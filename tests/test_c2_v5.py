import json
from types import SimpleNamespace
import networkx as nx
import pytest
import shapely as sh
from src.road_network.c2_v5 import scan,trial,inspect_source
from tests.test_c2_v4 import scenario
from scripts.c2_v5 import OUT,BASE


def exercise(gap,obstacle=False,manual=False,identity=True,layer='0'):
    graph,_,(ways,nodes),area=scenario(gap)
    for w in ways:
        ways[w]=(sorted(ways[w][0]),ways[w][1])
    ways['1'][1]['layer']=layer
    if not identity:
        graph[3][4][0]['name']='Other street'
        ways['3'][1]['name']='Other street'
    if manual:
        graph.graph['reviews']={('2','3'):'uncertain'}
    for n in (1,4):
        graph.nodes[n]['boundary']=True
    labels={'1':'boundary','2':'unresolved','3':'unresolved','4':'boundary'}
    terrain=SimpleNamespace(at=lambda *_:25)
    obstacles=sh.STRtree([area] if obstacle else [])
    rows,audit,actions=scan(graph,labels,area,terrain,obstacles,ways,nodes)
    assert audit['scanned']==2
    return graph,rows[0],actions


@pytest.mark.parametrize('gap,method',[(3,'snap'),(12,'bridge')])
def test_v5_accepts_safe_directional_link(gap,method):
    g,r,actions=exercise(gap)
    assert actions and r['decision']=='repaired' and r['kind']==method
    assert nx.has_path(g,1,4) and not nx.has_path(g,4,1)
    assert trial(g,r) is None


@pytest.mark.parametrize('settings,reason',[
    ({'obstacle':True},'mapped_obstacle'),
    ({'manual':True},'review_unconfirmed'),
    ({'layer':'1'},'layer_conflict'),
    ({'identity':False},'no_common_identity')])
def test_rejects_conflicts_and_keeps_baseline(settings,reason):
    g,r,actions=exercise(12,**settings)
    assert not actions and r['decision']=='rejected' and reason in r['checks']['blocks']
    assert not nx.has_path(g,1,4)
    assert trial(g,r) is None


def test_boundary_requires_outside_evidence():
    g=nx.DiGraph([(1,2)])
    args=(g,{'2':'unresolved'},{'w':([1,2,3],{})})
    assert inspect_source(*args,set())==(set(),[])
    assert inspect_source(*args,{3})==({2},[])


def test_trial_is_not_a_graph_edit():
    g,r,_=exercise(12,identity=False)
    for a,b in [(1,2),(3,4)]:
        g[a][b][0]['oneway_normalized']='bidirectional'
        g[a][b][0]['name']=''
        g.add_edge(b,a,**g[a][b][0])
    result=trial(g,r)
    assert result and result['method']=='angular bridging'
    assert r['decision']=='rejected' and not nx.has_path(g,1,4)


def test_published_v5_integrity():
    if not (OUT/'summary.json').exists():pytest.skip('Run the province rescan first')
    def read(name):return json.loads((OUT/name).read_bytes())
    a,s,r=read('audit.json'),read('summary.json'),read('events.json')
    expected=json.loads((BASE/'province/ends.json').read_bytes())
    assert set(a['endpoints'])=={n for n,k in expected.items() if k=='unresolved'}
    assert a['scanned']==s['scanned']==len(a['endpoints'])
    assert len(r)==s['processed']==sum(s['decisions'].values())
    assert all(e['decision'] in ('rejected','repaired') for e in r)
    assert s['trials']==len(read('trials.geojson')['features'])
    assert all(e['decision']=='rejected' and 'updated' not in e and e['checks']['blocks']
               for e in r if e.get('trial'))
    assert s['new_gap_repairs']==sum(e['decision']=='repaired' for e in r)
    if not a['actions']:assert s['before']==s['after']
