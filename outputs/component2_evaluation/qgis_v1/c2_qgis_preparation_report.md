# Part A preparation · V1

# Part A validation · EPSG:5235

## PASS (9)

- Source and historical checksums before and after, V1 manifest and graph statistics
- CRS, metre units, area bounds, round trip and WGS84 geodesic comparison
- Graph fingerprint unchanged, V1 node, road, physical mapping and component membership
- Unique candidate IDs and pairs, endpoint references and metric line distances
- Tile centres, district containment, dimensions, separation, core and context selection
- Restored layer schemas, identifiers and geometry hashes, finite valid geometries
- SQLite integrity and RTree index counts for all listed layers
- QML XML syntax
- New independent reference copies unverified, reviews blank, defect and connection layers empty

## FAIL (0)



## WARNING (6)

- Endpoint lines are reconstructions. Missing tags and boundary proximity are inconclusive.
- Automated candidates are diagnostic only. No manual verification or healing performed.
- Proposed terrain and tile suitability require confirmation. One test tile cannot establish generality.
- Manual tasks include confirming tile coverage and independently verifying roads before viewing suggestions.
- The generator checks XML syntax only. Inspect styling in QGIS.
- All proposed cores contain zero predictions. Retain them for missed-defect review. These cores alone cannot estimate precision at the initial thresholds.

file | layer | geometry_type | features | crs | valid | spatial_index | integrity
--- | --- | --- | --- | --- | --- | --- | ---
tile_01_ratnapura.gpkg | context_boundary | Polygon | 1 | EPSG:5235 | True | True | ok
tile_01_ratnapura.gpkg | original_roads | LineString | 1802 | EPSG:5235 | True | True | ok
tile_01_ratnapura.gpkg | original_nodes | Point | 1712 | EPSG:5235 | True | True | ok
tile_01_ratnapura.gpkg | dangling_endpoints | Point | 87 | EPSG:5235 | True | True | ok
tile_01_ratnapura.gpkg | topology_candidates | LineString | 0 | EPSG:5235 | True | True | ok
tile_01_ratnapura.gpkg | candidate_endpoints | Point | 0 | EPSG:5235 | True | True | ok
tile_01_ratnapura.gpkg | disconnected_components | LineString | 0 | EPSG:5235 | True | True | ok
tile_01_ratnapura.gpkg | tile_boundary | Polygon | 1 | EPSG:5235 | True | True | ok
tile_02_kegalle.gpkg | context_boundary | Polygon | 1 | EPSG:5235 | True | True | ok
tile_02_kegalle.gpkg | original_roads | LineString | 1839 | EPSG:5235 | True | True | ok
tile_02_kegalle.gpkg | original_nodes | Point | 1755 | EPSG:5235 | True | True | ok
tile_02_kegalle.gpkg | dangling_endpoints | Point | 76 | EPSG:5235 | True | True | ok
tile_02_kegalle.gpkg | topology_candidates | LineString | 0 | EPSG:5235 | True | True | ok
tile_02_kegalle.gpkg | candidate_endpoints | Point | 0 | EPSG:5235 | True | True | ok
tile_02_kegalle.gpkg | disconnected_components | LineString | 0 | EPSG:5235 | True | True | ok
tile_02_kegalle.gpkg | tile_boundary | Polygon | 1 | EPSG:5235 | True | True | ok
tile_03_balangoda.gpkg | context_boundary | Polygon | 1 | EPSG:5235 | True | True | ok
tile_03_balangoda.gpkg | original_roads | LineString | 1272 | EPSG:5235 | True | True | ok
tile_03_balangoda.gpkg | original_nodes | Point | 1215 | EPSG:5235 | True | True | ok
tile_03_balangoda.gpkg | dangling_endpoints | Point | 55 | EPSG:5235 | True | True | ok
tile_03_balangoda.gpkg | topology_candidates | LineString | 0 | EPSG:5235 | True | True | ok
tile_03_balangoda.gpkg | candidate_endpoints | Point | 0 | EPSG:5235 | True | True | ok
tile_03_balangoda.gpkg | disconnected_components | LineString | 0 | EPSG:5235 | True | True | ok
tile_03_balangoda.gpkg | tile_boundary | Polygon | 1 | EPSG:5235 | True | True | ok
c2_topology_analysis_v1.gpkg | province_boundary | Polygon | 1 | EPSG:5235 | True | True | ok
c2_topology_analysis_v1.gpkg | district_boundaries | Polygon | 2 | EPSG:5235 | True | True | ok
c2_topology_analysis_v1.gpkg | road_network | LineString | 300027 | EPSG:5235 | True | True | ok
c2_topology_analysis_v1.gpkg | disconnected_components | LineString | 4351 | EPSG:5235 | True | True | ok
c2_topology_analysis_v1.gpkg | road_nodes | Point | 297581 | EPSG:5235 | True | True | ok
c2_topology_analysis_v1.gpkg | dangling_endpoints | Point | 8106 | EPSG:5235 | True | True | ok
c2_topology_analysis_v1.gpkg | topology_candidates | LineString | 40 | EPSG:5235 | True | True | ok
c2_topology_analysis_v1.gpkg | candidate_endpoints | Point | 80 | EPSG:5235 | True | True | ok
c2_topology_analysis_v1.gpkg | sample_tiles | Polygon | 3 | EPSG:5235 | True | True | ok
c2_ground_truth_v1.gpkg | verified_reference_roads | LineString | 4298 | EPSG:5235 | True | True | ok
c2_ground_truth_v1.gpkg | ground_truth_defects | Point | 0 | EPSG:5235 | True | True | ok
c2_ground_truth_v1.gpkg | ground_truth_connections | LineString | 0 | EPSG:5235 | True | True | ok
c2_ground_truth_v1.gpkg | candidate_reviews | LineString | 40 | EPSG:5235 | True | True | ok
c2_ground_truth_v1.gpkg | verification_tiles | Polygon | 3 | EPSG:5235 | True | True | ok

