# Research workflow · Component 01 V1

This is a reading guide to the eight saved notebooks and their published outputs. It describes completed experiments. Opening the application does not execute notebook cells. For file-level prerequisites and verification see [Artifact setup](ARTIFACT_SETUP.md). The [artifact audit](STEP_17_4_5_3_research_artifact_verification.md) distinguishes full comparisons from sampled checks.

## GIS preparation and model inputs

The project owner identifies Sri Lanka’s Disaster Management Centre (DMC) as the source of the flood occurrence polygons and landslide observations. Preserve the original shapefile groups with their sidecars. Administrative boundaries identify Ratnapura and Kegalle. The projected study polygon defines the analysis boundary.

**QGIS and upstream GIS work.** The workflow starts with prepared boundary and Copernicus GLO-30 DEM products, a filled elevation grid, terrain and drainage derivatives, aligned and masked rainfall, and QGIS-processed inventories. Flood preparation included geometry repair, duplicate removal and clipping. The projected landslide inventory keeps all 79 points. Preserve these products and the DMC project. The notebooks do not recreate the entire GIS processing history. Some upstream tool parameters and data units remain unresolved.

**Python work.** Notebook 01 onward validates these inputs, constructs samples, evaluates fits and publishes raster and road results. Separate preprocessing records document the two native ASF HAND tiles assembled in memory and aligned by inverse-coordinate nearest neighbour through PyProj. Bilinear interpolation was a sensitivity check. ESA WorldCover 2021 v200 land use/land cover (LULC) used dominant projected overlap area, at least 0.999 valid share and lowest ESA code for ties. Preserve both preprocessing records, previews and original tiles.

The final estimators expect the following **11 predictors in order**.

| Position | Published name | Quantity |
|---:|---|---|
| 1 | Elevation | Filled DEM elevation |
| 2 | Slope | Surface gradient in degrees |
| 3 | Aspect | Slope orientation, a circular variable |
| 4 | TRI | Terrain ruggedness index |
| 5 | Profile Curvature | Curvature along the slope |
| 6 | Tangential Curvature | Curvature across the slope |
| 7 | Flow Accumulation | Upstream accumulation |
| 8 | TWI | Topographic wetness index |
| 9 | Distance to Streams | Proximity to the derived stream network |
| 10 | Drainage Density | Local drainage network density |
| 11 | HAND_m | Height above nearest drainage in metres |

The original eligibility mask and Notebook 04 tables use rainfall in position 11. The selected fits sample HAND separately. Retain the original rainfall input to reproduce the cohort. Resampling the coarse 2020–2024 surface to 30 m does not increase its native detail. Units and aggregation remain uncertain. Neither rainfall nor WorldCover appears in the selected feature order.

## [01_raster_validation.ipynb](../notebooks/component_1/01_raster_validation.ipynb) — Reference grid and eligibility

**Inputs and method.** Read the filled DEM and ten additional conditioning rasters. Check availability, one-band structure, dimensions, CRS, origin, pixel size and affine compatibility. Combine valid source masks, declared NoData and finite-value checks. Exclude the exact Float32 minimum sentinel from flow accumulation separately.

**Decision and output.** Use EPSG:32644, 2,978 columns × 4,311 rows and 30 m cells. The largest small affine difference observed was about 0.0000404 m, within the 0.0001 m check. Retain saved diagnostics, visualizations and a common eligibility rule covering 5,417,434 cells. Later stages reconstruct the mask. Raster agreement does not certify the upstream hydrological assumptions.

## [02_inventory_validation.ipynb](../notebooks/component_1/02_inventory_validation.ipynb) — Occurrence inventory audit

**Inputs and method.** Use stage 01 eligibility, original and processed inventories, projected study boundary and district geometry. Check validity, duplicate attributes, IDs, spatial intersections, district counts and raster support. Exclude identifiers and administrative fields from predictors.

**Decision and output.** Of 7,990 flood features, removing 529 duplicates after repair left 7,461 valid clipped features. Python detected 89 invalid original geometries against 58 in a historical QGIS check. Save the discrepancy and do not infer its cause. Drainage density NoData alone excluded landslide FIDs 25 and 72 from fitting. Preserve both for occurrence exclusion. Saved audit tables and maps establish eligibility, without establishing event dates, independent event counts or completeness.

