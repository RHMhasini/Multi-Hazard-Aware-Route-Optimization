"""Initialize an independent workspace once. Existing work is read-only here."""
import os
import pandas as pd
import geopandas as gpd
import pyogrio
from .c2_qgis_export import GRID, encode, require
from .c2_qgis_store import Store, inspect

DEFECT = """gt_id tile_id source_node_id source_segment_ids source_road_ids defect_type actual_connection
verification_status reference_source evidence_date confidence reviewer verified_date remarks"""
CONNECTION = """gt_connection_id gt_id tile_id source_node_id target_node_id source_segment_ids
connection_type direction_rule length_m evidence_source confidence reviewer verified_date remarks"""
WORKSPACE = "c2_ground_truth_v1.gpkg"


def blank(fields):
    columns = {k:pd.Series(dtype="float64" if k == "length_m" else "object") for k in fields.split()}
    return gpd.GeoDataFrame(columns, geometry=gpd.GeoSeries([], crs=GRID))


def reference(roads, tile):
    rows = roads[roads.in_tile][["segment_id", "road_ids", "osmid", "name", "highway", "oneway_normalized",
                                 "bridge", "tunnel", "layer", "access", "geometry"]].copy()
    rows.rename(columns=dict(segment_id="source_segment_id", road_ids="source_road_ids", osmid="original_osmid",
                             name="road_name", oneway_normalized="direction_rule"), inplace=True)
    rows["tile_id"] = tile
    rows["gt_feature_id"] = "GT_" + tile + "_" + rows.source_segment_id
    rows["reference_status"], rows["edit_type"], rows["is_new_connection"] = "unverified", "unchanged", False
    for key in "evidence_source evidence_date confidence reviewer verified_date remarks".split():
        rows[key] = None
    return rows


def initial_layers(refs, candidates, tiles):
    reviews = candidates[["candidate_id", "endpoint_u", "endpoint_v", "distance_m", "heading_deviation_deg",
                          "automated_status", "geometry"]].copy()
    reviews["review_status"] = "unreviewed"
    for key in "manual_classification actual_connection suggested_action reference_source confidence reviewer reviewed_date remarks".split():
        reviews[key] = None
    areas = tiles[["tile_id", "tile_name", "proposed_role", "geometry"]].copy()
    areas["verification_status"], areas["reference_complete"] = "not_started", False
    for key in "reviewer verification_start verification_end remarks".split():
        areas[key] = None
    roads = pd.concat(refs, ignore_index=True)
    require(roads.gt_feature_id.is_unique and (roads.reference_status == "unverified").all(), "Reference identities")
    return dict(verified_reference_roads=roads, ground_truth_defects=blank(DEFECT),
                ground_truth_connections=blank(CONNECTION), candidate_reviews=reviews, verification_tiles=areas)


def check_existing(path, config):
    metadata = pyogrio.read_info(path, layer="verification_tiles")["dataset_metadata"] or {}
    require(metadata.get("C2_CONFIG") == encode(config),
            "Ground truth configuration mismatch. Keep this file and use a new --workspace-version.")
    return inspect(path)


def prepare(destination, stage, config, initialize, layers):
    if destination.exists():
        return "preserved", check_existing(destination, config)
    if not initialize:
        return "absent", []
    store = Store(stage, {"C2_CONFIG":encode(config)})
    for name, data in layers.items():
        store.put(name, data)
    inventory = store.validate()
    check_existing(stage, config)
    return "initialized", inventory


def publish(stage, destination):
    # A same-volume hard link is atomic and fails if another process won the
    # race. Never use replace(), even for an explicit initialization request.
    destination.parent.mkdir(parents=True, exist_ok=True)
    os.link(stage, destination)
    stage.unlink()
