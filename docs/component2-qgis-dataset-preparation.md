# Component 2 · QGIS preparation (Part A)

Part A creates a reproducible diagnostic map and an **unverified** editable reference workspace for subsequent independent review. No graph edit, candidate approval, calibration, manual classification or TOPO evaluation occurs. The word “verified” in a layer name describes its intended eventual use.

## Reproducing the export

Run from the repository root with the existing Python 3.13 environment and local V1 files. Close any open copies of the derived layers before refreshing them on Windows.

```powershell
.\.venv\Scripts\python.exe scripts\c2_prepare_qgis_dataset.py --init-ground-truth
.\.venv\Scripts\python.exe scripts\c2_prepare_qgis_dataset.py
.\.venv\Scripts\python.exe -m pytest -q
```

The first command stages and validates the release and initializes the editor database only if absent. The second refreshes analysis without creating an absent editor database. Existing work is protected in both modes. For a changed configuration, use a separate directory, for example `--workspace-version v1-trial2 --tile-m 1800 --context-m 150 --init-ground-truth`. Results land under the specified version and its corresponding report directory. Internal filenames retain the input V1 designation. Optional `--distance-m 20 --angle-deg 45 --boundary-m 1` configure the initial experiment and boundary diagnostic. Use a new version label for experiments. A failed build raises an error and leaves its unique hidden staging directory for diagnosis. Only use published files with a matching successful inventory.

The graph in `data/shared/v1/c2_sabaragamuwa_road_network_v1.graphml` supplies topology, permanent identifiers, direction and tags. The manifest pins all five payloads by SHA-256. The mapping CSV and physical GeoJSON supply the crosswalk and geometry. The other directed exports are checksum controls. The normalized source is checked against its recorded hash. Raw and intermediate GraphML, the existing report, review file and boundary GeoJSONs are hashed before and after processing. The procedure uses the project [V1 conventions](component2-shared-dataset-v1.md). Keep the reference IDs as text, including long negative clipping node IDs.

## Spatial methods

Source coordinates are longitude, latitude in EPSG:4326. GeoJSON output remains geographic. All GeoPackage layers use EPSG:5235, SLD99 / Sri Lanka Grid 1999, an onshore metre grid. The exporter uses PyProj with `always_xy=True`, checks axis units and bounds, projects every node and inverts it using the same operation. It rejects a maximum round-trip error of 0.000001 degrees or more. Every 3,001st directed edge longer than 0.1 m in that sample is compared with WGS84 ellipsoidal distance. The 0.2% relative difference limit is a gross coordinate/unit check. Neither tolerance is a defect threshold. Inspect measured errors and software versions in the preparation report.

Commit `89b85a8` replaced EPSG:32644 in the detector with the national grid. The older evaluation JSON still identifies UTM 44N. Its heading function used unscaled differences in geographic degrees. Part A explicitly supplies projected vectors to the shared detector. Both headings and diagnostic connector alignments now use the same metric plane. The historical code path and results remain available. The comparison files show current minus previous measurements and retain IDs even when a status changes.

A dangling endpoint has one distinct undirected neighbour. Parallel and reverse records collapse for this count and self-loops contribute nothing. Degree one alone cannot distinguish a real road end from a defect. For each pair returned by the STRtree within the configured radius, keep only one ordering and remove directly connected pairs. Candidate IDs use the existing truncated SHA-256 of lexically ordered node IDs. Headings point from the endpoint into its road, counterclockwise from grid east. The absolute difference between 180° and the smaller heading separation is zero for opposing headings. At most 45° passes the initial angular test. Alignment against the gap is an additional diagnostic only.

Incompatible headings or confirmed tag conflicts cause rejection. A missing heading without conflict, uncertain tags, restrictions or missing core evidence require review. The existing semantic screen compares layer, bridge, tunnel, highway, access, motor_vehicle, vehicle and service. Junction and normalized direction are reported as extra context. Missing counts count candidate pairs with a missing value at either end, once per field. `semantic_status` is the tag assessment alone. `automated_status` includes heading screening. Even eligible records need independent evidence. No automated status authorizes a change.

## Why these initial values

