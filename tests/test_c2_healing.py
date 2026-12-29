import json
import networkx as nx
import pytest
from shapely.geometry import LineString
from src.road_network.c2_healing import kd_pairs,repair,drivable,guard
from src.road_network.c2_benchmark import demo,fixture
from src.road_network.c2_topo import Index,compare
from scripts.c2_v2 import export,fixture_scores

def test_end_to_end_v2(tmp_path):
    original,after,rows=demo()
    assert {r['kind'] for r in rows if r['status']=='repaired'}=={'snap','bridge','junction','undershoot'}
    assert len(rows)==8 and sum(r['status']=='blocked' for r in rows)==4
    for src,dst in [(0,3),(4,7),(24,27),(28,31)]:
        assert not nx.has_path(original,src,dst)
        assert nx.has_path(after,src,dst)
        assert not nx.has_path(after,dst,src)
    for n in (8,12,16,20):
        assert not nx.has_path(after,n,n+3)
    assert 2 not in after and 2 in original
    assert after.number_of_edges()==20
    scores=fixture_scores(original,after)
    assert scores['before']['f1']<scores['after']['f1']==1
    export(after,tmp_path)
    restored=nx.read_graphml(tmp_path/'network.graphml',force_multigraph=True)
    fc=json.loads((tmp_path/'network.geojson').read_text())
    assert restored.graph['dataset']=='synthetic_only'
    assert all(f['properties']['dataset']=='synthetic_only' for f in fc['features'])
    assert len(fc['features'])==restored.number_of_edges()==20
    assert restored.is_directed() and nx.has_path(restored,'0','3')
    assert {e['road_id'] for *_,e in restored.edges(data=True)}=={f['id'] for f in fc['features']}
    assert all(float(e['length'])>0 for *_,e in restored.edges(data=True))

@pytest.mark.parametrize('key,value',[('layer','1'),('bridge','yes'),('tunnel','yes'),
        ('access','no'),('vehicle','private'),('motor_vehicle','no'),('layer',''),('bridge',''),('tunnel','')])
def test_no_unsafe_join(key,value):
    g=fixture()
    for n in (0,4,24,28):
        g.edges[n,n+1,0][key]=value
    rows,_,edits=repair(g)
    assert not edits and all(row['status']=='blocked' for row in rows)

def test_no_false_snap_to_separate_roads():
    g=fixture()
    g.edges[0,1,0]['osmid']='unrelated'
    repair(g)
    assert 2 in g and not nx.has_path(g,0,3)

def test_reverse_travel_only_when_present():
    g=fixture()
    for u,v in [(4,5),(6,7)]:
        g.add_edge(v,u,**dict(g.edges[u,v,0],oneway_normalized='bidirectional'))
    repair(g)
    assert g.has_edge(6,5) and g.has_edge(5,6)

def test_radius_and_vehicle_filter():
    xy={1:(0,0),2:(3,4),3:(-3,4)}
    assert set(kd_pairs(xy,xy,5))=={(1,2),(1,3)}
    for h in ['footway','steps','cycleway','pedestrian','path']:
        assert not drivable({'highway':h})
    with pytest.raises(ValueError):
        repair(fixture(),snap=80,bridge=30)

def test_topo_missed_seeds_and_orientation():
    line=LineString([(0,0),(200,0)])
    a=Index([(line,'forward')])
    assert compare(a,a)['f1']==1
    assert compare(a,Index([(line,'reverse')]))['f1']<0.3
    assert compare(a,Index([]))['recall']==0
    with pytest.raises(ValueError):
        compare(Index([]),a)
