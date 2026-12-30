"""Final decisions for the V3 candidate cohort. Preserve source and review history."""
from collections import Counter
import re
import osmium
import shapely as sh
from .c2_healing import incident, physical_edges, guard, repair, TO_LONLAT
from .c2_evidence import restricted


def key(row):
    return tuple(sorted(tuple(sorted(map(int,row[k].split('/')))) for k in ('u','v')))


def source_context(rows, path):
    wanted={n for r in rows for side in key(r) for n in side if n>0}
    ways={}
    nodes={}
    for n in osmium.FileProcessor(str(path),osmium.osm.NODE).with_filter(osmium.filter.IdFilter(list(wanted))):
        nodes[n.id]=dict(n.tags)
    for w in osmium.FileProcessor(str(path),osmium.osm.WAY).with_filter(osmium.filter.KeyFilter('highway')):
        refs=[n.ref for n in w.nodes]
        if not wanted.isdisjoint(refs):
            ways[str(w.id)]=(set(refs),dict(w.tags))
    return ways,nodes


def identity(sides):
    for field in ('osmid','ref','name'):
        values={re.sub(r'[^\w]+',' ',str(e.get(field,'')).casefold()).strip()
                for side in sides for e in side}
        if len(values)==1 and not values.intersection({'','unknown','none','nan'}):
            return field
    return None


def assess(g,row,context,area,angle):
    ways,nodes=context
    left,right=key(row)
    ids=left+right
    if any(n not in g for n in ids):
        raise ValueError('Missing candidate nodes: '+row['id'])
    sides=[incident(g,s[0]) if len(s)==1 else physical_edges(g,*s) for s in (left,right)]
    if not all(sides):
        raise ValueError('Missing incident road: '+row['id'])
    way_ids=[{str(e.get('osmid')) for e in side} for side in sides]
    tags=[ways[w][1] for ws in way_ids for w in ws if w in ways]
    shared=set.intersection(*[set().union(*(ways[w][0] for w in ws if w in ways)) for ws in way_ids])
    merged=[[dict(e,**ways.get(str(e.get('osmid')),(None,{}))[1]) for e in side] for side in sides]
    safety=guard(merged[0]+merged[1])
    manual=g.graph.get('reviews',{}).get(tuple(sorted((row['u'],row['v'])))) or row.get('manual')
    line=sh.LineString([(g.nodes[n]['x'],g.nodes[n]['y']) for n in ids]) if len(ids)==2 else None
    clipped=any(n<0 for n in ids) or (line is not None and not area.covers(line))
    match=identity(merged)
    nearby=sorted(n for n in shared if n in g and n in ids)
    checks=dict(ways=sorted(set.union(*way_ids)),shared_nodes=nearby,identity=match,
                semantic=safety or 'passed',clipped=clipped,angle_limit=angle,
                manual=manual,terrain_warning=bool(row.get('terrain_warning')))
    blocks=[]
    if clipped or row['reason']=='boundary':
        blocks.append('boundary_clip')
    if safety in ('bridge_conflict','layer_conflict','tunnel_conflict','grade_separation'):
        blocks.append(safety)
    if any(restricted(t) or t.get('access') in ('no','private') or t.get('noexit')=='yes'
           for t in tags+[nodes.get(n,{}) for n in ids]):
        blocks.append('protected_endpoint')
    if manual:
        blocks.append('review_unconfirmed')
    if row.get('terrain_warning') or row.get('elevation') in ('invalid','conflict'):
        blocks.append('elevation_conflict')
    if row.get('turn') is not None and row['turn']>angle:
        blocks.append('heading')
    if row['kind']=='junction' and nearby:
        blocks.append('shared_osm_vertex')
    if row['reason']=='near_vertex':
        blocks.append('near_vertex')
    if line is not None and not match:
        blocks.append('no_common_identity')
    if any(n not in nodes for n in ids) or not set.union(*way_ids).issubset(ways):
        blocks.append('incomplete_source')
    if safety and safety not in blocks:
        blocks.append(safety)
    checks['blocks']=blocks
    return checks


def finalize(g,rows,context,area,angle=60):
    candidates=[r for r in rows if r['kind']!='access_filter']
    pending=[r for r in candidates if r['decision']=='uncertain']
    if len({r['id'] for r in rows})!=len(rows) or len({key(r) for r in pending})!=len(pending):
        raise ValueError('Duplicate candidate')
    screened={}
    for r in pending:
        r['screening_reason']=r['reason']
        r['checks']=assess(g,r,context,area,angle)
        screened[key(r)]=r

    def veto(fresh):
        old=screened.get(key(fresh))
        if not old or old['kind']!=fresh['kind']:
            return 'outside_cohort'
        return next(iter(old['checks']['blocks']),'')

    # Re-run geometry, direction, obstruction and collision checks on the restored graph.
    fresh,ends,actions=repair(g,angle=angle,veto=veto)
    indexed={key(r):r for r in fresh}
    for r in pending:
        updated=indexed.get(key(r))
        if updated and updated['status']=='repaired':
            if veto(updated):
                raise ValueError('Unexpected repair')
            r.update(updated)
            r['points']=[TO_LONLAT.transform(*p)[::-1] for p in r.pop('xy')]
            r['reason']='validated_'+r['kind']
        else:
            reason=updated['reason'] if updated else 'geometry_changed'
            blocks=r['checks']['blocks']
            if reason and reason not in blocks:
                blocks.append(reason)
            r.update(decision='rejected',status='rejected',reason=blocks[0],confidence='safety check')
    for r in candidates:
        if r['decision']=='repaired':
            if not r.get('updated') or r['status']!='repaired':
                raise ValueError('Repair without geometry')
            if r['reason']=='source_segment_restored' and not any(
                    e.get('repair_type')=='access_filter' and str(e['osmid'])==str(r['way'])
                    for e in g.get_edge_data(int(r['u']),int(r['v']),default={}).values()):
                raise ValueError('Missing restored segment')
        elif r['decision']=='rejected' and r.get('reason') and not r.get('updated'):
            r['status']='rejected'
            r['rejection_type']='safety' if r['reason'] in {
                'no_common_identity','missing_elevation','review_unconfirmed','unverified_access',
                'incomplete_source','geometry_changed','near_vertex','excluded_way_end',
                'road_class_change','shared_osm_vertex','competing_repairs'} else 'rule'
        else:
            raise ValueError('Incomplete decision')
    counts=Counter(r['decision'] for r in candidates)
    return dict(decisions={k:counts[k] for k in ('repaired','rejected')},
                processed=len(candidates),reassessed=len(pending),
                additional_repairs=sum(r['decision']=='repaired' for r in pending),
                rejection_reasons=Counter(r['reason'] for r in candidates if r['decision']=='rejected'),
                rejection_types=Counter(r['rejection_type'] for r in candidates if r['decision']=='rejected'),
                new_gap_repairs=counts['repaired']),ends,actions
