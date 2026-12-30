from pathlib import Path
import argparse
import sys
import json
import time
import gc
import mmap
import re
import os
import tempfile
from html import unescape
from xml.sax.saxutils import escape
from collections import Counter
import networkx as nx
import shapely as sh
import shapely.geometry
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.road_network.c2_validation import reviews, recovery, probes, check_paths
from src.road_network.c2_healing import repair,drivable,road_id,TO_LONLAT
from src.road_network.c2_experiment import CACHE
from src.road_network.c2_benchmark import fixture,reference_status,benchmark,as_index,compare

RAW=ROOT/'data/raw'
FIELDS=('road_id','osmid','highway','name','ref','length','oneway_normalized','layer','bridge','tunnel',
        'access','motor_vehicle','vehicle','service','junction','maxspeed','repair_type','parent_road_id','is_repaired','road_origin')
def polygon(scope):
    features=json.loads((RAW/'c2_sabaragamuwa_district_boundaries.geojson').read_text())['features']
    if scope=='province':
        return sh.union_all([sh.geometry.shape(f['geometry']) for f in features])
    return sh.geometry.shape(next(f['geometry'] for f in features if f['properties']['district']==scope))

def add(g,u,v,k,r):
    if drivable(r):
        length=float(r['length'])
        if length>0 and np.isfinite(length):
            data={key:sys.intern(str(value)) for key,value in r.items() if key in FIELDS and value and key!='length'}
            data.update(road_id=road_id(u,v,k),length=length,oneway_normalized='forward' if str(r.get('oneway')).lower()=='true' else 'bidirectional')
            if r.get('noexit'):data['noexit']=str(r['noexit'])
            g.add_edge(u,v,key=k,**data)

def tag_ends(g):
    import osmium
    path=ROOT/'cache/sri-lanka-latest.osm.pbf'
    if not path.exists():
        return False
    f=osmium.FileProcessor(str(path),osmium.osm.NODE|osmium.osm.WAY)
    f.with_filter(osmium.filter.KeyFilter('noexit','barrier','highway','ele'))
    endpoints={n for n in g if len(set(g.pred[n])|set(g.succ[n]))==1}
    ways=set()
    for obj in f:
        if obj.is_node() and obj.id in g:
            attrs=g.nodes[obj.id]
            for key in ('barrier','noexit','highway','ele'):
                value=obj.tags.get(key)
                if value:
                    attrs[key]=value
        elif obj.is_way():
            if obj.tags.get('noexit')=='yes':
                ways.add(str(obj.id))
            if obj.tags.get('highway') and not drivable(obj.tags):
                for ref in obj.nodes:
                    if ref.ref in endpoints:
                        g.nodes[ref.ref]['excluded_way']=True
    for n in g:
        if len(set(g.pred[n])|set(g.succ[n]))==1:
            if any(e.get('osmid') in ways for *_,e in list(g.in_edges(n,data=True))+list(g.out_edges(n,data=True))):
                g.nodes[n]['noexit']='yes'
    return True

