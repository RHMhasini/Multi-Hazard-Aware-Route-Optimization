# STEP 17.4.5.5 — Final Component 01 system validation

**22 December 2026 · Component 01 V1 · PASS WITH WARNINGS**

**Flood and Landslide Susceptibility Modelling and Road-Level Hazard Assessment using Machine Learning**

The approved V1 baseline is ready for local research use and a versioned handoff to the receiving teams. No unresolved software defect blocks that scope. The maps and road scores describe relative spatial susceptibility in Ratnapura and Kegalle districts, Sabaragamuwa Province, Sri Lanka. They cannot predict event timing, establish calibrated occurrence probabilities, confirm closures or guarantee safe travel.

This record consolidates earlier evidence. No application tests, research execution or publication changes took place in this step. Acceptance covers the recorded local configuration. It does not certify a running service today, a deployed system or an integrated routing product.

## Acceptance matrix

| Area | Status | Basis and boundary |
|---|---|---|
| Research methodology implementation | PASS WITH WARNINGS | Eight notebooks reviewed. Inventory and sampling assumptions limit inference. |
| Research artifact consistency | PASS WITH WARNINGS | Local hashes and contents reconcile. Intermediate linkage and execution history have gaps. |
| Model result consistency | PASS | 58 fold records and both selected prediction sets reconciled. |
| Susceptibility mapping | PASS | Six grids, masks, fusion and classes verified. Model inference sampled. |
| Published road assessment | PASS | All 599,077 records reconciled. Independent traversal sampled. |
| Backend functionality | PASS | 21 operations and six readiness checks after corrections. |
| Backend regression testing | PASS | 17/17 passed twice after corrections. |
| Frontend functionality | PASS | Four pages, three layers, selection, scores and evidence. |
| Responsive layout | PASS | 215/215 combinations in Chrome at five CSS sizes. |
| Manual browser verification | PASS | Six owner-reported checks. |
| Local runtime readiness | PASS | Corrected IPv4 service reached from development and preview. |
| Component 02 V1 compatibility | PASS | Complete one-to-one directed join. |
| Component 03 handoff readiness | PASS WITH WARNINGS | Data contract verified. Consumer policy and joint testing remain open. |
| Documentation readiness | PASS | Verification history, guide and scope recorded below. |

**NOT TESTED** — independent external scientific validation, complete notebook replay, exhaustive live road reassessment, physical devices, cross-browser compatibility, production load and deployment, Component 02 V2 and actual end-to-end group integration.

## Evidence register

- [1 · Original backend findings](STEP_17_4_5_1_backend_verification.md) and [1A · Corrections and regression](STEP_17_4_5_1A_backend_corrections_and_regression.md). The corrected inventory supersedes the initial count of 20.
- [2 · Original browser findings](STEP_17_4_5_2_frontend_verification.md) and [2A · Frontend corrections and regression](STEP_17_4_5_2A_frontend_corrections_and_regression.md). These include automated browser captures.
- **2B** comes from the local runtime conversation record. **2C** comes from the owner's manual results supplied for this report. No standalone reports for these two stages were available in docs. The owner reported screenshot support in the research conversation. The manual screenshots were not independently inspected for this record.
- [3 · Research artifact audit](STEP_17_4_5_3_research_artifact_verification.md) supplies the model, raster and publication tables below. [4 · Integration readiness](STEP_17_4_5_4_integration_readiness.md) and the [integration guide](COMPONENT_01_INTEGRATION_GUIDE.md) document the full join, checksums, schema and API examples.

## Research design and evaluation · 3

The project owner identifies the Disaster Management Centre (DMC) as the authoritative inventory supplier. Independent metadata, exact dates, completeness and mapping procedures remain unavailable. Python counted 89 invalid geometries in 7,990 raw flood features against 58 historically reported in QGIS. The reason remains unresolved. Repair and removal of 529 duplicates left 7,461 valid flood polygons. Conflicting duplicate attributes were excluded from predictors. Polygon counts cannot establish independent event counts.

