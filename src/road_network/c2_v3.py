"""V3 motor-vehicle network. Keep original geometry, node identity and direction."""
from collections import Counter
from math import dist, isfinite
import json
import networkx as nx
import shapely as sh
from .c2_evidence import V2, allow, restricted
from .c2_healing import TO_METRES
from .c2_refinement import bend


def load(scope, evidence, *, folder_root=V2):
    folder=folder_root/scope
    g=nx.MultiDiGraph(crs='EPSG:4326',dataset='C2_V3_experimental')
    with (folder/'network.geojson').open('rb') as f:
        for line in f:
            if not line.startswith(b'{"type":"Feature",'):
                continue
            feature=json.loads(line.strip().rstrip(b','))
            r=feature['properties']
            u,v=int(r.pop('source')),int(r.pop('target'))
            k=r.pop('edge_key')
            r.pop('dataset')
            for n,(lon,lat) in zip((u,v),feature['geometry']['coordinates']):
                if n not in g:
                    g.add_node(n,x=lon,y=lat)
            if g.has_edge(u,v,k):
                raise ValueError('Duplicate V2 edge key')
            r.update(evidence['extra'].get(str(r.get('osmid')),{}))
            g.add_edge(u,v,key=k,**r)
    summary=json.loads((folder/'summary.json').read_text())
    if (len(g),g.number_of_edges())!=(summary['after']['nodes'],summary['after']['edges']):
        raise ValueError('Incomplete V2 network')
    return g,json.loads((folder/'events.json').read_text()),json.loads((folder/'ends.json').read_text())


def route(g,u,v):
    try:
        return round(nx.shortest_path_length(g,u,v,weight='length'),2)
    except nx.NetworkXNoPath:
        return None


def restore(g,area,evidence):
    events=[]
    original=set(g)
    for way,data in evidence['ways'].items():
        tags,ids=data['tags'],data['nodes']
        if not allow(tags) or len(set(ids))!=len(ids) or len(ids)<2:
            continue
        if ids[0] not in original or ids[-1] not in original:
            continue
        nodes=[evidence['nodes'][str(n)] for n in ids]
        if any(restricted(p) or p.get('access') in ('no','private') or p.get('noexit')=='yes' for x,y,p in nodes):
            continue
        coords=[(x,y) for x,y,p in nodes]
        line=sh.LineString(coords)
        if not line.is_simple or not area.covers(line):
            continue
        if any(n in g and dist((g.nodes[n]['x'],g.nodes[n]['y']),point)>1e-7 for n,point in zip(ids,coords)):
            continue
        order=ids[::-1] if tags.get('oneway')=='-1' else ids
        directed=tags.get('oneway') in ('yes','1','true','-1')
        pairs=list(zip(order,order[1:]))
        if any(g.has_edge(a,b) or g.has_edge(b,a) for a,b in pairs):
            continue
        xy={n:TO_METRES.transform(*p) for n,p in zip(ids,coords)}
        lengths=[dist(xy[a],xy[b]) for a,b in pairs]
        if not all(isfinite(d) and d>0 for d in lengths):
            continue
        u,v=order[0],order[-1]
        before=route(g,u,v)
        for n,(x,y) in zip(ids,coords):
            if n not in g:
                g.add_node(n,x=x,y=y)
        changes=[]
        for (a,b),length in zip(pairs,lengths):
            for s,t in ([(a,b)] if directed else [(a,b),(b,a)]):
                road_id=f'C3_OSM_{way}_{s}_{t}'
                g.add_edge(s,t,**tags,osmid=way,length=length,road_id=road_id,
                           oneway_normalized='forward' if directed else 'bidirectional',
                           road_origin='osm_pbf',repair_type='access_filter',is_repaired=True)
                changes.append(road_id)
        after=route(g,u,v)
        if after is None or (before is not None and after>before):
            raise ValueError('Source restoration failed routing check')
        path=[[g.nodes[n]['y'],g.nodes[n]['x']] for n in order]
        events.append(dict(id='osm-'+way,kind='access_filter',status='repaired',decision='repaired',
                    reason='motor_vehicle_override',confidence='OSM source',u=str(u),v=str(v),
                    distance=round(sum(lengths),2),points=[path[0],path[-1]],roads=[],updated=[path],
                    name=tags.get('name',way),way=way,oneway=directed,edge_ids=changes,
                    route_before_m=before,route_after_m=after))
    return events


