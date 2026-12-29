# STEP 17.4.5.3 — Final research artifact verification

22 December 2026 · Component 01 · Ratnapura and Kegalle · Component 02 V1 baseline

**Verdict — PASS for local artifact integrity and internal numerical consistency, with reproducibility and provenance warnings.** No blocking discrepancy was found in the verified publications. The evidence banner reflects the scope of the evidence reader. The Stage 08 table agrees with the current files to the precision it displays. An uninterrupted notebook replay, independent scientific validation and final group integration remain unverified.

## Verification scope

| Status | Work performed during this stage |
|---|---|
| PASS | Static inspection of source, dependencies, parameters, export branches, counter sequences and saved output structure in all eight notebooks. Parsed Python cells after excluding the IPython-only matplotlib directive from the in-memory syntax check. |
| PASS | Read saved notebook outputs and resolved all 43 evidence selectors using the existing catalogue and evidence reader. Checked table content and image decodability. Compared selected results with current files. |
| PASS | Fresh independent checks on existing inputs, saved predictions, rasters, publication hashes, source road geometries and every handoff record. Sampled inference used existing fitted estimators only. |
| WARNING | Saved execution counters and some export messages do not describe a clean sequential run of the currently saved source. Output fingerprints are not execution attestations. |
| NOT TESTED | Full notebook execution, model retraining, dataset or raster regeneration, exhaustive live road assessment, external validation, operational forecasting and downstream system integration. |

Used PowerShell and the project interpreter with in-memory scripts via `.\.venv\Scripts\python.exe -B -u -`, UTF-8 output and GDAL_PAM_ENABLED=NO. Used JSON and AST inspection, hashlib SHA-256, pandas, NumPy, GeoPandas, Shapely, Rasterio, joblib, scikit-learn metrics and read-only immutable SQLite. Access to restricted local publications required elevated reads. No notebook cell was invoked, no model was fitted, and no output was exported. In-memory mask, class and intersection checks did not create datasets.

**Prior evidence kept separate.** [Backend corrections](STEP_17_4_5_1A_backend_corrections_and_regression.md) recorded 17 tests and 11 representative live assessments with independent cell intersections. [Frontend corrections](STEP_17_4_5_2A_frontend_corrections_and_regression.md) recorded browser rendering at five sizes. The owner reported six manual browser passes. These are prior results. This stage did not repeat browser testing or the 11 live traversals. The full source-to-publication comparison below was run afresh.

## Notebook audit

Paths below are relative to notebooks/component_1. All use the python3 kernel. Notebooks 01–04 use format 4.4 without cell IDs. Notebooks 05–08 use format 4.5 with unique cell IDs. No saved error outputs, stderr messages or conflicting execute_result counters were found. Counts include stream and display outputs as separate objects.

| Notebook | Total / code cells | Saved outputs | Execution counters | Result |
|---|---:|---:|---|---|
| 01_raster_validation.ipynb | 19 / 9 | 13 | 1–9 | PASS |
| 02_inventory_validation.ipynb | 29 / 14 | 30 | 1–14 | WARNING — original validity count |
| 03_presence_sampling.ipynb | 27 / 13 | 24 | 1–13 | PASS |
| 04_dataset_preparation.ipynb | 27 / 14 | 28 | 15, then 2–14 | WARNING — first cell executed later |
| 05_flood_model_training.ipynb | 39 / 22 | 32 | 1–21, 23 | WARNING — counter gap and saved publication message |
| 06_landslide_model_training.ipynb | 30 / 18 | 54 | 1–17, final counter null | WARNING — publication output retained without a counter |
| 07_susceptibility_mapping.ipynb | 34 / 21 | 94 | 1–20, 23 | WARNING — counter gap and saved publication message |
| 08_road_hazard_assessment.ipynb | 12 / 7 | 18 | 2–5, 8–10 | WARNING — counter gaps and saved publication message |

### Source and dependency findings

