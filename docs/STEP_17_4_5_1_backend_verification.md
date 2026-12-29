# STEP 17.4.5.1 — Component 01 final backend verification

21 December 2026 · Local Windows working tree at HEAD 6064a3a · Component 02 V1

**Verdict — Conditional readiness.** The current publication supports local use and representative live assessment. Withhold unconditional backend sign-off. Validation can claim readiness when a required boundary is missing. The viewport limit also rejects some legal widths. Client disconnects leave active calculations running. No automated backend regression suite was found.

These scores describe relative susceptibility. They do not establish event probabilities, road closures or safe routes.

## Scope and execution

The working tree included existing modified and untracked backend files. HEAD alone cannot reproduce this run. Used local Python 3.13.7, four fresh single-process Uvicorn runs with the existing backend.main.app on ephemeral IPv4 loopback ports, and real HTTP requests. The application used local published files. No training, notebook execution, output regeneration, frontend changes, staging, commits or pushes. File access required elevated reads because the sandbox denied publication directories. The apparent missing mapping manifest in restricted Git status was present and verified with that access.

Commands included `git status --short --branch`, `git rev-parse --short HEAD`, `git check-ignore -v AGENTS.md` (local exclude line 7), `git diff --cached --name-only` (empty), `.\.venv\Scripts\python.exe -B -m unittest discover -s backend` (0 tests), and `.\.venv\Scripts\python.exe -B -m pytest --version` (No module named pytest). Each verification script ran with `.\.venv\Scripts\python.exe -B -u $file` from the workspace root. Scripts in the user TEMP directory, in run order, were

- c01_2697080b-8009-4234-9255-82bb55419ff9.py — endpoint matrix, metrics, load and integrity
- c01_fbc9c30d-7a65-4454-8eb7-0667e34c0708.py — model source hashes, independent intersections, limits and faults
- c01_55cc1063-2cf8-46c4-a4c1-f5e5753fee9f.py — full cross-file comparison, disconnect and readiness reproduction
- c01_222185ec-dfa0-4959-a50c-b4ad9a1371c0.py — change during live calculation and recovery

Temporary fixture directories were scoped to the test processes. Only this report was added to the repository working tree. No application or published artifact was edited. The scripts are temporary verification aids, not installed regression tests.

## Endpoint matrix

All 20 OpenAPI operations returned HTTP 200 for valid requests. All use GET except POST /roads/assess. Status below evaluates the specified behavior. Times are local client elapsed milliseconds, including response reads, from the first run unless qualified.

| Endpoint | Expected | Actual | Status |
|---|---|---|---|
| / and /health | Service message and ok | Running, status ok, 131.37 and 4.62 ms | PASS |
| /openapi.json, /docs, /docs/oauth2-redirect, /redoc | Schema and documentation responses | 20 operations, all four HTTP 200 | PASS |
| /research/stages and /research/stages/{stage_id} | Catalogue and stages 01–08 available | All responded, stage requests 2.20–14.07 ms | PASS |
| /research/evidence/{evidence_id} | Nonempty table rows or PNG signature for each catalogue selector | 43 items across eight stages, counts 4/5/4/5/6/6/7/6 | PASS |
| /models/flood and /models/landslide | Match published selection, folds and metrics | 30 and 28 fold rows reconciled, 62.45 and 78.99 ms | PASS |
| /features/flood and /features/landslide | Match ordered native estimator importances | All 11 each, first requests 10558.03 and 1158.30 ms | PASS |
| /hazards/metadata | Match published native grid and mask | 1079.58 ms, grid below | PASS |
| /hazards/study-area | Valid geometry equal to projected source transformed to WGS84 | Topological equality, 32.20 ms | PASS |
| /hazards/tiles/{layer}/{z}/{x}/{y}.png | Nonempty 256×256 RGBA, stable cache and transparent exterior | All three layers at 10/741/492 returned identical repeat bytes, MISS then HIT. Flood 8/0/0 transparent | PASS |
| /hazards/location | Native data or explicit nulls by domain | Three expected statuses and values below | PASS |
| /roads/summary | Validate full CSV, reconcile counts and lengths | 599,077 edges, 8162.90 ms | PASS |
| /roads/example | Correct class and score availability | Full, partial and unknown matched, 5.49–23.58 ms | PASS |
| /roads/network/metadata | V1, directed count, CRS, limits, publication hash | Matched, 730.76 ms | PASS |
| /roads/network/bbox | Returned geometries intersect viewport | 147 intersected 80.2086326–80.2146326 E, 7.2390527–7.2450527 N, 43.97 ms | PASS |
| /roads/network/nearby | Sorted distances within radius | 45 within reported 150 m of 80.2116326 E, 7.2420527 N, 17.32 ms | PASS |
| /roads/network/detail | Exact directed identity and published fields | Nine matched, first 978.74 ms, subsequent 6.40–24.66 ms | PASS |
| POST /roads/assess | Recompute and agree with Notebook 08 | 11 directed IDs matched, independent geometry checks below | PASS |
| /validation/summary | Intact baseline passes all four declared checks | ready true, 4/4, 130.77 ms after loading publications | PASS |

