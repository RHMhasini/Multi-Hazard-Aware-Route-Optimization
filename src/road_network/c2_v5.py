"""Province-wide rescan and isolated counterfactuals. No changes to V4."""
from collections import Counter
from math import dist, isfinite
import networkx as nx
import shapely as sh
from .c2_healing import (kd_pairs, TO_LONLAT, TO_METRES, incident, physical_edges, guard,
                         repair, grade_check, end_kind)
from .c2_evidence import restricted
from .c2_v4 import key, identity
from .c2_refinement import bend


def point(g,n):
    return [g.nodes[n]['y'],g.nodes[n]['x']]


def route(g,a,b):
    try:
        return round(nx.shortest_path_length(g,a,b,weight='length'),2)
    except nx.NetworkXNoPath:
        return None


def inspect_source(g,labels,source,outer):
    """Identify clipped ways even when the last retained node has a positive ID."""
    missing=[]
    clipped=set()
    for way,(refs,tags) in source.items():
        for a,b in zip(refs,refs[1:]):
            if labels.get(str(a))!='unresolved' and labels.get(str(b))!='unresolved':
                continue
            if a not in g or b not in g:
                if a in outer or b in outer:
                    clipped.update(n for n in (a,b) if n in g and labels.get(str(n))=='unresolved')
            elif not g.has_edge(a,b) and not g.has_edge(b,a):
                missing.append([way,a,b])
    return clipped,missing