1. **01 — PASS.** Reads the filled DEM and conditioning rasters, compares grids and computes per-factor eligibility and intersections from source masks, NoData, finite values and the exact Float32 flow sentinel. Technical checks and interpretation warnings are separate. No stochastic modelling step.
2. **02 — PASS with WARNING.** Reads original and processed DMC inventories and boundary evidence, checks geometry and IDs, and derives pixel eligibility. Historical QGIS and eligible-count checkpoints are identified as references. The present raw validity discrepancy is detailed below. DMC attribution comes from owner confirmation. Event dates, completeness and acquisition methods remain unresolved.
3. **03 — PASS.** Constructs eligible flood centres, seeded district queues, a shared 500 m grid and polygon cap. Main target 1,000 at seed 42, cap 50. Seeds 21 and 84 and alternative designs support sensitivity analysis. Retains eligible landslide observations without moving them. Code explicitly separates historical reference, observed and difference columns. Exports disabled in source and saved message.
4. **04 — PASS with WARNING.** Reads accepted presences and full inventories. Uses seed 42, separate 100 m flood and 250 m landslide buffers, district quotas, shared 500 m cells within each hazard, deterministic sampling and a repeat-selection check. Extracts predictors, keeps metadata separate and performs exploratory correlation and VIF analysis. Raw aspect is circular. Zero labels are sampled backgrounds, not confirmed non-events. Export disabled in source and saved message. The first cell’s later counter prevents a clean execution-order claim.
5. **05 — PASS with WARNING.** Reads modelling data, polygons and aligned experimental variables. Builds spatial folds, purges polygon overlap, applies guards, fits candidates inside training partitions, generates held-out scores and ranks current outer F1 values. Threshold, predictor and guard sensitivity are separate. Full-cohort tuning precedes final fit. Backup checks protect publication. No evidence of inserting historical scores into the reported primary metrics.
6. **06 — PASS with WARNING.** Verifies source fingerprints and aligned HAND, constructs guarded spatial partitions, evaluates terrain, rainfall and HAND arms, examines 1,000 m guard sensitivity and retunes the winning model. A saved note says Notebook 07 hashes still needed refreshing at that time. The current Notebook 07 manifest now matches both model and training-record digests, resolving the current linkage question.
7. **07 — PASS with WARNING.** Loads verified models, assembles ordered raster windows, calls predict_proba, checks window consistency, compares classifications, computes approximate Jenks, fuses maxima and verifies publications. Uses seed 42. Synthetic partition examples test the classifier algorithm and are separate from the research rasters.
8. **08 — PASS with WARNING.** Streams V1 GeoJSON, checks directed attributes, projects coordinates, clips to the study polygon and traverses positive-length raster intersections. Computes maxima, lengths and coverage, then checks and writes separate publication files only in the approval branch. Preview seed 42. Synthetic geometry cases are algorithm tests, not delivered edges.

**Export safety — PASS.** All six applicable notebooks 03–08 have EXPORT_APPROVED = False. No equivalent publication gate was needed in 01–02. **WARNING** — 05–08 retain successful publication outputs even though the current false branches would print disabled messages. This is consistent with retaining earlier output after resetting flags. The exact editing and execution history cannot be inferred. No evidence of hardcoded historical values substituting for calculated research outputs was found in the reviewed code paths. Fixed seeds, tolerances, test expectations and historical diagnostic references are present. Static inspection cannot certify execution lineage or exclude every possible source/output divergence.

## Inputs, provenance and sampling

**PASS — file integrity.** Recomputed SHA-256 from disk against the four published reproducibility records. All listed checks matched. Counts overlap across publications and do not represent distinct files.

| Bundle under workspace | Matched checks | Manifest SHA-256 |
|---|---:|---|
| models/original_research/flood/step_13_15_2_seed42 | 20 | 2861d23d99fdfb3d0c132498ad43418f84919181a2e5a3fe44ec69b03ca65a98 |
| models/original_research/landslide/step_14_2_seed42 | 30 | 42fa4f7c9e1b7491ee558b13d308ce72bc27e055b2abb73fa43ba1e1fbdaf33a |
| outputs/original_research/susceptibility/step_15_final_seed42 | 50 | b4d6d3ce696ab0a7b882aa23eb427d7618271320d814b57fc0a762fa3602472d |
| outputs/original_research/road_hazard_assessment/component02_v1 | 8 | 01bd698c1260131852c08f8494eca18e5b24ca25f8851ba2d191deff2704b981 |

