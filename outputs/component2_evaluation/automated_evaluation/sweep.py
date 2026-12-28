from common import *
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
def detect(m,a):
    t=clock()
    report,_=detect_candidates(g,m,a,projected_xy=xy)
    dt=clock()-t
    print(m,a,report['counts'],dt,flush=True)
    return report['candidates'],dt
raw,dt=detect(20,45)
expected={r['candidate_id']:r['automated_status'] for r in table(Q/'c2_topology_candidates_v1.csv')}
assert {r['candidate_id']:r['status'] for r in raw}==expected
wide,wide_s=detect(30,180)
grid=[]
for m,a in itertools.product(range(5,31,5),range(30,61,5)):
    selected={r['candidate_id']:('rejected' if r['heading_deviation_degrees'] is not None and r['heading_deviation_degrees']>a else r['status']) for r in wide if r['distance_m']<=m}
    cnt=Counter(selected.values())
    if (m,a)==(20,45):assert selected==expected
    grid.append(dict(distance_m=m,angle_deg=a,total=len(selected),rejected=cnt['rejected'],needs_review=cnt['needs_review'],eligible=cnt['eligible']))
save('sensitivity',grid)
dump('detection_time',dict(load_projection_s=load_s,default_s=dt,wide_s=wide_s,matched_v1=len(expected)))
# One frozen perturbation with non-overlapping neighborhoods, without eligibility prefiltering.
random.seed(23144712)
nodes=list(g)
random.shuffle(nodes)
degree={n:len(set(g.pred[n])|set(g.succ[n])) for n in g}
cuts=[]
for u in nodes:
    if degree[u]!=2:continue
    for v in sorted(g.succ[u]):
        if degree[v]!=2 or not g.has_edge(v,u):continue
        dist=math.dist(xy[u],xy[v])
        if not 2<=dist<=20 or any(math.dist(xy[u],xy[k])<100 for k,_ in cuts):continue
        cuts.append((u,v))
        break
    if len(cuts)==100:break
assert len(cuts)==100
for u,v in cuts:
    g.remove_edge(u,v)
    g.remove_edge(v,u)
perturbed,tt=detect(20,45)
index={frozenset((r['endpoint_u'],r['endpoint_v'])):r for r in perturbed}
cases=[]
for u,v in cuts:
    r=index.get(frozenset((u,v)),{})
    cases.append(dict(source=u,target=v,distance_m=round(math.dist(xy[u],xy[v]),4),status=r.get('status','missed'),angle=r.get('heading_deviation_degrees'),reasons='|'.join(r.get('reasons',[]))))
save('removed_links',cases)
dump('removal_test',dict(counts=dict(Counter(r['status'] for r in cases)),runtime_s=tt,removed_edges=len(cuts)*2,other_new_pairs=sum(r['candidate_id'] not in expected for r in perturbed)-sum(r['status']!='missed' for r in cases)))