## [03_presence_sampling.ipynb](../notebooks/component_1/03_presence_sampling.ipynb) — Presence selection

**Inputs and method.** Rebuild eligible centres from stages 01–02 using the final flood polygons, centre inclusion and the shared grid. Start from 446,920 eligible centres. Use row-major candidates, seed 42, a 500 m sampling grid anchored at the DEM origin, one centre per sampling cell across districts and at most 50 per final polygon. Allocate district quotas by largest remainder and interleave by proportion filled.

**Experiments and checks.** Compare uncapped random selection and alternative sample sizes, polygon caps and seeds 42, 21 and 84. The selected design represents 720 polygon owners, compared with 462 in the seed-42 simple random comparison. Verify owner containment, unique grid cells, sample IDs, district totals and original point coordinates. These design choices change representation and cannot guarantee independence.

**Outputs.** The two presence GeoPackages contain 1,000 flood centres (599 Ratnapura, 401 Kegalle) and 77 eligible landslides (12 and 65). Keep original landslide coordinates distinct from raster centres. The intermediate flood presence file lacks direct linkage in downstream digest lists. Its contents were reconciled separately.

## [04_dataset_preparation.ipynb](../notebooks/component_1/04_dataset_preparation.ipynb) — Background sampling and modelling tables

**Inputs and method.** Combine both presence releases with complete inventories, district quotas, reference grid and stage 01 factors. Compare buffer feasibility and environmental representation. With seed 42, exclude known occurrences and apply 100 m flood and 250 m landslide buffers. Use 500 m sampling cells within each hazard and match background counts to presence counts by district.

**Outputs and checks.** Separate modelling and sample metadata CSVs retain 2,000 flood and 154 landslide rows. Check repeat selection, exclusion distances, 1:1 label ratios, duplicates, missing data and raster extraction. The prior audit matched 23,694 extracted factor values. Explore correlation and variance inflation without treating raw aspect as an ordinary linear quantity. Label 0 means sampled background. Unrecorded events remain possible.

## Spatial evaluation shared by stages 05 and 06

Assign occupied 5 km blocks to outer folds with seed 42. Keep each block together. Apply a 500 m training guard around held-out blocks. Evaluate candidate presets with three inner folds inside training partitions. Compare held-out classifications at the fixed 0.50 score threshold. The separate 1,000 m guard experiment examines sensitivity to spatial separation. It is not a second independent test.

Rank configurations by mean outer F1. Retune the selected configuration on the full cohort and refit for publication. The outer scores informed this selection. Differences among configurations are exploratory. Pooled out-of-fold (OOF) metrics recompute each statistic across all held-out records, whereas outer means give each fold equal weight.

## [05_flood_model_training.ipynb](../notebooks/component_1/05_flood_model_training.ipynb) — Flood model

**Inputs and design.** Use stage 04 flood tables, polygon identities and geometry, boundary and aligned HAND and LULC. Purge training samples associated with audited flood polygons intersecting the held-out set. Check block separation, class support, polygon overlap and spatial predictor patterns. Compare Random Forest, XGBoost and LightGBM with Terrain + HAND and Terrain + LULC + HAND across five outer folds. Keep guard, slope/TRI omission and threshold sensitivity diagnostics separate.

**Selection and output.** The six configurations give 30 primary fold rows. LightGBM with Terrain + HAND reached mean F1 0.698588 versus 0.698023 with LULC included. The small difference does not establish general superiority. The full fit uses 160 estimators, 23 leaves, learning rate 0.04 and minimum child samples 30. Preserve the estimator, fold assignments, scores, comparison plots, metrics and training record.

## [06_landslide_model_training.ipynb](../notebooks/component_1/06_landslide_model_training.ipynb) — Landslide model

**Inputs and design.** Reconcile stage 04 records with the retained presence export and full occurrence inventory. Check aligned factors, source fingerprints, spatial separation and training support. Compare Random Forest, XGBoost and CatBoost on Terrain and Terrain + Rainfall. Evaluate Terrain + HAND for Random Forest. These seven configurations yield 28 primary rows over four outer folds.

