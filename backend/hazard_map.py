"""Offline map tiles and native-grid location assessment for Notebook 07."""

from collections import OrderedDict
from contextlib import ExitStack
from functools import lru_cache
from hashlib import sha256
from backend.artifact_hash import checksum as file_checksum
from io import BytesIO
from pathlib import Path
from threading import RLock
from typing import Annotated, Literal
import json
import math

import geopandas as gpd
import numpy as np
import rasterio
import shapely as sh
from fastapi import APIRouter, HTTPException, Query, Response
from matplotlib import colormaps
from PIL import Image
from pyproj import Transformer
from rasterio.windows import Window

router = APIRouter(prefix="/hazards", tags=["hazard assessment"])
ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "outputs/original_research/susceptibility/step_15_final_seed42"
BOUNDARY = ROOT.parent / "dataset/ratnapura_kegalle_boundary_utm.gpkg"
LAYERS = ("flood", "landslide", "multi_hazard")
Layer = Literal["flood", "landslide", "multi_hazard"]
TILE_SIZE = 256
MIN_ZOOM, MAX_ZOOM = 8, 15
CACHE_BYTES = 16 * 1024 * 1024
CACHE_ENTRIES = 192
UNKNOWN = (213, 213, 213, 255)
WORLD_WIDTH = 2 * math.pi * 6378137
TO_GRID = Transformer.from_crs(4326, 32644, always_xy=True)
MERCATOR_TO_GRID = Transformer.from_crs(3857, 32644, always_xy=True)
GRID_TO_WGS84 = Transformer.from_crs(32644, 4326, always_xy=True)
PALETTE = colormaps["viridis"]


class BundleError(ValueError):
    """The current mapping or boundary bundle cannot be used."""


def require(condition, message):
    if not condition:
        raise BundleError(message)


def file_stamp(path):
    stat = path.stat()
    require(path.is_file(), f"Expected a regular file: {path.name}.")
    return path, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns, stat.st_ino


def stamps_match(stamps):
    require(all(file_stamp(stamp[0]) == stamp for stamp in stamps),
            "The hazard bundle changed during the request. Please retry.")


@lru_cache(maxsize=2)
def load_bundle(stamps):
    manifest_path, boundary_path, *raster_paths = [stamp[0] for stamp in stamps]
    manifest_hash = file_checksum(stamps[0])
    record = json.loads(manifest_path.read_text(encoding="utf-8"))
    entries = {item["filename"]: item for item in record["outputs"]}
    recorded_inputs = {Path(path).resolve(): value for path, value in record["input_sha256"].items()}
    boundary_hash = file_checksum(stamps[1])
    require(recorded_inputs.get(boundary_path.resolve()) == boundary_hash,
            "The study boundary SHA-256 differs from the mapping manifest.")
    boundary = gpd.read_file(boundary_path, engine="pyogrio")
    require(boundary.crs is not None and boundary.crs.to_epsg() == 32644
            and not boundary.empty and boundary.geometry.notna().all()
            and not boundary.geometry.is_empty.any() and boundary.geometry.is_valid.all()
            and boundary.geom_type.isin(["Polygon", "MultiPolygon"]).all(),
            "The authoritative study area is invalid or uses an unexpected CRS.")
    study = boundary.geometry.union_all()
    sh.prepare(study)

    # Verify every raster against the published grid and common source mask.
    grid, validity = record["grid"], record["validity"]
    rasters = {}
    mask_hash = validity["common_mask_sha256"]
    shape = (grid["height"], grid["width"])
    for layer, path, stamp in zip(LAYERS, raster_paths, stamps[2:], strict=True):
        entry = entries[path.name]
        checksum = file_checksum(stamp)
        require(checksum == entry["sha256"] and stamp[1] == entry["size_bytes"],
                f"Size or SHA-256 mismatch: {path.name}.")
        with rasterio.Env(GDAL_PAM_ENABLED="NO"), rasterio.open(path) as src:
            require(src.crs is not None and src.crs.to_epsg() == 32644
                    and grid["crs"] == "EPSG:32644" and src.shape == shape
                    and src.res == tuple(grid["resolution_m"]) == (30, 30)
                    and list(src.transform)[:6] == grid["affine"]
                    and (src.transform.a, src.transform.b, src.transform.d, src.transform.e)
                    == (30, 0, 0, -30)
                    and list(src.bounds) == grid["bounds_west_south_east_north"]
                    and src.count == 1 and src.dtypes == ("float32",)
                    and src.nodata == validity["continuous_nodata"],
                    f"Published raster grid or encoding differs: {path.name}.")
            mask = src.read_masks(1) > 0
            require(int(mask.sum()) == validity["valid_cells"]
                    and sha256(np.packbits(mask.ravel(), bitorder="big").tobytes()).hexdigest() == mask_hash,
                    f"Published common mask differs: {path.name}.")
        rasters[layer] = {"path": path, "sha256": checksum}
    require(record["fusion"] ==
            "Cell-wise maximum of continuous flood and landslide scores on the common mask.",
            "The published mapping bundle does not record maximum fusion.")
    stamps_match(stamps)

    a, _, west, _, e, north = grid["affine"]
    height, width = shape
    wgs84_study = boundary.to_crs(4326).geometry.union_all()
    metadata = {
        "bundle": {"run": record["run"], "manifest_sha256": manifest_hash,
                   "study_area_sha256": boundary_hash, "common_mask_sha256": mask_hash},
        "layers": [{"id": name, "filename": rasters[name]["path"].name,
                    "sha256": rasters[name]["sha256"]} for name in LAYERS],
        "study_bounds_wgs84": list(wgs84_study.bounds),
        "raster": {"crs": grid["crs"], "width": width, "height": height,
                   "resolution_m": grid["resolution_m"], "affine": grid["affine"],
                   "bounds": grid["bounds_west_south_east_north"], "nodata": validity["continuous_nodata"]},
        "tiles": {"crs": "EPSG:3857", "scheme": "XYZ", "size": TILE_SIZE,
                  "min_zoom": MIN_ZOOM, "max_zoom": MAX_ZOOM, "resampling": "nearest",
                  "template": "/hazards/tiles/{layer}/{z}/{x}/{y}.png"},
        "legend": {"palette": "viridis", "min": 0, "max": 1, "unknown": "#d5d5d5",
                   "outside_study": "transparent", "label": "Relative susceptibility score"},
        "fusion": "Maximum of the flood and landslide scores on the common valid mask.",
        "grid_boundary_ownership": "Shared vertical edges belong to the east cell; horizontal edges to the south cell. The outer east and south edges are excluded.",
    }
    return {
        "metadata": metadata, "study": study, "paths": rasters,
        "study_geojson": {"type": "Feature", "geometry": json.loads(sh.to_geojson(wgs84_study)),
                          "properties": {"name": "Ratnapura and Kegalle"}},
        "x_edges": west + a * np.arange(width + 1),
        "south_edges": -north - e * np.arange(height + 1),
        "stamps": stamps,
    }