Seed 42 governed sampling. Of 446,920 eligible flood cell centres, 1,000 were sampled across 720 polygon owners with one per 500 m grid cell and a cap of 50 per polygon. Ratnapura contributed 599 and Kegalle 401. Of 79 recorded landslides, 77 retained their original positions for modelling (12 and 65 respectively). Drainage density NoData excluded FIDs 25 and 72 from fitting. Both remained in the inventory.

District-matched pseudo-absences balanced each cohort 1:1 using separate 100 m flood and 250 m landslide exclusions. These background samples may include unrecorded occurrences. Spatial sampling alters representation. The small, district-imbalanced landslide cohort and residual spatial dependence constrain generalization.

All 23,694 stored factor values matched raster reads. The selected models use ten terrain and hydrological factors plus height above nearest drainage (HAND). Rainfall in the base tables was excluded from both selected models. Its units and aggregation remain uncertain and alignment to 30 m cannot increase native detail.

| Selected configuration | Cohort | Outer folds | Fit |
|---|---:|---:|---|
| Flood LightGBM | 2,000 | 5 | 160 estimators, 23 leaves, learning rate 0.04, minimum child samples 30, deterministic column-wise fit |
| Landslide Random Forest | 154 | 4 | 250 trees, depth 5, minimum leaf size 3, square-root feature selection, Gini |

Both used 11 predictors, seed 42, 5 km spatial blocks, a 500 m primary guard, three inner folds and a fixed 0.50 prediction threshold. Flood also purged intersecting inventory polygons. The audit inspected inner splits, guards and purge logic in source. It did not reconstruct those partitions. Model selection used mean outer F1 on development data. Small ranking margins cannot establish independent superiority.

Outer means weight folds equally. SD measures variation across folds. Pooled out-of-fold (OOF) metrics combine all held-out predictions before scoring. Selected predictions covered each cohort ID once. Recomputed selected metrics agreed within 1e-12.

| Hazard and summary | Accuracy | Precision | Recall | F1 | ROC AUC |
|---|---:|---:|---:|---:|---:|
| Flood outer mean | .720023 | .754477 | .651954 | .698588 | .777832 |
| Flood sample SD | .022405 | .015856 | .055577 | .034566 | .011978 |
| Flood pooled OOF | .720000 | .754630 | .652000 | .699571 | .776562 |
| Landslide outer mean | .752554 | .748972 | .764819 | .754273 | .779611 |
| Landslide sample SD | .057651 | .079482 | .072658 | .060558 | .060078 |
| Landslide pooled OOF | .753247 | .746835 | .766234 | .756410 | .778715 |

Pooled TN / FP / FN / TP were 788 / 212 / 348 / 652 for flood and 57 / 20 / 18 / 59 for landslide.

### Native importance

The browser regression verified all 22 values. Random Forest contributions appear rounded here. LightGBM counts splits and Random Forest measures relative impurity reduction. Their scales differ and neither establishes causation.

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

### Notebook 07 maps

All six single-band products use EPSG:32644, 2,978 columns × 4,311 rows and 30 × 30 m pixels. Each has 5,417,434 valid cells and **7,420,724 masked cells** by subtraction across the rectangular grid. This remainder includes exterior cells and cannot quantify interior gaps alone. Continuous Float32 NoData is −9999. Classified UInt8 zero marks NoData. The valid combined score is the cellwise maximum of the two continuous scores.

Approximate Jenks classification used 1,024 histogram bins and five relative classes. Internal ties enter the higher class. The last class includes 1. All 12 breaks were recovered with zero class or fusion discrepancies across valid cells. Inference from the saved estimators agreed at 128 sampled cells per hazard.

| Layer | Valid score range | Internal Jenks breaks | Class counts 1 through 5 |
|---|---|---|---|
| Flood | .018886186–.99190944 | .2119140625, .3779296875, .564453125, .763671875 | 1,659,326 / 1,188,031 / 957,451 / 840,013 / 772,613 |
| Landslide | .03219151–.9490517 | .2119140625, .3515625, .5, .66015625 | 1,642,034 / 1,219,329 / 1,034,870 / 867,798 / 653,403 |
| Combined | .05025167–.99190944 | .28515625, .4462890625, .609375, .7802734375 | 1,072,123 / 1,210,540 / 1,198,115 / 1,118,201 / 818,455 |