**Selection and output.** Random Forest with Terrain + HAND reached mean F1 0.754273 compared with 0.742979 for XGBoost with Terrain. The published fit uses 250 trees, maximum depth 5, minimum leaf size 3 and square-root feature sampling. Preserve the model, assignments, fold metrics, OOF predictions and training record. The small, district-imbalanced cohort limits interpretation.

### Evaluation evidence

| Hazard and estimator | Accuracy | Precision | Recall | F1 | ROC-AUC |
|---|---:|---:|---:|---:|---:|
| Flood LightGBM, outer mean | 0.720023 | 0.754477 | 0.651954 | 0.698588 | 0.777832 |
| Flood LightGBM, pooled OOF | 0.720000 | 0.754630 | 0.652000 | 0.699571 | 0.776562 |
| Landslide Random Forest, outer mean | 0.752554 | 0.748972 | 0.764819 | 0.754273 | 0.779611 |
| Landslide Random Forest, pooled OOF | 0.753247 | 0.746835 | 0.766234 | 0.756410 | 0.778715 |

Pooled true negatives, false positives, false negatives and true positives were 788/212/348/652 and 57/20/18/59 respectively. LightGBM importance counts splits. Random Forest importance measures relative impurity reduction. These model-specific summaries cannot establish causality.

## [07_susceptibility_mapping.ipynb](../notebooks/component_1/07_susceptibility_mapping.ipynb) — Susceptibility publication

**Inputs and method.** Validate the fitted bundles from 05–06 and the ordered raster windows. Compute positive-class scores on the common valid domain. Combine the two continuous scores by cellwise maximum. Compare mapping windows, seams, masks, score ranges and classifications. Approximate Jenks natural breaks by partitioning a frequency-weighted 1,024-bin histogram for each layer. Internal ties enter the higher class.

| Layer | Four internal breaks for five classes |
|---|---|
| Flood | 0.2119140625, 0.3779296875, 0.564453125, 0.763671875 |
| Landslide | 0.2119140625, 0.3515625, 0.5, 0.66015625 |
| Combined | 0.28515625, 0.4462890625, 0.609375, 0.7802734375 |

**Outputs and checks.** Three Float32 continuous layers use −9999 for NoData. Three UInt8 display layers use 1–5 and reserve zero for NoData. The manifest links trained inputs and raster digests. The previous audit checked masks, classes and fusion across all valid cells and sampled inference at 128 cells per model. These distribution-based classes have no calibrated event-frequency interpretation.

## [08_road_hazard_assessment.ipynb](../notebooks/component_1/08_road_hazard_assessment.ipynb) — Directed road handoff

**Inputs and method.** Stream the Component 02 V1 GeoJSON in EPSG:4326. Preserve road_id, ordered source, target and edge_key. Project to EPSG:32644, clip to the study polygon and traverse positive-length grid intersections. Vertical boundary segments belong to the east cell and horizontal ones to the south. Record each hazard maximum over valid portions and take their maximum. Different cells may supply the two maxima.

**Outputs and checks.** Publish the GeoPackage, 16-field CSV and reproducibility record together. Compare identifiers, ordered geometry, coverage counts, length conservation, valid fraction, score ranges and nulls. Across 599,077 directed records, 594,559 are full, 484 partial and 4,034 unknown. Only valid portions contribute to scores. Retain unknown and exterior metres separately. Reverse edges count twice in directed totals. The [integration guide](COMPONENT_01_INTEGRATION_GUIDE.md) defines the handoff.

Full-record publication checks and representative live traversal answer different questions. Eleven live cases matched independent intersections during regression. Exhaustive live rescoring was outside that test. Endpoint-only geometry, missing access information and connectivity limits constrain downstream use.

## Reading saved evidence

Preserve alternative fits, unsuccessful comparisons and sampling experiments so reviewers can examine dependence on design choices. Saved cell counters have gaps and some publication messages predate disabled export controls. The evidence reader verifies selected saved payloads. The [final validation record](STEP_17_4_5_5_final_system_validation.md) describes the separate artifact comparisons. No full notebook replay or external scientific validation is implied.