## Models and spatial artifacts

**PASS** — Both selections used Terrain + HAND, 11 predictors, seed 42, 5,000 m blocks, 500 m guard and three inner folds. Flood used 2,000 rows and five outer folds with polygon purge. Landslide used 154 rows and four outer folds. Recomputed every returned configuration's mean and sample SD from primary fold CSVs, within 1e-12. The backend checked selected statistics against manifests and fold assignments against cohort size. These are exploratory spatial CV results on development data.

| Selected model | Accuracy | Precision | Recall | F1 | ROC AUC |
|---|---:|---:|---:|---:|---:|
| Flood LightGBM | .7200 ± .0224 | .7545 ± .0159 | .6520 ± .0556 | .6986 ± .0346 | .7778 ± .0120 |
| Landslide Random Forest | .7526 ± .0577 | .7490 ± .0795 | .7648 ± .0727 | .7543 ± .0606 | .7796 ± .0601 |

**PASS** — Flood leading split counts were Aspect 490, Elevation 421, HAND_m 388. Landslide leading impurity contributions were TRI .160674, Elevation .147941, Slope .147138. Units differ between estimators.

**PASS** — All three continuous Float32 rasters shared EPSG:32644, 2978 × 4311, 30 m, origin (405444.9323, 817720.658), NoData −9999 and 5,417,434 valid cells. The fused raster equalled the cellwise maximum across the valid domain. Flood range .018886–.991909, landslide .032192–.949052, fused .050252–.991909. Classified files passed digest and size checks. Independent class-by-class reconstruction was NOT TESTED.

| Longitude, latitude | Expected from boundary and raster | Actual flood / landslide / fused | Status |
|---|---|---|---|
| 80.65164185288731, 6.709289142140273 | Valid native cell | valid · .069617 / .335713 / .335713 · 32.35 ms | PASS |
| 80.82110790353377, 6.4759915390478575 | Interior masked cell | unknown_in_study · null / null / null · 17.66 ms | PASS |
| 0, 0 | Outside boundary | outside_study · null / null / null · 5.06 ms | PASS |

## V1 publication versus live traversal

**PASS — exhaustive publication comparison.** Read the GeoPackage using immutable read-only SQLite. PRAGMA quick_check returned ok. Compared all 16 handoff fields in FID order against CSV chunks with round-trip floats and string identifiers. All 599,077 rows matched exactly. Zero duplicate (source, target, edge_key) tuples. The backend also checked unique road IDs, valid fractions, length conservation, score ranges and maximum fusion across the CSV. Geometry uses EPSG:4326 and distance/scoring uses EPSG:32644.

| Class | Rows | Non-null values per score field |
|---|---:|---:|
| Full | 594,559 | 594,559 |
| Partial | 484 | 484 |
| Unknown | 4,034 | 0 |

595,043 scored edges (99.3266%). Projected directed length 17,447,089.127 m, valid 17,233,182.468 m (98.7740%), unknown inside 182,005.692 m and outside 31,900.968 m. Directed lengths include reverse edges. Unknown susceptibility stayed null throughout both publications and all tested API representations. Zero valid length or zero coverage fraction is legitimate.

