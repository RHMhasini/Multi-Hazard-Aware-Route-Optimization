"""Run the full provincial endpoint rescan against immutable V4 inputs."""
import sys
from pathlib import Path
import time, json, tempfile, os, shutil
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import osmium
import shapely as sh
from scripts.c2_v2 import counts,export,polygon
from src.road_network.c2_evidence import V3,PBF,Terrain
from src.road_network.c2_obstacles import obstacle_index
from src.road_network.c2_v3 import load
from src.road_network.c2_v5 import scan,trial
from src.road_network.c2_validation import reviews,probes,check_paths

BASE=V3.parent/'v4'
OUT=V3.parent/'v5'/'province'

def context(ids):
    nodes={n.id:dict(n.tags) for n in osmium.FileProcessor(str(PBF),osmium.osm.NODE).with_filter(osmium.filter.IdFilter(list(ids)))}
    ways={}
    for w in osmium.FileProcessor(str(PBF),osmium.osm.WAY).with_filter(osmium.filter.KeyFilter('highway')):
        seq=[n.ref for n in w.nodes]
        if not ids.isdisjoint(seq):
            ways[str(w.id)]=(seq,dict(w.tags))
    return ways,nodes

def main():
    start=time.perf_counter()
    base=BASE/'province'
    previous=json.loads((base/'summary.json').read_bytes())
    labels=json.loads((base/'ends.json').read_bytes())
    ways,nodes=context({int(n) for n in labels if int(n)>0})
    area=polygon('province')
    sh.prepare(area)
    outside=set()
    neighbors={t for seq,_ in ways.values() for t in seq if t not in nodes}
    for n in osmium.FileProcessor(str(PBF),osmium.osm.NODE).with_filter(osmium.filter.IdFilter(list(neighbors))):
        if not area.covers(sh.Point(n.location.lon,n.location.lat)):outside.add(n.id)
    print('Source context',len(ways),len(nodes),flush=True)
    def blocked(windows,extra,ways,nodes):
        additional={n for n in extra if n>0 and n not in nodes}
        if additional:
            new_ways,new_nodes=context(additional)
            ways.update(new_ways)
            nodes.update(new_nodes)
        return obstacle_index([w.bounds for w in windows])
    g,_,_=load('province',{'extra':{}},folder_root=BASE)
    g.graph['reviews']=reviews(ROOT/'data/qgis/v1/ground_truth/c2_ground_truth_v1.gpkg')
    print('Loaded V4 graph',len(g),flush=True)
    tests=probes(g)
    rows,audit,actions=scan(g,labels,area,Terrain(),blocked,ways,nodes,outer=outside)
    print('Scanned',audit['scanned'],audit['geometry_counts'],len(actions),flush=True)
    features=[]
    for r in rows:
        proposal=trial(g,r)
        if proposal:
            r['trial']=proposal
            features.append(dict(type='Feature',geometry=dict(type='MultiLineString',
                coordinates=[[p[::-1] for p in line] for line in proposal['geometry']]),
                properties=dict(candidate=r['id'],usage='unverified_trial_only',routing=False,
                    gap_m=r['distance'],turn=r.get('turn'),blocks=r['checks']['blocks'],
                    **{k:v for k,v in proposal.items() if k!='geometry'})))
            print(r['id'],r['u'],r['v'],proposal,flush=True)
    after=counts(g)
    before=previous['after']
    if after['weak']>before['weak'] or after['sinks']>before['sinks'] or (not actions and after!=before):
        raise ValueError('Connectivity regression')
    audit['actions']=actions
    routes=check_paths(g,tests,rows)
    final={str(n):('boundary' if n in audit['boundary_nodes'] else labels.get(str(n),'unresolved'))
           for n in g if len(set(g.pred[n])|set(g.succ[n]))==1}
    decisions=Counter(r['decision'] for r in rows)
    rows.sort(key=lambda r:('trial' not in r,r['decision']!='repaired'))
    summary=dict(scope='province',version='v5',source='V4 provincial rescan',before=before,after=after,
                 classification=Counter(final.values()),decisions={k:decisions[k] for k in ('repaired','rejected')},
                 reachability=routes,reference=previous['reference'],topo={},scanned=audit['scanned'],
                 processed=len(rows),geometry_counts=audit['geometry_counts'],new_gap_repairs=decisions['repaired'],
                 trials=sum('trial' in r for r in rows),through_healing_s=time.perf_counter()-start)
    OUT.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        dest=Path(tmp)
        (dest/'trials.geojson').write_text(json.dumps(dict(type='FeatureCollection',features=features),allow_nan=False),encoding='utf8')
        if actions:
            g.graph['dataset']='C2_V5_experimental'
            export(g,dest)
        else:
            for file in ('network.graphml','network.geojson'):shutil.copyfile(base/file,dest/file)
        summary['through_export_s']=time.perf_counter()-start
        for name,data in [('events',rows),('audit',audit),('ends',final),('summary',summary)]:
            (dest/(name+'.json')).write_text(json.dumps(data,allow_nan=False),encoding='utf8')
        for f in sorted(dest.iterdir(),key=lambda f:f.name=='summary.json'):os.replace(f,OUT/f.name)
    print(summary,flush=True)

if __name__=='__main__':main()
