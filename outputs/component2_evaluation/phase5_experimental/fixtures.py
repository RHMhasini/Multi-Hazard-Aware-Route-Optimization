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
from refine import classify,permitted,POLICIES
from copy import deepcopy
result=[];detail=[]
def run(policy,group):
    cases=deepcopy(template)
    recs=classify(g,xy,policy)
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
    if policy=='guarded':
        wrong=[dict(a,direction='v_to_u' if a['direction']=='u_to_v' else 'u_to_v') for a in approvals]
        assert not permitted(recs,wrong)
        approvals=permitted(recs,approvals)
    t=clock()
    h,report=repair_candidates(g,recs,approvals)
    repair_s=clock()-t
    for r in cases:
        u,v=r['u'],r['v']
        r['repaired']=int(h.has_edge(u,v))
        assert not h.has_edge(v,u) and nx.has_path(h,u-1,v+1)==bool(r['repaired'])
    assert sum(r['repaired'] for r in cases)==h.number_of_edges()-g.number_of_edges()==report['counts']['accepted_repair_count']
    def score(key):
        tp,fn,fp,tn=[sum(r['positive']==a and r[key]==b for r in cases) for a,b in [(1,1),(1,0),(0,1),(0,0)]]
        return dict(stage=key,tp=tp,fn=fn,fp=fp,tn=tn,precision=tp/(tp+fp) if tp+fp else None,recall=tp/(tp+fn),f1=2*tp/(2*tp+fn+fp),false_positive_rate=fp/(fp+tn))
    scores=[score(k) for k in ('screened','eligible','repaired')]
    for row in scores:result.append(dict(group=group,policy=policy,**row))
    for r in cases:detail.append(dict(group=group,policy=policy,**r))
    print(group,policy,[(r['tp'],r['fp']) for r in scores])
    if group=='replay' and policy=='original':
        original=list(table(ROOT/'outputs/component2_evaluation/automated_evaluation/controlled_cases.csv'))
        assert len(original)==len(cases)==144
        for orig,r in zip(original,cases):assert all(str(r[k])==v for k,v in orig.items())
template=cases
for p in POLICIES:run(p,'replay')
# Synthetic counterfactual: reveal the intentionally masked access value only here.
for r in cases:
    if r['kind']=='sparse_gap':g.edges[r['u']-1,r['u'],0]['access']=tags['access']
run('guarded','known_access')
for r in cases:
    if r['kind']=='sparse_gap':del g.edges[r['u']-1,r['u'],0]['access']
# Geometry and direction stress tests, all negative. Independent of the 144 scored cases.
for r in cases:
    if r['kind']=='independent_ends':
        u,v=r['u'],r['v']
        if r['gap_m'] in (3,13,23):
            for n in [v,v+1]:
                x,y=xy[n]
                xy[n]=x-r['gap_m'],y+r['gap_m']
                g.nodes[n]['x'],g.nodes[n]['y']=inverse.transform(*xy[n])
            r['kind']='lateral'
        else:
            g.remove_edge(v,v+1);g.add_edge(v+1,v,**tags)
            r['kind']='two_incoming'
    elif r['kind']=='gap':
        g.edges[r['v'],r['v']+1,0]['access']='no'
        r['kind']='access_conflict'
    elif r['kind']=='sparse_gap':
        g.edges[r['v'],r['v']+1,0]['tunnel']='yes'
        r['kind']='tunnel_conflict'
    r['positive']=0
stress=[]
for policy in POLICIES:
    records=classify(g,xy,policy)
    index={frozenset([r['endpoint_u'],r['endpoint_v']]):r['status'] for r in records}
    for r in cases:
        st=index.get(frozenset([r['u'],r['v']]),'out_of_range')
        stress.append(dict(policy=policy,kind=r['kind'],gap=r['gap_m'],angle=r['angle'],status=st))
    print(policy,Counter(r['status'] for r in stress if r['policy']==policy))
assert all(r['status']=='rejected' for r in stress if r['policy']=='guarded')
save('stress',stress);save('paired_cases',detail);save('scores',result)

