"""Read-only spatial selection of published Component 02 V1 directed roads."""

from contextlib import closing, contextmanager
from functools import lru_cache
from backend.artifact_hash import checksum
from pathlib import Path
from threading import RLock
from typing import Annotated
import json
import math
import sqlite3

import shapely as sh
from fastapi import APIRouter, HTTPException, Query
from pyproj import Transformer

router = APIRouter(prefix="/roads/network", tags=["V1 road selection"])
BUNDLE = Path(__file__).resolve().parents[1] / "outputs/original_research/road_hazard_assessment/component02_v1"
FILENAME = "road_susceptibility_v1.gpkg"
LAYER = "road_hazard_v1"
INDEX = "rtree_road_hazard_v1_geom"
IDENTIFIERS = ("road_id", "segment_id", "source", "target", "edge_key")
MAP_FIELDS = (*IDENTIFIERS, "dataset_version", "name", "highway")
ASSESSMENT_FIELDS = (
    "length_projected_m", "valid_in_study_m", "unknown_in_study_m", "outside_study_m",
    "valid_length_fraction", "coverage_status", "flood_score", "landslide_score", "combined_score",
)
DETAIL_FIELDS = (*MAP_FIELDS, "length_geodesic_m", *ASSESSMENT_FIELDS)
MAX_SPAN = 0.05
MIN_ZOOM = 16
MAX_FEATURES = 1500
MAX_CANDIDATES = 6000
MAX_RADIUS = 500
INDEX_LOCK = RLock()
TO_GRID = Transformer.from_crs(4326, 32644, always_xy=True)
TO_WGS84 = Transformer.from_crs(32644, 4326, always_xy=True)
Longitude = Annotated[float, Query(ge=-180, le=180, allow_inf_nan=False)]
Latitude = Annotated[float, Query(ge=-90, le=90, allow_inf_nan=False)]


class RoadBundleError(ValueError):
    """The published road bundle failed an integrity check."""


def require(condition, message):
    if not condition:
        raise RoadBundleError(message)


def stamp(path):
    stat = path.stat()
    return path, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns, stat.st_ino


def stable(signatures):
    require(all(stamp(signature[0]) == signature for signature in signatures),
            "The road publication changed during the request. Retry the request.")


def connection(path):
    # This publication is a standalone GeoPackage. Immutable mode creates no SQLite sidecars.
    conn = sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)
    conn.row_factory = sqlite3.Row
    return conn


@lru_cache(maxsize=1)
def verify_bundle(signatures):
    manifest_path, gpkg_path = (signature[0] for signature in signatures)
    raw = manifest_path.read_bytes()
    manifest = json.loads(raw)
    entries = [entry for entry in manifest["outputs"] if entry["filename"] == FILENAME]
    require(len(entries) == 1 and entries[0]["size_bytes"] == signatures[1][1],
            "The road GeoPackage size does not match its publication manifest.")
    digest = checksum(signatures[1])
    require(digest == entries[0]["sha256"], "Road GeoPackage SHA-256 mismatch.")
    require(manifest["geopackage_layer"] == LAYER and manifest["geometry_crs"] == "EPSG:4326"
            and manifest["dataset_version"] == "v1", "Unexpected road publication schema.")
    with closing(connection(gpkg_path)) as conn:
        geometry = conn.execute("SELECT column_name, geometry_type_name, srs_id FROM gpkg_geometry_columns "
                                "WHERE table_name=?", (LAYER,)).fetchall()
        require([tuple(row) for row in geometry] == [("geom", "LINESTRING", 4326)],
                "The published road geometry schema is invalid.")
        fields = {row["name"]: row["type"] for row in conn.execute(f"PRAGMA table_info({LAYER})")}
        require(set(DETAIL_FIELDS) <= fields.keys() and all(fields[name] == "TEXT" for name in IDENTIFIERS),
                "Required road fields or identifier types are missing.")
        count = conn.execute(f"SELECT count(*) FROM {LAYER}").fetchone()[0]
        indexed = conn.execute(f"SELECT count(*) FROM {INDEX}").fetchone()[0]
        require(count == indexed == manifest["directed_edges"], "The directed edge count or R-tree count is invalid.")
        bounds = tuple(conn.execute("SELECT min_x,min_y,max_x,max_y FROM gpkg_contents WHERE table_name=?",
                                    (LAYER,)).fetchone())
        require(len(bounds) == 4 and all(math.isfinite(v) for v in bounds), "Road bounds are invalid.")
    stable(signatures)
    return {"dataset_version": manifest["dataset_version"], "directed_edges": count,
            "bounds_wgs84": bounds, "geometry_crs": "EPSG:4326", "distance_crs": "EPSG:32644",
            "geopackage_sha256": digest, "assessment_source": "published_notebook_08"}


