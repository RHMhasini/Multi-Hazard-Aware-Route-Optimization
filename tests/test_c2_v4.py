import json
from collections import Counter

import networkx as nx
import pytest
from shapely.geometry import box

from src.road_network.c2_healing import TO_LONLAT
from src.road_network.c2_evidence import V3
from src.road_network.c2_v4 import finalize


def scenario(gap=12):
    graph=nx.MultiDiGraph()
    for n,x in enumerate((-80,0,gap,gap+80),1):
        lon,lat=TO_LONLAT.transform(460000+x,470000)
        graph.add_node(n,x=lon,y=lat)
    ways={}
    for a,b in ((1,2),(3,4)):
        attrs=dict(name='Station Road',access='yes',highway='residential',
                   layer='0',bridge='no',tunnel='no',oneway_normalized='forward')
        ways[str(a)]=({a,b},attrs.copy())
        graph.add_edge(a,b,road_id=str(a),osmid=str(a),**attrs)
    row=dict(id='test',u='2',v='3',distance=gap,turn=0,kind='bridge' if gap>5 else 'snap',
             reason='no_common_identity',decision='uncertain',status='blocked')
    return graph,[row],(ways,{2:{},3:{}}),box(79,5,83,10)


@pytest.mark.parametrize('gap',[3,12])
def test_final_repair_requires_changed_graph(gap):
    g,rows,context,area=scenario(gap)
    result,_,actions=finalize(g,rows,context,area)
    assert result['decisions']=={'repaired':1,'rejected':0}
    assert result['additional_repairs']==1 and actions and rows[0]['updated']
    assert nx.has_path(g,1,4) and not nx.has_path(g,4,1)


@pytest.mark.parametrize('reason',['heading','review_unconfirmed','boundary_clip',
                                   'layer_conflict','elevation_conflict','no_common_identity',
                                   'incomplete_source','protected_endpoint','missing_elevation'])
def test_safety_veto_does_not_create_an_edge(reason):
    g,rows,context,area=scenario()
    ways,nodes=context
    if reason=='heading':
        rows[0]['turn']=105
    elif reason=='review_unconfirmed':
        g.graph['reviews']={('2','3'):'uncertain'}
    elif reason=='boundary_clip':
        area=box(0,0,1,1)
    elif reason=='layer_conflict':
        ways['1'][1]['layer']='1'
    elif reason=='elevation_conflict':
        rows[0]['terrain_warning']=True
    elif reason=='no_common_identity':
        ways['1'][1]['name']='Another road'
    elif reason=='incomplete_source':
        nodes.pop(2)
    elif reason=='protected_endpoint':
        nodes[2]['barrier']='gate'
    else:
        ways['1'][1]['layer']='unknown'
    result,_,actions=finalize(g,rows,context,area)
    assert not actions and not nx.has_path(g,1,4)
    assert result['decisions']=={'repaired':0,'rejected':1}
    assert rows[0]['status']=='rejected' and rows[0]['reason']==reason


def test_unlisted_case_cannot_change_graph():
    g,_,context,area=scenario()
    _,_,actions=finalize(g,[],context,area)
    assert not actions and not nx.has_path(g,1,4)


@pytest.mark.parametrize('scope',['province','Ratnapura','Kegalle'])
def test_published_decisions(scope):
    out=V3.parent/'v4'/scope
    if not out.exists():
        pytest.skip('Local final network unavailable')
    source=json.loads((V3/scope/'events.json').read_bytes())
    rows=json.loads((out/'events.json').read_bytes())
    summary=json.loads((out/'summary.json').read_bytes())
    assert [r['id'] for r in source]==[r['id'] for r in rows]
    counts=Counter()
    for old,new in zip(source,rows):
        assert old.get('manual')==new.get('manual')
        if new['kind']=='access_filter':
            assert new==old
            continue
        assert new['decision']==new['status'] and new['decision'] in ('repaired','rejected')
        if old['decision']=='uncertain':
            assert new['checks'] and new['screening_reason']==old['reason']
        if new['decision']=='rejected':
            assert new['reason'] and not new.get('updated') and new['rejection_type'] in ('safety','rule')
        else:
            assert new['updated']
        counts[new['decision']]+=1
    assert counts==Counter(summary['decisions'])
    assert sum(counts.values())==summary['processed']==summary['previous_candidates']
    assert counts['repaired']==summary['new_gap_repairs']