### Notebook 08 directed roads

V1 line coordinates in EPSG:4326 were projected to EPSG:32644. Exact road–raster intersections with positive length contribute to traversal. Each hazard takes its maximum over valid portions. Combined susceptibility takes the higher maximum. Coverage uses valid divided by projected length, capped at one.

| Coverage | Directed edges | Interpretation |
|---|---:|---|
| Full | 594,559 | Entire assessed edge covered |
| Partial | 484 | Scores describe only valid portions |
| Unknown | 4,034 | Zero valid length and three null scores |

595,043 edges (99.3266%) had scores. Of 17,447,089.127 projected directed metres, 17,233,182.468 were valid (98.7740%), 182,005.692 unknown inside and 31,900.968 outside. Reverse directions count separately. All score ranges, maximum fusion, nulls and length balances passed publication checks. A measured zero length is meaningful. Missing susceptibility must remain null.

### Publication trail

- Under `models/original_research/`, `flood/step_13_15_2_seed42` and `landslide/step_14_2_seed42` contain model.joblib, outer_folds.csv, spatial_cv_fold_metrics.csv, selected_spatial_cv_predictions.csv and reproducibility.json.
- Under `outputs/original_research/susceptibility/step_15_final_seed42/`, flood, landslide and multi_hazard each have _continuous.tif and _classified.tif products. Notebook 07 records training inputs including the flood fold-metrics digest omitted from its training manifest.
- `data/component2/c2_sabaragamuwa_roads_v1.geojson` feeds `outputs/original_research/road_hazard_assessment/component02_v1/` containing road_susceptibility_v1.gpkg, component03_road_susceptibility_v1.csv and reproducibility.json. The manifest links the network, boundary, mapping manifest and continuous rasters. Full release SHA-256 values appear in the guide.
- The installation-specific 65-file snapshot remained `72b03bf7d73ac4f3df3685c089b2af83ebcc54cdb003a0bac5e00f796a8c3ffb`. Thirty-five originals matched backup records. The intermediate flood presence GeoPackage lacks a downstream digest, though its IDs, coordinates and source records reconcile.
- Saved outputs showed no cell errors. Irregular execution counters and retained publication messages alongside disabled exports preclude a clean replay claim. Stage 08's generic saved-evidence warning reflects a reader that checks payloads without establishing publication linkage. Its table shows only 46 digest characters. Separate checks matched names, sizes, prefixes and full release hashes against the manifest and prior record.

## Backend verification · 1, 1A, 2A and 4

The corrected suite checked the exact method and path set and exercised all 21 operations. The original count omitted the root from its total. No route addition explains the difference.

| Method | Paths | Verified result |
|---|---|---|
| GET | `/`, `/health`, `/validation/summary` | Running message, status ok and ready true, 6/6 |
| GET | `/models/flood`, `/models/landslide`, `/features/flood`, `/features/landslide` | Families, fold statistics, predictor order and native importance agreed |
| GET | `/research/stages`, `/research/stages/{stage_id}`, `/research/evidence/{evidence_id}` | Eight stages and 43 readable items |
| GET | `/hazards/metadata`, `/hazards/study-area`, `/hazards/tiles/{layer}/{z}/{x}/{y}.png`, `/hazards/location` | Native grid and transformed boundary agreed. Three repeatable RGBA layers. Valid scores and three nulls for both unknown_in_study and outside_study |
| GET | `/roads/summary`, `/roads/example`, `/roads/network/metadata` | Publication totals, coverage examples, V1 identity, CRS and digest matched |
| GET | `/roads/network/bbox`, `/roads/network/nearby`, `/roads/network/detail` | 147 viewport features, 45 results within 150 m and exact directed lookup in guide cases |
| POST | `/roads/assess` | Live scores, coverage, provenance, diagnostics and Notebook 08 comparison agreed |

