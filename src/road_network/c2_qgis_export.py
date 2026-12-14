"""Read-only V1 analysis. All spatial tables use the national metric grid."""
import csv
import json
import math
from collections import Counter
from itertools import batched

import geopandas as gpd
import networkx as nx
import numpy as np
import shapely as sh
from pyproj import CRS, Geod, Transformer

from . import c2_topology_detection as det, c2_shared_dataset as io
from .c2_dataset_validation import features

GRID = CRS(det.METRIC_CRS)
PROJECT = Transformer.from_crs(4326, GRID, always_xy=True)
TAGS = (*det.SEMANTIC_ATTRIBUTES, "junction", "oneway_normalized")
ROAD_FIELDS = (*TAGS, "name", "osmid", "maxspeed", "road_origin", "is_repaired",
               "dataset_version", "pairing_status", "length")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


def frame(rows):
    return gpd.GeoDataFrame(rows, geometry="geometry", crs=GRID)


def boundaries(raw):
    result = {}
    for name, suffix, source in [
        ("province_boundary", "boundary", "OSM Nominatim"),
        ("district_boundaries", "district_boundaries", "geoBoundaries gbOpen LKA ADM2")]:
        data = gpd.read_file(raw / f"c2_sabaragamuwa_{suffix}.geojson")
        require(data.crs == CRS(4326) and data.is_valid.all() and
                sh.box(*GRID.area_of_use.bounds).covers(data.geometry.union_all()), name)
        data = data.to_crs(GRID)
        require(data.is_valid.all() and (data.area > 0).all(), name)
        out = data[["geometry"]].copy()
        out["province_name"] = "Sabaragamuwa"
        out["source"], out["area_km2"], out["dataset_version"] = source, data.area / 1e6, "v1"
        if name == "district_boundaries":
            out["district_name"] = data.district
            require(sorted(data.district) == ["Kegalle", "Ratnapura"], name)
        result[name] = out
    return result


def project_nodes(graph):
    det._validate_graph_crs(graph)
    require(GRID.is_projected and all(a.unit_name == "metre" for a in GRID.axis_info), "CRS units")
    lon, lat = np.array([det._node_xy(graph, n) for n in graph]).T
    west, south, east, north = GRID.area_of_use.bounds
    inside = (lon >= west) & (lon <= east) & (lat >= south) & (lat <= north)
    if not inside.all():
        raise ValueError(f"Outside EPSG:5235 bounds: {np.array(list(graph))[~inside][:10]}")
    x, y = PROJECT.transform(lon, lat, errcheck=True)
    a, b = PROJECT.transform(x, y, direction="INVERSE", errcheck=True)
    error = float(max(abs(a-lon).max(), abs(b-lat).max()))
    require(error < 1e-6 and np.isfinite([x, y]).all(), f"Round trip error {error}")
    xy = dict(zip(graph, zip(x.tolist(), y.tolist())))
    geod = Geod(ellps="WGS84")
    errors = []
    for i, (u, v) in enumerate(graph.edges()):
        if i % 3001 == 0:
            distance = geod.inv(*io.xy(graph, u), *io.xy(graph, v))[2]
            if distance > 0.1:
                errors.append(abs(math.dist(xy[u], xy[v])/distance - 1))
    require(errors and max(errors) < 0.002, f"Grid/geodesic discrepancy {errors[:5]}")
    return xy, dict(name=GRID.name, metric_crs=GRID.to_string(), source_crs="EPSG:4326",
                    units="metres", always_xy=True, bounds=GRID.area_of_use.bounds,
                    max_roundtrip_deg=error, geodesic_samples=len(errors),
                    max_relative_error=max(errors), transform=PROJECT.description)


def components(graph):
    groups = sorted(nx.weakly_connected_components(graph), key=lambda g: (-len(g), min(g)))
    by_node, stats = {}, {}
    for i, group in enumerate(groups):
        cid = "WCC_" + str(min(group))
        by_node.update(dict.fromkeys(group, cid))
        stats[cid] = dict(component_id=cid, in_largest_component=i == 0,
                          component_node_count=len(group), component_edge_count=sum(graph.out_degree(n) for n in group),
                          component_segment_count=0, component_length_m=0.)
    return by_node, stats