def audit(g,ends,area_events,terrain):
    xy={n:TO_METRES.transform(p['x'],p['y']) for n,p in g.nodes(data=True)}
    edges=list(dict.fromkeys((min(u,v),max(u,v)) for u,v in g.edges()))
    counts=Counter()
    for a,b in edges:
        for s,t in ((a,b),(b,a)):
            ways=[e.get('osmid') for e in g.get_edge_data(s,t,default={}).values()]
            counts['duplicate_arcs']+=len(ways)-len(set(ways))
    lines=sh.linestrings([[xy[a],xy[b]] for a,b in edges])
    counts['invalid_geometry']=int((~sh.is_valid(lines)).sum())
    counts['submetre_segments']=int((sh.length(lines)<1).sum())
    counts['small_components']=sum(len(c)<=5 for c in nx.weakly_connected_components(g))
    tree=sh.STRtree(lines)
    left,right=tree.query(lines,predicate='crosses')
    counts['interior_crossings']=len(left)//2
    flags=[]
    for i,j in zip(left,right):
        if i<j:
            point=lines[i].intersection(lines[j])
            flags.append(dict(type='crossing',a=edges[i],b=edges[j],xy=point.coords[0]))
    for n in g:
        neighbors=set(g.pred[n])|set(g.succ[n])
        if len(neighbors)!=1 or n<0 or ends.get(str(n))=='boundary':
            continue
        prev=next(iter(neighbors))
        p=sh.Point(xy[n])
        for j in tree.query(p,predicate='dwithin',distance=5):
            a,b=edges[j]
            if {prev,n}&{a,b}:
                continue
            foot=lines[j].interpolate(lines[j].project(p))
            kind='near_vertex' if min(dist(xy[k],foot.coords[0]) for k in (a,b))<0.25 else 'undershoot'
            turn=bend(xy[prev],xy[n],foot.coords[0])
            counts[kind]+=1
            flags.append(dict(type=kind,node=n,target=[a,b],gap_m=round(p.distance(foot),3),turn=round(turn,2)))
        for j in tree.query(sh.LineString([xy[prev],xy[n]]),predicate='crosses'):
            hit=lines[j].intersection(sh.LineString([xy[prev],xy[n]]))
            if p.distance(hit)<=5:
                counts['overshoot']+=1
                flags.append(dict(type='overshoot',node=n,target=edges[j],overrun_m=round(p.distance(hit),3)))
    for event in area_events:
        coords=event.get('updated',[event['points']])[0] if event['kind']=='access_filter' else event['points']
        samples=[terrain.at(*p) for p in coords]
        z=[v for v in samples if v is not None]
        event['terrain_m']=[min(z),max(z)] if z else None
        sides=[]
        for key in ('u','v'):
            nodes=list(map(int,event[key].split('/')))
            links=(list(g.in_edges(nodes[0],data=True))+list(g.out_edges(nodes[0],data=True)))
            sides.append([e for a,b,e in links if len(nodes)==1 or nodes[1] in (a,b)])
        def values(k):
            return [sorted({e[k] for e in side if e.get(k)}) for side in sides]
        event['surfaces']=values('surface')
        event['classes']=values('highway')
        event['common_way']=bool(set.intersection(*map(set,values('osmid'))))
        event['terrain_warning']=bool(z and len(z)>1 and max(z)-min(z)>max(3.,event['distance']*.2))
        if event['kind']!='access_filter':
            # Priority for manual corroboration, never a probability or a repair trigger.
            match=lambda vs:bool(vs[0] and vs[0]==vs[1])
            event['priority']=sum((event['distance']<=10,event.get('turn',180)<=20,
                                    match(event['classes']),match(event['surfaces']),event['common_way']))
    return dict(counts=counts,flags=flags)

def reconcile(rows,summary):
    # One way can repair multiple gaps. Count the two units separately.
    corrections=[r for r in rows if r['kind']=='access_filter']
    baseline=[r for r in rows if r['kind']!='access_filter']
    arcs={}
    for row in corrections:
        for rid in row['edge_ids']:
            s,t=rid.split('_')[-2:]
            arcs[s,t]=row
    for row in baseline:
        if row['kind'] not in ('bridge','snap'):
            continue
        a,b=row['u'],row['v']
        correction=arcs.get((a,b)) or arcs.get((b,a))
        if correction is None:
            continue
        if (a,b) not in arcs:
            a,b=b,a
            row['points'].reverse()
        row.setdefault('previous_reason',row['reason'])
        row.update(u=a,v=b,decision='repaired',status='repaired',confidence='OSM source',
                   name=correction['name'],way=correction['way'],reason='source_segment_restored',
                   oneway=correction['oneway'],updated=[row['points']])
    summary['decisions']=Counter(r['decision'] for r in baseline)
    summary['new_gap_repairs']=summary['decisions']['repaired']
    summary['terrain_samples']=sum(r.get('terrain_m') is not None for r in baseline)
    rows[:]=sorted(baseline,key=lambda r:(r['status']!='repaired',-r.get('priority',0)))+corrections

def compare_routes(g,rows):
    # Measure every route against the same unchanged V2 edge set.
    old=nx.subgraph_view(g,filter_edge=lambda u,v,k:not g[u][v][k].get('is_repaired'))
    for row in rows:
        if row['status']!='repaired':
            continue
        a,b=int(row['u']),int(row['v'])
        row['route_before_m']=route(old,a,b)
        row['route_after_m']=route(g,a,b)
        if row['route_after_m'] is None or (row['route_before_m'] is not None and row['route_after_m']>row['route_before_m']):
            raise ValueError('Route regression')