## Proposed tiles

tile_id | tile_name | district | proposed_terrain | centre_lon | centre_lat | centre_x_m | centre_y_m | width_m | height_m | area_km2 | proposed_role | selection_status | context_m | selection_method | coordinate_source | node_count | segment_count | directed_edge_count | dangling_count | candidate_count | disconnected_component_count | branching_nodes | road_length_km | road_density
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
tile_01 | Ratnapura | Ratnapura | urban | 80.4022975 | 6.6803691 | 458933.81608764606 | 464582.1478018193 | 2000.0 | 2000.0 | 4.0 | calibration | proposed_pending_manual_confirmation | 100.0 | Fixed OSM place node before detection | https://www.openstreetmap.org/node/637897018 | 1452 | 1535 | 2907 | 74 | 0 | 0 | 187 | 39.65948720100488 | 9.91487180025122
tile_02 | Kegalle | Kegalle | mixed urban/rural | 80.3454132 | 7.2532006 | 452702.43160383904 | 527933.0203739662 | 2000.0 | 2000.0 | 4.0 | calibration | proposed_pending_manual_confirmation | 100.0 | Fixed OSM place node before detection | https://www.openstreetmap.org/node/49374844 | 1554 | 1636 | 3194 | 67 | 0 | 0 | 173 | 39.84931525341626 | 9.962328813354064
tile_03 | Balangoda | Ratnapura | rural/mountainous | 80.6985655 | 6.6501434 | 491688.5437125324 | 461224.7647265993 | 2000.0 | 2000.0 | 4.0 | independent_test | proposed_pending_manual_confirmation | 100.0 | Fixed OSM place node before detection | https://www.openstreetmap.org/node/13738457427 | 1074 | 1127 | 2060 | 51 | 0 | 0 | 126 | 30.94339224062765 | 7.735848060156912

## Stage

~~~json
"Part A"
~~~

## Source Sha256

