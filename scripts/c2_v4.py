"""Reassess the V3 candidate cohort without changing historical datasets."""
import gc
import gzip
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time
from collections import Counter

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.c2_v2 import polygon, counts, export
from src.road_network.c2_evidence import V3,PBF
from src.road_network.c2_v3 import load
from src.road_network.c2_v4 import finalize,source_context
from src.road_network.c2_validation import reviews,probes,check_paths
from src.road_network.c2_map import pack,SCOPES

V4=V3.parent/'v4'

def run(scope,context,stage):
    start=time.perf_counter()
    base=V3/scope
    out=stage/scope
    out.mkdir()
    summary=json.loads((base/'summary.json').read_bytes())
    g,rows,labels=load(scope,{'extra':{}},folder_root=V3)
    print(scope,'loaded',len(g),flush=True)
    for n,p in g.nodes(data=True):
        kind=labels.get(str(n))
        if kind=='excluded_way_end':
            p['excluded_way']=True
        if kind=='boundary':
            p['boundary']=True
        for k in ('barrier','ele','highway','noexit'):
            if k in context[1].get(n,{}):
                p[k]=context[1][n][k]
    g.graph['reviews']=reviews(ROOT/'data/qgis/v1/ground_truth/c2_ground_truth_v1.gpkg')
    paths=probes(g)
    decisions,ends,actions=finalize(g,rows,context,polygon(scope))
    if decisions['processed']!=summary['previous_candidates']:
        raise ValueError('Candidate mismatch')
    stats=counts(g)
    routes=check_paths(g,paths,[r for r in rows if r.get('screening_reason')])
    if stats['weak']>summary['after']['weak'] or stats['sinks']>summary['after']['sinks']:
        raise ValueError('Connectivity regression')
    if not actions and stats!=summary['after']:
        raise ValueError('Graph changed without actions')
    original=summary['after']
    summary.update(decisions)
    summary.update(version='v4',source='V3 network + automatic candidate reassessment',
                   v3_stats=original,after=stats,v4_reachability=routes,
                   v4_decision_s=time.perf_counter()-start)
    print(scope,decisions,flush=True)
    if actions:
        g.graph['dataset']='C2_V4_experimental'
        export(g,out)
        labels={str(n):ends.get(n,'unresolved') for n in g if len(set(g.pred[n])|set(g.succ[n]))==1}
        summary['classification']=Counter(labels.values())
        summary['topo']={}
    else:
        for name in ('network.geojson','network.graphml'):
            shutil.copyfile(base/name,out/name)
    del g
    gc.collect()
    audit=dict(input_version='v3',decisions=decisions,changes=actions,
               candidates=[{k:r.get(k) for k in ('id','decision','reason','rejection_type','screening_reason','checks')}
                           for r in rows if r['kind']!='access_filter'])
    for name,data in [('summary',summary),('events',rows),('ends',labels),('audit',audit)]:
        (out/(name+'.json')).write_text(json.dumps(data,allow_nan=False),encoding='utf8')
    packed=pack(out)
    if packed['repairs']!=decisions['decisions']['repaired']:
        raise ValueError('Map mismatch')
    with gzip.open(out/'district_map.json.gz','wt',encoding='utf8',compresslevel=2) as stream:
        stream.write(json.dumps(packed,separators=(',',':'),ensure_ascii=False))

def main():
    rows=[r for s in SCOPES for r in json.loads((V3/s/'events.json').read_bytes()) if r['decision']=='uncertain']
    context=source_context(rows,PBF)
    print('PBF context loaded',len(context[0]),flush=True)
    with tempfile.TemporaryDirectory(dir=V4.parent) as tmp:
        stage=Path(tmp)
        for scope in SCOPES:
            run(scope,context,stage)
            gc.collect()
        V4.mkdir(exist_ok=True)
        for scope in SCOPES:
            dest=V4/scope
            dest.mkdir(exist_ok=True)
            for f in sorted((stage/scope).iterdir(),key=lambda p:p.name=='summary.json'):
                os.replace(f,dest/f.name)

if __name__=='__main__':
    main()