**Six passing readiness checks** covered flood model and primary outer folds, landslide model and primary outer folds, V1 road bundle and coverage, maps and V1 mapping provenance, authoritative boundary with native grids and live V1 network, and saved research evidence.

**Corrections verified.** The former four-check response could stay ready with a missing boundary. Missing or corrupt boundary fixtures now failed readiness while liveness remained healthy. Missing model, network or notebook and inconsistent mapping fixtures also failed readiness. A changed boundary signature during assessment produced 503 and a clean retry succeeded. The exact 0.05° floating-point rejection was corrected and retested on both axes. A real disconnect now stopped traversal at a cooperative checkpoint while another request completed. Shared initialization and individual native operations may finish before cancellation takes effect.

**Limits and errors.** Viewports allow 0.05° per axis, up to 1,500 features and 6,000 indexed candidates. Excess returns zoom_in. Nearby accepts (0, 500] m, default 75 m, up to 100 results. Dense searches return narrow_search. Invalid coordinates, tile zoom, bounds, limits, empty IDs and missing or unsupported POST versions returned 422. Nonexistent directed IDs returned 404. Unavailable dependencies produced 503 on affected operations.

**Representative live assessment.** Three longest roads per class plus two additional records with outside length above 0.01 m yielded three full, four partial and four unknown cases. All 11 matched Notebook 08 and independent cell intersections, including maxima, nulls, visited, valid and masked counts. Projected, valid, unknown and outside lengths agreed within 1e-6 m + 1e-10 × projected length. Stage 4 also matched four live cases. Neither sample establishes exhaustive recalculation of network maxima.

**Regression and timing.** Five unit and twelve integration tests passed in 20.967 s and again in 21.350 s with no failures, errors or skips. Local HTTP timings from 1A include response reads. Different cache states and small samples preclude a production latency guarantee.

| Measurement | Milliseconds |
|---|---:|
| First / repeat readiness, separate process | 13,617.83 / 29.27 |
| Health | 19.25 |
| Initial / cached road summary | 8,108.04 / 3.86 |
| First / warm live assessment | 3,152.96 / 17.87–35.11 |
| Viewport / nearby | 14.61 / 11.00 |
| 18 sequential requests, wall / median / p95 | 511 / 29.61 / 36.73 |
| 18 requests with four workers, wall / median / p95 | 365 / 65.69 / 147.33 |

Concurrent IDs remained isolated. Cold validation should be allowed sufficient time.

## Browser and runtime verification · 2 through 2B

Windows headless Chrome 159.0.8154.59 used real local responses and normal CORS enforcement. Isolated delays and faults exercised recovery. The corrected build passed the following checks.

| Page | Recorded behavior |
|---|---|
| Home | V1, study area, navigation, published combined preview and safety wording displayed |
| Interactive Hazard Map | Flood, landslide and combined tiles, zoom, opacity, click and native location assessment worked. Masked and exterior points displayed distinct unavailable states |
| Road Assessment | Automatic viewport loading from zoom 16, click and nearby selection without ID entry, live results and published comparison worked. Four browser cases included opposite arrows about 180° apart |
| About the System | Ten outer-mean metrics matched at three decimals. Separate model scales displayed all 22 native values. Eight stages exposed 29 tables and 14 figures |

**Resolved browser findings.** Preview port 4173 initially failed CORS. Both localhost and 127.0.0.1 on 5173 and 4173 passed preflight after correction, while localhost:4199 remained rejected. Missing importance panels and malformed catalogue and loading text were corrected. Stage 08 tables now scroll within their containers.

| CSS viewport | Document width before → after (px) | Items passed | Importance values passed |
|---|---:|---:|---:|
| 1440 × 900 | 1425 → 1425 | 43/43 | 22/22 |
| 1366 × 768 | 1351 → 1351 | 43/43 | 22/22 |
| 768 × 1024 | 981 → 753 | 43/43 | 22/22 |
| 393 × 852 | 763 → 378 | 43/43 | 22/22 |
| 360 × 800 | 763 → 345 | 43/43 | 22/22 |

