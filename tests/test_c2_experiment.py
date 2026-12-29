import json
from http.client import HTTPConnection
from threading import Thread
import networkx as nx
import pytest
from src.road_network import c2_experiment as lab
from src.road_network.c2_api import create_server


@pytest.mark.parametrize("policy,n",[("original",2),("guarded",3)])
def test_direction_and_gates(policy,n):
    result,g,h=lab.simulation(policy)
    assert g.number_of_edges()==16 and h.number_of_edges()==16+n
    assert result["repairs"]==n
    for i,r in enumerate(result["items"]):
        u,v=i*4+1,i*4+2
        assert not g.has_edge(u,v)
        assert h.has_edge(u,v)==r["repaired"]==(i<n)
        assert not h.has_edge(v,u)
        assert nx.has_path(h,u-1,v+1)==r["repaired"]
    assert result["items"][3]["status"]=="rejected"
    assert result["items"][4]["status"]=="needs_review"
    assert result["items"][5]["status"]=="eligible"
    if policy=="guarded":
        assert result["items"][6]["status"]=="rejected"


def test_province_snapshot():
    if not lab.SNAPSHOT.is_file():
        pytest.skip("local provincial snapshot unavailable")
    for policy,count,reviews in [("original",40,6),("guarded",111,10)]:
        data=lab.province(policy)
        assert data["repairs"]==0 and len(data["items"])==count
        assert sum(r["status"]=="needs_review" for r in data["items"])==reviews
        assert all(r["roads"] and len(r["points"])==2 for r in data["items"])


def test_live_exports_and_validation():
    server=create_server(port=0)
    worker=Thread(target=server.serve_forever,daemon=True)
    worker.start()
    def get(path,expected=200):
        con=HTTPConnection("127.0.0.1",server.server_port,timeout=10)
        try:
            con.request("GET","/api/experiment/"+path)
            response=con.getresponse()
            assert response.status==expected
            return response.read()
        finally:
            con.close()
    try:
        get("unknown",404)
        get("simulation?policy=invalid",400)
        get("simulation?policy=original&policy=guarded",400)
        assert json.loads(get("simulation"))["repairs"]==3
        for stage,count in [("before",16),("after",19)]:
            graph=nx.parse_graphml(get(stage+".graphml"))
            assert graph.is_directed() and graph.number_of_edges()==count
            fc=json.loads(get(stage+".geojson"))
            assert len(fc["features"])==count
            assert all(f["properties"]["dataset"]=="synthetic_only" for f in fc["features"])
    finally:
        server.shutdown()
        server.server_close()
        worker.join()


def test_flat_summary_needs_no_graph_load(tmp_path,monkeypatch):
    from src.road_network.c2_api import Component2Data
    data=Component2Data()
    path=tmp_path/'summary.json'
    path.write_text(json.dumps({'before': dict(node_count=10,edge_count=16,
        weak_component_count=2,strong_component_count=3)}))
    for name in ['baseline_path','candidate_report_path','repair_report_path']:
        monkeypatch.setattr(data,name,path)
    monkeypatch.setattr(data,'graph',lambda: pytest.fail("Unexpected full graph load"))
    assert data.summary()['graph']==dict(nodes=10,directed_edges=16,weak_components=2,strong_components=3)
