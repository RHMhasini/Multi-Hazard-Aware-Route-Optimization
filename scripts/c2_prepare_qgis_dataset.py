"""Part A only. Stage derived layers and protect any existing manual workspace."""
import argparse
import gc
from itertools import batched
import json
import math
from pathlib import Path
import re
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import networkx as nx
import pyogrio
from src.road_network import c2_qgis_export as gis, c2_shared_dataset as io
from src.road_network import c2_ground_truth_setup as gt, c2_sample_tiles as tiles
from src.road_network.c2_dataset_validation import checksum
from src.road_network.c2_qgis_store import Store

SHARED = ROOT / "data/shared/v1"
RAW = ROOT / "data/raw"
REPORTS = ROOT / "outputs/component2_evaluation"
HISTORY = REPORTS / "c2_topology_candidates.json"
MAIN = "c2_topology_analysis_v1.gpkg"


def inputs():
    paths = [SHARED / name for name in (io.META, io.GRAPH, io.MAPPING, io.PHYSICAL, io.IDS, io.ROADS)]
    paths += sorted(RAW.glob("*geojson")) + sorted(RAW.glob("*.graphml"))
    paths += sorted((ROOT/"data/intermediate").glob("*.graphml"))
    paths += [HISTORY, REPORTS/"c2_topology_candidate_reviews.json"]
    return {p.relative_to(ROOT).as_posix():checksum(p) for p in paths}