All 215 item–viewport checks passed without page overflow. Enlarging, closing and local scrolling worked. Rapid layer switches retained only the last layer. Delayed location, nearby and viewport responses could not overwrite newer results. Switching roads triggered cancellation at the backend and navigation cleared pending results. The exact 0.05° Leaflet boundary remains unverified in-browser despite the passing backend test.

**Standard runtime closure.** Stage 2A exercised corrected IPv6 while the old IPv4 process still returned four checks. In 2B the owner-approved replacement of verified PID 28360 resolved this condition. The recorded backend PID 33568 at http://127.0.0.1:8000 returned health ok and ready true with six passes in 13,690 ms for readiness. Development on 5173 and preview on 4173 used that default API without overrides. Both passed all four pages, layers, point and partial road assessment, metrics, importance and Stage 08 evidence with no unexpected console or network failures. Stage 4 reconfirmed health and six checks. These are historical observations.

## Owner manual browser record · 2C

All six checks were performed by the owner in the standard local application. The values below transcribe visual observations. Independent numerical checks are documented separately in 1A, 3 and 4. No independent recalculation of these exact manual selections is claimed here.

| Test | Status | Owner observation |
|---|---|---|
| 01 Home | PASS | Title, study area, navigation, published preview, V1 and safety disclaimer visible |
| 02 Interactive Hazard Map | PASS | Flood layer loaded and selection populated coordinates. Valid 30 × 30 m cell at row 1300, column 687 displayed flood 0.5280, landslide 0.4873 and combined 0.5280 |
| 03 Road Assessment | PASS | Zoom loaded roads automatically. Malwatte Road selected without typing an ID. Directed highlight and arrow visible for `C2_4793206963_5267390582_0` |
| 04 Feature Importance | PASS | Both models showed metrics and 11 predictors each with their respective methods |
| 05 Mobile Research Evidence | PASS | Stage 08 Verified V1 publication table scrolled horizontally inside its container |
| 06 Backend Readiness | PASS | Six passes, 599,077 directed edges, 99.33% scored and 98.77% valid length |

Malwatte Road displayed flood 0.7076, landslide 0.1800 and combined 0.7076. Geodesic length was 48.329 m. Projected and valid lengths were both 48.312 m with 100% coverage. Both intersected cells were valid and zero were masked.

## Integration decision and remaining limits · 4

**Component 02 V1.** The complete source-to-publication join found zero unmatched or duplicate road IDs and zero duplicate directed triples. All ordered coordinates and identities agreed. All 16 CSV fields matched the GeoPackage with null-aware comparison. The delivery has 297,581 endpoint nodes, 299,050 reverse pairs and 977 single edges. Endpoint-only geometries limit road curvature fidelity.

**Component 03.** Preserve string IDs and ordered source, target and edge_key. Use exact road_id for detail and send road_id with dataset_version `v1` for live POST assessment. Check network version and publication digest before joining. Missing keys are integration errors. Matched unknown scores remain null. The receiving team must define partial and unknown treatment, warnings, fallback and access policy.

**Operational limits.** Component 02 flags 8,688 edges outside the largest weak component, 515,351 with unknown vehicle access and 885 excluded by filter, including 839 fully scored. Susceptibility cannot authorize access. Directed reachability and actual consumer behavior remain unverified. No routing policy or deployment approval follows from this handoff.

**Future V2.** Require a versioned source, checksum, schema, CRS and change map. Compare ordered identities and complete geometries, track additions, removals, splits, merges and reversals, and reassess changed or uncertain edges. Preserve V1, publish separately, recheck access and connectivity, update version validation, rerun the full join and invalidate stale caches and selections before joint acceptance.

**Final disposition — PASS WITH WARNINGS.** Scientific uncertainties constrain interpretation. Operational gaps constrain deployment and downstream use. The original blocking software findings were corrected and retested within local V1 scope. No outstanding blocker was identified for that scope. This document is the sole change for STEP 17.4.5.5. Further work awaits manual approval.