The previous 65-file snapshot was independently recomputed using the same absolute-path dictionary. The aggregate SHA-256 was unchanged at `72b03bf7d73ac4f3df3685c089b2af83ebcc54cdb003a0bac5e00f796a8c3ffb`. This covers direct files of the four publications, recorded source/input files, the boundary and eight notebooks. Additionally, 35 relevant originals matched the 20261203_125352 research backup manifest. No backup was modified. These checks establish consistency with local records, not independent source authenticity.

| Research input | Observed result | Status |
|---|---|---|
| Sabaragamuwa_Flood.shp | 7,990 EPSG:4326 features. Python found 7,901 valid, 89 invalid both before and after projection. Notebook 02 agrees. Historical QGIS count was 58 invalid. Cause unresolved. | WARNING |
| data/processed/DMC_Flood_7990_Fixed.gpkg | All 7,990 valid. 529 duplicate WKB groups. FID_Flood_, Id_1 and Area differed in all 529 groups. Other inspected attributes agreed. These fields are excluded from the models. Do not treat records as independent events or merge attributes silently. | WARNING |
| DMC_Flood_7461_Unique.gpkg and DMC_Flood_Final.gpkg | Both have 7,461 valid EPSG:32644 features with zero duplicate geometries. All final MultiPolygons intersect the boundary. Independent centre-in-polygon mask yielded 446,920 eligible cells. | PASS |
| Sabaragamuwa_Landslide.shp and DMC_Landslide_79.gpkg | 79 valid EPSG:32644 points each. Processed features unique and intersecting. Drainage Density alone excluded FIDs 25 and 72. All 79 retained in the occurrence inventory. | PASS |
| C:/GIS_Work/dataset/ratnapura_kegalle_boundary_utm.gpkg | One valid EPSG:32644 boundary feature. All 2,154 modelling locations covered. Boundary SHA-256 matched model, mapping and road references. | PASS |
| data/original_research/presence/step_11_8_seed42 | dmc_flood_presence_n1000_seed42.gpkg and dmc_landslide_presence_n77.gpkg matched all positive sample IDs, row/column, source FID and coordinates. Flood covered 720 owners, maximum 50 per owner, 1,000 distinct sampling cells and 1,000 points inside their owners. All 77 landslide XY positions matched source points. | PASS |
| Intermediate file linkage | Flood presence GeoPackage is absent from the four downstream source/input hash lists. Current SHA-256 is 390e39dde7906854f2783a9444b06b4c068030cc8f338826809ed19a3c3243ed. Its content reconciles with the hashed tables. Landslide presence has a direct recorded hash. | WARNING |

### Conditioning factors and modelling tables

**PASS.** The filled DEM at C:/GIS_Work/ratnapura_kegalle_DEM_filled.tif is the reference. EPSG:32644, 2,978 columns × 4,311 rows, 30 m, upper left (405444.9323, 817720.658). Slope, aspect, TRI and drainage density had maximum affine coefficient differences of 0.0000404164 m, within 0.0001 m. Remaining aligned inputs matched exactly. No resampling performed.

| Input | Valid cells | Encoding or method |
|---|---:|---|
| Elevation | 5,500,581 | Filled DEM |
| Slope and TRI | 5,478,859 each | 04_Terrain_Factors |
| Aspect and TWI | 5,456,774 each | 04_Terrain_Factors |
| Profile and tangential curvature | 5,478,859 each | 04_Terrain_Factors |
| Flow accumulation | 5,500,581 | 7,337,577 exact Float32-minimum sentinels excluded separately from declared −9999 |
| Distance to streams | 5,500,989 | 03_Flood_Factors |
| Drainage density | 5,460,340 | 03_Flood_Factors |
| Rainfall_2020_2024_Final_30m.tif | 5,500,581 | Float32-minimum NoData, experimental/static |
| HAND_ASF_GLO30_2021_Aligned_30m.tif | 5,500,581 | Two native 3,600² EPSG:4326 tiles. Exact inverse-coordinate nearest neighbour in provenance. Bilinear sensitivity only |
| LULC_ESA_WorldCover_2021_Dominant_30m.tif | 5,500,581 | Native 36,000² EPSG:4326 ESA WorldCover 2021 v200. Dominant projected area, minimum valid share 0.999, lowest code on ties. UInt8 NoData 0 |

