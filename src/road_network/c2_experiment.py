"""Separate offline screening snapshots and isolated directed repair experiments."""
import hashlib
import json
import math
import os
import sqlite3
import sys
from pathlib import Path
from time import perf_counter

import networkx as nx
from pyproj import Transformer

from .c2_refinement import classify, permitted
from .c2_topology_detection import SEMANTIC_ATTRIBUTES
from .c2_topology_repair import repair_candidates

ROOT = Path(__file__).resolve().parents[2]
V1 = ROOT / 'data/shared/v1'
CACHE = ROOT / 'data/processed/c2_experiment'
GRAPH = V1 / 'c2_sabaragamuwa_road_network_v1.graphml'
ROADS = V1 / 'c2_sabaragamuwa_roads_v1.geojson'
SNAPSHOT = CACHE / 'screening.json'


def project(g):
    transform = Transformer.from_crs(4326, 5235, always_xy=True)
    return {n: transform.transform(p['x'],p['y']) for n,p in g.nodes(data=True)}


def coordinates(g, n):
    return [g.nodes[n]['y'], g.nodes[n]['x']]


def describe(g, row):
    u,v = row['endpoint_u'], row['endpoint_v']
    return dict(id=row['candidate_id'], u=str(u), v=str(v),
                points=[coordinates(g,u),coordinates(g,v)],
                distance=row['distance_m'], angle=row['heading_deviation_degrees'],
                turn=round(row['turn'],2), status=row['status'], queue=row['queue'],
                directions=row['directions'], reasons=row['reasons'],
                missing=row['semantic_missing_attributes'], conflicts=row['semantic_conflicts'])


def build_snapshot():
    metadata=json.loads((V1/'c2_dataset_metadata_v1.json').read_text())
    start=perf_counter()
    g=nx.MultiDiGraph(crs='EPSG:4326')
    digest=hashlib.sha256()
    with ROADS.open('rb') as f:
        for line in f:
            digest.update(line)
            if b'"Feature"' not in line:
                continue
            r=json.loads(line.strip().strip(b','))['properties']
            u,v=r['source'],r['target']
            for n,side in [(u,'source'),(v,'target')]:
                if n not in g:
                    g.add_node(n,x=float(r[side+'_lon']),y=float(r[side+'_lat']))
            g.add_edge(u,v,key=int(r['edge_key']),**{k:sys.intern(r[k]) for k in SEMANTIC_ATTRIBUTES if r.get(k)})
    if (digest.hexdigest()!=metadata['exports'][ROADS.name]['sha256']
            or len(g)!=metadata['nodes'] or g.number_of_edges()!=metadata['directed_edges']):
        raise ValueError('V1 export failed integrity checks')
    xy=project(g)
    result=dict(nodes=len(g),edges=g.number_of_edges(),sha256=digest.hexdigest(),runs={})
    centers={}
    for policy in ('original','guarded'):
        t=perf_counter()
        rows=classify(g,xy,policy)
        items=[]
        for row in rows:
            item=describe(g,row)
            items.append(item)
            centers[item['id']]=row['endpoint_u']
        result['runs'][policy]=dict(seconds=round(perf_counter()-t,3),items=items)
        print(policy,len(items),flush=True)
    # A bounded local window per pair avoids sending the entire provincial layer to Leaflet.
    from collections import defaultdict
    bins=defaultdict(list)
    for n,(x,y) in xy.items():
        bins[math.floor(x/500),math.floor(y/500)].append(n)
    result['roads']={}
    for cid,u in centers.items():
        x,y=xy[u]
        edges=set()
        for i in range(math.floor(x/500)-1,math.floor(x/500)+2):
            for j in range(math.floor(y/500)-1,math.floor(y/500)+2):
                for n in bins[i,j]:
                    if math.dist(xy[n],xy[u])<=500:
                        for v in set(g.succ[n])|set(g.pred[n]):
                            edges.add(tuple(sorted((n,v))))
        result['roads'][cid]=[[coordinates(g,a),coordinates(g,b)] for a,b in sorted(edges)]
    CACHE.mkdir(exist_ok=True,parents=True)
    tmp=SNAPSHOT.with_suffix('.tmp')
    tmp.write_text(json.dumps(result,separators=(',',':')),encoding='utf8')
    os.replace(tmp,SNAPSHOT)
    print('Snapshot ready',round(perf_counter()-start,2),flush=True)

def province(policy):
    with SNAPSHOT.open(encoding='utf8') as stream:
        data=json.load(stream)
    run=data['runs'][policy]
    db=ROOT/'data/qgis/v1/ground_truth/c2_ground_truth_v1.gpkg'
    labels={}
    if db.exists():
        try:
            con=sqlite3.connect(db.as_uri()+'?mode=ro',uri=True,timeout=1)
            try:
                labels=dict(con.execute('SELECT candidate_id,manual_classification FROM candidate_reviews'))
            finally:
                con.close()
        except sqlite3.Error:
            labels={}
    original={r['id']:r['status'] for r in data['runs']['original']['items']}
    for item in run['items']:
        item.update(review=labels.get(item['id']) or 'unreviewed', roads=data['roads'][item['id']],
                    original=original.get(item['id'],'outside radius'))
    run.update(nodes=data['nodes'],edges=data['edges'],sha256=data['sha256'],
               mode='province',policy=policy,repairs=0)
    return run


