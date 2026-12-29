"""Calculate live susceptibility along a published directed V1 edge."""

from contextlib import ExitStack
from functools import lru_cache
from hashlib import sha256
from backend import artifact_paths as artifacts
from backend.road_categories import interpret
from threading import Event, Lock
import asyncio
from time import perf_counter
from typing import Literal
import json
import math

import numpy as np
import rasterio
import shapely as sh
from fastapi import APIRouter, HTTPException, Request
from starlette.concurrency import run_in_threadpool
from pydantic import BaseModel, Field
from pyproj import Transformer
from rasterio.windows import Window

from backend import hazard_map as maps, notebook08_kernel as kernel, road_network as roads

router = APIRouter(prefix="/roads", tags=["live road assessment"])
PROJECT = Transformer.from_crs("OGC:CRS84", 32644, always_xy=True)
INITIALIZE_MAPS = Lock()
RESULT_FIELDS = roads.ASSESSMENT_FIELDS
SCORE_FIELDS = ("flood_score", "landslide_score", "combined_score")
LENGTH_FIELDS = ("length_projected_m", "valid_in_study_m", "unknown_in_study_m", "outside_study_m")
BLOCK_SIZE = 128


class RoadAssessmentRequest(BaseModel):
    road_id: str = Field(min_length=1, max_length=160, pattern=r"^\S+$")
    dataset_version: Literal["v1"]


@lru_cache(maxsize=1)
def verify_assessment_inputs(road_manifest_signature, map_signatures, map_hash, mask_hash):
    raw = artifacts.verified_bytes(road_manifest_signature)
    manifest = json.loads(raw)
    require(manifest["common_mask_sha256"] == mask_hash
            and manifest["scoring_crs"] == "EPSG:32644"
            and manifest["absolute_length_tolerance_m"] == kernel.absolute_tol_m
            and manifest["relative_length_tolerance"] == kernel.relative_tol
            and manifest["corner_parameter_tolerance_epsilons"] == 8,
            "Notebook 08 provenance or numerical tolerances differ.")
    for signature, digest in zip(map_signatures, map_hash, strict=True):
        require(artifacts.provenance(manifest, signature[0]) == digest,
                "Notebook 08 does not reference the current susceptibility inputs.")
    roads.stable((road_manifest_signature,))
    return sha256(raw).hexdigest()


def require(condition, message):
    if not condition:
        raise roads.RoadBundleError(message)


def checkpoint(disconnected):
    if disconnected.is_set():
        raise HTTPException(499, "Client disconnected.")