@contextmanager
def publication():
    try:
        signatures = tuple(stamp(BUNDLE / name) for name in ("reproducibility.json", FILENAME))
        with INDEX_LOCK:
            metadata = verify_bundle(signatures)
        stable(signatures)
        yield signatures, metadata
        stable(signatures)
    except FileNotFoundError as exc:
        raise HTTPException(503, "The published road GeoPackage or manifest is missing.") from exc
    except RoadBundleError as exc:
        raise HTTPException(503, str(exc)) from exc
    except (OSError, sqlite3.Error, sh.errors.ShapelyError, ValueError, TypeError, KeyError) as exc:
        raise HTTPException(503, "The published V1 roads could not be read or validated.") from exc


@lru_cache(maxsize=1)
def road_ids(signature, count):
    # The published table has no road_id index. Read only the identifier and its FID.
    with closing(connection(signature[0])) as conn:
        index = {row[0]: row[1] for row in conn.execute(f"SELECT road_id, fid FROM {LAYER}")}
    require(len(index) == count and None not in index, "Missing or duplicate published road identifiers.")
    stable((signature,))
    return index


def decode_geometry(blob):
    # Strip the GeoPackage header and its optional envelope to recover the original WKB.
    require(len(blob) >= 8 and blob[:2] == b"GP", "Invalid published road geometry header.")
    sizes = (0, 32, 48, 48, 64)
    envelope = (blob[3] >> 1) & 7
    require(envelope < len(sizes), "Unsupported road geometry envelope.")
    geom = sh.from_wkb(blob[8 + sizes[envelope]:])
    require(geom.geom_type == "LineString" and not geom.is_empty, "Invalid published road geometry.")
    return geom


def feature(row, geometry, **extra):
    properties = {key: row[key] for key in MAP_FIELDS}
    require(all(isinstance(properties[key], str) and properties[key] for key in IDENTIFIERS),
            "A published road lacks a required string identifier.")
    properties.update(extra)
    return {"type": "Feature", "geometry": geometry.__geo_interface__, "properties": properties}


def candidates(path, bounds):
    west, south, east, north = bounds
    with closing(connection(path)) as conn:
        # Stop before reading any geometry when the indexed candidate budget is exceeded.
        ids = conn.execute(f"SELECT id FROM {INDEX} WHERE maxx>=? AND minx<=? AND maxy>=? AND miny<=? "
                           "LIMIT ?", (west, east, south, north, MAX_CANDIDATES + 1)).fetchall()
        if len(ids) > MAX_CANDIDATES:
            return None
        return [conn.execute(f"SELECT geom, {', '.join(MAP_FIELDS)} FROM {LAYER} WHERE fid=?",
                             (fid,)).fetchone() for (fid,) in sorted(ids, key=lambda row: row[0])]


def collection(meta, features, status="ok"):
    return {"type": "FeatureCollection", "features": features, "status": status,
            "returned_count": len(features), "dataset_version": meta["dataset_version"],
            "geopackage_sha256": meta["geopackage_sha256"]}


@router.get("/metadata")
def road_metadata():
    with publication() as (_, meta):
        return {**meta, "available": True, "recommended_min_zoom": MIN_ZOOM,
                "max_bbox_span_degrees_per_axis": MAX_SPAN, "max_bbox_features": MAX_FEATURES,
                "max_index_candidates": MAX_CANDIDATES, "max_nearby_radius_m": MAX_RADIUS,
                "max_nearby_features": 100}


def oversized(low, high):
    # Decimal endpoints round independently. Allow one unit in the last place
    # at the larger coordinate magnitude, never a geographic padding distance.
    rounding = max(math.ulp(low), math.ulp(high), math.ulp(MAX_SPAN))
    return high - low > MAX_SPAN + rounding