* Changyong Liu, Lian Xiong, Xiangyun Hu and Jie Shan (2015), [A Progressive Buffering Method for Road Map Update Using OpenStreetMap Data](https://doi.org/10.3390/ijgi4031246), ISPRS International Journal of Geo-Information 4(3), 1246–1264. Their map matching experiments include buffers around 20 m. An endpoint search is a different operation. The project adopts 20 m as a starting scale.
* Bin Jiang, Sijian Zhao and Junjun Yin (2008), [Self-organized natural roads for predicting traffic flow: a sensitivity study](https://doi.org/10.1088/1742-5468/2008/07/P07008), Journal of Statistical Mechanics, P07008. Their natural-road continuity analysis includes 45°. The project uses that angle as an exploratory heading limit.

Neither publication establishes optimal local repair parameters. Existing sensitivity sweeps describe changes in algorithm output. Independent labels are still required for calibration and evaluation.

## Outputs and field dictionary

Under `data/qgis/v1/`, open `c2_topology_analysis_v1.gpkg` for automatic diagnostics. In `styles/`, load the matching QML through Layer Properties → Symbology → Style. Candidate lines are dashed and separate from solid reference connections. The optional `scripts/c2_check_qgis_styles.py data/qgis/v1` smoke test requires the QGIS Python environment. The generator itself needs only the project dependencies.

Layer | Meaning and field conventions
--- | ---
road_network | Physical lines. `segment_id` identifies a segment, `road_ids` is a JSON string array of directed IDs. `osmid` is the way, shared across many segments. `length_m` uses projected geometry, `stored_length_m` and `length` retain the source length. `geometry_source=endpoints` indicates a reconstructed straight line.
road_nodes | Graph vertices, including shape points. `longitude/latitude` are degrees, `x_m/y_m` are grid metres. `unique_degree` counts neighbours, `in_degree/out_degree` count arcs. `incident_segment_ids/incident_road_ids` are JSON arrays. Branching vertices are a complexity proxy.
dangling_endpoints | `endpoint_id` is the original `node_id`. `neighbour_id` and `heading_deg` describe its only neighbour. `distance_to_boundary_m` is nearest province perimeter distance. `candidate_count/has_candidate` include rejected cases. Multiple incident text values are pipe separated.
topology_candidates | Diagnostic lines between `endpoint_u/v`. Role suffixes identify directed and physical ID arrays, component IDs, inward headings and gap alignment. `distance_m`, `heading_deviation_deg`, `heading_compatible` and thresholds describe screening. Conflicts, missing attributes, endpoint evidence and rejection reasons are JSON. `same_component` and `boundary_related` are diagnostic.
candidate_endpoints | One point per candidate and role, keyed by `candidate_id` and `endpoint_role`. Node IDs may recur across candidate pairs.
disconnected_components | Whole physical lines outside the largest weak component. Component totals count nodes, directed edges and physical segments. Length totals count each physical segment once. Boundary proximity here refers to the line.
province_boundary | OSM Nominatim province polygon. Area in projected square kilometres.
district_boundaries | Ratnapura and Kegalle polygons from the existing geoBoundaries extract, with projected areas.
sample_tiles | Proposed study polygons, WGS84 and metric centres, anchor URLs, dimensions, coverage statistics and roles.

`component_id` is WCC_ plus the lexically smallest node ID. Largest membership uses node count, with lexical tie breaking. Negative IDs flag extraction clipping nodes. The default boundary-related flag marks proximity within 1 m to the province perimeter, independently of ID sign. This tolerance accommodates boundary reprojection and rounding. Candidate boundary flags combine both endpoints. None of these flags excludes any record.

For each segment the first listed road supplies display fields. `directed_differences` maps differing attributes to road IDs and their original values. Physical coordinate order is independent of travel direction. Use the directed graph for orientation. `oneway_normalized` reports extraction semantics. `highway/name/maxspeed/service/junction` describe class, identity, speed and context. `layer/bridge/tunnel` describe grade separation. `access/vehicle/motor_vehicle` are restrictions. Blank values are unknown. `pairing_status`, `road_origin`, `dataset_version` and `is_repaired` retain baseline provenance.

Under `outputs/component2_evaluation/qgis_v1/` see the preparation JSON and Markdown, validation summary, layer inventory, component summary, sample statistics, four candidate exports and two comparison reports. The CSV inventory includes empty layers. Sizes are bytes. The reports describe structural checks only.

## Sample design and context

Fixed OSM place anchors were read from city/town nodes in the cached Sri Lanka PBF before running detection. Extract SHA-256 is `384d1962351697d3176de4dff09ee7b9c7f98a2a2c95d22bdbef071b52abf895`. Coordinates are pinned in `c2_sample_tiles.py` so later live edits cannot shift the sample.

Tile and file under sample_tiles/ | Anchor (longitude, latitude) | Proposed role
--- | --- | ---
tile_01_ratnapura.gpkg | [Ratnapura](https://www.openstreetmap.org/node/637897018) 80.4022975, 6.6803691 | Urban calibration
tile_02_kegalle.gpkg | [Kegalle](https://www.openstreetmap.org/node/49374844) 80.3454132, 7.2532006 | Mixed calibration
tile_03_balangoda.gpkg | [Balangoda](https://www.openstreetmap.org/node/13738457427) 80.6985655, 6.6501434 | Proposed mountainous independent test

Each 2 km square is a practical initial inspection area. Town centres establish locality only. In particular, central Balangoda may represent built-up terrain. Confirm rural and slope coverage independently before freezing the design. Keep zero-candidate tiles. Confirm coverage without looking for favourable detector performance. Never tune thresholds on tile 03. Three purposive samples and one held-out area cannot support province-wide significance claims.

`tile_boundary` is the evaluation area. `context_boundary` is its outer extent with 100 m square-corner padding. The six spatial subsets are original_roads, original_nodes, dangling_endpoints, topology_candidates, candidate_endpoints and disconnected_components. Each layer is queried independently by intersection. A candidate line can have endpoints outside the extent. Consult the main layer for both roles. `in_tile` includes boundary touches. `fully_inside` excludes touches. `boundary_intersecting` records such contact and `context_only` excludes evaluation records. `boundary_clipped` remains false because all geometries are whole. Only length statistics intersect lines with the square. Density is physical km per km². Directed counts expand intersecting segments via road IDs. Node, dangling and branch counts use points inside or touching the square. Disconnected counts are distinct non-main components. No artificial end nodes are created.

## Editable workspace and next steps

`ground_truth/c2_ground_truth_v1.gpkg` is separate from all algorithm outputs. The configuration in GeoPackage GDAL metadata (`C2_CONFIG`) records the graph hash, tile centres, sizes, roles, CRS and thresholds. A mismatch stops reuse. Initialization uses a no-overwrite hard link on the same volume and fails if another writer creates the destination. Subsequent runs only inspect existing layers. Keep independent backups before editing and close the file before copying. A configuration change requires a separate version. Never replace the earlier manual file with an analysis export.

Layer | Editing contract
--- | ---
verification_tiles | `tile_id`, name and role identify each proposed area. Status starts not_started, reference_complete is false. Reviewer, start, end and remarks are empty.
verified_reference_roads | One full working copy per intersecting physical segment and tile. `gt_feature_id` initially combines tile and source segment. Preserve `source_segment_id`, `source_road_ids` and `original_osmid`. Keep road name, class, grade and access evidence. `reference_status` starts unverified, `edit_type` unchanged and `is_new_connection` false. `direction_rule` initially summarizes original tags, not line orientation. Record edits and evidence explicitly.
ground_truth_defects | Empty points. `gt_id` identifies the observation. Link tile, source node and segment/road lists. Use defect_type missing_connection, undershoot, missing_junction, disconnected_fragment, legitimate_dead_end, cul_de_sac, boundary_artifact, grade_separated_crossing, access_restricted, uncertain or other. Set actual_connection to yes, no or uncertain and record verification_status.
ground_truth_connections | Empty lines. `gt_connection_id` identifies a confirmed link, `gt_id` links to its defect. Record tile, source/target nodes, segment references, connection type, direction rule, metric length and evidence.
candidate_reviews | Separate diagnostic copies. Keep candidate ID, endpoints, distance, heading deviation and automated status intact. Review status starts unreviewed. Later record manual classification, actual connection, suggested action, source, confidence, reviewer, review date and remarks.

For future manual additions, set the QGIS field default expression `uuid()` on each layer's independent GT identifier. Leave “apply default on update” off. Require a unique non-null value and regenerate any duplicated child ID after splitting. Retain source references for all children and record the replaced GT ID in remarks. Do not mint C2 road IDs. New links without original records should leave source fields null. Prefer an explicit removal status over losing lineage. Record evidence_source or reference_source, dates in ISO format, reviewer, remarks and confidence (high, medium or low).

For Part B, first load verification_tiles, verified_reference_roads and the two empty independent annotation layers. Use tile boundaries and original layers for context. Hide candidate and dangling layers until the independent reference pass is complete. Verify all roads, including locations with no detections, using permitted independent evidence. Only then inspect automated suggestions and candidate_reviews separately. This avoids using predictions as their own benchmark. No manual classifications, precision, recall, F1 or TOPO results are supplied here.

© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL 1.0. District data © [geoBoundaries](https://www.geoboundaries.org/) gbOpen, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), OpenStreetMap / Wambacher. See the README for the pinned district source.