**PASS — representative live sample only.** Selected three longest directed records per class plus the longest partial and unknown records with over 0.01 m outside. Reverse pairs reduce geographic diversity. Compared live scores exactly with the published reference and independently intersected projected lines with study geometry and individual native cell boxes using Shapely. Verified maxima, unique cell counts, valid cells and lengths with the published tolerance of 1e-6 m + 1e-10 × projected length. The API also compared fractions with length tolerance divided by projected length. Rounded display below. Combined equals the larger known score, or null for unknown.

| Directed road ID | Class | Valid / unknown inside / outside m | Valid / visited cells | Flood / landslide | Status |
|---|---|---|---|---|---|
| C2_3484230373_3484230294_0 | Full | 3658.296 / 0 / 0 | 173/173 | .827569 / .272039 | PASS |
| C2_3484230294_3484230373_0 | Full | 3658.296 / 0 / 0 | 173/173 | .827569 / .272039 | PASS |
| C2_3620124529_3620124564_0 | Full | 1656.087 / 0 / 0 | 77/77 | .857585 / .245833 | PASS |
| C2_-141256193133730630_912270527_0 | Partial | 567.319 / 57.151 / 0 | 25/27 | .608869 / .328403 | PASS |
| C2_912270527_-141256193133730630_0 | Partial | 567.319 / 57.151 / 0 | 25/27 | .608869 / .328403 | PASS |
| C2_6128781017_6128780994_0 | Partial | 413.044 / 99.954 / 0 | 15/19 | .820429 / .250294 | PASS |
| C2_2081182847_2081182883_0 | Unknown | 0 / 728.353 / 0 | 0/34 | null / null | PASS |
| C2_2081182883_2081182847_0 | Unknown | 0 / 728.353 / 0 | 0/34 | null / null | PASS |
| C2_5108816880_5108816881_0 | Unknown | 0 / 722.671 / 0 | 0/34 | null / null | PASS |
| C2_3464794582_1140291182_0 | Partial | 77.669 / 21.695 / 307.168 | 5/6 | .597297 / .245455 | PASS |
| C2_1140291669_5071558074_0 | Unknown | 0 / 0 / 435.650 | 0/0 | null / null | PASS |

The extra partial case had a valid fraction of 0.1910533644. Its three exact maxima matched the independent cell reads and publication. The displayed values for this edge come from a separate read-only SQLite lookup by road ID.

## Integrity and provenance

**PASS** — SHA-256 matched 18 flood and 26 landslide source entries plus each estimator and fold assignment. Four landslide artifact entries also matched, overlapping the estimator and folds. Map inputs and outputs matched 50 entries, road inputs and outputs eight. The initial generic hash check found no flood entries because it looked for input_sha256. A second run used source_sha256 for both models. Mapping references matched both model files and manifests. Road provenance matched the map manifest, mask, boundary, continuous layers, scoring CRS and kernel tolerances.

| File or publication manifest | Observed SHA-256 |
|---|---|
| Flood step_13_15_2_seed42 | 2861d23d99fdfb3d0c132498ad43418f84919181a2e5a3fe44ec69b03ca65a98 |
| Landslide step_14_2_seed42 | 42fa4f7c9e1b7491ee558b13d308ce72bc27e055b2abb73fa43ba1e1fbdaf33a |
| Mapping step_15_final_seed42 | b4d6d3ce696ab0a7b882aa23eb427d7618271320d814b57fc0a762fa3602472d |
| Roads component02_v1 | 01bd698c1260131852c08f8494eca18e5b24ca25f8851ba2d191deff2704b981 |
| road_susceptibility_v1.gpkg | 114c4c989a332850776b7136e7f45d420bbca55e8a536450d161f3e65ebaa32e |

**NOT TESTED — independent flood metric-file digest verification.** The flood model manifest lacks an artifact_sha256 entry for spatial_cv_fold_metrics.csv. Observed SHA-256 edabbacd6cdabf16ebc8159eb6bd27ee5ba69210bfce764ab113284fdd67e861. The backend checks the selected statistics but lacks a file digest check for that CSV. Manifest consistency does not establish independent authenticity.

## Negative cases and operational findings