class RasterWindows:
    """Serve the notebook kernel's indexed cells from small request-local windows."""

    def __init__(self, readers, disconnected):
        self.disconnected = disconnected
        self.readers = readers
        self.shape = readers[0].shape
        self.visited = {}
        self.block = lru_cache(maxsize=8)(self.read_block)

    def read_block(self, row, col):
        height, width = self.shape
        window = Window(col, row, min(BLOCK_SIZE, width - col), min(BLOCK_SIZE, height - row))
        pairs = [maps.valid_cells(src, window) for src in self.readers]
        valid = pairs[0][1]
        arrays = [values for values, _ in pairs]
        require(all(np.array_equal(mask, valid) and np.array_equal(values != src.nodata, valid)
                    for src, (values, mask) in zip(self.readers, pairs, strict=True)),
                "Susceptibility masks or NoData differ in a traversed window.")
        require(np.array_equal(arrays[2][valid], np.maximum(arrays[0][valid], arrays[1][valid])),
                "The fused raster differs from the hazard maximum in a traversed window.")
        return valid, arrays

    def pixel(self, index):
        row, col = index
        start_row, start_col = (row // BLOCK_SIZE) * BLOCK_SIZE, (col // BLOCK_SIZE) * BLOCK_SIZE
        valid, bands = self.block(start_row, start_col)
        return valid, bands, (row - start_row, col - start_col)

    def __getitem__(self, index):
        checkpoint(self.disconnected)
        valid, _, local = self.pixel(index)
        self.visited[index] = bool(valid[local])
        return self.visited[index]

    def band(self, band):
        return RasterBand(self, band)


class RasterBand:
    def __init__(self, windows, band):
        self.windows, self.band = windows, band

    def __getitem__(self, index):
        _, bands, local = self.windows.pixel(index)
        return bands[self.band][local]


def calculate(geometry, bundle, disconnected):
    checkpoint(disconnected)
    coords = np.asarray(geometry.coords)
    require(coords.ndim == 2 and coords.shape[1] == 2 and np.isfinite(coords).all()
            and (np.abs(coords) <= [180, 90]).all(), "Invalid delivered road coordinates.")
    x, y = PROJECT.transform(coords[:, 0], coords[:, 1], errcheck=True)
    line = sh.linestrings(np.column_stack((x, y)))
    total = float(line.length)
    require(line.is_valid and math.isfinite(total) and total > 0, "Invalid projected road geometry.")
    study = bundle["study"]
    clipped = line if sh.covers(study, line) else sh.intersection(line, study)
    checkpoint(disconnected)
    with rasterio.Env(GDAL_PAM_ENABLED="NO", GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"), ExitStack() as stack:
        readers = [stack.enter_context(rasterio.open(bundle["paths"][name]["path"])) for name in maps.LAYERS]
        windows = RasterWindows(readers, disconnected)
        try:
            result = kernel.assess_edge(clipped, total, bundle["x_edges"], bundle["south_edges"],
                                        windows, tuple(windows.band(i) for i in range(len(readers))))
            diagnostics = {"unique_in_grid_cells": len(windows.visited),
                           "unique_valid_cells": sum(windows.visited.values()),
                           "unique_masked_cells": len(windows.visited) - sum(windows.visited.values()),
                           "clipped_line_parts": sum(1 for _ in kernel.line_parts(clipped)),
                           "native_resolution_m": bundle["metadata"]["raster"]["resolution_m"],
                           "grid_boundary_ownership": "east and south"}
        finally:
            windows.block.cache_clear()
    values = (total, *result)
    live = {key: (None if key in SCORE_FIELDS and math.isnan(value)
                  else value if key == "coverage_status" else float(value))
            for key, value in zip(RESULT_FIELDS, values, strict=True)}
    require(all(value is None or isinstance(value, str) or math.isfinite(value)
                for value in live.values()), "The live calculation produced non-finite output.")
    return live, diagnostics


def compare(live, published):
    length_tol = kernel.absolute_tol_m + kernel.relative_tol * live["length_projected_m"]
    differences = {key: live[key] - published[key] for key in (*LENGTH_FIELDS, "valid_length_fraction")}
    require(all(math.isfinite(value) for value in differences.values()),
            "The published assessment contains non-finite lengths or coverage.")
    lengths_match = all(abs(differences[key]) <= length_tol for key in LENGTH_FIELDS)
    fraction_tol = length_tol / live["length_projected_m"]
    fraction_matches = abs(differences["valid_length_fraction"]) <= fraction_tol
    scores_match = all(live[key] == published[key] for key in SCORE_FIELDS)
    coverage_matches = live["coverage_status"] == published["coverage_status"]
    return {"matches": lengths_match and fraction_matches and scores_match and coverage_matches,
            "lengths_match": lengths_match, "fraction_matches": fraction_matches,
            "scores_match_exactly": scores_match, "coverage_matches": coverage_matches,
            "length_tolerance_m": length_tol, "fraction_tolerance": fraction_tol,
            "live_minus_published": differences}


def verify_inputs(road_signature, bundle):
    meta = bundle["metadata"]
    hashes = (meta["bundle"]["manifest_sha256"], meta["bundle"]["study_area_sha256"],
              *(bundle["paths"][name]["sha256"] for name in maps.LAYERS))
    return verify_assessment_inputs(road_signature, bundle["stamps"], hashes,
                                    meta["bundle"]["common_mask_sha256"])


async def watch_disconnect(client, disconnected):
    # FastAPI has already consumed the validated JSON body.
    while True:
        if (await client.receive())["type"] == "http.disconnect":
            disconnected.set()
            return


@router.post("/assess")
async def assess(request: RoadAssessmentRequest, client: Request):
    disconnected = Event()
    watcher = asyncio.create_task(watch_disconnect(client, disconnected))
    try:
        return await run_in_threadpool(assess_edge, request, disconnected)
    finally:
        disconnected.set()
        watcher.cancel()
        await asyncio.gather(watcher, return_exceptions=True)


def assess_edge(request, disconnected):
    started = perf_counter()
    checkpoint(disconnected)
    with roads.publication() as (signatures, metadata):
        checkpoint(disconnected)
        fid = roads.lookup_fid(signatures[1], metadata["directed_edges"], request.road_id)
        checkpoint(disconnected)
        original = roads.read_edge(signatures[1][0], fid, request.road_id,
                                   (*roads.MAP_FIELDS, "length_geodesic_m"))
        require(original["dataset_version"] == request.dataset_version, "The road dataset version differs.")
        geometry = roads.decode_geometry(original["geom"])
        with INITIALIZE_MAPS:
            checkpoint(disconnected)
            bundle = maps.current_bundle()
        checkpoint(disconnected)
        meta = bundle["metadata"]
        manifest_hash = verify_inputs(signatures[0], bundle)
        live_started = perf_counter()
        try:
            live, diagnostics = calculate(geometry, bundle, disconnected)
            checkpoint(disconnected)
            maps.stamps_match(bundle["stamps"])
        except (rasterio.errors.RasterioError, RuntimeError) as exc:
            raise HTTPException(503, "Live road assessment could not be completed.") from exc
        calculation_ms = (perf_counter() - live_started) * 1000
        reference = roads.read_edge(signatures[1][0], fid, request.road_id, ("road_id", *RESULT_FIELDS))
        published = {key: reference[key] for key in RESULT_FIELDS}
        require(all(value is None or isinstance(value, str) or math.isfinite(value)
                    for value in published.values()) and math.isfinite(original["length_geodesic_m"]),
                "The published road reference contains non-finite fields.")
        return {
            "road": roads.feature(original, geometry, length_geodesic_m=original["length_geodesic_m"]),
            "live_assessment": {**live, **interpret(live)},
            "intersection_diagnostics": diagnostics,
            "published_assessment": {"source": "published_notebook_08", **published, **interpret(published)},
            "comparison": compare(live, published),
            "provenance": {"method": "notebook_08_native_grid_traversal", "scoring_crs": "EPSG:32644",
                           "road_manifest_sha256": manifest_hash,
                           "road_geopackage_sha256": metadata["geopackage_sha256"],
                           "susceptibility_bundle": meta["bundle"], "rasters": meta["layers"]},
            "timing_ms": {"calculation": calculation_ms, "request": (perf_counter() - started) * 1000},
            "interpretation": "Relative susceptibility over valid intersected road portions. This does not predict road closures or guarantee safe travel.",
        }
