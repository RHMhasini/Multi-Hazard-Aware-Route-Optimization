import math
import networkx as nx
import pytest
import pyogrio
from src.road_network import c2_qgis_export as gis
from src.road_network.c2_qgis_store import Store
from src.road_network.c2_road_identification import assign_road_ids
from src.road_network import c2_shared_dataset as io


def fixture():
    g = nx.MultiDiGraph(crs="EPSG:4326")
    x, y = gis.PROJECT.transform(80.4, 6.7)
    for n, offset in [("-1", -100), ("2", 0), ("3", 10), ("4", 110)]:
        lon, lat = gis.PROJECT.transform(x+offset, y, direction="INVERSE")
        g.add_node(n, x=lon, y=lat)
    for a, b in [("-1","2"), ("2","-1"), ("3","4")]:
        g.add_edge(a, b, "0", osmid="12", length="100", highway="service")
    return g


def test_projected_detection():
    g = fixture()
    g.add_edge("2","-1","8",osmid="14")
    g.add_edge("2","2","9")
    before = io.fingerprint(g)
    xy, checks = gis.project_nodes(g)
    assert checks["max_roundtrip_deg"] < 1e-6
    assert math.dist(xy["2"], xy["3"]) == pytest.approx(10, abs=1e-4)
    report, _ = gis.det.detect_candidates(g, projected_xy=xy)
    assert report["counts"]["endpoint_count"] == 4
    candidate, = report["candidates"]
    assert candidate["candidate_id"] == gis.det._candidate_id("3", "2")
    assert candidate["heading_deviation_degrees"] < .001
    assert candidate["semantic_missing_attributes"] and candidate["status"] == "needs_review"
    assert before == io.fingerprint(g)
    g.nodes["2"]["x"] = 7
    with pytest.raises(ValueError):
        gis.project_nodes(g)


def test_mapping_and_reopen(tmp_path):
    graph = fixture()
    io.annotate(graph)
    assign_road_ids(graph)
    io.export(graph, tmp_path)
    components, stats = gis.components(graph)
    counts = {}
    data = gis.frame(list(gis.road_rows(graph, tmp_path, components, stats, counts)))
    assert counts["bidirectional_segments"] == 1 and len(data) == 2
    store = Store(tmp_path/"roads.gpkg")
    for i in range(2):
        store.put("road_network", data.iloc[[i]])
    assert store.validate()[0]["features"] == 2
    restored = pyogrio.read_dataframe(store.path)
    assert restored.segment_id.tolist() == data.segment_id.tolist()
    assert 'C2_-1_2_0' in restored.road_ids.iloc[0]


def test_empty_candidate_export():
    g = fixture()
    xy, _ = gis.project_nodes(g)
    report, _ = gis.det.detect_candidates(g, search_distance_m=1, projected_xy=xy)
    lines, points = gis.candidate_layers(report, {})
    assert lines.empty and points.empty
    assert "automated_status" in lines and "endpoint_role" in points