Other continuous aligned factors use Float32 and −9999. The HAND source pair and processed raster/preview digests matched preprocessing records. WorldCover source, processed raster and preview matched too. Intersection of terrain and rainfall equalled terrain and HAND exactly. Neither auxiliary factor nor LULC removed a terrain-eligible cell. **WARNING** — rainfall units and aggregation, original inventory completeness, acquisition dates and aspects of upstream hydrology lineage remain unverified. Grid alignment does not improve native rainfall detail.

**PASS — data/original_research/modelling/step_12_3_seed42.** Each hazard has a modelling CSV and separate sample_metadata CSV. ID, label, district and reference cell joins to the fold assignments were one-to-one. No missing modelling entries or repeated reference cells per hazard. All 23,694 stored predictor values across the two 13-column tables matched direct raster reads exactly. The stored 11th factor is rainfall. Final model inputs use HAND sampled separately in its place. HAND and LULC had valid sampled support.

| Hazard | Rows | Presence / background | Ratnapura / Kegalle per class | Minimum background distance to inventory | Required buffer |
|---|---:|---:|---:|---:|---:|
| Flood | 2,000 | 1,000 / 1,000 | 599 / 401 | 100.295 m | 100 m |
| Landslide | 154 | 77 / 77 | 12 / 65 | 477.759 m | 250 m |

## Models and evaluation

**PASS.** Each bundle contains its named model.joblib, outer_folds.csv, spatial_cv_fold_metrics.csv, selected_spatial_cv_predictions.csv and reproducibility.json. Notebook 07 links each training record, estimator, fold metrics and selected predictions by matching SHA-256. The flood training record lacks a standalone fold-metrics digest. The mapping input list covers it, including hash `edabbacd6cdabf16ebc8159eb6bd27ee5ba69210bfce764ab113284fdd67e861`.

Both trained models matched their recorded estimator parameters, feature names and order, including LightGBM’s underscore normalization. Both use Terrain + HAND, seed 42, 5 km blocks, a 500 m primary guard, three inner folds and a fixed 0.50 threshold. Each occupied block had a single outer assignment. Flood also specifies purging all audited intersecting final inventory polygons. Inner splits, guard removals and polygon purge were inspected in source, not independently reconstructed.

- Flood LightGBM — 2,000 training rows, 160 estimators, 23 leaves, learning rate 0.04, minimum child samples 30, deterministic column-wise fitting. Five validation folds with 399/398/400/401/402 rows and 200/199/200/199/202 positives.
- Landslide Random Forest — 154 rows, 250 trees, depth 5, minimum leaf size 3, square-root feature selection and Gini criterion. Four validation folds with 41/38/38/37 rows and 22/18/19/18 positives.

### Native feature order and importance

The same 11 predictors were confirmed in both published estimators. Values below are in model order, with relative contributions rounded for this report. The methods have different units and do not establish causality.

| Predictor | Flood split count | Landslide impurity contribution |
|---|---:|---:|
| Elevation | 421 | .14794141 |
| Slope | 307 | .14713766 |
| Aspect | 490 | .05282538 |
| TRI | 310 | .16067407 |
| Profile Curvature | 299 | .09002795 |
| Tangential Curvature | 335 | .08549263 |
| Flow Accumulation | 141 | .06487902 |
| TWI | 337 | .06699623 |
| Distance to Streams | 291 | .05473371 |
| Drainage Density | 201 | .07403408 |
| HAND_m | 388 | .05525786 |

### Fresh arithmetic on saved records

