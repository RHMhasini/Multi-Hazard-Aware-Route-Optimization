"""Build isolated V3 outputs from immutable V2 road exports and the local OSM extract."""
from pathlib import Path
import sys, os, json, tempfile, time, argparse, gc
from collections import Counter
import networkx as nx
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.c2_v2 import counts, export, polygon
from src.road_network.c2_validation import probes,check_paths
from src.road_network.c2_evidence import source,Terrain,V2,V3
from src.road_network.c2_v3 import load,restore,audit,reconcile,compare_routes
from src.road_network.c2_benchmark import reference_status,benchmark
from src.road_network.c2_map import pack


def main(scope):
    start=time.perf_counter()
    evidence=source()
    terrain=Terrain()
    g,baseline,ends=load(scope,evidence)
    print(scope,'loaded',len(g),flush=True)
    before=counts(g)
    paths=probes(g)
    checks=reference_status() if scope=='province' else []
    original=g.copy() if any(x['ready'] for x in checks) else None
    if any(r['status']=='repaired' for r in baseline):
        raise ValueError('Rebaseline V3 after V2 repair changes')
    changes=restore(g,polygon(scope),evidence)
    rows=changes+baseline
    print(scope,'source corrections',len(changes),flush=True)
    report=audit(g,ends,rows,terrain)
    routes=check_paths(g,paths,[])
    after=counts(g)
    added=sum(len(c['edge_ids']) for c in changes)
    if (after['edges']!=before['edges']+added or after['weak']>before['weak']
            or report['counts']['invalid_geometry'] or report['counts']['duplicate_arcs']):
        raise ValueError('Topology check failed')
    for e in changes:
        if e['oneway']:
            for rid in e['edge_ids']:
                _,_,_,s,t=rid.split('_')
                if g.has_edge(int(t),int(s)):
                    raise ValueError('Unexpected reverse link')
    ends={str(n):ends.get(str(n),'unresolved') for n in g if len(set(g.pred[n])|set(g.succ[n]))==1}
    elapsed=time.perf_counter()-start
    folder=V3/scope
    folder.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        dest=Path(tmp)
        export(g,dest)
        scores=benchmark(original,g) if original is not None else {}
        summary=dict(scope=scope,version='v3',source='V2 + OSM motor vehicle access',before=before,after=after,
            reachability=routes,reference=checks,topo=scores,classification=Counter(ends.values()),
            decisions=Counter(r['decision'] for r in rows),changed_edges=added,source_ways=len(changes),
            previous_candidates=len(baseline),new_gap_repairs=0,audit=report['counts'],
            terrain_samples=sum(r['terrain_m'] is not None for r in rows),
            through_healing_s=elapsed,through_export_s=time.perf_counter()-start)
        reconcile(rows,summary)
        compare_routes(g,rows)
        for name,data in [('events',rows),('summary',summary),('ends',ends),('audit',report)]:
            (dest/(name+'.json')).write_text(json.dumps(data),encoding='utf8')
        del g
        gc.collect()
        # Validate final feature and directed-edge counts before publishing.
        checked=pack(dest)
        if checked['repairs']!=summary['new_gap_repairs']:
            raise ValueError('Unexpected repair count')
        del checked
        for f in dest.iterdir():
            os.replace(f,folder/f.name)
        print(summary,flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--scope',choices=['all','province','Ratnapura','Kegalle'],default='all')
    args=parser.parse_args()
    for scope in (['province','Ratnapura','Kegalle'] if args.scope=='all' else [args.scope]):
        main(scope)