def road_rows(graph, shared, by_node, stats, counts):
    # Cross-check the mapping in graph order, then consume each directed ID
    # exactly once via its physical feature. No second graph is needed.
    index = {}
    with (shared / io.MAPPING).open(encoding="utf8", newline="") as stream:
        for (u, v, k, d), row in zip(graph.edges(keys=True, data=True), csv.DictReader(stream), strict=True):
            rid = d["road_id"]
            require(rid and rid not in index and d["segment_id"] and
                    (row["source"], row["target"], row["edge_key"]) == (u, v, k) and
                    all(row[f] == d[f] for f in ("road_id", "segment_id", "osmid", "pairing_status")), rid)
            index[rid] = (u, v, d)
    counts["unique_road_ids"] = len(index)
    seen, statuses = set(), Counter()
    for feat in features(shared / io.PHYSICAL):
        props, sid = feat["properties"], feat["id"]
        ids = props["road_ids"]
        edges = [index.pop(r) for r in ids]
        require(sid == props["segment_id"] and sid not in seen and len(edges) in (1, 2), sid)
        seen.add(sid)
        u, v, d = edges[0]
        require(all(e["segment_id"] == sid and e["pairing_status"] == props["pairing_status"]
                    for _, _, e in edges) and (len(edges) == 2) == (d["pairing_status"] == "paired"), sid)
        if len(edges) == 2:
            require(edges[1][:2] == (v, u) and edges[1][2]["osmid"] == d["osmid"], sid)
        statuses[d["pairing_status"]] += 1
        coords = feat["geometry"]["coordinates"]
        require({tuple(coords[0]), tuple(coords[-1])} == {tuple(io.xy(graph, u)), tuple(io.xy(graph, v))}, sid)
        line = sh.LineString(zip(*PROJECT.transform(*zip(*coords), errcheck=True)))
        info = stats[by_node[u]]
        require(by_node[u] == by_node[v] and info["in_largest_component"] == d["in_largest_weak_component"], sid)
        info["component_segment_count"] += 1
        info["component_length_m"] += line.length
        attrs = {f: d.get(f, "") for f in ROAD_FIELDS}
        differences = {f: {e["road_id"]: e.get(f, "") for _, _, e in edges}
                       for f in ROAD_FIELDS if any(e.get(f, "") != attrs[f] for _, _, e in edges[1:])}
        yield dict(**attrs, segment_id=sid, road_ids=encode(ids), length_m=line.length,
                   stored_length_m=float(d["length"]), directed_differences=encode(differences),
                   component_id=by_node[u], in_largest_component=info["in_largest_component"],
                   geometry_source=props["geometry_source"], geometry=line)
    require(not index, f"Unmapped road {next(iter(index), '')}")
    counts.update(unique_segment_ids=len(seen), bidirectional_segments=statuses["paired"],
                  one_way_segments=statuses["single"], ambiguous_pairings=statuses["ambiguous"],
                  duplicate_road_ids=0, missing_road_ids=0)


def incident(graph, n):
    edges = [*graph.in_edges(n, data=True), *graph.out_edges(n, data=True)]
    return sorted({d["road_id"] for _, _, d in edges}), sorted({d["segment_id"] for _, _, d in edges})


def node_rows(graph, xy, by_node, stats, province, report, endpoints, tolerance):
    neighbors = det._undirected_neighbors(graph)
    candidate_counts = Counter(c[f"endpoint_{role}"] for c in report["candidates"] for role in "uv")
    # Nearest boundary segment, including any interior rings.
    segments = []
    for ring in sh.get_parts(province.boundary):
        points = list(ring.coords)
        segments.extend(sh.LineString(pair) for pair in zip(points, points[1:]))
    tree = sh.STRtree(segments)
    for batch in batched(graph, 20000):
        points = sh.points([xy[n] for n in batch])
        indices, distances = tree.query_nearest(points, return_distance=True, all_matches=False)
        for i, distance in zip(indices[0], distances, strict=True):
            n = batch[i]
            roads, sids = incident(graph, n)
            degree = len(neighbors[n])
            base = dict(node_id=n, unique_degree=degree, component_id=by_node[n],
                        is_synthetic_node=n.startswith("-"), is_boundary_related=distance <= tolerance,
                        distance_to_boundary_m=float(distance), geometry=points[i])
            if degree == 1:
                other = next(iter(neighbors[n]))
                values = [d for _, _, d in (*graph.in_edges(n, data=True), *graph.out_edges(n, data=True))]
                attrs = {f: "|".join(sorted({d.get(f, "") for d in values})) for f in (*TAGS, "name")}
                endpoints[n] = dict(**base, **attrs, endpoint_id=n, neighbour_id=other,
                                    segment_ids=encode(sids), road_ids=encode(roads), road_name=attrs["name"],
                                    heading_deg=det.metric_heading(xy[n], xy[other]), candidate_count=candidate_counts[n],
                                    has_candidate=bool(candidate_counts[n]), review_status="unreviewed")
            lon, lat = io.xy(graph, n)
            yield dict(**base, longitude=lon, latitude=lat, x_m=xy[n][0], y_m=xy[n][1],
                       in_degree=graph.in_degree(n), out_degree=graph.out_degree(n), is_dangling=degree == 1,
                       in_largest_component=stats[by_node[n]]["in_largest_component"],
                       incident_road_ids=encode(roads), incident_segment_ids=encode(sids))