def analyze(stage, bounds, args, meta, log):
    graph = io.read_graph(SHARED / io.GRAPH)
    original = io.fingerprint(graph)
    xy, projection = gis.project_nodes(graph)
    by_node, groups = gis.components(graph)
    counts = dict(nodes=len(graph), directed_edges=graph.number_of_edges(), weak_components=len(groups),
                  strong_components=nx.number_strongly_connected_components(graph), graph_type=type(graph).__name__,
                  crs=graph.graph["crs"])
    report, _ = gis.det.detect_candidates(graph, args.distance_m, args.angle_deg, projected_xy=xy)
    report["input_graph"]["path"] = (SHARED/io.GRAPH).relative_to(ROOT).as_posix()
    report["configuration"].update(projection=projection, boundary_tolerance_m=args.boundary_m)
    log(report["counts"])
    store = Store(stage/MAIN)
    for name, table in bounds.items():
        store.put(name, table)
    province = bounds["province_boundary"].geometry.union_all()
    fragments = []
    for batch in batched(gis.road_rows(graph, SHARED, by_node, groups, counts), 25000):
        data = gis.frame(batch)
        store.put("road_network", data)
        fragments.extend(row for row in batch if not row["in_largest_component"])
    for key, value in counts.items():
        gis.require(value == meta[key], f"Manifest mismatch {key} {value}")
    log(counts)
    for row in fragments:
        row.update(groups[row["component_id"]], road_name=row["name"], review_status="unreviewed",
                   boundary_related=province.boundary.distance(row["geometry"]) <= args.boundary_m)
    store.put("disconnected_components", gis.frame(fragments))
    endpoints = {}
    boundary_count = synthetic_count = 0
    for batch in batched(gis.node_rows(graph, xy, by_node, groups, province, report, endpoints, args.boundary_m), 25000):
        table = gis.frame(batch)
        store.put("road_nodes", table)
        boundary_count += int(table.is_boundary_related.sum())
        synthetic_count += int(table.is_synthetic_node.sum())
    gis.require(len(endpoints) == report["counts"]["endpoint_count"], "Dangling count mismatch")
    dangling = gis.frame(list(endpoints.values()))
    store.put("dangling_endpoints", dangling)
    lines, points = gis.candidate_layers(report, endpoints)
    store.put("topology_candidates", lines)
    store.put("candidate_endpoints", points)
    gis.require(original == io.fingerprint(graph), "Graph changed")
    counts.update(boundary_nodes=boundary_count, synthetic_nodes=synthetic_count,
                  boundary_endpoints=int(dangling.is_boundary_related.sum()),
                  synthetic_endpoints=int(dangling.is_synthetic_node.sum()), disconnected_segments=len(fragments))
    return store, counts, groups, report, lines


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--distance-m", type=float, default=gis.det.DEFAULT_SEARCH_DISTANCE_M)
    parser.add_argument("--angle-deg", type=float, default=gis.det.DEFAULT_MAX_HEADING_DEVIATION_DEGREES)
    parser.add_argument("--boundary-m", type=float, default=1.)
    parser.add_argument("--tile-m", type=float, default=2000.)
    parser.add_argument("--context-m", type=float, default=100.)
    parser.add_argument("--init-ground-truth", action="store_true")
    parser.add_argument("--workspace-version", default="v1")
    args = parser.parse_args()
    gis.require(re.fullmatch(r"v1(?:-[a-z0-9_]+)*", args.workspace_version), "Use v1 or v1-<label>")
    gis.require(math.isfinite(args.distance_m) and args.distance_m > 0 and 0 <= args.angle_deg <= 180
                and math.isfinite(args.boundary_m) and args.boundary_m >= 0, "Invalid thresholds")
    start = time.perf_counter()
    def log(message):
        print(f"{time.perf_counter()-start:.1f}s {message}", flush=True)
    out = ROOT / "data/qgis" / args.workspace_version
    dest = out / "ground_truth" / gt.WORKSPACE
    reports = REPORTS / ("qgis_" + args.workspace_version)
    suffix = ".stage-" + str(time.time_ns())
    stage, docs = out.parent/suffix, REPORTS/suffix
    stage.mkdir(parents=True)
    docs.mkdir()
    log(f"Checking immutable sources. Staging in {stage}")
    hashes = inputs()
    meta = json.loads((SHARED/io.META).read_text(encoding="utf8"))
    gis.require(meta["dataset_version"] == "v1" and hashes[meta["source_graph"]] == meta["source_sha256"], "Source")
    for name in (io.GRAPH, io.MAPPING, io.PHYSICAL, io.IDS, io.ROADS):
        gis.require(hashes["data/shared/v1/" + name] == meta["exports"][name]["sha256"], name)
    bounds = gis.boundaries(RAW)
    rows = tiles.propose(bounds, args.tile_m, args.context_m)
    config = dict(graph_sha256=meta["exports"][io.GRAPH]["sha256"], crs="EPSG:5235",
                  tiles=[{k:v for k,v in row.items() if k != "geometry"} for row in rows],
                  distance_m=args.distance_m, angle_deg=args.angle_deg, boundary_m=args.boundary_m)
    if dest.exists():
        gt.check_existing(dest, config)
    log("Loading the V1 graph once")
    store, counts, groups, report, lines = analyze(stage, bounds, args, meta, log)
    gc.collect()
    log("Exporting tiles")
    refs, inventory, coverage = [], [], {}
    for row in rows:
        layers, coverage[row["tile_id"]] = tiles.extract(store.path, row)
        tile = Store(stage/"sample_tiles"/f"{row['tile_id']}_{row['tile_name'].lower()}.gpkg")
        for name, data in layers.items():
            tile.put(name, data)
        refs.append(gt.reference(layers["original_roads"], row["tile_id"]))
        inventory.extend(tile.validate())
        log(row)
    areas = gis.frame(rows)
    store.put("sample_tiles", areas)
    log("Reopening main layers and checking SQLite integrity")
    inventory.extend(store.validate())
    state, records = gt.prepare(dest, stage/gt.WORKSPACE, config, args.init_ground_truth,
                                gt.initial_layers(refs, lines, areas))
    inventory.extend(records)
    log(f"Ground truth {state}. Rechecking source hashes")
    gis.require(hashes == inputs(), "Source files changed")
    from src.road_network.c2_qgis_reports import write_reports
    write_reports(docs, stage, dest, state, hashes, counts, report, lines, groups, areas, inventory,
                  coverage, json.loads(HISTORY.read_text(encoding="utf8")), start)
    # Only generated analysis files can be refreshed. The editor database
    # has its own no-clobber publication path and never enters this loop.
    if not out.exists():
        if state == "initialized":
            (stage/"ground_truth").mkdir()
            gt.publish(stage/gt.WORKSPACE, stage/"ground_truth"/gt.WORKSPACE)
        stage.rename(out)
    else:
        refresh(stage, out)
        if state == "initialized":
            gt.publish(stage/gt.WORKSPACE, dest)
        stage.rmdir()
    if reports.exists():
        refresh(docs, reports)
        docs.rmdir()
    else:
        docs.rename(reports)
    log(f"Published {out}")


def refresh(source, target):
    """Replace only derived files. Retry transient Windows reader locks."""
    for p in sorted(source.rglob("*"), reverse=True):
        relative = p.relative_to(source)
        if p == source/gt.WORKSPACE or relative.parts[0] == "ground_truth":
            continue
        if p.is_dir():
            p.rmdir()
            continue
        final = target/relative
        final.parent.mkdir(exist_ok=True, parents=True)
        for attempt in range(61):
            try:
                p.replace(final)
                break
            except PermissionError as exc:
                if getattr(exc, "winerror", None) != 32 or attempt == 60:
                    raise
                time.sleep(1)


if __name__ == "__main__":
    main()
