# STEP 17.4.5.4 — Component 02 and Component 03 integration readiness

22 December 2026 · Component 01 · Sabaragamuwa Province · Approved V1 baseline

**PASS — Component 01 V1 handoff readiness.** The actual versioned CSV joined one-to-one to the supplied directed road network. The standard local API returned the current six-check readiness verdict. No blocking Component 01 data mismatch was found. **NOT TESTED — end-to-end group integration.** Component 03 ingestion in its own software, route policy, transport eligibility and V2 acceptance remain external work.

[Component 01 integration guide](COMPONENT_01_INTEGRATION_GUIDE.md) contains the complete field dictionary, required and optional source properties, pinned digests, two tested Python examples, local startup instructions, API constraints, interpretation and migration checklist.

## Scope and method

Read-only verification used the local project interpreter through `.\.venv\Scripts\python.exe -B -u -` with inline checks. Read GeoJSON and CSV in streams, used immutable read-only SQLite for the GeoPackage, compared complete coordinate arrays, and projected batches in memory with PyProj and Shapely to verify length. The ID join used a source dictionary keyed by the exact string road_id, independently of row order. Separate sequential comparisons with GeoPackage FID order tested preservation. No graph reconstruction or repair was performed.

All counts below were checked during this stage. [STEP 17.4.5.3](STEP_17_4_5_3_research_artifact_verification.md) supplied a prior pinned manifest digest and independent map verification. The current check rehashed all six road inputs and both payloads. The road manifest does not list its own digest. Its separately computed SHA-256 matched the previous report.

## Publication inventory — PASS

All paths are relative to `C:\GIS_Work\Multi_Hazard_Susceptibility` unless absolute. Use the exact version token `v1`. The source is `data/component2/c2_sabaragamuwa_roads_v1.geojson`. All three output files are directly under `outputs/original_research/road_hazard_assessment/component02_v1/`.

| File | Bytes | SHA-256 |
|---|---:|---|
| c2_sabaragamuwa_roads_v1.geojson | 735157911 | `30f316b182d570a38d64b70bd7735ae3b4ad240bb3c9ae5da0fca0861af6af9a` |
| road_susceptibility_v1.gpkg | 357044224 | `114c4c989a332850776b7136e7f45d420bbca55e8a536450d161f3e65ebaa32e` |
| component03_road_susceptibility_v1.csv | 154603571 | `8fc87e5d1cf815f4d07d7ae7032a0ba30584f88e836ade5458fde976b91780c0` |
| reproducibility.json | 3733 | `01bd698c1260131852c08f8494eca18e5b24ca25f8851ba2d191deff2704b981` |

All six input hashes matched, including the road source, authoritative boundary, map manifest and three continuous rasters. The approved mapping run is step_15_final_seed42. Native scoring uses EPSG:32644, 30 m, 2,978 × 4,311. Geometry remains EPSG:4326. The guide lists each input digest.

## Component 02 input — PASS with operational warnings

| Check | Actual result | Status |
|---|---|---|
| Version, schema and identity | 599,077 GeoJSON features, 44 uniform property names/types, zero feature-ID or version mismatches. Every road_id followed C2_<source>_<target>_<edge_key> with key “0”. | PASS |
| Node and edge counts | 297,581 distinct endpoint node strings. 599,077 distinct ordered pairs and 599,077 distinct directed triples. No self-loops in this delivery. | PASS |
| Endpoint and geometry consistency | Zero invalid coordinate sequences, first/last endpoint mismatches, or inconsistent coordinates for the same node. Zero invalid projected lines. Every ordered source coordinate sequence equalled its GeoPackage counterpart. | PASS |
| Length | All supplied lengths were positive and matched length_geodesic_m. Minimum 0.088022 m, maximum 3659.727284 m, directed total 17,453,224.294 m. All projected lengths agreed with fresh projection within 0.000001 m. | PASS |
| Direction | 598,100 directed edges with a reverse, forming 299,050 two-member segment groups. Every pair had exchanged endpoints and paired/bidirectional labels. Exactly 977 single/forward segment groups. Zero pairing inconsistencies, zero score/class differences within reverse pairs. | PASS |
| Geometry fidelity | All 599,077 features were endpoint-only lines. The comparison establishes preservation of the delivery. Detailed road curvature and physical positional accuracy were not established. | WARNING |
| Connectivity | Component 02 flags 590,389 edges inside the largest weak component and 8,688 outside. These are inherited attributes. No directed reachability or network topology certification. | WARNING |
| Vehicle access | 82,841 explicit_yes, 515,351 unknown and 885 excluded_by_filter. Of those excluded, 839 have full susceptibility coverage, 8 partial and 38 unknown. Scores must never override transport filters. | WARNING |

Component 02 is responsible for confirming network semantics, eligibility and changes. The geodesic check was a source-value comparison rather than an independent geodesic survey. Stable identity was verified within this delivery only.

## Component 01 output and Component 03 join

