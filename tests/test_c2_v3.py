import networkx as nx
import pytest
from shapely.geometry import box
from src.road_network.c2_v3 import restore,reconcile
from src.road_network.c2_evidence import allow


def case(**tags):
    g=nx.MultiDiGraph()
    nodes={str(i):[80.1+i*.001,6.7,{}] for i in (1,2,3)}
    for i in (1,3):
        g.add_node(i,x=nodes[str(i)][0],y=6.7)
    attrs=dict(highway='residential',access='no',motor_vehicle='yes')
    attrs.update(tags)
    return g,box(80,6,81,7),dict(nodes=nodes,ways={'4':dict(tags=attrs,nodes=[1,2,3])})


@pytest.mark.parametrize('tags',[{'motor_vehicle':'no'},{'motorcar':'no'},{'access':'private'},
    {'motor_vehicle:conditional':'yes @ (Mo-Fr)'},{'highway':'cycleway'},{'oneway':'alternating'}])
def test_veto(tags):
    g,area,data=case(**tags)
    assert not allow(data['ways']['4']['tags'])
    assert restore(g,area,data)==[] and not g.edges


@pytest.mark.parametrize('direction,start,end,count',[('yes',1,3,2),('-1',3,1,2),('no',1,3,4)])
def test_source_direction_and_repeat(direction,start,end,count):
    g,area,data=case(oneway=direction)
    rows=restore(g,area,data)
    assert len(rows)==1 and g.number_of_edges()==count
    assert nx.has_path(g,start,end)
    assert nx.has_path(g,end,start)==(count==4)
    assert not restore(g,area,data)
    summary={}
    rows.append(dict(kind='snap',u='2',v='1',points=[[0,0],[1,1]],reason='excluded_way_end',status='blocked',decision='rejected'))
    reconcile(rows,summary)
    assert summary['new_gap_repairs']==1 and summary['decisions']=={'repaired':1}
    assert g.has_edge(int(rows[0]['u']),int(rows[0]['v']))


def test_no_cross_boundary_or_gate():
    g,area,data=case()
    assert not restore(g,box(80,6,80.102,7),data)
    data['nodes']['2'][2]['barrier']='gate'
    assert not restore(g,area,data)

def test_all_routes_compared_to_common_baseline():
    from src.road_network.c2_v3 import compare_routes
    g,area,data=case()
    rows=restore(g,area,data)
    rows.append(dict(status='repaired',u='1',v='3'))
    compare_routes(g,rows)
    assert all(r['route_before_m'] is None and r['route_after_m']>0 for r in rows)