def ingest(scope,live):
    g=nx.MultiDiGraph(crs='EPSG:4326',dataset='C2_V2_experimental')
    if live:
        import osmnx as ox
        ox.settings.useful_tags_way=list(set(ox.settings.useful_tags_way)|set(FIELDS)|{'noexit'})
        ox.settings.useful_tags_node=list(set(ox.settings.useful_tags_node)|{'noexit','barrier'})
        raw=ox.graph_from_polygon(polygon(scope),network_type='drive',simplify=False,retain_all=True)
        for n,p in raw.nodes(data=True):
            g.add_node(n,**{k:v for k,v in p.items() if k in ('x','y','highway','noexit','barrier')})
        for u,v,k,r in raw.edges(keys=True,data=True):
            add(g,u,v,k,r)
        del raw
    else:
        # Schema-specific streaming reader for the stored unsimplified directed OSM graph.
        path=RAW/'c2_sabaragamuwa_raw_drive_network.graphml'
        with path.open('rb') as f, mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as m:
            keys=dict(re.findall(rb'<key id="([^"]+)" for="edge" attr.name="([^"]+)"',m[:6000]))
            keys={k:v.decode() for k,v in keys.items()}
            if b'edgedefault="directed"' not in m[:6000] or keys.get(b'd10')!='length':
                raise ValueError('Unexpected raw schema')
            nodes={int(z[1]):(float(z[2]),float(z[3])) for z in re.finditer(
                rb'<node id="(-?\d+)">\s*<data key="d7">([^<]+)</data>\s*<data key="d8">([^<]+)',m)}
            meta=json.loads((RAW/'c2_sabaragamuwa_osm_metadata.json').read_text())
            if len(nodes)!=meta['node_count']:
                raise ValueError('Incomplete raw nodes')
            if scope!='province':
                poly=polygon(scope)
                sh.prepare(poly)
                a=np.array(list(nodes.values()))
                nodes={n:p for (n,p),keep in zip(nodes.items(),sh.contains_xy(poly,a[:,0],a[:,1])) if keep}
            for n,(x,y) in nodes.items():
                g.add_node(n,x=x,y=y)
            attrs=re.compile(rb'<data key="(d\d+)">([^<]*)</data>')
            size=0
            for z in re.finditer(rb'<edge source="(-?\d+)" target="(-?\d+)" id="(\d+)">',m):
                size+=1
                u,v,k=map(int,z.groups())
                if u in nodes and v in nodes:
                    end=m.find(b'</edge>',z.end())
                    add(g,u,v,k,{keys[a]:unescape(b.decode()) for a,b in attrs.findall(m,z.end(),end)})
                elif u in nodes or v in nodes:
                    g.nodes[u if u in nodes else v]['boundary']=True
            if size!=meta['edge_count']:
                raise ValueError('Incomplete raw edges')
    g.remove_nodes_from(list(nx.isolates(g)))
    if not live:
        g.graph['pbf_end_tags']=tag_ends(g)
    g.graph['reviews']=reviews(ROOT/'data/qgis/v1/ground_truth/c2_ground_truth_v1.gpkg')
    if not g:
        raise ValueError('Empty graph')
    return g

def export(g,folder):
    dataset=g.graph.get("dataset","C2_V2_experimental")
    fields={name:'e'+str(i) for i,name in enumerate(FIELDS)}
    with (folder/'network.graphml').open('w',encoding='utf8',newline='') as xml,(folder/'network.geojson').open('w',encoding='utf8',newline='') as geo:
        xml.write('<?xml version="1.0" encoding="UTF-8"?>\n<graphml xmlns="http://graphml.graphdrawing.org/xmlns">\n')
        for key in ['x','y']:
            xml.write(f'<key id="{key}" for="node" attr.name="{key}" attr.type="double"/>\n')
        for k,i in fields.items():
            dtype='double' if k=='length' else 'string'
            xml.write(f'<key id="{i}" for="edge" attr.name="{k}" attr.type="{dtype}"/>\n')
        xml.write('<key id="crs" for="graph" attr.name="crs" attr.type="string"/><key id="dataset" for="graph" attr.name="dataset" attr.type="string"/><graph edgedefault="directed"><data key="crs">EPSG:4326</data><data key="dataset">'+escape(dataset)+'</data>\n')
        coords={}
        for n,r in g.nodes(data=True):
            x,y=r['x'],r['y']
            coords[n]=[x,y]
            xml.write(f'<node id="{n}"><data key="x">{x}</data><data key="y">{y}</data></node>\n')
        geo.write('{"type":"FeatureCollection","features":[\n')
        ids=set()
        for index,(u,v,k,r) in enumerate(g.edges(keys=True,data=True)):
            if r['road_id'] in ids:
                raise ValueError('Duplicate road_id')
            ids.add(r['road_id'])
            data=''.join(f'<data key="{fields[name]}">{escape(str(value))}</data>' for name,value in r.items() if name in fields)
            xml.write(f'<edge source="{u}" target="{v}" id="{k}">{data}</edge>\n')
            feature=dict(type='Feature',id=r['road_id'],properties=dict(r,source=str(u),target=str(v),edge_key=k,dataset=dataset),
                         geometry=dict(type='LineString',coordinates=[coords[u],coords[v]]))
            if index:geo.write(',\n')
            geo.write(json.dumps(feature,ensure_ascii=False,separators=(',',':'),allow_nan=False))
        xml.write('</graph></graphml>')
        geo.write('\n]}')

def counts(g):
    return dict(nodes=len(g),edges=g.number_of_edges(),weak=nx.number_weakly_connected_components(g),
                strong=nx.number_strongly_connected_components(g),
                dangling=sum(len(set(g.pred[n])|set(g.succ[n]))==1 for n in g),
                sinks=sum(g.out_degree(n)==0 for n in g))