def candidate_layers(report, endpoints):
    lines, points, pairs = [], [], set()
    missing, conflicts = Counter(), Counter()
    cfg = report["configuration"]
    for c in report["candidates"]:
        u, v = c["endpoint_u"], c["endpoint_v"]
        a, b = endpoints[u], endpoints[v]
        pair = tuple(sorted((u, v)))
        require(pair not in pairs and c["candidate_id"] == det._candidate_id(u, v), pair)
        pairs.add(pair)
        semantics = c["endpoint_semantics"]
        status = det._semantic_assessment(semantics["u"], semantics["v"])[0]
        # Junction and direction are additional evidence, never new rejection rules.
        for role, endpoint in zip("uv", [a, b]):
            for key in ("junction", "oneway_normalized"):
                values = sorted(set(endpoint[key].split("|")) - {""})
                semantics[role][key] = dict(values=values, missing=not values, ambiguous=len(values) > 1)
                if not values and key not in c["semantic_missing_attributes"]:
                    c["semantic_missing_attributes"].append(key)
        missing.update(c["semantic_missing_attributes"])
        conflicts.update(c["semantic_conflicts"])
        line = sh.LineString([a["geometry"], b["geometry"]])
        require(abs(line.length - c["distance_m"]) < 1e-5, c["candidate_id"])
        common = dict(candidate_id=c["candidate_id"], distance_m=c["distance_m"],
                      automated_status=c["status"], review_status="unreviewed")
        row = dict(**common, endpoint_u=u, endpoint_v=v, heading_deviation_deg=c["heading_deviation_degrees"],
                   heading_compatible=c["heading_compatible"], semantic_status=status,
                   semantic_conflicts=encode(c["semantic_conflicts"]), missing_attributes=encode(c["semantic_missing_attributes"]),
                   endpoint_semantics=encode(semantics), rejection_reasons=encode(c["reasons"] if c["status"] == "rejected" else []),
                   same_component=a["component_id"] == b["component_id"], is_repaired=False,
                   boundary_related=a["is_boundary_related"] or b["is_boundary_related"],
                   threshold_distance_m=cfg["search_distance_m"], threshold_angle_deg=cfg["max_heading_deviation_degrees"],
                   dataset_version="v1", geometry=line)
        for role, end, other in [("u", a, b), ("v", b, a)]:
            for key in ("road_ids", "segment_ids"):
                row[f"{key}_{role}"] = end[key]
            row[f"component_{role}"] = end["component_id"]
            h = end["heading_deg"]
            row[f"heading_{role}_deg"] = h
            gap = det.metric_heading(end["geometry"].coords[0], other["geometry"].coords[0])
            row[f"alignment_{role}_deg"] = det._heading_deviation(h, gap) if None not in (gap, h) else None
            points.append(dict(**common, endpoint_role=role, **{k:end[k] for k in
                          ("node_id", "road_ids", "segment_ids", "heading_deg", "geometry")}))
        lines.append(row)
    report.update(semantic_missing_counts=dict(missing), semantic_conflict_counts=dict(conflicts))
    require(len({r["candidate_id"] for r in lines}) == len(lines), "Duplicate candidates")
    if not lines:
        # A narrow search can legitimately return no pairs. Retain the
        # schema so the editable review layer can still be initialized.
        common = "candidate_id distance_m automated_status review_status geometry "
        def empty(fields):
            return gpd.GeoDataFrame(columns=(common+fields).split(), geometry="geometry", crs=GRID)
        return (empty("""endpoint_u endpoint_v heading_deviation_deg heading_compatible semantic_status
                       semantic_conflicts missing_attributes endpoint_semantics rejection_reasons same_component
                       is_repaired boundary_related threshold_distance_m threshold_angle_deg dataset_version
                       road_ids_u road_ids_v segment_ids_u segment_ids_v component_u component_v heading_u_deg
                       heading_v_deg alignment_u_deg alignment_v_deg"""),
                empty("endpoint_role node_id road_ids segment_ids heading_deg"))
    return frame(lines), frame(points)
