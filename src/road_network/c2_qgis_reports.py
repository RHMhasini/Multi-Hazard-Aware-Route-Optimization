"""Machine-readable audit records and human-readable summaries of Part A."""
from importlib.metadata import version
import platform
import time
import pandas as pd
import pyogrio
from .c2_qgis_export import det
from .c2_qgis_styles import write_styles
import json


def save(path, value):
    if isinstance(value, dict):
        value = json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False)
    path.write_text(value+"\n", encoding="utf8")


def table(rows):
    if not rows:
        return "None"
    fields = list(rows[0])
    return "\n".join([" | ".join(fields), " | ".join(["---"]*len(fields))] +
                      [" | ".join(str(r.get(k, "")).replace("|","/") for k in fields) for r in rows])


def compare(old, new):
    def summary(data):
        return dict(input=data["input_graph"]["path"], **data["counts"],
                    **{key:data["configuration"][key] for key in
                       ("metric_crs", "search_distance_m", "max_heading_deviation_degrees")},
                    heading_crs=data["configuration"].get("heading_crs", "EPSG:4326"))
    a, b = ({x["candidate_id"]:x for x in d["candidates"]} for d in (old,new))
    retained = sorted(a.keys() & b.keys())
    changes = []
    for key in retained:
        change = dict(candidate_id=key, previous=a[key]["status"], current=b[key]["status"])
        for field in ("distance_m", "heading_u_degrees", "heading_v_degrees", "heading_deviation_degrees"):
            x, y = a[key][field], b[key][field]
            change[field+"_delta"] = round(y-x, 6) if None not in (x,y) else None
        changes.append(change)
    return dict(previous=summary(old), current=summary(new), retained=retained,
                added=sorted(b.keys()-a.keys()), removed=sorted(a.keys()-b.keys()),
                status_changes=[r for r in changes if r["previous"] != r["current"]], changes=changes,
                explanation="Commit 89b85a8 changed the distance grid from EPSG:32644 to EPSG:5235 without refreshing the historical report. V1 carries the same normalized topology with permanent IDs. Distances now use the national grid. Headings now use projected vectors instead of raw degree differences. Deltas below are current minus previous, before wrapping. Different threshold arguments can also alter membership and status. No human decisions transferred.")


def detection(folder, old, report, lines):
    for item in report["candidates"]:
        item["semantic_status"] = det._semantic_assessment(
            item["endpoint_semantics"]["u"], item["endpoint_semantics"]["v"])[0]
        item.update(review_status="unreviewed", is_repaired=False)
    base = folder/"c2_topology_candidates_v1"
    save(base.with_suffix(".json"), report)
    save(base.with_suffix(".md"), det.render_markdown(report)+"\nHeadings use the projected EPSG:5235 grid.")
    lines.drop(columns="geometry").to_csv(base.with_suffix(".csv"), index=False)
    geo = json.loads(lines.to_crs(4326).to_json(drop_id=True))
    for feat in geo["features"]:
        feat["id"] = feat["properties"]["candidate_id"]
    save(base.with_suffix(".geojson"), geo)
    diff = compare(old, report)
    base = folder/"c2_detection_comparison_v1"
    save(base.with_suffix(".json"), diff)
    save(base.with_suffix(".md"), "\n\n".join(["# V1 detection comparison", diff["explanation"],
         table([dict(metric=k, previous=v, current=diff["current"][k]) for k,v in diff["previous"].items()]),
         *[f"## {key.title()}\n\n{diff[key]}" for key in ("added","removed","status_changes")],
         "## Retained candidate IDs and changes",table(diff["changes"])]))