def fixture_scores(original,healed):
    # Construct expected connectivity independently from the four positive layouts.
    expected=original.copy()
    def add(a,b):
        expected.add_edge(a,b)
    expected=nx.contracted_nodes(expected,1,2,self_loops=False,copy=False)
    expected.nodes[1]['x'],expected.nodes[1]['y']=TO_LONLAT.transform(460001.5,470000)
    add(5,6)
    expected.remove_edge(24,25)
    expected.remove_edge(26,27)
    lon,lat=TO_LONLAT.transform(467200,470000)
    expected.add_node('center',x=lon,y=lat)
    for u,v in [(24,25),(26,27)]:
        add(u,'center');add('center',v)
    expected.remove_edge(30,31)
    expected.nodes[29]['x'],expected.nodes[29]['y']=TO_LONLAT.transform(468403,470000)
    add(30,29);add(29,31)
    ref=as_index(expected)
    return {k:compare(ref,as_index(graph),samples=100) for k,graph in [('before',original),('after',healed)]}

def main(scope,live,snap,bridge,angle):
    out=CACHE/('v2_live' if live else 'v2')/scope
    out.mkdir(parents=True,exist_ok=True)
    start=time.perf_counter()
    test=scope=='fixture'
    g=fixture() if test else ingest(scope,live)
    ingested=time.perf_counter()
    print('ingested',scope,len(g),ingested-start,flush=True)
    before=counts(g)
    checks=reference_status() if scope=='province' else []
    original=g.copy() if test or any(c['ready'] for c in checks) else None
    trials=recovery(g) if scope=='province' and not live else None
    paths=probes(g)
    rows,ends,actions=repair(g,snap,bridge,angle)
    reachability=check_paths(g,paths,rows)
    healed=time.perf_counter()
    print('screened',scope,len(rows),len(actions),healed-start,flush=True)
    after=counts(g)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        folder=Path(tmp)
        export(g,folder)
        exported=time.perf_counter()
        scores={}
        if test:
            (folder/'input').mkdir()
            export(original,folder/'input')
            for ext in ['graphml','geojson']:
                os.replace(folder/'input'/('network.'+ext),out/('input.'+ext))
            scores={'synthetic':fixture_scores(original,g)}
        elif original is not None:
            scores=benchmark(original,g)
        for i,r in enumerate(rows):
            r['points']=[TO_LONLAT.transform(*p)[::-1] for p in r.pop('xy')]
            r['id']=f"{r['kind']}-{i+1}"
        (folder/'events.json').write_text(json.dumps(rows),encoding='utf8')
        (folder/'ends.json').write_text(json.dumps(ends),encoding='utf8')
        if trials:
            (folder/'recovery.json').write_text(json.dumps(trials.pop('samples')),encoding='utf8')
            os.replace(folder/'recovery.json',out/'recovery.json')
        summary=dict(reachability=reachability,recovery=trials,decisions=Counter(r['decision'] for r in rows),
                     pbf_end_tags=g.graph.get('pbf_end_tags',False),scope=scope,reference=checks,topo=scores,source='synthetic' if test else 'OSMnx Overpass' if live else 'stored directed raw OSM',
                     snap=snap,bridge=bridge,angle=angle,before=before,after=after,
                     classification=Counter(ends.values()),repairs=Counter(r['kind'] for r in rows if r['status']=='repaired'),
                     blocked=Counter(r['reason'] for r in rows if r['status']=='blocked'),
                     changed_edges=len(actions),ingest_s=ingested-start,through_healing_s=healed-start,
                     through_export_s=exported-start)
        (folder/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf8')
        for name in ['network.graphml','network.geojson','events.json','ends.json','summary.json']:
            os.replace(folder/name,out/name)
        print(summary,flush=True)
    del g
    gc.collect()

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--scope',choices=['province','Ratnapura','Kegalle','fixture','all'],default='province')
    p.add_argument('--overpass',action='store_true')
    p.add_argument('--snap',type=float,default=5)
    p.add_argument('--bridge',type=float,default=30)
    p.add_argument('--angle',type=float,default=60)
    args=p.parse_args()
    if args.overpass and args.scope=='fixture':p.error('Choose a geographical area')
    for area in (['fixture','Kegalle','Ratnapura','province'] if args.scope=='all' else [args.scope]):
        main(area,args.overpass and area!='fixture',args.snap,args.bridge,args.angle)