| Test | Observed result | Status |
|---|---|---|
| Header and data types | CSV header exactly matched all 16 integration_fields in manifest order. GeoPackage layer road_hazard_v1 has text IDs, version and status, REAL lengths, fraction and scores, plus source attributes and LineString geometry. | PASS |
| Join cardinality | 599,077 source IDs and 599,077 unique CSV IDs, 599,077 matches. No duplicate IDs in either, no CSV-only or source-only identifiers. Both streams exhausted with no remaining GeoPackage rows. | PASS |
| Identity comparison | Zero differences in segment_id, ordered source, target, edge_key, dataset_version or numeric supplied length per exact ID. GeoPackage directed identities also matched. | PASS |
| Handoff fields | Zero differing CSV/GeoPackage records over all 16 fields, including null-aware comparison. CSV blank scores corresponded to SQL NULL. | PASS |
| Coverage mathematics | No invalid length reconciliations, class assignments or fraction discrepancies. Tolerance 1e-6 m plus 1e-10 × projected metres. | PASS |
| Score contract | Zero known scores outside [0,1], zero maximum-fusion mismatches, zero unknown rows with any numeric score. | PASS |
| Consumer examples | Both guide snippets ran against the real release. The file example consumed each ID once and rejected any remaining or inconsistent identity by design. The API example checked exact road identity, version, publication hash and live comparison. | PASS |
| Actual consuming system | No Component 03 code, routing engine or group deployment was run or modified. | NOT TESTED |

The six identifier/version columns are road_id, segment_id, source, target, edge_key and dataset_version. The remaining fields are length_geodesic_m, length_projected_m, valid_in_study_m, unknown_in_study_m, outside_study_m, valid_length_fraction, coverage_status, flood_score, landslide_score and combined_score. Join by version and road_id. Using segment_id would collapse reverse directions.

### Coverage and ranges

- 594,559 full, 484 partial, 4,034 unknown. The 595,043 scored records represent 99.3266% of directed edges.
- 17,447,089.127 m projected total, 17,233,182.468 m valid, 182,005.692 m unknown inside and 31,900.968 m outside. Valid projected coverage is 98.7740%. Totals count both directions where present.
- Observed known score ranges were flood 0.020295–0.986908, landslide 0.040774–0.929478 and combined 0.065001–0.986908.

### Representative joined IDs and live checks — PASS

| Directed road_id | Status | Valid fraction | Flood | Landslide | Combined |
|---|---|---:|---:|---:|---:|
| C2_3484230373_3484230294_0 | full | ≈1 | .827569 | .272039 | .827569 |
| C2_3484230294_3484230373_0 | full | ≈1 | .827569 | .272039 | .827569 |
| C2_-141256193133730630_912270527_0 | partial | .908480 | .608869 | .328403 | .608869 |
| C2_2081182847_2081182883_0 | unknown | 0 | null | null | null |

Four distinct live requests returned the correct directed IDs and comparison.matches true. The partial example traversed 27 grid cells, 25 valid and two masked. All live minus published length/fraction differences for that example were zero. These representative requests complement the full publication join. **NOT TESTED** — exhaustive live raster reassessment of every edge.

## Corrected local API verification

Real requests to http://127.0.0.1:8000 used the existing service. No process restart or endpoint change.

| Operation | Actual result | Status |
|---|---|---|
| GET /health and /validation/summary | HTTP 200, status ok, ready true and 6/6 checks passed | PASS |
| GET /hazards/metadata and /hazards/location | Correct map run and grid. Valid cell 2536/1868 returned flood .069617, landslide and combined .335713. Masked cell 3396/2492 returned unknown_in_study. (0,0) returned outside_study. Both unavailable cases had three nulls. | PASS |
| GET /roads/network/metadata | v1, 599,077, available true, expected GeoPackage digest, geometry EPSG:4326 and distance EPSG:32644 | PASS |
| GET /roads/network/bbox | Guide example returned 147 features. A one-degree span returned zoom_in with zero features. | PASS |
| GET /roads/network/nearby | 150 m search returned 45. 500 m at the same point returned narrow_search with zero. At (0,0) the response was ok with zero. | PASS |
| GET /roads/network/detail and POST /roads/assess | Exact partial edge returned published_notebook_08 and the expected identity. Four distinct live cases matched as above. | PASS |
| Invalid requests | Missing ID value “missing” returned 404 for detail and assessment. Longitude 181, radius 501 m, missing POST version and v2 POST version returned 422. | PASS |
| OPTIONS /roads/assess | All four allowed loopback origins on 5173/4173 returned 200 and the matching origin. localhost:4199 returned 400. | PASS |
| Missing publication | Existing 503 behavior is documented from code and earlier regression. No failure simulation against active files in this stage. | NOT TESTED |

## Interpretation, dependencies and migration

**WARNING — downstream policy required.** Relative modelled susceptibility is not a calibrated probability or evidence of a closure, emergency vehicle access or safe passage. Road scores are maxima over valid portions only. Unknown means zero assessed length and null scores. Missing join keys are data errors. Component 03 must decide how to handle uncertain and partial coverage, penalties or exclusions, operational restrictions, fallback behavior and user-facing warnings. No cost function was specified.

**NOT TESTED — V2 migration.** No V2 release was verified. Require Component 02’s change mapping and stable identifiers for unchanged edges. Compare complete geometry and ordered identities, review added, changed, removed, split and merged edges, reassess affected geometries on the approved rasters, publish separately with versioned hashes, revalidate all joins, and invalidate incompatible caches before switching. A new network alone does not justify retraining susceptibility models.

**Decision.** No internal V1 handoff blocker identified. Group acceptance still depends on the receiving teams’ network/version confirmation, access and uncertainty policy, and an actual consumer-side integration test.

Created only docs/COMPONENT_01_INTEGRATION_GUIDE.md and docs/STEP_17_4_5_4_integration_readiness.md. No code, notebook, publication, manifest, model or network edits. No staging, commits or pushes. Stop at STEP 17.4.5.4 pending manual approval.