def write_reports(folder, stage, dest, state, hashes, counts, report, lines, groups, areas,
                  inventory, coverage, old, start):
    # GDAL can create a redundant PAM sidecar beside the staging database.
    # Verify the embedded metadata without it before publishing a single file.
    if state == "initialized":
        from .c2_ground_truth_setup import WORKSPACE
        path = stage / WORKSPACE
        cached = pyogrio.read_info(path, layer="verification_tiles")["dataset_metadata"]
        path.with_suffix(".gpkg.aux.xml").unlink(missing_ok=True)
        if pyogrio.read_info(path, layer="verification_tiles")["dataset_metadata"] != cached:
            raise ValueError("Ground truth metadata not embedded")
    write_styles(stage/"styles")
    detection(folder, old, report, lines)
    stats = areas.drop(columns="geometry")
    stats.to_csv(folder/"c2_sample_tile_statistics.csv", index=False)
    pd.DataFrame(groups.values()).to_csv(folder/"c2_connected_component_summary.csv", index=False)
    pd.DataFrame(inventory).to_csv(folder/"c2_qgis_layer_inventory.csv", index=False)
    sizes = {p.name:p.stat().st_size for p in stage.rglob("*") if p.is_file()}
    if state == "preserved":
        sizes[dest.name] = dest.stat().st_size
    passed = ["Source and historical checksums before and after, V1 manifest and graph statistics",
              "CRS, metre units, area bounds, round trip and WGS84 geodesic comparison",
              "Graph fingerprint unchanged, V1 node, road, physical mapping and component membership",
              "Unique candidate IDs and pairs, endpoint references and metric line distances",
              "Tile centres, district containment, dimensions, separation, core and context selection",
              "Restored layer schemas, identifiers and geometry hashes, finite valid geometries",
              "SQLite integrity and RTree index counts for all listed layers", "QML XML syntax"]
    if state == "initialized":
        passed.append("New independent reference copies unverified, reviews blank, defect and connection layers empty")
    warnings = ["Endpoint lines are reconstructions. Missing tags and boundary proximity are inconclusive.",
                "Automated candidates are diagnostic only. No manual verification or healing performed.",
                "Proposed terrain and tile suitability require confirmation. One test tile cannot establish generality.",
                "Manual tasks include confirming tile coverage and independently verifying roads before viewing suggestions.",
                "The generator checks XML syntax only. Inspect styling in QGIS."]
    if state != "initialized":
        warnings.append("Ground truth " + state + ". No manual content was reset or assessed.")
    if not stats.candidate_count.sum():
        warnings.append("All proposed cores contain zero predictions. Retain them for missed-defect review. These cores alone cannot estimate precision at the initial thresholds.")
    checks = dict(PASS=passed, FAIL=[], WARNING=warnings)
    versions = {lib:version(lib) for lib in ("geopandas","networkx","pandas","numpy","pyproj","shapely","pyogrio")}
    versions.update(python=platform.python_version(), GDAL=pyogrio.__gdal_version_string__)
    result = dict(stage="Part A", source_sha256=hashes, input_statistics=counts, configuration=report["configuration"],
                  detection=report["counts"], missing_attributes=report["semantic_missing_counts"],
                  conflicts=report["semantic_conflict_counts"], tiles=stats.to_dict("records"), tile_coverage=coverage,
                  layers=inventory, bytes=sizes, validation=checks, dependencies=versions, ground_truth=state,
                  seconds=round(time.perf_counter()-start,2))
    save(folder/"c2_qgis_preparation_report.json", result)
    summary = "\n\n".join(["# Part A validation · EPSG:5235", *[
        f"## {k} ({len(v)})\n\n"+"\n".join("- "+s for s in v) for k,v in checks.items()], table(inventory)])
    save(folder/"c2_qgis_validation_report.md", summary)
    sections = ["# Part A preparation · V1", summary, "## Proposed tiles", table(result["tiles"])]
    for key, item in result.items():
        if key not in ("layers","tiles","validation"):
            sections.extend(["## "+key.replace("_"," ").title(), "~~~json\n"+json.dumps(item,indent=2)+"\n~~~"])
    save(folder/"c2_qgis_preparation_report.md", "\n\n".join(sections))
