"""Persistent directed IDs and conservative physical pairing for Component 2."""
from collections import defaultdict
import hashlib
import json

from shapely import from_wkt

BASELINE = dict(road_origin="osm", parent_road_id="", repair_type="none",
                dataset_version="v1", is_repaired=False, is_synthetic=False)
ORIGINAL = ("original_source", "original_target", "original_edge_key", "original_osmid")


def road_id(source, target, key):
    return f"C2_{source}_{target}_{key}"


def digest(parts):
    # JSON arrays avoid delimiter collisions and preserve string identifiers.
    return hashlib.sha256(json.dumps(parts, separators=(",", ":")).encode()).hexdigest()


def connector_id(approval_id, source, target):
    """The approval must identify a specific connector, including parallel work."""
    return "C2_REPAIR_" + digest([str(approval_id), str(source), str(target)])


def split_lineage(parent, position):
    if not parent or type(position) is not int or position < 1:
        raise ValueError("Expected parent road ID and positive traversal position")
    return dict(road_id=f"{parent}_S{position}", parent_road_id=parent)


def line_points(value):
    line = from_wkt(value) if isinstance(value, str) else value
    if line.geom_type != "LineString" or line.is_empty or not line.is_valid:
        raise ValueError("Expected valid LineString")
    return tuple(line.coords)


def _groups(graph):
    groups = defaultdict(list)
    seen = set()
    incomplete = set()
    for u, v, k, data in graph.edges(keys=True, data=True):
        way = "" if data.get("osmid") is None else str(data["osmid"])
        current = (str(u), str(v), str(k), way)
        original = tuple(str(data.get(name, val)) for name, val in zip(ORIGINAL, current))
        a, b, key, osm = original
        rid = road_id(a, b, key)
        if rid in seen:
            raise ValueError(f"Duplicate road ID {rid}")
        seen.add(rid)
        if osm != way or data.get("road_id", rid) != rid:
            raise ValueError(f"Conflicting road ID or way at {current}")
        if original != current and not all(name in data for name in (*ORIGINAL, "road_id")):
            raise ValueError("Incomplete original provenance after reassignment")
        shape = ()
        if data.get("geometry"):
            points = line_points(data["geometry"])
            shape = min(points, points[::-1])
        # A key identifies a directed edge only. The reverse can have a different key.
        base = min(a, b), max(a, b), osm
        if shape:
            incomplete.add(base)
        groups[(*base, shape)].append((original, rid, data))
    # A shapeless candidate could match any of the observed geometries.
    incomplete = {base for base in incomplete if (*base, ()) in groups}
    return groups, incomplete


def assignments(graph):
    """Compute V1 expectations without changing the graph, including on reload."""
    groups, incomplete = _groups(graph)
    for signature, members in groups.items():
        a, b, way, shape = signature
        valid = bool(way.strip()) and a != b and signature[:3] not in incomplete
        paired = (valid and len(members) == 2
                  and members[0][0][0] != members[1][0][0]
                  and all(d.get("oneway_normalized", "bidirectional") == "bidirectional"
                          and all(str(d.get(tag, "")).strip().lower() not in ("true", "yes", "1", "-1")
                                  for tag in ("oneway", "oneway_osm"))
                          for _, _, d in members))
        status = "paired" if paired else "single" if valid and len(members) == 1 else "ambiguous"
        for original, rid, data in members:
            # Keep an individual traceable record for each unresolved edge.
            sid = "C2_SEG_" + digest([*signature, rid if status == "ambiguous" else ""])
            yield data, dict(zip(ORIGINAL, original), road_id=rid, segment_id=sid,
                             pairing_status=status, **BASELINE)


def assign_road_ids(graph):
    """Enrich a normalized MultiDiGraph in place. Reject conflicting stored values."""
    for data, expected in assignments(graph):
        for name, value in expected.items():
            if name in data and data[name] != value:
                raise ValueError(f"Conflicting {name} on {expected['road_id']}")
        data.update(expected)
    return graph