| Check | Expected | Actual | Status |
|---|---|---|---|
| Bad longitude, NaN longitude, invalid tile layer, zoom 7 or x=256 at z=8, invalid coverage | 422 | All 422 | PASS |
| Missing evidence, stage, road detail and live road ID | 404 | All 404 | PASS |
| Empty detail ID, whitespace assessment ID, missing version, v2 | 422 | All 422 | PASS |
| Reversed bbox, limits 1501 and 101, radii 0 and 501 m | 422 | All 422 | PASS |
| Far nearby query at 500 m, oversized viewport, limit 1 in populated areas | Empty, zoom_in or narrow_search as appropriate | All expected signals, no misleading truncated sets | PASS |
| Exact advertised 0.05° viewport width | Allowed at low density | 2 of 10 narrow test boxes returned zoom_in due to floating-point subtraction | FAIL |
| Missing flood bundle, road summary bundle or network bundle | 503 | Model, summary, network metadata and live assessment returned 503 | PASS |
| Missing boundary or wrong boundary digest | Refuse affected data | Missing boundary returned 503 for metadata, tile, location and live assessment. Wrong digest returned 503 for metadata | PASS |
| Validation with missing flood model | ready false | HTTP 200, ready false, 2/4 | PASS |
| Validation with missing study boundary | Readiness should reflect unavailable live functions | HTTP 200, ready true, 4/4 twice despite affected endpoints returning 503 | FAIL |
| Mid-request change | Reject stale calculation and recover | Simulated boundary stamp changed after calculation, HTTP 503 then 200 after restoration | PASS |
| Client disconnect after calculation starts | Stop unneeded work | Calculation finished after disconnect, including a controlled 200 ms pause. Health remained responsive | FAIL |
| Concurrent assessments | Correct directed ID, class and publication comparison | All 18 four-worker responses matched, no cross-request mix-up | PASS |

Faults used temporary paths and process-local overrides only. A first attempt at stale-input testing added an extra signature and failed before calculation. The corrected test changed a temporary file during calculation and supplied its changed stamp for the boundary check. The 503 message referred generically to published roads, obscuring the actual changed input.

**Readiness gap.** The four checks in backend/main.py verify publications and references but omit the active boundary dependency checked by backend/hazard_map.py. Treat /health as liveness only. A readiness consumer should also probe /hazards/metadata pending correction.

**Viewport reproduction.** With south 7.20 and north 7.20001, west/east 80.20/80.25 returned ok with 18 features. 80.21/80.26 and 80.24/80.29 returned zoom_in. The direct comparison in backend/road_network.py sees 0.05000000000001137 for the latter widths.

## Performance and remaining verification

**PASS for bounded local operation.** No latency target was supplied. Import through server startup took 1.831–2.291 s. First assessment before road and map initialization took 2.05–2.88 s. Warm assessments on the original nine cases took 14.33–51.35 ms in the first pass. A fresh process served repeat flood importance in 7.23–7.51 ms and landslide in 4.95–14.44 ms. Warm road summary took 5.86 ms. Tile misses took 79.37–111.95 ms and cache hits 4.35–5.16 ms. Cold summary, validation and model imports can take several seconds. The slowest observed first feature response was 10.56 s.

| Warm load | Requests | Wall ms | Median ms | p95 ms | Max ms |
|---|---:|---:|---:|---:|---:|
| Sequential | 18 | 574 | 31.91 | 50.69 | 60.16 |
| Four workers | 18 | 387 | 75.09 | 142.88 | 153.58 |

**NOT TESTED** — Existing regression suite execution beyond discovery, exhaustive live retraversal of 599,077 edges, independent enumeration of all spatial search matches, forced 6,000-candidate overflow, exact grid-line and corner ownership fixtures, frontend stale-result suppression, browser rendering, sustained production load and multi-process deployments. The Python test search and backend unittest discovery found no runnable project tests. No dependency installation was performed.

Priority regression cases are missing-boundary readiness, decimal viewport limits, disconnect handling, stale stamp rejection and recovery, directed reverse pairs, outside-only and masked nulls, exact grid boundaries, model metric integrity and candidate overflow. No fixes were implemented. Work stops at STEP 17.4.5.1.