~~~json
{
  "data/shared/v1/c2_dataset_metadata_v1.json": "8e3ce67ce85440f3cefeccdc5ef69c144e0ce30e69a8e3c6da2fbe535c90f84f",
  "data/shared/v1/c2_sabaragamuwa_road_network_v1.graphml": "8ce8f0de95cac35cd58ef86bfd703297792f639b93741a6a5d408f4ac6da8cde",
  "data/shared/v1/c2_segment_road_mapping_v1.csv": "7c18010155d102ed4dd87de2db52d003311a721aee56932f7d887594d0515b46",
  "data/shared/v1/c2_sabaragamuwa_physical_segments_v1.geojson": "a115229f5f9837176a5c056daebcc9e163e09de59d26a111c86091e17509100b",
  "data/shared/v1/c2_sabaragamuwa_road_ids_v1.csv": "0f0bdd0dc8e3264e6bf7bae8419d434a45270c0e6039af77b8ecde11ebe0ca80",
  "data/shared/v1/c2_sabaragamuwa_roads_v1.geojson": "30f316b182d570a38d64b70bd7735ae3b4ad240bb3c9ae5da0fca0861af6af9a",
  "data/raw/c2_sabaragamuwa_boundary.geojson": "92977e2cefea610247ad857fd71801acab4023b764b90f5bc4d7559246b3dafc",
  "data/raw/c2_sabaragamuwa_district_boundaries.geojson": "6d65b2bcfb7093c6cfc7396c4666640cbb48647d295482bd48aeb7ebc270bd25",
  "data/raw/c2_sabaragamuwa_raw_drive_network.graphml": "0d9e1ad30fa6fb8b247add31b7773b54e7d329aa555db40d6f6fad20d3b85e0a",
  "data/intermediate/c2_sabaragamuwa_cleaned_graph.graphml": "0d9e1ad30fa6fb8b247add31b7773b54e7d329aa555db40d6f6fad20d3b85e0a",
  "data/intermediate/c2_sabaragamuwa_direction_normalized_graph.graphml": "d20538e1b51a2e2cb867265187026e37902f08d276a3786baf6d46c8102fc562",
  "data/intermediate/c2_sabaragamuwa_topology_repaired_graph.graphml": "d20538e1b51a2e2cb867265187026e37902f08d276a3786baf6d46c8102fc562",
  "outputs/component2_evaluation/c2_topology_candidates.json": "e0e178caf8a31af10bd830955299de1e7555a4d431a0a637168257870e67cdf3",
  "outputs/component2_evaluation/c2_topology_candidate_reviews.json": "a988ec7ee719cfb9d9122ff3529c6fda8786a8a9ef3c4b2a98a028ee8bba1304"
}
~~~

## Input Statistics

~~~json
{
  "nodes": 297581,
  "directed_edges": 599077,
  "weak_components": 196,
  "strong_components": 222,
  "graph_type": "MultiDiGraph",
  "crs": "EPSG:4326",
  "unique_road_ids": 599077,
  "unique_segment_ids": 300027,
  "bidirectional_segments": 299050,
  "one_way_segments": 977,
  "ambiguous_pairings": 0,
  "duplicate_road_ids": 0,
  "missing_road_ids": 0,
  "boundary_nodes": 227,
  "synthetic_nodes": 218,
  "boundary_endpoints": 222,
  "synthetic_endpoints": 218,
  "disconnected_segments": 4351
}
~~~

## Configuration

~~~json
{
  "search_distance_m": 20.0,
  "max_heading_deviation_degrees": 45.0,
  "source_crs": "EPSG:4326",
  "metric_crs": "EPSG:5235",
  "heading_crs": "EPSG:5235",
  "geojson_crs": "EPSG:4326",
  "coordinate_validation": {
    "status": "validated",
    "unprocessable_node_count": 0
  },
  "threshold_status": "exploratory; not empirically calibrated",
  "degree_definition": "An endpoint is a node with exactly one unique undirected neighbor after collapsing directed and parallel edge records.",
  "projection": {
    "name": "SLD99 / Sri Lanka Grid 1999",
    "metric_crs": "EPSG:5235",
    "source_crs": "EPSG:4326",
    "units": "metres",
    "always_xy": true,
    "bounds": [
      79.64,
      5.86,
      81.95,
      9.88
    ],
    "max_roundtrip_deg": 1.791777037851716e-08,
    "geodesic_samples": 200,
    "max_relative_error": 9.13417782987258e-05,
    "transform": "Inverse of SLD99 to WGS 84 (1) + Sri Lanka Grid 1999 (with axis order normalized for visualization)"
  },
  "boundary_tolerance_m": 1.0
}
~~~

## Detection

~~~json
{
  "endpoint_count": 8106,
  "nearby_endpoint_pair_count": 47,
  "candidate_pair_count": 40,
  "redundant_pair_count": 7,
  "eligible_count": 0,
  "rejected_count": 34,
  "needs_review_count": 6
}
~~~

## Missing Attributes

~~~json
{
  "access": 38,
  "bridge": 39,
  "layer": 39,
  "motor_vehicle": 36,
  "service": 38,
  "tunnel": 40,
  "vehicle": 40,
  "junction": 40
}
~~~

## Conflicts

~~~json
{}
~~~

## Tile Coverage