def scan(g,labels,area,terrain,obstacles,ways,nodes,outer=None):
    xy={n:TO_METRES.transform(p['x'],p['y']) for n,p in g.nodes(data=True)}
    ends={}
    for n in g:
        nbr=set(g.pred[n])|set(g.succ[n])
        if len(nbr)==1:
            ends[n]=next(iter(nbr))
    if set(map(str,ends))!=set(labels):
        raise ValueError('Endpoint inventory changed')
    unresolved={n for n in ends if labels[str(n)]=='unresolved'}
    clipped,missing=inspect_source(g,labels,ways,outer or set())
    for n in unresolved:
        if not area.covers(sh.Point(*point(g,n)[::-1])):
            clipped.add(n)
    for n in clipped:
        g.nodes[n]['boundary']=True
    for n in ends:
        tag=labels[str(n)]
        if tag=='boundary':g.nodes[n]['boundary']=True
        if tag=='excluded_way_end':g.nodes[n]['excluded_way']=True
        g.nodes[n].update({k:v for k,v in nodes.get(n,{}).items() if k in ('highway','noexit','barrier','ele')})
    inventory={str(n):dict(classification=end_kind(g,n),candidates=[]) for n in unresolved}
    edges=list(dict.fromkeys(tuple(sorted((a,b))) for a,b in g.edges() if a!=b))
    lines=sh.linestrings([[xy[a],xy[b]] for a,b in edges])
    tree=sh.STRtree(lines)
    counts=Counter()
    short=[]
    for i in (sh.length(lines)<1).nonzero()[0]:
        short.append(edges[i])
    small=[sorted(c) for c in nx.weakly_connected_components(g) if len(c)<=5]
    flags=[]
    for n,prev in ends.items():
        if n<0 or labels[str(n)]=='boundary':continue
        p=sh.Point(xy[n])
        for j in tree.query(p,predicate='dwithin',distance=5):
            a,b=edges[j]
            if {prev,n}&{a,b}:continue
            foot=lines[j].interpolate(lines[j].project(p)).coords[0]
            kind='near_vertex' if min(dist(foot,xy[t]) for t in (a,b))<.25 else 'undershoot'
            counts[kind]+=1
            flags.append(dict(type=kind,node=n,target=[a,b],gap_m=dist(xy[n],foot),
                              angle=bend(xy[prev],xy[n],foot),classification=end_kind(g,n)))
        stub=sh.LineString([xy[prev],xy[n]])
        for j in tree.query(stub,predicate='crosses'):
            if p.distance(lines[j].intersection(stub))<=5:
                counts['overshoot']+=1
                flags.append(dict(type='overshoot',node=n,target=edges[j]))
    left,right=tree.query(lines,predicate='crosses')
    for i,j in zip(left,right):
        if i<j:
            counts['interior_crossings']+=1
            flags.append(dict(type='crossing',a=edges[i],b=edges[j]))
    counts.update(submetre_segments=len(short),small_components=len(small))
    audit=dict(scanned=len(unresolved),physical_segments=len(edges),geometry_counts=counts,
               short_segments=short,small_components=small,geometry_flags=flags,
               boundary_nodes=sorted(clipped),missing_direct_segments=missing,endpoints=inventory)
    # Build obstacle windows from this scan, including new pairs absent from V4.
    extra=set()
    windows=[]
    for f in flags:
        if f['type']=='crossing':
            extra.update(f['a']+f['b'])
            pt=sh.LineString([xy[n] for n in f['a']]).intersection(sh.LineString([xy[n] for n in f['b']]))
            windows.append(sh.Point(TO_LONLAT.transform(pt.x,pt.y)).buffer(.001))
        else:
            extra.update(f['target'])
            windows.append(sh.Point(point(g,f['node'])[::-1]).buffer(.001))
    for a,b in kd_pairs(ends,xy,30):
        if ends[a]!=b:
            windows.append(sh.Point(point(g,a)[::-1]).buffer(.001))
    coverage=sh.union_all(windows)
    if callable(obstacles):
        obstacles=obstacles(windows,extra,ways,nodes)
    audit['obstacle_features']=len(obstacles)
    for f in flags:
        if f['type']=='near_vertex':
            n=f['node']
            v=min(f['target'],key=lambda t:dist(xy[n],xy[t]))
            f['nearest']=v
            f['reason']=('protected_endpoint' if end_kind(g,n)!='unresolved' else
                         'endpoint_pair' if v in ends else 'heading' if f['angle']>60 else
                         guard(incident(g,n)+incident(g,v)) or 'ambiguous_vertex')
        elif f['type']=='crossing':
            f['reason']=guard(physical_edges(g,*f['a'])+physical_edges(g,*f['b'])) or 'geometry_check'
        else:
            f['reason']=('protected_endpoint' if end_kind(g,f['node'])!='unresolved'
                         else 'heading' if f.get('angle',0)>60 else 'geometry_check')
    # Use existing strict snap/bridge/split engine with extra independent vetoes.
    def evidence(row):
        parts=[tuple(map(int,row[k].split('/'))) for k in ('u','v')]
        ids=sum(parts,())
        sides=[incident(g,s[0]) if len(s)==1 else physical_edges(g,*s) for s in parts]
        src=sorted({str(e.get('osmid')) for side in sides for e in side})
        tags=[ways[w][1] for w in src if w in ways]
        pts=row['xy']
        lonlat=[TO_LONLAT.transform(*p) for p in pts]
        line=sh.LineString(lonlat) if pts[0]!=pts[1] else sh.Point(lonlat[0])
        z=[terrain.at(lat,lon) for lon,lat in lonlat]
        blocks=[]
        if any(n in clipped or n<0 for n in ids) or not area.covers(line):blocks.append('boundary_clip')
        if row.get('manual') or any(tuple(sorted(map(str,(a,b)))) in g.graph.get('reviews',{})
                                   for a in parts[0] for b in parts[1]):blocks.append('review_unconfirmed')
        if any(labels.get(str(n),'unresolved')!='unresolved' or (n in ends and end_kind(g,n)!='unresolved') for n in ids):
            blocks.append('protected_endpoint')
        if any(restricted(t) or t.get('noexit')=='yes' or t.get('access') in ('no','private')
               for t in tags+[nodes.get(n,{}) for n in ids]):blocks.append('restricted')
        if len(tags)!=len(src) or any(n not in nodes for n in ids):blocks.append('incomplete_source')
        if coverage is not None and not coverage.covers(line):blocks.append('outside_obstacle_index')
        if len(obstacles.query(line,predicate='intersects')):blocks.append('mapped_obstacle')
        if None in z or abs(z[0]-z[1])>max(3.,row['distance']*.2):blocks.append('terrain_warning')
        if len(ids)==2 and grade_check(g,*ids,row['distance']) in ('invalid','conflict'):
            blocks.append('elevation_conflict')
        if row['kind']=='undershoot':
            n=ids[0]
            row['turn']=round(bend(xy[ends[n]],xy[n],pts[1]),2)
        if row.get('turn',0)>60:blocks.append('heading')
        if len(ids)==2 and not identity(sides):blocks.append('no_common_identity')
        semantic=guard([dict(e,**ways.get(str(e.get('osmid')),(None,{}))[1]) for s in sides for e in s])
        if semantic:blocks.append(semantic)
        return dict(ways=src,blocks=blocks,angle_limit=60,terrain=z)
    def veto(r):
        r['checks']=evidence(r)
        return next(iter(r['checks']['blocks']),'')
    rows,_,actions=repair(g,veto=veto)
    for i,r in enumerate(rows):
        if 'checks' not in r:
            r['checks']=evidence(r)
        c=r['checks']
        if r['reason'] and r['reason'] not in c['blocks']:c['blocks'].append(r['reason'])
        r['id']='v5-'+r['kind']+'-'+str(i+1)
        r['points']=[TO_LONLAT.transform(*p)[::-1] for p in r.pop('xy')]
        for side in key(r):
            for n in side:
                if str(n) in inventory:inventory[str(n)]['candidates'].append(r['id'])
        if r['status']=='repaired':
            if c['blocks']:raise ValueError('Blocked change')
            r['reason']='validated_'+r['kind']
        else:
            r.update(status='rejected',decision='rejected',reason=c['blocks'][0])
    audit['endpoints_with_candidates']=sum(bool(x['candidates']) for x in inventory.values())
    return rows,audit,actions

