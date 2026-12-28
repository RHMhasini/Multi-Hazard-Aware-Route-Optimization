"""Experimental screening only. No source writes, missing tags are never filled."""
import math
from src.road_network.c2_topology_detection import detect_candidates
POLICIES={'original':(20,45),'expanded':(30,60),'guarded':(30,60)}
def bend(p,q,r):
    a=math.atan2(q[1]-p[1],q[0]-p[0])
    b=math.atan2(r[1]-q[1],r[0]-q[0])
    return abs(math.degrees(math.remainder(b-a,2*math.pi)))
def classify(g,xy,policy):
    distance,angle=POLICIES[policy]
    rows=detect_candidates(g,distance,angle,projected_xy=xy)[0]['candidates']
    for r in rows:
        u,v=r['endpoint_u'],r['endpoint_v']
        def neighbor(n):
            (k,)=(set(g.pred[n])|set(g.succ[n]))-{n}
            return k
        a,b=neighbor(u),neighbor(v)
        r['turn']=max(bend(xy[a],xy[u],xy[v]),bend(xy[u],xy[v],xy[b]))
        r['directions']=[label for label,x,y,s,t in [('u_to_v',a,u,v,b),('v_to_u',b,v,u,a)] if g.has_edge(x,y) and g.has_edge(s,t)]
        if policy=='guarded':
            if r['distance_m']<=0 or r['turn']>60.000001 or not r['directions']:
                r['status']='rejected'
                r['reasons'].append('connector_angle_or_direction')
            elif r['status']=='eligible':
                ends=list(r['endpoint_semantics'].values())
                if any(ends[0][k]['values']!=ends[1][k]['values'] for k in ('highway','service')) or any(x['ambiguous'] for end in ends for x in end.values()):
                    r['status']='needs_review'
                    r['reasons'].append('check_class_or_ambiguity')
            if r['semantic_conflicts']:assert r['status']=='rejected'
            if r['semantic_missing_attributes']:assert r['status']!='eligible'
        r['queue']='blocked' if r['status']=='rejected' else ('verify_tags' if r['semantic_missing_attributes'] else ('check_context' if r['status']=='needs_review' else 'await_approval'))
    return rows

def permitted(rows,approvals):
    byid={r['candidate_id']:r for r in rows}
    return [a for a in approvals if a['candidate_id'] in byid and a['direction'] in byid[a['candidate_id']]['directions']]
