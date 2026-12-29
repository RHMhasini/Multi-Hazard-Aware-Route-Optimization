"""Component 2 experimental V2. All edits are made on a dedicated working graph."""
from collections import Counter
from math import dist, isfinite
from hashlib import sha256
from itertools import chain
import networkx as nx
from pyproj import Transformer
import shapely as sh
from .c2_refinement import bend

TO_METRES = Transformer.from_crs(4326, 5235, always_xy=True)
TO_LONLAT = Transformer.from_crs(5235, 4326, always_xy=True)
VEHICLE = {'motorway','trunk','primary','secondary','tertiary','residential',
           'unclassified','living_street','service','road'}
UNKNOWN = {'', 'none', 'nan', 'unknown'}
PUBLIC = {'yes','permissive','designated'}
def val(x):
    return str(x).strip().lower()

def drivable(e):
    return (val(e.get('highway','')).removesuffix('_link') in VEHICLE
            and not any(val(e.get(k,'')) in {'no','private','agricultural','forestry'}
                        for k in ('motor_vehicle','access','vehicle')))

def road_id(u,v,k):
    return f'C2_{u}_{v}_{k}'

def token(*parts):
    return 'v2_'+sha256(repr(parts).encode()).hexdigest()[:20]

def kd_pairs(nodes,xy,radius):
    def build(ids,axis):
        if not ids:
            return None
        ids.sort(key=lambda n:xy[n][axis])
        m=len(ids)//2
        return ids[m],axis,build(ids[:m],1-axis),build(ids[m+1:],1-axis)
    def query(n,branch):
        if branch is None:
            return
        v,a,left,right=branch
        delta=xy[n][a]-xy[v][a]
        if str(n)<str(v) and dist(xy[n],xy[v])<=radius:
            yield n,v
        if delta<=radius:
            yield from query(n,left)
        if delta>=-radius:
            yield from query(n,right)
    tree=build(list(nodes),0)
    for n in nodes:
        yield from query(n,tree)

def incident(g,n):
    return [e for *_,e in chain(g.in_edges(n,data=True),g.out_edges(n,data=True))]

def end_kind(g,n):
    p=g.nodes[n]
    if str(n).startswith('-') or p.get('boundary'):
        return 'boundary'
    if val(p.get('noexit'))=='yes' or p.get('highway') in ('turning_circle','turning_loop') or any(val(e.get('noexit'))=='yes' for e in incident(g,n)):
        return 'marked_dead_end'
    if p.get('barrier') or any(val(e.get('service')) in ('driveway','parking_aisle') for e in incident(g,n)):
        return 'restricted_or_access_end'
    return 'unresolved'

def guard(edges):
    if not edges or not all(drivable(e) for e in edges):
        return 'restricted'
    for k in ('layer','bridge','tunnel'):
        if len({val(e.get(k,'')) for e in edges}-UNKNOWN)>1:
            return k+'_conflict'
    if any(val(e.get('bridge','')) not in UNKNOWN|{'no','false','0'} or
           val(e.get('tunnel','')) not in UNKNOWN|{'no','false','0'} or
           val(e.get('layer','')) not in UNKNOWN|{'0'} for e in edges):
        return 'grade_separation'
    if any(e.get('junction') or e.get('barrier') or val(e.get('service')) in ('driveway','parking_aisle') for e in edges):
        return 'restricted_context'
    if any(val(e.get(k,'')) in UNKNOWN for e in edges for k in ('layer','bridge','tunnel')):
        return 'missing_elevation'
    if any(not any(val(e.get(k,'')) in PUBLIC for k in ('access','vehicle','motor_vehicle')) or
           any(val(e.get(k,'')) not in PUBLIC|UNKNOWN for k in ('access','vehicle','motor_vehicle')) for e in edges):
        return 'unverified_access'
    return ''

def physical_edges(g,a,b):
    return list(g.get_edge_data(a,b,default={}).values())+list(g.get_edge_data(b,a,default={}).values())