def trial(g,r):
    """Simulate a geometry-only proposal on a detached local graph, never on g."""
    if r['decision']!='rejected' or r['kind'] not in ('undershoot','bridge','snap'):
        return None
    if set(r['checks']['blocks'])-{'missing_elevation','unverified_access','no_common_identity'}:
        return None
    u=int(r['u'])
    if not 0<r['distance']<=30 or r.get('turn',180)>30:
        return None
    target=list(map(int,r['v'].split('/')))
    sides=[incident(g,u),incident(g,target[0]) if len(target)==1 else physical_edges(g,*target)]
    if any(e.get('oneway_normalized')!='bidirectional' for side in sides for e in side):
        return None
    inputs=[u,*target]
    if any(not g.has_edge(b,a) for a,b in g.edges(inputs)):return None
    for field in ('surface','name','ref','highway') if len(target)==1 else ():
        vals={e[field] for s in sides for e in s if e.get(field)}
        if len(vals)>1:return None
    if any(e.get('junction') or e.get('service') for s in sides for e in s):return None
    if len(target)==1 and set(g[u])&set(g[target[0]]):return None
    if len(target)==2 and (r['distance']>2 or r['turn']>10):return None
    gap=sh.LineString([p[::-1] for p in r['points']])
    for a,b in r['roads']:
        if a in r['points'] or b in r['points']:continue
        segment=sh.LineString([a[::-1],b[::-1]])
        if gap.crosses(segment) and segment.distance(sh.Point(gap.coords[-1]))>1e-7:
            return None
    # A local graph is sufficient for validating the new path. Baseline distance uses the full graph.
    local=g.subgraph(set(inputs).union(*(set(g[n]) for n in inputs))).copy()
    def xy(n):
        return TO_METRES.transform(*point(local,n)[::-1])
    def connect(a,b):
        length=dist(xy(a),xy(b))
        if not isfinite(length) or length<=0 or local.has_edge(a,b):raise ValueError('Invalid trial')
        for i,j in ((a,b),(b,a)):local.add_edge(i,j,length=length)
    v=target[0]
    start=u
    if r['kind']=='bridge':
        existing=route(g,u,v)
        if existing is not None and existing<=2*r['distance']:return None
        connect(u,v)
        geometry=[[point(local,u),point(local,v)]]
    else:
        start=next(iter(g[u]))
        if start in target or local.number_of_edges(start,u)!=1:return None
        foot=r['points'][1]
        local.remove_edge(start,u);local.remove_edge(u,start)
        if len(target)==2:
            if local.number_of_edges(*target)!=1:return None
            local.nodes[u].update(x=foot[1],y=foot[0])
            local.remove_edge(*target);local.remove_edge(*target[::-1])
            for t in target:connect(u,t)
            connect(start,u)
            geometry=[[point(local,u),point(local,t)] for t in [start,*target]]
        else:
            if local.has_edge(start,v):return None
            local.remove_node(u)
            connect(start,v)
            geometry=[[point(local,start),point(local,v)]]
    before=route(g,start,v)
    after=route(local,start,v)
    if after is None or route(local,v,start) is None or (before is not None and before<=after):return None
    return dict(method='angular bridging' if r['kind']=='bridge' else 'proximity snapping',
                geometry=geometry,origin=str(start),destination=str(v),before_m=before,after_m=after)
