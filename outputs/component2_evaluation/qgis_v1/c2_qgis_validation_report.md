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
