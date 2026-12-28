from common import *
from src.road_network.c2_topology_detection import detect_candidates
from src.road_network.c2_topology_repair import repair_candidates
from pyproj import Transformer
import math
inverse=Transformer.from_crs(5235,4326,always_xy=True)
g=nx.MultiDiGraph(crs='EPSG:4326')
xy={}
cases=[]
tags=dict(highway='service',service='driveway',vehicle='yes',motor_vehicle='yes',access='yes',layer='0',bridge='no',tunnel='no',oneway_normalized='forward')
for i,(kind,d,a) in enumerate(itertools.product(['gap','sparse_gap','grade_separation','independent_ends'],[3,8,13,18,23,28],[0,15,30,44,55,70])):
    x,y=460000+(i%12)*300,470000+(i//12)*300
    rad=math.radians(a)
    before,u,v,after=range(4*i,4*i+4)
    for n,pt in zip(range(before,after+1),[(x-60,y),(x,y),(x+d,y),(x+d+60*math.cos(rad),y+60*math.sin(rad))]):
        xy[n]=pt
        lon,lat=inverse.transform(*pt)
        g.add_node(n,x=lon,y=lat)
    left=tags.copy()
    if kind=='sparse_gap':left.pop('access')
    right=tags.copy()
    if kind=='grade_separation':right.update(layer='1',bridge='yes')
    g.add_edge(before,u,**left)
    g.add_edge(v,after,**right)
    truth=kind in ('gap','sparse_gap')
    if truth:g.add_edge(u,v,**tags)
    cases.append(dict(case=i,kind=kind,gap_m=d,angle=a,positive=int(truth),u=u,v=v))
def dangling(graph):
    return sum(len(set(graph.pred[n])|set(graph.succ[n]))==1 for n in graph)
initial=dangling(g)
for r in cases:
    if r['positive']:g.remove_edge(r['u'],r['v'])
t=clock()
recs=detect_candidates(g,20,45,projected_xy=xy)[0]['candidates']
detect_s=clock()-t
idx={frozenset((r['endpoint_u'],r['endpoint_v'])):r for r in recs}
approvals=[]
for r in cases:
    c=idx.get(frozenset((r['u'],r['v'])),{})
    r['status']=c.get('status','out_of_range')
    r['screened']=int(r['status'] in ('eligible','needs_review'))
    r['eligible']=int(r['status']=='eligible')
    if r['positive'] and c:
        approvals.append(dict(candidate_id=c['candidate_id'],approved=True,direction='u_to_v' if c['endpoint_u']==r['u'] else 'v_to_u',reason='Controlled fixture with known directed link',edge_attributes=dict(layer='0',bridge='no',tunnel='no',oneway_normalized='forward',direction_source='component2_explicit_approval')))
assert repair_candidates(g,recs,[])[1]['counts']['accepted_repair_count']==0
t=clock()
h,report=repair_candidates(g,recs,approvals)
repair_s=clock()-t
for r in cases:
    u,v=r['u'],r['v']
    r['repaired']=int(h.has_edge(u,v))
    assert not h.has_edge(v,u) and nx.has_path(h,u-1,v+1)==bool(r['repaired'])
assert sum(r['repaired'] for r in cases)==h.number_of_edges()-g.number_of_edges()==report['counts']['accepted_repair_count']
save('controlled_cases',cases)
def score(key):
    tp,fn,fp,tn=[sum(r['positive']==a and r[key]==b for r in cases) for a,b in [(1,1),(1,0),(0,1),(0,0)]]
    return dict(stage=key,tp=tp,fn=fn,fp=fp,tn=tn,precision=tp/(tp+fp) if tp+fp else None,recall=tp/(tp+fn),f1=2*tp/(2*tp+fn+fp),false_positive_rate=fp/(fp+tn))
scores=[score(k) for k in ('screened','eligible','repaired')]
save('controlled_scores',scores)
dump('controlled',dict(initial_ends=initial,broken_ends=dangling(g),final_ends=dangling(h),detect_s=detect_s,repair_s=repair_s,approvals=len(approvals),scores=scores))
