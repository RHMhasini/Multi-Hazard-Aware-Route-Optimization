# STEP 17.4.5.1A — Backend corrections and regression

21 December 2026 · Component 01 · Component 02 road publication V1 · Local Windows working tree

**PASS for the requested local backend scope.** All six readiness checks passed on the intact publication. All 17 regression tests passed. Cooperative cancellation was verified during raster traversal. Full preemption, browser behavior and production capacity are outside this verdict.

## Reproduction and correction

Read the [previous verification](STEP_17_4_5_1_backend_verification.md) and inspected its four temporary Python harnesses. Before editing, reran the original reproduction script with the local environment and actual Uvicorn requests. It also reconfirmed exact CSV/GeoPackage agreement on all 599,077 published rows. This was a tabular comparison only.

| Check | Before editing | Final result |
|---|---|---|
| Missing authoritative boundary | FAIL. Live assessment and location returned 503 while validation reported ready true. | PASS. Missing and corrupt boundary fixtures both returned ready false. Hazard metadata and assessment returned 503. Liveness remained ok and readiness recovered after restoration. |
| Legal viewport widths | FAIL. Two of ten 0.05° boxes returned zoom_in. Widths 80.21–80.26 and 80.24–80.29 rounded to 0.05000000000001137. | PASS. Both original cases and a 7.10–7.15 latitude case returned ok. Above-limit controls returned zoom_in. |
| Client disconnect | FAIL. Closing a real socket during a paused calculation still allowed it to finish. | PASS for cooperative cancellation. A real socket close at the first cell stopped traversal. A second live request completed while the first was paused. Health remained ok. |
| Regression coverage | NOT TESTED in the previous stage because discovery found zero tests. | PASS. Five unit and twelve integration tests, zero failures, errors or skips. |

### Readiness and integrity

The original four checks verified publication files and some cross-references without opening the authoritative boundary through the active map service. The new validation path runs the actual map loader, checks the native grids and boundary hash, verifies the live V1 GeoPackage schema, index, directed IDs and map-to-road provenance, and checks the selected saved evidence. Model checks include native estimator loading and feature ordering. The two extra checks bring the total to six. Missing dependencies, failed integrity checks and loader exceptions prevent a positive verdict.

GET /health remains a liveness check. GET /validation/summary returns HTTP 200 with ready, passed, total, checks and scope. Consumers must examine ready. Each check retains check, status and optional detail. Source material used only for training is outside runtime readiness. A missing or unreadable catalogue at module import can prevent startup entirely.

The readers share a bounded digest cache keyed by path, size, modification and creation/change timestamps in nanoseconds, and file identity. Each new digest is checked against the post-read file signature. The existing publication guards remain in place. First fresh-process readiness yielded 14 checksum hits and 18 misses. The second yielded 25 hits and 18 misses cumulatively. A signature-preserving replacement or coordinated alteration of files and trusted manifests is outside these local integrity guarantees. Simultaneous first reads can duplicate work.

### Viewport and cancellation

The direct floating-point span comparison now allows one unit in the last place at the larger endpoint magnitude or the span limit, whichever is larger. At longitude 80° this is approximately 1.42e-14°. The 0.05° policy, 1,500 viewport features, 6,000 indexed candidates, 500 m nearby radius and 100 nearby features remain unchanged. Tests exercise below, equal and above cases, negative coordinates, dense responses and a synthetic SQLite index exceeding the candidate budget.

The old synchronous FastAPI handler ran in a worker without observing ASGI disconnects. With FastAPI 0.146.0 and Starlette 1.9.0, the async handler now listens for http.disconnect after validated body consumption. Starlette runs blocking work in its worker pool. A request-local threading event is checked around initialization, before and after clipping and calculation, and at traversed in-grid mask reads. The watcher is cleaned up on exit. Cancellation unwinds resource contexts. The internal 499 exception was observed at the checkpoint. A disconnected client cannot receive that response.

The test pauses only the first mask lookup, lets another real assessment complete, then closes the first TCP socket. The production listener must signal the worker for the test to pass. No thread is killed. Shared initialization, lock waits, an individual native geometry operation, raster read, hashing and kernel work between checkpoints may run to completion. Proxy buffering can delay disconnect delivery. No guarantee of immediate or universal cancellation is made.