def current_bundle():
    paths = (BUNDLE / "reproducibility.json", BOUNDARY,
             *(BUNDLE / f"{layer}_continuous.tif" for layer in LAYERS))
    try:
        stamps = tuple(file_stamp(path) for path in paths)
        return load_bundle(stamps)
    except FileNotFoundError as exc:
        filename = Path(exc.filename).name if exc.filename else "required source"
        raise HTTPException(503, f"Missing hazard artifact: {filename}.") from exc
    except BundleError as exc:
        raise HTTPException(503, str(exc)) from exc
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, rasterio.errors.RasterioError) as exc:
        raise HTTPException(503, "A published hazard artifact could not be read or validated.") from exc


def cells(bundle, x, y):
    # Search ordered edges directly to give east/south ownership at exact grid lines.
    col = np.searchsorted(bundle["x_edges"], x, side="right") - 1
    row = np.searchsorted(bundle["south_edges"], -y, side="right") - 1
    return row, col


def valid_cells(src, window):
    values = src.read(1, window=window)
    mask = src.read_masks(1, window=window) > 0
    require(np.isfinite(values[mask]).all() and ((values[mask] >= 0) & (values[mask] <= 1)).all(),
            "A valid raster cell has an invalid susceptibility score.")
    return values, mask


class TileCache:
    """Bound both PNG payload bytes and the number of cached entries."""

    def __init__(self):
        self.lock = RLock()
        self.signature = None
        self.entries = OrderedDict()
        self.bytes = 0

    def fetch(self, signature, key, render):
        with self.lock:
            if self.signature != signature:
                self.signature = signature
                self.entries.clear()
                self.bytes = 0
            if key in self.entries:
                self.entries.move_to_end(key)
                return self.entries[key], "HIT"
        payload = render()
        with self.lock:
            if self.signature == signature and key not in self.entries and len(payload) <= CACHE_BYTES:
                self.entries[key] = payload
                self.bytes += len(payload)
                while self.bytes > CACHE_BYTES or len(self.entries) > CACHE_ENTRIES:
                    self.bytes -= len(self.entries.popitem(last=False)[1])
        return payload, "MISS"


TILES = TileCache()