~~~json
{
  "tile_01": {
    "original_roads": {
      "fully_inside": 1489,
      "in_tile": 1535,
      "context_only": 267,
      "boundary_intersecting": 46,
      "boundary_clipped": 0
    },
    "original_nodes": {
      "fully_inside": 1452,
      "in_tile": 1452,
      "context_only": 260,
      "boundary_intersecting": 0,
      "boundary_clipped": 0
    },
    "dangling_endpoints": {
      "fully_inside": 74,
      "in_tile": 74,
      "context_only": 13,
      "boundary_intersecting": 0,
      "boundary_clipped": 0
    },
    "topology_candidates": {
      "fully_inside": 0,
      "in_tile": 0,
      "context_only": 0,
      "boundary_intersecting": 0,
      "boundary_clipped": 0
    },
    "candidate_endpoints": {
      "fully_inside": 0,
      "in_tile": 0,
      "context_only": 0,
      "boundary_intersecting": 0,
      "boundary_clipped": 0
    },
    "disconnected_components": {
      "fully_inside": 0,
      "in_tile": 0,
      "context_only": 0,
      "boundary_intersecting": 0,
      "boundary_clipped": 0
    }
  },
  "tile_02": {
    "original_roads": {
      "fully_inside": 1595,
      "in_tile": 1636,
      "context_only": 203,
      "boundary_intersecting": 41,
      "boundary_clipped": 0
    },
    "original_nodes": {
      "fully_inside": 1554,
      "in_tile": 1554,
      "context_only": 201,
      "boundary_intersecting": 0,
      "boundary_clipped": 0
    },
    "dangling_endpoints": {
      "fully_inside": 67,
      "in_tile": 67,
      "context_only": 9,
      "boundary_intersecting": 0,
      "boundary_clipped": 0
    },
    "topology_candidates": {
      "fully_inside": 0,
      "in_tile": 0,
      "context_only": 0,
      "boundary_intersecting": 0,
      "boundary_clipped": 0
    },
    "candidate_endpoints": {
      "fully_inside": 0,
      "in_tile": 0,
      "context_only": 0,
      "boundary_intersecting": 0,
      "boundary_clipped": 0
    },
    "disconnected_components": {
      "fully_inside": 0,
      "in_tile": 0,
      "context_only": 0,
      "boundary_intersecting": 0,
      "boundary_clipped": 0
    }
  },
  "tile_03": {
    "original_roads": {
      "fully_inside": 1099,
      "in_tile": 1127,
      "context_only": 145,
      "boundary_intersecting": 28,
      "boundary_clipped": 0
    },
    "original_nodes": {
      "fully_inside": 1074,
      "in_tile": 1074,
      "context_only": 141,
      "boundary_intersecting": 0,
      "boundary_clipped": 0
    },
    "dangling_endpoints": {
      "fully_inside": 51,
      "in_tile": 51,
      "context_only": 4,
      "boundary_intersecting": 0,
      "boundary_clipped": 0
    },
    "topology_candidates": {
      "fully_inside": 0,
      "in_tile": 0,
      "context_only": 0,
      "boundary_intersecting": 0,
      "boundary_clipped": 0
    },
    "candidate_endpoints": {
      "fully_inside": 0,
      "in_tile": 0,
      "context_only": 0,
      "boundary_intersecting": 0,
      "boundary_clipped": 0
    },
    "disconnected_components": {
      "fully_inside": 0,
      "in_tile": 0,
      "context_only": 0,
      "boundary_intersecting": 0,
      "boundary_clipped": 0
    }
  }
}
~~~

## Bytes

~~~json
{
  "c2_ground_truth_v1.gpkg": 2224128,
  "c2_topology_analysis_v1.gpkg": 281063424,
  "tile_01_ratnapura.gpkg": 1937408,
  "tile_02_kegalle.gpkg": 1994752,
  "tile_03_balangoda.gpkg": 1433600,
  "candidate_endpoints.qml": 1336,
  "dangling_endpoints.qml": 667,
  "disconnected_components.qml": 608,
  "ground_truth_connections.qml": 608,
  "ground_truth_defects.qml": 6441,
  "road_network.qml": 608,
  "road_nodes.qml": 729,
  "sample_tiles.qml": 773,
  "topology_candidates.qml": 1740,
  "verified_reference_roads.qml": 1728
}
~~~

## Dependencies

~~~json
{
  "geopandas": "1.2.0",
  "networkx": "3.7",
  "pandas": "3.0.6",
  "numpy": "2.5.3",
  "pyproj": "3.8.0",
  "shapely": "2.1.2",
  "pyogrio": "0.13.0",
  "python": "3.13.15",
  "GDAL": "3.12.4"
}
~~~

## Ground Truth

~~~json
"initialized"
~~~

## Seconds

~~~json
924.96
~~~