### Flood metrics provenance

**PASS for linkage to an existing digest.** The flood training publication in models/original_research/flood/step_13_15_2_seed42 has model and fold-assignment digests and selected CV statistics. Its reproducibility.json lacks a dedicated artifact_sha256 entry for spatial_cv_fold_metrics.csv. The old endpoint checked schema, numeric bounds, fold completeness and selected means and sample SDs. Those checks alone could miss changes to unselected comparisons or changes preserving aggregate statistics.

Notebook 07 recorded the CSV under input_sha256 in outputs/original_research/susceptibility/step_15_final_seed42/reproducibility.json. Its resolved path and actual SHA-256 matched. The digest was identical before and after verification.

`edabbacd6cdabf16ebc8159eb6bd27ee5ba69210bfce764ab113284fdd67e861`

Both model services now require their matching mapping-manifest entry and verify the referenced model and training manifest. The landslide training digest remains checked too. A temporary mismatched mapping entry caused HTTP 503 for the flood model and a failed readiness verdict. This adds a runtime dependency on the mapping record for model responses. The mapping record establishes the bytes consumed at mapping time. It cannot independently prove the file's original state before that publication. For a future approved training publication, record the fold CSV digest directly at export. No finalized record was edited.

## Verification coverage

The earlier report counted 20 operations. The original and current OpenAPI listings contain **21 operations including GET /**. No route was added. The suite checks the exact method and path set and sends real requests to all 21. All entries below passed.

| Operations | Expected and observed |
|---|---|
| GET /, /health, /validation/summary | Running message, liveness ok, intact readiness 6/6 and failed readiness under isolated faults |
| GET /models/flood, /models/landslide, /features/flood, /features/landslide | Published family and predictor order, all 58 primary fold rows reconciled by configuration, five metric means and sample SDs within 1e-12, all 22 ordered native importances matched |
| GET /research/stages, /research/stages/{stage_id}, /research/evidence/{evidence_id} | Eight stages and 43 selected outputs served as tables or readable PNGs |
| GET /hazards/metadata, /hazards/study-area, /hazards/tiles/{layer}/{z}/{x}/{y}.png, /hazards/location | CRS and affine matched, boundary equal to transformed source, three repeatable nonempty RGBA tiles, native valid values and explicit nulls for unknown and outside locations |
| GET /roads/summary, /roads/example, /roads/network/metadata | V1 directed count and class totals matched, unknown example scores null |
| GET /roads/network/bbox, /roads/network/nearby, /roads/network/detail | Intersecting features, ordered reported distances within 150 m, overflow signals and exact directed identities |
| POST /roads/assess | All 11 representative results matched published assessments, independent intersections and score maxima. Concurrent IDs remained isolated. A simulated changed boundary signature after calculation caused 503, then a clean retry succeeded. |

**PASS for representative live assessment.** The original selection rule takes the three longest records in each class plus the longest partial and unknown records with over 0.01 m outside. This yields three full, four partial and four unknown directed edges including reverse pairs. The original report lists their IDs. GeoPackage references and HTTP details agreed. Exact flood, landslide and combined scores matched. Unknown scores remained null. Projected, valid, unknown and outside lengths matched independent Shapely cell-box intersections and published lengths within 1e-6 m + 1e-10 × projected length. Fractions matched within that tolerance divided by projected length. Unique visited, valid and masked cell counts matched. No change to the Notebook 08 kernel or scoring method.

**PASS for negative controls.** Invalid coordinates, tile zoom, reversed bounds, excessive limits, empty IDs, missing version and v2 returned 422. Unknown road details and assessments returned 404. Temporary missing model, network and notebook paths, missing or corrupted boundary, and an inconsistent mapping record failed readiness. Failure-case warnings during the test run are expected. The original publications were never used as writable fixtures.

**PASS for API contract compatibility.** Reviewed App.jsx, HazardMap.jsx and RoadAssessment.jsx consumers against returned JSON and OpenAPI. The validation component iterates checks without assuming a count. The assessment request still takes road_id and dataset_version. Directed properties, live and published results, diagnostics, comparison and timing fields remain available. No frontend edits. Browser rendering and end-to-end frontend cancellation were NOT TESTED.

## Running the tests

From the workspace root with the existing local environment, use PowerShell. Integration requires read access to the V1 publications, mapping and training files, notebooks and external authoritative boundary. It opens a temporary loopback port and closes it after the suite. Run against the local trusted model publications only.

```powershell
# Reproduction before correction only
.\.venv\Scripts\python.exe -B -u "$env:TEMP\c01_55cc1063-2cf8-46c4-a4c1-f5e5753fee9f.py"

# Permanent suites
.\.venv\Scripts\python.exe -B -m unittest discover -s backend/tests -p test_unit.py -v
.\.venv\Scripts\python.exe -B -m unittest discover -s backend/tests -p test_published.py -v
.\.venv\Scripts\python.exe -B -u -m unittest discover -s backend/tests -v
```

The first combined run had one failed assertion because it expected the earlier count of 20. Both route inventories showed 21. The permanent test now compares the exact routes and methods. A stale-input test was added. The separate lightweight run passed 5/5. The final combined command ran **17 tests in 20.967 s with 17 passed, 0 failed, 0 errors and 0 skipped**. The standalone integration command is provided for convenience. The published tests ran as part of combined discovery. No dependency was installed.

## Local performance

Elapsed HTTP milliseconds including response reads unless specified. Single Uvicorn process on loopback. These are small local samples with different cache states and no formal latency target.

| Measurement | STEP 17.4.5.1 | Final corrective run |
|---|---:|---:|
| Health | 4.62 | 19.25 |
| First flood / landslide importance | 10558 / 1158 | 1698 / 294 |
| Cached flood / landslide importance | 7.23–7.51 / 4.95–14.44 | 7.41 / 3.69 |
| Initial road summary | 8162.90 | 8108.04 |
| Cached road summary | 5.86 | 3.86 |
| First live assessment | 2050–2880 | 3152.96 |
| Warm representative live requests | 14.33–51.35 for first nine | 17.87–35.11 for eleven |
| Tile miss / repeat | 79.37–111.95 / 4.35–5.16 | 94.96–158.30 / 4.02–15.01 |
| Bbox / nearby | 43.97 / 17.32 | 14.61 / 11.00 |
| 18 sequential requests, wall / median / p95 | 574 / 31.91 / 50.69 | 511 / 29.61 / 36.73 |
| 18 requests, four workers, wall / median / p95 | 387 / 75.09 / 142.88 | 365 / 65.69 / 147.33 |
| Validation after loading other assets | 130.77 | 204.19 then 17.46 |

A separate fresh process returned 6/6 in **13,617.83 ms** on first readiness and **29.27 ms** on repeat. Budget for the first full validation when configuring timeouts. Uvicorn startup after imports took 58 ms in the final suite. The original 1.83–2.29 s included imports, so the two startup measurements are not directly comparable. Four-worker p95 and initial assessment increased in this run. These measurements do not establish a sustained performance trend.

## File accounting and limits

Edited existing working files, including previously untracked implementation files

- backend/main.py
- backend/hazard_map.py
- backend/road_network.py
- backend/road_assessment.py

Created

- backend/artifact_hash.py
- backend/tests/__init__.py
- backend/tests/test_unit.py
- backend/tests/test_published.py
- docs/STEP_17_4_5_1A_backend_corrections_and_regression.md

**PASS for publication preservation.** Before edits and after the final tests, Python hashlib calculated SHA-256 for 65 distinct resolved files. The set covered direct files in the two model runs, map and V1 road runs, eight notebooks, the boundary and files listed in source_sha256 or input_sha256. SHA-256 of the sorted JSON path-to-digest dictionary was identical on both passes.

`72b03bf7d73ac4f3df3685c089b2af83ebcc54cdb003a0bac5e00f796a8c3ffb`

The aggregate includes absolute paths and is specific to this installation. No training, research regeneration, frontend edits, staging, commits or pushes. The existing verification report was preserved. No dependency changes.

**NOT TESTED** — Exhaustive live network traversal, sustained multi-process deployment, disconnects through intermediaries, and browser interaction. Results describe relative susceptibility only. The local corrective stage ends here pending manual approval.
