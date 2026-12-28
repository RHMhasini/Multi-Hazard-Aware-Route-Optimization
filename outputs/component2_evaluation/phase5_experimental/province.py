from common import *
from refine import classify,POLICIES
before=integrity('before')

from src.road_network.c2_topology_detection import detect_candidates,SEMANTIC_ATTRIBUTES
from src.road_network.c2_topology_repair import repair_candidates
from pyproj import Transformer
import random,math
start=clock()
g=nx.MultiDiGraph(crs='EPSG:4326')
def read_roads():
    with next(V.glob('*roads*.geojson')).open('rb') as f:
        for l in f:
            if b'"Feature"' in l:yield json.loads(l.strip().strip(b','))['properties']
for r in read_roads():
    u,v=r['source'],r['target']
    for n,side in [(u,'source'),(v,'target')]:
        if n not in g:g.add_node(n,x=float(r[side+'_lon']),y=float(r[side+'_lat']))
    g.add_edge(u,v,key=int(r['edge_key']),**{k:sys.intern(r[k]) for k in SEMANTIC_ATTRIBUTES if r.get(k)})
assert (len(g),g.number_of_edges())==(297581,599077)
tr=Transformer.from_crs(4326,5235,always_xy=True)
xy={n:tr.transform(d['x'],d['y']) for n,d in g.nodes(data=True)}
load_s=clock()-start

prior=ROOT/'outputs/component2_evaluation/automated_evaluation'
old=list(table(prior/'removed_links.csv'))
cuts=[(r['source'],r['target']) for r in old]
def pair(r):return frozenset([r['endpoint_u'],r['endpoint_v']])
seen={};summary=[];detail=[];real=[]
def evaluate(group,links):
    truth=set(map(frozenset,links))
    for u,v in links:
        assert g.has_edge(u,v) and g.has_edge(v,u)
        seen[u,v]=[g.get_edge_data(a,b,0).copy() for a,b in [(u,v),(v,u)]]
        g.remove_edge(u,v,0);g.remove_edge(v,u,0)
    for version in POLICIES:
        t=clock()
        rows=classify(g,xy,version)
        secs=clock()-t
        idx={pair(r):r for r in rows}
        if group=='V1':
            if version=='original':assert {r['candidate_id']:r['status'] for r in rows}=={r['candidate_id']:r['automated_status'] for r in table(Q/'c2_topology_candidates_v1.csv')}
            evaluated=rows
            for r in rows:
                real.append(dict(policy=version,id=r['candidate_id'],u=r['endpoint_u'],v=r['endpoint_v'],distance=r['distance_m'],angle=r['heading_deviation_degrees'],turn=round(r['turn'],3),status=r['status'],queue=r['queue'],missing='|'.join(r['semantic_missing_attributes']),reasons='|'.join(r['reasons'])))
        else:
            evaluated=[]
            for i,(u,v) in enumerate(links):
                r=idx.get(frozenset((u,v)),{'status':'missed'})
                if group=='replay100' and version=='original':assert old[i]['status']==r['status']
                evaluated.append(r)
                detail.append(dict(group=group,policy=version,u=u,v=v,distance=math.dist(xy[u],xy[v]),status=r['status'],turn=r.get('turn'),angle=r.get('heading_deviation_degrees')))
        c=Counter(r['status'] for r in evaluated)
        summary.append(dict(group=group,policy=version,n=len(evaluated),screened=c['eligible']+c['needs_review'],review=c['needs_review'],eligible=c['eligible'],rejected=c['rejected'],missed=c['missed'],seconds=round(secs,4)))
        print(summary[-1],flush=True)
    for u,v in links:
        for (a,b),data in zip([(u,v),(v,u)],seen[u,v]):g.add_edge(a,b,key=0,**data)
evaluate('V1',[])
evaluate('replay100',cuts)
nodes=sorted(g)
random.Random(50317).shuffle(nodes)
degree={n:len(set(g.pred[n])|set(g.succ[n])) for n in g}
extra=[]
for u in nodes:
    if degree[u]!=2:continue
    for v in sorted(g.succ[u]):
        if degree[v]!=2 or not g.has_edge(v,u) or not 2<=math.dist(xy[u],xy[v])<=30:continue
        if any(math.dist(xy[u],xy[k])<100 for k,_ in cuts+extra):continue
        extra.append((u,v));break
    if len(extra)==200:break
assert len(extra)==200
evaluate('new200',extra)
assert g.number_of_edges()==599077
save('province_summary',summary);save('cut_results',detail);save('candidate_audit',real)
assert integrity('after')==before