**PASS.** All 30 flood and 28 landslide primary fold rows had complete fold sets for six and seven respective configurations. Accuracy, precision, recall and F1 recomputed from confusion counts differed by at most 1.12e-16. Each selected OOF table joined all cohort IDs exactly once to the correct label, district and fold. Predictions matched score ≥ 0.5. Recomputed all five metrics and confusion counts by selected fold and pooled cohort, including ROC AUC from continuous OOF scores, within 1e-12. Means and sample SDs matched training records. Nonselected OOF scores were not reconstructed.

| Hazard and summary | Accuracy | Precision | Recall | F1 | ROC AUC |
|---|---:|---:|---:|---:|---:|
| Flood outer mean | .720023 | .754477 | .651954 | .698588 | .777832 |
| Flood sample SD | .022405 | .015856 | .055577 | .034566 | .011978 |
| Flood pooled OOF | .720000 | .754630 | .652000 | .699571 | .776562 |
| Landslide outer mean | .752554 | .748972 | .764819 | .754273 | .779611 |
| Landslide sample SD | .057651 | .079482 | .072658 | .060558 | .060078 |
| Landslide pooled OOF | .753247 | .746835 | .766234 | .756410 | .778715 |

Pooled TN/FP/FN/TP were 788/212/348/652 for flood and 57/20/18/59 for landslide. Outer means weight folds equally. Pooled metrics combine all held-out rows before calculation. Both selections ranked first by mean outer F1. Flood runner-up LightGBM Terrain + LULC + HAND reached .698023. Landslide runner-up XGBoost Terrain reached .742979. **WARNING** — these small differences do not establish superiority on independent data. Ranking used development outer results. Spatial dependence, assumed backgrounds, district imbalance and the small landslide inventory limit interpretation.

## Notebook 07 raster publication

**PASS.** Checked flood, landslide and multi_hazard files with suffixes _continuous.tif and _classified.tif. All six have one band, exact filled-DEM transform, EPSG:32644 and matching dimensions. Every valid mask matched the independently intersected 5,417,434 cells. The packed row-major mask SHA-256 was `d8447a1cfb13e4183247a458794f69e305d0a4257360096d6de96bd54e5bf994`. No misplaced Float32 −9999 or UInt8 zero values. Published file sizes and digests matched. All valid combined scores equalled the higher hazard score.

Using existing model files and direct ordered factor reads at 128 evenly spaced valid row-major indices per hazard, all 256 predicted positive-class scores matched their stored Float32 values exactly. No map was rebuilt. This is sampled inference, separate from the exhaustive mask, fusion and classification checks.

| Layer | Valid score range | Internal Jenks breaks | Class counts 1 through 5 |
|---|---|---|---|
| Flood | .018886186–.99190944 | .2119140625, .3779296875, .564453125, .763671875 | 1,659,326 / 1,188,031 / 957,451 / 840,013 / 772,613 |
| Landslide | .03219151–.9490517 | .2119140625, .3515625, .5, .66015625 | 1,642,034 / 1,219,329 / 1,034,870 / 867,798 / 653,403 |
| Combined | .05025167–.99190944 | .28515625, .4462890625, .609375, .7802734375 | 1,072,123 / 1,210,540 / 1,198,115 / 1,118,201 / 818,455 |

Independently optimized a five-group partition of occupied 1,024-bin histograms using cumulative weights and sums. All 12 published boundaries were recovered. Internal ties enter the higher class and the stated rule includes 1 in the final class. One flood score fell exactly on a break. No class mismatches in any valid cell. No observed score equalled 1. These are distribution-dependent relative classes, not calibrated probabilities or physically equivalent hazard magnitudes.

## Notebook 08 — V1 publication

**PASS for all 599,077 published records.** Streamed the original c2_sabaragamuwa_roads_v1.geojson and compared every feature with the GeoPackage in FID order. GeoJSON SHA-256 `30f316b182d570a38d64b70bd7735ae3b4ad240bb3c9ae5da0fca0861af6af9a` matched the recorded input. No source features or database rows remained. SQLite quick_check returned ok. Geometry schema is LINESTRING EPSG:4326. The scoring grid and mask match Notebook 07 in EPSG:32644.

