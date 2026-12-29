"""Build a new handoff from authenticated V1 files. Never edit an existing release."""

from collections import Counter
from contextlib import closing
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile

from backend import artifact_paths as artifacts
from backend.road_categories import DIRECTORY, FIELDS, FLOOD_HIGH, LANDSLIDE_HIGH, classify

LAYER = "road_hazard_v1"
CSV = "component03_road_susceptibility_c01_1_1.csv"
GPKG = "road_susceptibility_c01_1_1.gpkg"


def require(ok):
    if not ok:
        raise ValueError("Road publication verification failed")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def readonly(path):
    return sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)


def extend_geometry(source, target):
    shutil.copyfile(source, target)
    with closing(sqlite3.connect(target)) as db, db:
        db.execute("BEGIN")
        for field in FIELDS:
            db.execute(f"ALTER TABLE {LAYER} ADD COLUMN {field} TEXT")
        # The spatial triggers reference GDAL functions unavailable in SQLite.
        # Only the new text attributes change. Preserve all triggers and R-tree bytes.
        triggers = db.execute("SELECT name,sql FROM sqlite_master WHERE type='trigger' "
                              "AND tbl_name=? AND sql LIKE '%AFTER UPDATE ON%'", (LAYER,)).fetchall()
        for name, _ in triggers:
            db.execute(f'DROP TRIGGER "{name}"')
        for index, field in enumerate(FIELDS):
            db.create_function(field, 3, lambda c, f, l, i=index: classify(c, f, l)[i])
        args = "(coverage_status,flood_score,landslide_score)"
        db.execute(f"UPDATE {LAYER} SET " + ",".join(f"{field}={field}{args}" for field in FIELDS))
        for _, sql in triggers:
            db.execute(sql)
        require(db.execute("PRAGMA integrity_check").fetchone() == ("ok",))


def extend_table(source, target, geometry, columns):
    counts = {status: {key: Counter() for key in FIELDS} for status in ("full", "partial", "unknown")}
    with closing(readonly(geometry)) as db, source.open("rb") as before, target.open("xb") as after:
        header = next(before)
        require(header == (",".join(columns) + "\n").encode())
        after.write(header[:-1] + b"," + ",".join(FIELDS).encode() + b"\n")
        rows = db.execute(f"SELECT road_id,dataset_version,coverage_status,flood_score,landslide_score,"
                          f"{','.join(FIELDS)} FROM {LAYER} ORDER BY fid")
        for line, (road, version, status, flood, land, *values) in zip(before, rows, strict=True):
            require(line.endswith(b"\n") and line.split(b",", 1)[0] == road.encode() and version == "v1")
            require(tuple(values) == classify(status, flood, land))
            for field, value in zip(FIELDS, values, strict=True):
                counts[status][field][value] += 1
            after.write(line[:-1] + b"," + ",".join(values).encode() + b"\n")
    return counts


def publish(root):
    roles = ("roads.manifest", "roads.csv", "roads.gpkg", "maps.manifest")
    inputs = {role: artifacts.signature(artifacts.PATHS[role]) for role in roles}
    road = json.loads(artifacts.verified_bytes(inputs["roads.manifest"]))
    mapping = json.loads(artifacts.verified_bytes(inputs["maps.manifest"]))
    rules = mapping["classification"]
    limits = rules["internal_boundaries"]
    require((limits["flood"][2], limits["landslide"][2]) == (FLOOD_HIGH, LANDSLIDE_HIGH))
    require(rules["boundary_rule"] == "Internal boundary values enter the higher class. Score 1 is included.")
    require(road["geopackage_layer"] == LAYER and road["directed_edges"] == 599077)
    destination = root / DIRECTORY
    if destination.exists():
        raise FileExistsError("Choose a new release destination")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        stage = Path(tmp) / "release"
        stage.mkdir()
        extend_geometry(inputs["roads.gpkg"][0], stage / GPKG)
        counts = extend_table(inputs["roads.csv"][0], stage / CSV, stage / GPKG, road["integration_fields"])
        for status, stats in counts.items():
            require(all(sum(values.values()) == road["coverage_counts"][status] for values in stats.values()))
        totals = {key: sum((stats[key] for stats in counts.values()), Counter()) for key in FIELDS}
        totals[FIELDS[0]].setdefault("tie", 0)
        require(all(artifacts.signature(sig[0]) == sig for sig in inputs.values()))
        record = {
            "component01_release": "1.1", "dataset_version": "v1", "created": datetime.now(timezone.utc).isoformat(),
            "directed_edges": road["directed_edges"], "coverage_counts": road["coverage_counts"],
            "geopackage_layer": LAYER, "integration_fields": road["integration_fields"] + list(FIELDS),
            "sources": {role: {k: artifacts.FILES[role][k] for k in ("path", "bytes", "sha256")} for role in roles},
            "threshold_source": "maps.manifest classification.internal_boundaries per hazard, index 2 (High)",
            "boundary_rule": rules["boundary_rule"], "high_thresholds": {"flood": FLOOD_HIGH, "landslide": LANDSLIDE_HIGH},
            "rules": {
                "dominant_hazard": "Greater unrounded GeoPackage score (flood or landslide), tie on exact equality.",
                "high_susceptibility_hazards": "Each maximum >= its own threshold: both, flood, landslide or neither.",
                "coverage": "Unknown coverage or missing score gives unknown for both fields. Partial uses valid portion only.",
                "meaning": "Relative susceptibility only. Both maxima may occur on different road portions. No event prediction.",
                "preservation": "Append to original CSV lines and GeoPackage attributes in directed order without modifying geometry."
            },
            "category_counts": totals, "by_coverage": counts,
            "outputs": [{"filename": p.name, "size_bytes": p.stat().st_size, "sha256": digest(p)}
                        for p in (stage / CSV, stage / GPKG)]
        }
        (stage / "reproducibility.json").write_bytes((json.dumps(record, indent=2) + "\n").encode())
        stage.rename(destination)
    print(destination, record["category_counts"], record["outputs"], digest(destination / "reproducibility.json"))


if __name__ == "__main__":
    publish(Path(sys.argv[1]).resolve())