@router.get("/bbox")
def roads_in_bounds(west: Longitude, south: Latitude, east: Longitude, north: Latitude,
                    limit: Annotated[int, Query(ge=1, le=MAX_FEATURES)] = MAX_FEATURES):
    if not (west < east and south < north):
        raise HTTPException(422, "Expected west < east and south < north in WGS84.")
    with publication() as (signatures, meta):
        if oversized(west, east) or oversized(south, north):
            return collection(meta, [], "zoom_in")
        bounds = (west, south, east, north)
        query = sh.box(*bounds)
        rows = candidates(signatures[1][0], bounds)
        if rows is None:
            return collection(meta, [], "zoom_in")
        selected = []
        for row in rows:
            geometry = decode_geometry(row["geom"])
            if geometry.intersects(query):
                selected.append(feature(row, geometry))
                if len(selected) > limit:
                    return collection(meta, [], "zoom_in")
        return collection(meta, selected)


@router.get("/nearby")
def nearby_roads(lon: Longitude, lat: Latitude,
                 radius_m: Annotated[float, Query(gt=0, le=MAX_RADIUS, allow_inf_nan=False)] = 75,
                 limit: Annotated[int, Query(ge=1, le=100)] = 100):
    with publication() as (signatures, meta):
        west, south, east, north = meta["bounds_wgs84"]
        # Requests far from this Sri Lankan network need no coordinate transformation.
        if not (west - MAX_SPAN <= lon <= east + MAX_SPAN and south - MAX_SPAN <= lat <= north + MAX_SPAN):
            return collection(meta, [])
        x, y = TO_GRID.transform(lon, lat, errcheck=True)
        bounds = TO_WGS84.transform_bounds(x - radius_m, y - radius_m, x + radius_m, y + radius_m)
        rows = candidates(signatures[1][0], bounds)
        if rows is None:
            return collection(meta, [], "narrow_search")
        point = sh.Point(x, y)
        selected = []
        for row in rows:
            geometry = decode_geometry(row["geom"])
            distance = sh.transform(geometry, TO_GRID.transform, interleaved=False).distance(point)
            if distance <= radius_m:
                selected.append(feature(row, geometry, distance_m=distance))
                if len(selected) > limit:
                    return collection(meta, [], "narrow_search")
        selected.sort(key=lambda item: (item["properties"]["distance_m"], item["properties"]["road_id"]))
        return collection(meta, selected)


def lookup_fid(signature, count, road_id):
    with INDEX_LOCK:
        fid = road_ids(signature, count).get(road_id)
    if fid is None:
        raise HTTPException(404, "No published V1 directed edge has that road ID.")
    return fid


def read_edge(path, fid, road_id, fields):
    with closing(connection(path)) as conn:
        row = conn.execute(f"SELECT geom, {', '.join(fields)} FROM {LAYER} WHERE fid=?", (fid,)).fetchone()
    require(row is not None and row["road_id"] == road_id, "The road ID index does not match the publication.")
    return row


@router.get("/detail")
def road_detail(road_id: Annotated[str, Query(min_length=1, max_length=160)]):
    with publication() as (signatures, meta):
        fid = lookup_fid(signatures[1], meta["directed_edges"], road_id)
        row = read_edge(signatures[1][0], fid, road_id, DETAIL_FIELDS)
        published = {key: row[key] for key in ASSESSMENT_FIELDS}
        score_keys = ("flood_score", "landslide_score", "combined_score")
        scores = [published[key] for key in score_keys]
        status = published["coverage_status"]
        require(status in ("full", "partial", "unknown"), "Invalid published coverage status.")
        require((all(score is None for score in scores) if status == "unknown" else
                 all(score is not None and math.isfinite(score) and 0 <= score <= 1 for score in scores)),
                "Invalid published road susceptibility scores.")
        numbers = ("length_projected_m", "valid_in_study_m", "unknown_in_study_m",
                   "outside_study_m", "valid_length_fraction")
        require(all(math.isfinite(published[key]) for key in numbers)
                and math.isfinite(row["length_geodesic_m"]), "Invalid published road lengths.")
        return feature(row, decode_geometry(row["geom"]), length_geodesic_m=row["length_geodesic_m"],
                       geopackage_sha256=meta["geopackage_sha256"],
                       published_assessment={"source": meta["assessment_source"], **published})
