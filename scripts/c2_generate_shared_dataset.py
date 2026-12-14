"""Build, reload and validate the complete direction-normalized development baseline."""
from datetime import datetime, timezone
import gc
import json
from pathlib import Path
import sys
from contextlib import contextmanager
from time import perf_counter, time_ns

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.road_network import c2_shared_dataset as io
from src.road_network.c2_dataset_validation import checksum, validate
from src.road_network.c2_road_identification import assign_road_ids

SOURCE = ROOT / "data/intermediate/c2_sabaragamuwa_direction_normalized_graph.graphml"
DEST = ROOT / "data/shared/v1"
REPORT = ROOT / "outputs/component2_evaluation/c2_road_id_validation_report"


def write_json(path, obj):
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf8")


def report(checks, stats, ambiguous, error=None):
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    status = "FAIL" if error or not all(checks.values()) else "PASS"
    results = {k:"PASS" if v else "FAIL" for k,v in checks.items()}
    write_json(REPORT.with_suffix(".json"), dict(status=status, checks=results, statistics=stats,
                                                ambiguous_road_ids=ambiguous, error=error))
    lines = [f"# V1 development baseline validation — {status}", "",
             "Structural and export checks only. Routing suitability remains unverified.", "",
             "Check | Result", "--- | ---", *(f"{k} | {v}" for k,v in results.items()),
             "", "Metric | Value", "--- | ---", *(f"{k} | {v}" for k,v in stats.items()),
             "", "## Ambiguous roads", "", *[f"- `{rid}`" for rid in ambiguous]]
    if not ambiguous:
        lines.append("No ambiguous IDs recorded.")
    if error:
        lines.append(error)
    REPORT.with_suffix(".md").write_text("\n".join(lines) + "\n", encoding="utf8")


@contextmanager
def staging_directory():
    # Inherit the project's Windows ACL rather than a private temp ACL
    # that can prevent collaborators from reading the published release.
    folder = DEST.parent / f".v1-{time_ns()}"
    folder.mkdir()
    try:
        yield folder
    finally:
        if folder.exists():
            for name in (io.GRAPH, io.ROADS, io.PHYSICAL, io.IDS, io.MAPPING, io.META):
                (folder / name).unlink(missing_ok=True)
            folder.rmdir()


def main():
    start = perf_counter()
    checks, stats, ambiguous = {}, {}, []

    def progress(message):
        print(f"{perf_counter()-start:.1f}s  {message}", flush=True)

    DEST.parent.mkdir(parents=True, exist_ok=True)
    with staging_directory() as folder:
        try:
            progress("Reading normalized source")
            before = checksum(SOURCE)
            stats["source_sha256"] = before
            graph = io.read_graph(SOURCE)
            if graph.graph.get("crs") != "EPSG:4326":
                raise ValueError("Unexpected source CRS")
            original = io.fingerprint(graph)
            stats.update(nodes=len(graph), directed_edges=original["directed_edges"], **io.annotate(graph))
            progress(stats)
            assign_road_ids(graph)
            progress("Writing staged files")
            io.export(graph, folder)
            del graph
            gc.collect()
            stats["export_seconds"] = round(perf_counter()-start, 2)
            progress("Reloading GraphML and checking every feature and CSV row")
            ambiguous = validate(folder, original, SOURCE, before, checks, stats)
            files = {p.name:dict(bytes=p.stat().st_size, sha256=checksum(p))
                     for p in sorted(folder.iterdir())}
            if DEST.exists() and any(DEST.iterdir()):
                # A released baseline is immutable. Rebuilds verify it in place.
                old = json.loads((DEST / io.META).read_text(encoding="utf8"))
                checks["existing_release_matches"] = (old["source_sha256"] == before and
                    old["exports"] == files and all(checksum(DEST / n) == f["sha256"]
                                                    for n,f in files.items()))
            if not all(checks.values()):
                raise ValueError(f"Failed checks: {[k for k,v in checks.items() if not v]}")
            stats["total_seconds"] = round(perf_counter()-start, 2)
            metadata = dict(dataset_name="C2 Sabaragamuwa road network", dataset_version="v1",
                status="Direction-normalized development baseline",
                created_utc=datetime.now(timezone.utc).isoformat(), study_area=graph_info(original, "study_area"),
                data_source=graph_info(original, "source"), source_graph=SOURCE.relative_to(ROOT).as_posix(),
                crs=graph_info(original, "crs"), graph_type="MultiDiGraph",
                road_id_format="C2_{original_source}_{original_target}_{original_edge_key}",
                segment_method="SHA-256 of canonical endpoints, OSM way, reversible geometry and ambiguity discriminator. See docs/component2-shared-dataset-v1.md",
                filtering_policy="All edges retained. Visualization uses largest weak component and scripts/export_roads_geojson.py motor filter.",
                limitations="Unhealed. Access and routing unverified. Single means one stored direction. Ambiguous counts are unresolved directed records, each exported separately. Endpoint lines approximate geometry where no shape exists.",
                attribution="© OpenStreetMap contributors, ODbL 1.0 https://www.openstreetmap.org/copyright",
                exports=files, **stats)
            write_json(folder / io.META, metadata)
            if "existing_release_matches" not in checks:
                if DEST.exists():
                    DEST.rmdir()  # empty directory only
                folder.rename(DEST)
            report(checks, stats, ambiguous)
            progress(stats)
            print(files)
        except Exception as exc:
            checks["pipeline_complete"] = False
            report(checks, stats, ambiguous, str(exc))
            raise


def graph_info(original, name):
    return original["graph_attributes"][name]


if __name__ == "__main__":
    main()
