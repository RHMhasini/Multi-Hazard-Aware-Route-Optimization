"""Validate V1 by reading the staged files back from disk."""
from collections import Counter
import csv
import hashlib
import json

from . import c2_shared_dataset as io
from .c2_road_identification import assignments


def checksum(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def features(path):
    # The exporter writes exactly one JSON object per line, comma before newline.
    with path.open(encoding="utf8") as f:
        if next(f) != io.HEADER:
            raise ValueError(f"Bad GeoJSON header in {path}")
        line = next(f)
        while line.endswith(",\n"):
            yield json.loads(line[:-2])
            line = next(f)
        if line.strip():
            yield json.loads(line)
        if f.read() != io.FOOTER:
            raise ValueError(f"Bad GeoJSON footer in {path}")


def valid_xy(point):
    return len(point) == 2 and -180 <= point[0] <= 180 and -90 <= point[1] <= 90


def valid_line(geom):
    points = geom["coordinates"]
    return (geom["type"] == "LineString" and len(points) >= 2 and
            all(map(valid_xy, points)) and any(p != points[0] for p in points[1:]))


def validate(folder, original, source, before, checks, stats):
    graph = io.read_graph(folder / io.GRAPH)
    checks["graphml_reload"] = graph.is_directed() and graph.is_multigraph()
    after = io.fingerprint(graph)
    for name in original:
        checks["same_" + name] = original[name] == after[name]
    checks["same_topology"] = all(checks["same_" + k] for k in
                                  ("node_ids", "endpoints_and_keys", "nodes", "directed_edges"))
    checks["coordinates"] = all(valid_xy(io.xy(graph, n)) for n in graph)
    roads, segments = set(), {}
    missing = duplicates = reconstructed = 0
    counts = Counter()
    ambiguous = []
    # Recompute expectations independently of stored IDs, then check both
    # membership and cardinality. A pair cannot contain two parallel arcs.
    # Verify immutable fields against the actual V1 topology before using
    # them for pairing. Later versions may legitimately have moved endpoints.
    checks["original_identity"] = all(
        (d.get("original_source"), d.get("original_target"), d.get("original_edge_key"),
         d.get("original_osmid")) == (u, v, k, str(d.get("osmid", "")))
        for u, v, k, d in graph.edges(keys=True, data=True))
    checks.update(repeatable_ids=True, reverse_sharing=True, provenance=True,
                  parallel_separation=True, geometry=True, road_to_segment=True)
    for d, expected in assignments(graph):
        rid, sid = d.get("road_id"), d.get("segment_id")
        missing += not rid
        duplicates += rid in roads
        roads.add(rid)
        checks["repeatable_ids"] &= rid == expected["road_id"] and sid == expected["segment_id"]
        checks["provenance"] &= expected.items() <= d.items()
        checks["reverse_sharing"] &= (sid == expected["segment_id"] and
                                      d["pairing_status"] == expected["pairing_status"])
        checks["road_to_segment"] &= bool(sid)
        if sid in segments:
            a, b, way, status = segments[sid]
            checks["parallel_separation"] &= (status == d["pairing_status"] == "paired"
                and (a, b, way) == (d["original_target"], d["original_source"], d["original_osmid"]))
            segments[sid] = (a, b, way, "complete")
        else:
            segments[sid] = tuple(d[x] for x in ("original_source", "original_target",
                                                 "original_osmid", "pairing_status"))
            counts[d["pairing_status"]] += 1
            if d["pairing_status"] == "ambiguous":
                ambiguous.append(rid)
        reconstructed += not d.get("geometry")
    checks["reverse_sharing"] &= all(s != "paired" for a,b,w,s in segments.values())
    stats.update(unique_road_ids=len(roads), unique_segment_ids=len(segments),
                 resolved_segments=counts["paired"] + counts["single"],
                 bidirectional_segments=counts["paired"], one_way_segments=counts["single"],
                 ambiguous_pairings=counts["ambiguous"], duplicate_road_ids=duplicates,
                 missing_road_ids=missing, geometry_reconstructions=reconstructed)
    checks.update(no_missing_road_ids=missing == 0, unique_directed_ids=duplicates == 0,
                  no_missing_segment_ids=all(segments), directed_geojson=True,
                  road_csv=True, mapping_no_orphans=True, physical_traceability=True)
    del roads, segments
    # Ordered full-record equality is stricter than comparing ID sets alone.
    with (folder / io.IDS).open(encoding="utf8", newline="") as f, (
            folder / io.MAPPING).open(encoding="utf8", newline="") as m:
        for (props, geom), geo, row, mapping in zip(
                io.records(graph), features(folder / io.ROADS), csv.DictReader(f),
                csv.DictReader(m), strict=True):
            checks["geometry"] &= valid_line(geo["geometry"])
            checks["directed_geojson"] &= geo == io.feature(props["road_id"], props, geom)
            checks["road_csv"] &= row == {k:str(props.get(k, "")) for k in io.FIELDS}
            checks["mapping_no_orphans"] &= mapping == {k:str(props[k]) for k in io.MAP_FIELDS}
    for expected, actual in zip(io.physical_records(io.records(graph)),
                                features(folder / io.PHYSICAL), strict=True):
        checks["physical_traceability"] &= expected == actual
        checks["geometry"] &= valid_line(actual["geometry"])
    checks["identical_road_id_sets"] = checks["directed_geojson"] and checks["road_csv"]
    checks["source_unchanged"] = checksum(source) == before
    return ambiguous