- Zero differences in source feature ID, road_id, segment_id, source, target, edge_key, V1 version, ordered coordinate arrays or supplied geodesic length. All 599,077 road IDs and directed endpoint/key tuples were unique.
- Compared all 16 CSV handoff columns in 10,000-row chunks with string identifiers, round-trip floats and null-aware equality. Zero differing rows.
- Zero negative component lengths, invalid totals, class mismatches or fraction discrepancies. Checked conservation within 1e-6 m + 1e-10 × projected length. Fraction is valid length divided by projected length, capped at 1.
- All 595,043 scored rows had finite scores in [0,1] and exact maximum fusion. All 4,034 unknown rows had nulls in all three score fields. No unknown score was replaced with zero.

| Coverage | Edges | Non-null scores per field |
|---|---:|---:|
| Full | 594,559 | 594,559 |
| Partial | 484 | 484 |
| Unknown | 4,034 | 0 |

Projected directed length 17,447,089.127 m, valid 17,233,182.468 m, unknown inside 182,005.692 m and outside 31,900.968 m. Reverse edges contribute separately. Scored ranges were .020295–.986908 flood, .040774–.929478 landslide and .065001–.986908 combined. Zero valid length is legitimate. Partial-edge scores describe valid portions only.

**NOT TESTED for exhaustive per-road raster maxima.** Static source uses the maximum over positive-length valid cell intersections for each hazard. Every published combined value was checked against the two stored maxima. Prior independent 11-edge traversal remains representative. No live road reassessment was performed during this stage.

## Research evidence and the Stage 08 warning

**PASS for saved-output correspondence.** Resolved all 43 catalogue references, comprising 29 tables and 14 figures. Counts by stage were 4, 5, 4, 5, 6, 6, 7 and 6. The reader identifies code cells by native ID or source fingerprint, checks the source hash, execution marker, output index, MIME and saved payload SHA-256. Tables parsed and figures passed image verification. The previous browser regression verified the displayed content. This stage checked the underlying evidence records directly.

The reader in backend/research_evidence.py assigns the same SAVED_LABEL to all selectors. Its message “Independent linkage to the current publication was not established” describes a missing comparison step in that reader. It is not a failed hash comparison. **WARNING** — a matching notebook payload alone cannot establish that the entire notebook was executed against today’s input set.

### Independent Stage 08 linkage check

The saved table 08-12-0 displays filenames, byte counts and only the first 46 hexadecimal characters of each digest followed by an ellipsis. All three filenames, sizes and displayed prefixes matched. The full binary and CSV digests also matched their manifest entries. The manifest digest matched the earlier verification record. The table alone cannot verify the omitted digest suffixes.

| Published file | Bytes | Fresh SHA-256 |
|---|---:|---|
| road_susceptibility_v1.gpkg | 357,044,224 | 114c4c989a332850776b7136e7f45d420bbca55e8a536450d161f3e65ebaa32e |
| component03_road_susceptibility_v1.csv | 154,603,571 | 8fc87e5d1cf815f4d07d7ae7032a0ba30584f88e836ade5458fde976b91780c0 |
| reproducibility.json | 3,733 | 01bd698c1260131852c08f8494eca18e5b24ca25f8851ba2d191deff2704b981 |

The saved coverage counts also match current totals. Selected model summary values, raster publication sizes and classification evidence agree with the fresh checks at displayed precision. **WARNING** — a saved Notebook 07 classification table heading contains “km?” where the area unit symbol appears damaged. This is a saved display issue. The notebook and catalogue were left untouched. No claim is made that every historical chart was independently regenerated or that every sensitivity arm was replayed.

## File accounting and decision

Created only docs/STEP_17_4_5_3_research_artifact_verification.md. No edits to research inputs, notebooks, publications, catalogues, frontend, backend or scientific algorithms. No new road columns, staging, commits or pushes.

The reviewed V1 artifacts are internally consistent for local Component 01 research use. Retain the execution-history, source-inventory, evidence-linkage and generalization warnings with any research presentation. Scores express relative susceptibility and do not guarantee road safety or predict event timing. Stop at STEP 17.4.5.3 pending owner approval.
