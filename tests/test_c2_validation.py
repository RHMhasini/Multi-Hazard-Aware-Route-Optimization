import networkx as nx
import pytest
from src.road_network.c2_healing import repair, TO_LONLAT
from src.road_network.c2_validation import probes, check_paths, recovery


def span():
    g=nx.MultiDiGraph(pbf_end_tags=True)
    for n,x in enumerate([0,50,60,110]):
        lon,lat=TO_LONLAT.transform(465000+x,470000)
        g.add_node(n,x=lon,y=lat)
    for s,t in [(0,1),(1,0),(2,3),(3,2)]:
        g.add_edge(s,t,road_id=f'{s}-{t}',highway='residential',length=50,
                   osmid='105',oneway_normalized='bidirectional')
    return g


def test_same_way_gap_and_idempotence():
    g=span()
    pairs=probes(g)
    rows,ends,actions=repair(g)
    assert len(actions)==2 and rows[0]['inferred']
    assert ends[1]==ends[2]=='repaired'
    assert nx.has_path(g,0,3) and nx.has_path(g,3,0)
    assert g[1][2][0]['road_origin']=='inferred_same_way'
    assert 'layer' not in g[1][2][0]
    assert check_paths(g,pairs,rows)['before']==4
    assert not repair(g)[2]


@pytest.mark.parametrize('case',['manual','grade','marked','different','layer','oneway','access','excluded','pbf','loop'])
def test_inference_veto(case):
    g=span()
    if case=='manual':
        g.graph['reviews']={('1','2'):'uncertain'}
    elif case=='grade':
        g.nodes[1]['ele']='8'
        g.nodes[2]['ele']='40'
    elif case=='marked':
        g.nodes[1]['noexit']='yes'
    elif case=='excluded':
        g.nodes[2]['excluded_way']=True
    elif case=='different':
        g[2][3][0]['osmid']='9'
    elif case=='access':
        g[0][1][0]['access']='private'
    elif case=='layer':
        g[2][3][0]['layer']='1'
    elif case=='oneway':
        g.remove_edge(1,0)
    elif case=='pbf':
        g.graph.clear()
    else:
        g.add_edge(0,3,highway='residential')
    assert not repair(g)[2]


def test_controlled_gap_keeps_input():
    g=span()
    for a,b in [(1,2),(2,1)]:
        g.add_edge(a,b,**dict(g[0][1][0],length=10))
    assert recovery(g,skip=0)['after']==1
    assert g.number_of_edges()==6


def test_lost_reachability_fails():
    g=span()
    pairs=probes(g)
    g.remove_edge(0,1)
    with pytest.raises(ValueError):
        check_paths(g,pairs,[])

def test_smooth_bend_but_not_zigzag():
    for sign,expected in [(1,True),(-1,False)]:
        g=span()
        for n,x,y in [(0,0,16),(3,110,16*sign)]:
            lon,lat=TO_LONLAT.transform(465000+x,470000+y)
            g.nodes[n].update(x=lon,y=lat)
        assert bool(repair(g)[2])==expected
