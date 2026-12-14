"""Batch writes and read-back checks for GDAL GeoPackages."""
import hashlib
from contextlib import closing
import sqlite3
from pathlib import Path
import numpy as np
import pyogrio
import shapely as sh
from .c2_qgis_export import GRID, require

POINTS = {"road_nodes", "original_nodes", "dangling_endpoints", "candidate_endpoints", "ground_truth_defects"}
POLYGONS = {"province_boundary", "district_boundaries", "sample_tiles", "tile_boundary",
            "context_boundary", "verification_tiles"}


def kind(name):
    return "Point" if name in POINTS else "Polygon" if name in POLYGONS else "LineString"


def fingerprint(data):
    # Persist only compact hashes between writing and independently reopening.
    h = hashlib.sha256()
    for field in sorted(data.columns):
        if field == "geometry":
            for wkb in data.geometry.to_wkb():
                h.update(wkb)
        elif field.endswith(("_id", "_ids", "_ids_u", "_ids_v", "_status")) or field in (
                "endpoint_u", "endpoint_v", "osmid", "reference_complete", "is_new_connection",
                "in_tile", "boundary_intersecting", "context_only", "manual_classification", "reviewer",
                "reference_source", "actual_connection", "confidence", "remarks", "distance_m"):
            h.update(field.encode())
            h.update("\0".join(data[field].fillna("").astype(str)).encode())
    return h.digest()


class Store:
    def __init__(self, path, metadata=None):
        self.path = Path(path)
        self.path.parent.mkdir(exist_ok=True, parents=True)
        require(not self.path.exists(), f"Refusing to replace {path}")
        self.expected = {}
        self.metadata = metadata

    def put(self, name, data):
        require(data.crs == GRID, name)
        batches = self.expected.setdefault(name, [])
        pyogrio.write_dataframe(data, self.path, layer=name, driver="GPKG", append=bool(batches),
                                dataset_metadata=self.metadata if not self.path.exists() else None,
                                geometry_type=kind(name), layer_options={"SPATIAL_INDEX":"YES"} if not batches else {})
        batches.append((len(data), set(data.columns), fingerprint(data)))

    def validate(self):
        return inspect(self.path, self.expected)


def inspect(path, expected=None):
    layers = dict(pyogrio.list_layers(path))
    inventory = []
    if expected is not None:
        require(set(layers) == set(expected), f"Unexpected layers at {path}")
    with closing(sqlite3.connect(path.resolve().as_uri()+"?mode=ro", uri=True)) as db:
        require(db.execute("PRAGMA integrity_check").fetchall() == [("ok",)], str(path))
        for name, actual in layers.items():
            info = pyogrio.read_info(path, layer=name)
            count = info["features"]
            require(actual == kind(name) and info["crs"] == GRID.to_string(), f"{name}: {actual} {info['crs']}")
            table = f"rtree_{name}_{info['geometry_name']}"
            indexed = db.execute("SELECT 1 FROM sqlite_master WHERE name=?", (table,)).fetchone()
            require(indexed and db.execute(f'SELECT count(*) FROM "{table}"').fetchone()[0] == count,
                    f"Spatial index {table}")
            batches = expected[name] if expected is not None else [(count, None, None)]
            offset = 0
            for length, fields, digest in batches:
                data = pyogrio.read_dataframe(path, layer=name, skip_features=offset, max_features=length or None)
                require(len(data) == length and data.crs == GRID, name)
                if fields is not None:
                    require(set(data.columns) == fields and fingerprint(data) == digest, f"{name} round trip {offset}")
                valid = data.is_valid & ~data.is_empty & (data.geom_type == actual)
                if not valid.all():
                    raise ValueError(f"{name}: {data[~valid].head().to_dict('records')}")
                require(np.isfinite(sh.get_coordinates(data.geometry)).all(), name)
                offset += length
            require(count == offset, f"{name} count")
            inventory.append(dict(file=path.name, layer=name, geometry_type=actual, features=count,
                                  crs=info["crs"], valid=True, spatial_index=True, integrity="ok"))
    return inventory
