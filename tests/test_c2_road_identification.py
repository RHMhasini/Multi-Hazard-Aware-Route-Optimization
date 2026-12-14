"""V1 identity, persistence and cross-format integration tests."""
import csv

import networkx as nx
import pytest

from src.road_network.c2_road_identification import (
    assign_road_ids, connector_id, road_id, split_lineage,
)
from src.road_network import c2_shared_dataset as io
from src.road_network.c2_dataset_validation import checksum, validate


@pytest.fixture
def graph():
    g = nx.MultiDiGraph(crs="EPSG:4326")
    for i, n in enumerate(("-123", "2", "3")):
        g.add_node(n, x=str(80 + i), y="7")
    g.add_edge("-123", "2", "0", osmid="17", highway="service")
    g.add_edge("2", "-123", "1", osmid="17", highway="service")
    g.add_edge("2", "3", "0", osmid="18", oneway_normalized="forward", access="private")
    return g


def test_deterministic_negative_and_bidirectional(graph):
    assign_road_ids(graph)
    a, b, c = graph.edges.values()
    assert a["road_id"] == road_id(-123, 2, 0) == "C2_-123_2_0"
    assert not a["is_synthetic"]
    assert len({d["road_id"] for d in (a,b,c)}) == 3
    assert a["segment_id"] == b["segment_id"] != c["segment_id"]
    assert c["pairing_status"] == "single"
    other = nx.MultiDiGraph()
    for u,v,k,d in reversed(list(graph.edges(keys=True, data=True))):
        other.add_edge(u,v,k,osmid=d["osmid"])
    assign_road_ids(other)
    for edge in graph.edges:
        assert graph.edges[edge]["segment_id"] == other.edges[edge]["segment_id"]


def test_parallel_geometry(graph):
    a,b,_ = graph.edges.values()
    a["geometry"] = "LINESTRING (80 7,81 7)"
    b["geometry"] = "LINESTRING (81 7,80 7)"
    graph.add_edge("-123", "2", "1", osmid="17", geometry="LINESTRING (80 7,80.5 8,81 7)")
    assign_road_ids(graph)
    assert a["segment_id"] == b["segment_id"] != graph["-123"]["2"]["1"]["segment_id"]


@pytest.mark.parametrize("way", ["19", None])
def test_different_or_missing_way(graph, way):
    a,b,_ = graph.edges.values()
    b.pop("osmid")
    if way:
        b["osmid"] = way
    assign_road_ids(graph)
    assert a["segment_id"] != b["segment_id"]
    if not way:
        assert b["pairing_status"] == "ambiguous"


def test_ambiguous_parallel(graph):
    graph.add_edge("-123", "2", "2", osmid="17")
    assign_road_ids(graph)
    ambiguous = [d for d in graph.edges.values() if d["pairing_status"] == "ambiguous"]
    assert len({d["segment_id"] for d in ambiguous}) == len(ambiguous) == 3


@pytest.mark.parametrize("evidence", [
    {"geometry": "LINESTRING (80 7,81 7)"},
    {"oneway_osm": "-1"},
    {"oneway_normalized": "forward"},
])
def test_incomplete_or_conflicting_reverse_evidence(graph, evidence):
    a, b, _ = graph.edges.values()
    a.update(evidence)
    assign_road_ids(graph)
    assert a["segment_id"] != b["segment_id"]
    assert a["pairing_status"] == b["pairing_status"] == "ambiguous"


def test_duplicate_original_after_reassignment(graph):
    assign_road_ids(graph)
    graph.add_edge("3", "2", "4", **graph["-123"]["2"]["0"])
    with pytest.raises(ValueError, match="Duplicate road ID"):
        assign_road_ids(graph)


def test_same_key_different_reverse_way(graph):
    graph.add_edge("3", "2", "0", osmid="19")
    assign_road_ids(graph)
    assert graph["3"]["2"]["0"]["segment_id"] != graph["2"]["3"]["0"]["segment_id"]


def test_duplicate_or_conflict(graph):
    assign_road_ids(graph)
    a,b,_ = graph.edges.values()
    b["road_id"] = a["road_id"]
    with pytest.raises(ValueError):
        assign_road_ids(graph)
    assert b["road_id"] == a["road_id"]


def test_persistence(graph):
    first = graph["-123"]["2"]["0"]
    first["road_id"] = "C2_-123_2_0"
    assign_road_ids(graph)
    saved = first.copy()
    assign_road_ids(graph)
    graph.nodes["-123"]["x"] = "80.1"
    nx.relabel_nodes(graph, {"-123":"9"}, copy=False)
    assign_road_ids(graph)
    assert graph["9"]["2"]["0"] == saved


def test_future_lineage():
    rid = connector_id("approved-1", 1, 2)
    assert rid.startswith("C2_REPAIR_")
    assert rid == connector_id("approved-1", "1", "2") != connector_id("approved-1", 2, 1)
    assert split_lineage(rid, 2) == dict(road_id=rid+"_S2", parent_road_id=rid)
    with pytest.raises(ValueError):
        split_lineage(rid, 0)


def test_pipeline(graph, tmp_path):
    source = tmp_path / "input.graphml"
    nx.write_graphml(graph, source)
    g = io.read_graph(source)
    original = io.fingerprint(g)
    assert io.annotate(g)["visualization_edges"] == 2
    assign_road_ids(g)
    io.export(g, tmp_path)
    loaded = nx.read_graphml(tmp_path / io.GRAPH, edge_key_type=str, force_multigraph=True)
    assert set(loaded.edges) == set(graph.edges)
    assign_road_ids(loaded)
    checks, stats = {}, {}
    assert validate(tmp_path, original, source, checksum(source), checks, stats) == []
    assert all(checks.values()), checks
    assert stats["unique_segment_ids"] == 2
    with (tmp_path / io.IDS).open() as rows:
        assert {d["road_id"] for d in csv.DictReader(rows)} == {d["road_id"] for d in loaded.edges.values()}
    path = tmp_path / io.MAPPING
    path.write_text(path.read_text().replace("C2_-123", "unknown"))
    validate(tmp_path, original, source, checksum(source), checks, stats)
    assert not checks["mapping_no_orphans"]