def make_tile(bundle, layer, z, x, y):
    # Inverse-project XYZ pixel centres and use the nearest native raster cell.
    # Global pixel indices make adjoining tiles share one continuous display grid.
    step = WORLD_WIDTH / (TILE_SIZE * 2 ** z)
    axis = np.arange(TILE_SIZE) + 0.5
    mx, my = np.meshgrid(-WORLD_WIDTH / 2 + (x * TILE_SIZE + axis) * step,
                         WORLD_WIDTH / 2 - (y * TILE_SIZE + axis) * step)
    east, north = MERCATOR_TO_GRID.transform(mx, my)
    inside = sh.intersects_xy(bundle["study"], east, north)
    rgba = np.zeros((TILE_SIZE, TILE_SIZE, 4), dtype=np.uint8)
    rgba[inside] = UNKNOWN
    row, col = cells(bundle, east, north)
    grid = bundle["metadata"]["raster"]
    eligible = inside & (row >= 0) & (row < grid["height"]) & (col >= 0) & (col < grid["width"])
    if eligible.any():
        rr, cc = row[eligible], col[eligible]
        r0, c0 = int(rr.min()), int(cc.min())
        window = Window(c0, r0, int(cc.max()) - c0 + 1, int(rr.max()) - r0 + 1)
        with rasterio.Env(GDAL_PAM_ENABLED="NO"), rasterio.open(bundle["paths"][layer]["path"]) as src:
            values, mask = valid_cells(src, window)
        samples = values[rr - r0, cc - c0]
        valid = mask[rr - r0, cc - c0]
        colours = np.tile(UNKNOWN, (len(rr), 1)).astype(np.uint8)
        colours[valid] = PALETTE(samples[valid], bytes=True)
        rgba[eligible] = colours
    buffer = BytesIO()
    Image.fromarray(rgba).save(buffer, format="PNG")
    return buffer.getvalue()


def locate(bundle, lon, lat):
    east, north = TO_GRID.transform(lon, lat)
    result = {"lon": lon, "lat": lat, "status": "outside_study", "cell": None,
              "scores": dict.fromkeys(LAYERS), "bundle": bundle["metadata"]["bundle"],
              "resolution_m": bundle["metadata"]["raster"]["resolution_m"]}
    if not math.isfinite(east) or not math.isfinite(north) or not sh.intersects_xy(bundle["study"], east, north):
        return result
    result["status"] = "unknown_in_study"
    row, col = map(int, cells(bundle, east, north))
    grid = bundle["metadata"]["raster"]
    if not (0 <= row < grid["height"] and 0 <= col < grid["width"]):
        return result
    centre_x = (bundle["x_edges"][col] + bundle["x_edges"][col + 1]) / 2
    centre_y = -(bundle["south_edges"][row] + bundle["south_edges"][row + 1]) / 2
    centre_lon, centre_lat = GRID_TO_WGS84.transform(centre_x, centre_y)
    result["cell"] = {"row": row, "column": col, "crs": grid["crs"],
                      "centre_easting_m": float(centre_x), "centre_northing_m": float(centre_y),
                      "centre_lon": centre_lon, "centre_lat": centre_lat}
    picked, masks = {}, []
    with rasterio.Env(GDAL_PAM_ENABLED="NO"), ExitStack() as stack:
        for layer in LAYERS:
            src = stack.enter_context(rasterio.open(bundle["paths"][layer]["path"]))
            values, mask = valid_cells(src, Window(col, row, 1, 1))
            masks.append(bool(mask[0, 0]))
            picked[layer] = float(values[0, 0])
    require(all(flag == masks[0] for flag in masks), "Native raster masks disagree at the selected cell.")
    if masks[0]:
        require(picked["multi_hazard"] == max(picked["flood"], picked["landslide"]),
                "Native fused score differs from the individual hazard maximum.")
        result["scores"] = picked
        result["status"] = "valid"
    return result


@router.get("/metadata")
def hazard_metadata():
    return current_bundle()["metadata"]


@router.get("/study-area")
def hazard_study_area():
    response = current_bundle()["study_geojson"]
    return Response(json.dumps(response, allow_nan=False), media_type="application/geo+json")


@router.get("/tiles/{layer}/{z}/{x}/{y}.png")
def hazard_tile(layer: Layer, z: int, x: int, y: int):
    if not (MIN_ZOOM <= z <= MAX_ZOOM and 0 <= x < 2 ** z and 0 <= y < 2 ** z):
        raise HTTPException(422, "Tile coordinates or zoom are outside the supported XYZ range.")
    bundle = current_bundle()
    try:
        payload, hit = TILES.fetch(bundle["stamps"], (layer, z, x, y),
                                   lambda: make_tile(bundle, layer, z, x, y))
        stamps_match(bundle["stamps"])
    except (BundleError, OSError, rasterio.errors.RasterioError) as exc:
        raise HTTPException(503, "The hazard tile could not be read from the current bundle.") from exc
    return Response(payload, media_type="image/png",
                    headers={"X-Tile-Cache": hit, "Cache-Control": "no-cache",
                             "X-Hazard-Bundle": bundle["metadata"]["bundle"]["manifest_sha256"]})


@router.get("/location")
def hazard_location(lon: Annotated[float, Query(ge=-180, le=180, allow_inf_nan=False)],
                    lat: Annotated[float, Query(ge=-90, le=90, allow_inf_nan=False)]):
    bundle = current_bundle()
    try:
        result = locate(bundle, lon, lat)
        stamps_match(bundle["stamps"])
    except (BundleError, OSError, rasterio.errors.RasterioError) as exc:
        raise HTTPException(503, "The native hazard values could not be verified for this location.") from exc
    return result