def repair(g,snap=5.,bridge=30.,angle=60.):
    if not all(map(isfinite,[snap,bridge,angle])) or not 0<snap<=bridge<=100 or not 0<=angle<=90:
        raise ValueError('Invalid distance or angle')
    xy={n:TO_METRES.transform(p['x'],p['y']) for n,p in g.nodes(data=True)}
    if any(not all(map(isfinite,p)) for p in xy.values()):
        raise ValueError('Invalid projected coordinates')
    neighbors={}
    for n in g:
        ns=(set(g.pred[n])|set(g.succ[n]))-{n}
        if len(ns)==1:
            neighbors[n]=next(iter(ns))
    ends={n:end_kind(g,n) for n in neighbors}
    segments=[(a,b) for a,b in g.edges() if a!=b and
              (str(a)<str(b) or not g.has_edge(b,a))]
    segments=list(dict.fromkeys(segments))
    lines=sh.linestrings([[xy[a],xy[b]] for a,b in segments]) if segments else []
    tree=sh.STRtree(lines)
    review=[]
    actions=[]
    counts=Counter()
    candidates=[]
    def consider(method,points,reason,resources,details):
        row=dict(kind=method,xy=points,reason=reason,status='blocked' if reason else 'pending')
        review.append(row)
        if not reason:
            candidates.append((resources,row,details))
            counts.update(resources)
    for u,v in kd_pairs(neighbors,xy,bridge):
        if neighbors[u]==v:
            continue
        p,q=xy[u],xy[v]
        a,b=neighbors[u],neighbors[v]
        d=dist(p,q)
        method='snap' if d<=snap else 'bridge'
        edges=incident(g,u)+incident(g,v)
        reason=guard(edges)
        directions=[(s,t) for s,t in [(u,v),(v,u)] if g.has_edge(neighbors[s],s) and g.has_edge(t,neighbors[t])]
        if ends[u]!='unresolved' or ends[v]!='unresolved':
            reason='protected_endpoint'
        elif a==b or not directions:
            reason='invalid_continuation'
        elif not reason:
            if len({e['highway'] for e in edges})>1:
                reason='road_class_change'
            elif not any(len({val(e.get(k,'')) for e in edges})==1 and val(edges[0].get(k,'')) not in UNKNOWN for k in ('osmid','name','ref')):
                reason='no_common_identity'
            elif (bend(xy[a],p,(p[0]+xy[b][0]-q[0],p[1]+xy[b][1]-q[1]))>angle or
                  (d>0.01 and max(bend(xy[a],p,q),bend(p,q,xy[b]))>angle)):
                reason='heading'
            elif d>0 and any(not ({u,v}&set(segments[j])) for j in tree.query(sh.LineString([p,q]),predicate='intersects')):
                reason='obstruction'
        consider(method,[p,q],reason,{u,v},(u,v,directions))
        review[-1].update(u=str(u),v=str(v),distance=d)
    # Detect an endpoint stopping just short of a line. Project onto its interior.
    for n,prev in neighbors.items():
        if ends[n]!='unresolved':
            continue
        p=sh.Point(xy[n])
        for j in tree.query(p,predicate='dwithin',distance=snap):
            a,b=segments[j]
            if n in (a,b) or prev in (a,b):
                continue
            along=lines[j].project(p)
            if min(along,lines[j].length-along)<0.25:
                continue
            foot=lines[j].interpolate(along).coords[0]
            reason=guard(incident(g,n)+physical_edges(g,a,b))
            if not reason and dist(xy[n],foot)>0.01 and bend(xy[prev],xy[n],foot)>angle:
                reason='heading'
            if not reason and dist(xy[n],foot)>0.01 and any(k!=j and n not in segments[k] for k in tree.query(sh.LineString([xy[n],foot]),predicate='intersects')):
                reason='obstruction'
            consider('undershoot',[xy[n],foot],reason,{n,a,b},(n,a,b,foot))
            review[-1].update(u=str(n),v=f'{a}/{b}',distance=dist(xy[n],foot))
    # Geometric crossings without a common vertex; ambiguous grade evidence blocks edits.
    if len(lines):
        ii,jj=tree.query(lines,predicate='crosses')
        for i,j in zip(ii,jj):
            if i>=j:
                continue
            a,b=segments[i];c,d=segments[j]
            point=lines[i].intersection(lines[j]).coords[0]
            reason=guard(physical_edges(g,a,b)+physical_edges(g,c,d))
            if min(dist(point,xy[n]) for n in (a,b,c,d))<0.25:
                reason='near_vertex'
            consider('junction',[point,point],reason,{a,b,c,d},(a,b,c,d,point))
            review[-1].update(u=f'{a}/{b}',v=f'{c}/{d}',distance=0.)
    def add(a,b,old,method):
        attrs=dict(old)
        source=attrs.get('road_id','')
        attrs.update(road_id=token(method,a,b,source),parent_road_id=source,
                     length=max(0.001,dist(xy[a],xy[b])),repair_type=method,is_repaired=True)
        g.add_edge(a,b,**attrs)
        actions.append((a,b,attrs['road_id']))
    def split(a,b,m,method):
        for s,t in [(a,b),(b,a)]:
            for k,attrs in list(g.get_edge_data(s,t,default={}).items()):
                g.remove_edge(s,t,k)
                add(s,m,attrs,method)
                add(m,t,attrs,method)
    for row in review:
        p,q=row['xy']
        midpoint=sh.Point((p[0]+q[0])/2,(p[1]+q[1])/2)
        row['roads']=[[[g.nodes[n]['y'],g.nodes[n]['x']] for n in segments[j]]
                      for j in tree.query(midpoint,predicate='dwithin',distance=220)]
    for resources,row,details in candidates:
        first_action=len(actions)
        if any(counts[n]>1 for n in resources):
            row.update(status='blocked',reason='competing_repairs')
            continue
        method=row['kind']
        old_points={(g.nodes[n]['y'],g.nodes[n]['x']) for n in resources}
        if method!='bridge':
            row['retained']=[line for line in row['roads'] if not (
                (method=='snap' and any(tuple(p) in old_points for p in line)) or
                (method=='junction' and all(tuple(p) in old_points for p in line)) or
                (method=='undershoot' and ([g.nodes[details[0]]['y'],g.nodes[details[0]]['x']] in line or
                                           all(tuple(p) in old_points for p in line))))]
        if method=='bridge':
            u,v,directions=details
            for s,t in directions:
                add(s,t,dict(highway=incident(g,s)[0]['highway'],layer='0',bridge='no',tunnel='no',
                             oneway_normalized='forward' if len(directions)==1 else 'bidirectional',
                             road_origin='experimental'),method)
        elif method=='junction':
            a,b,c,d,p=details
            m=token('junction',a,b,c,d)
            xy[m]=p
            x,y=TO_LONLAT.transform(*p)
            g.add_node(m,x=x,y=y)
            split(a,b,m,method);split(c,d,m,method)
        else:
            if method=='snap':
                n,v,_=details
                p=tuple((a+b)/2 for a,b in zip(xy[n],xy[v]))
                moving=(n,v)
            else:
                n,a,b,p=details
                moving=(n,)
            x,y=TO_LONLAT.transform(*p)
            xy[n]=p
            g.nodes[n].update(x=x,y=y)
            for member in moving:
                for s,t,k,e in list(g.in_edges(member,keys=True,data=True))+list(g.out_edges(member,keys=True,data=True)):
                    g.remove_edge(s,t,k)
                    add(n if s==member else s,n if t==member else t,e,method)
            if method=='snap':
                g.remove_node(v)
            else:
                split(a,b,n,method)
        row['status']='repaired'
        row['updated']=[[[g.nodes[n]['y'],g.nodes[n]['x']] for n in (a,b)] for a,b,_ in actions[first_action:]]

        affected=details[:2] if method in ('snap','bridge') else details[:1] if method=='undershoot' else ()
        for n in affected:
            if n in ends:
                ends[n]='repaired'
    return review,ends,actions