def apply_verified(g, rows, approvals):
    # Refuse ambiguous competing connectors. Never assume access or reverse travel.
    from collections import Counter
    allowed=permitted(rows,approvals)
    byid={r['candidate_id']:r for r in rows}
    use=Counter(byid[a['candidate_id']][k] for a in allowed for k in ('endpoint_u','endpoint_v'))
    accepted=[]
    for a in allowed:
        r=byid[a['candidate_id']]
        if any(use[r[k]]!=1 for k in ('endpoint_u','endpoint_v')):
            continue
        attrs=a['edge_attributes']
        if any(end[k]['values']!=[attrs[k]] for end in r['endpoint_semantics'].values()
               for k in ('layer','bridge','tunnel')):
            continue
        accepted.append(a)
    token=hashlib.sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest()
    return repair_candidates(g,rows,accepted,candidate_report_sha256=token)


def simulation(policy):
    # Isolated test graph with known directed paths. Coordinates are illustrative.
    inverse=Transformer.from_crs(5235,4326,always_xy=True)
    g=nx.MultiDiGraph(crs='EPSG:4326',dataset='synthetic_only')
    tags=dict(highway='service',service='driveway',vehicle='yes',motor_vehicle='yes',
              access='yes',layer='0',bridge='no',tunnel='no',oneway_normalized='forward')
    cases=[('Short gap',4,5),('Angled link',16,30),('Wide link',26,52),
           ('Bridge conflict',12,0),('Unknown access',8,0),('Independent ends',9,0),
           ('Wrong direction',10,0),('Sharp turn',14,80)]
    known={}
    for i,(label,d,angle) in enumerate(cases):
        x,y=460000+(i%4)*400,470000+(i//4)*400
        rad=math.radians(angle)
        a,u,v,b=range(4*i,4*i+4)
        for n,p in zip((a,u,v,b),[(x-80,y),(x,y),(x+d,y),(x+d+80*math.cos(rad),y+80*math.sin(rad))]):
            lon,lat=inverse.transform(*p)
            g.add_node(n,x=lon,y=lat)
        right=tags.copy()
        if label=='Bridge conflict':
            right.update(bridge='yes',layer='1')
        if label=='Unknown access':
            right.pop('access')
        g.add_edge(a,u,**tags)
        g.add_edge(*((b,v) if label=='Wrong direction' else (v,b)),**right)
        if i<3:
            g.add_edge(u,v,**tags)
            known[u,v]=g.edges[u,v,0].copy()
    for u,v in known:
        g.remove_edge(u,v)
    start=perf_counter()
    xy=project(g)
    rows=classify(g,xy,policy)
    lookup={frozenset((r['endpoint_u'],r['endpoint_v'])):r for r in rows}
    approvals=[]
    for (u,v),evidence in known.items():
        r=lookup.get(frozenset((u,v)))
        if r:
            approvals.append(dict(candidate_id=r['candidate_id'],approved=True,
                direction='u_to_v' if r['endpoint_u']==u else 'v_to_u',
                reason='Known synthetic reference edge',edge_attributes=dict(
                direction_source='component2_explicit_approval',oneway_normalized='forward',
                layer=evidence['layer'],bridge=evidence['bridge'],tunnel=evidence['tunnel'])))
    h,report=apply_verified(g,rows,approvals)
    for edit in report["accepted_repairs"]:
        data=h.edges[edit["source"],edit["target"],edit["edge_key"]]
        data.update(length=str(edit["distance_m"]),is_synthetic="true",
                    method="short_connector" if edit["distance_m"]<=5 else "directional_bridge")
    items=[]
    for i,(label,d,angle) in enumerate(cases):
        a,u,v,b=range(4*i,4*i+4)
        row=lookup.get(frozenset((u,v)))
        item=describe(g,row) if row else dict(id=f'outside-{i}',u=str(u),v=str(v),
            points=[coordinates(g,u),coordinates(g,v)],distance=d,angle=angle,
            turn=angle,status='outside',queue='outside_radius',missing=[],conflicts=[],
            reasons=['outside_radius'],directions=[])
        repaired=h.has_edge(u,v)
        item.update(label=label,review='reference link' if (u,v) in known else 'no authorization',
                    roads=[[coordinates(g,a),coordinates(g,u)],[coordinates(g,v),coordinates(g,b)]],
                    repaired=repaired,method=h.edges[u,v,0]['method'] if repaired else '')
        if repaired:
            item['points']=[coordinates(g,u),coordinates(g,v)]
        items.append(item)
    return dict(mode='simulation',policy=policy,nodes=len(g),edges=g.number_of_edges(),
                repairs=report['counts']['accepted_repair_count'],items=items,
                seconds=round(perf_counter()-start,4)),g,h


def geojson(g):
    features=[]
    for u,v,k,attrs in g.edges(keys=True,data=True):
        features.append(dict(type='Feature',geometry=dict(type='LineString',
            coordinates=[coordinates(g,n)[::-1] for n in (u,v)]),
            properties=dict(attrs,source=u,target=v,key=k,dataset='synthetic_only')))
    return dict(type='FeatureCollection',features=features)
