# Component 01 integration guide — Component 02 V1 to Component 03

**Use the directed V1 network as the base and join the susceptibility CSV by `(dataset_version, road_id)`.** Validate the ordered source, target, edge key and segment on every match. A missing row is a join failure. A matched row with unknown coverage is a valid observation of missing susceptibility.

This is a handoff specification for the verified local release. It does not define a route-cost function or certify end-to-end integration. [Verification results](STEP_17_4_5_4_integration_readiness.md)

## Component 01 release 1.1 for Member 3

Use `outputs/road_hazard/c01_1_1_component02_v1/component03_road_susceptibility_c01_1_1.csv` for the enhanced handoff. The matching GeoPackage is `road_susceptibility_c01_1_1.gpkg`, layer `road_hazard_v1`. Check [the manifest](../outputs/road_hazard/c01_1_1_component02_v1/reproducibility.json) against the release hash in [artifact setup](ARTIFACT_SETUP.md#component-01-road-delivery-11) before checking its two payload digests.

The CSV keeps all 599,077 directed rows in order. Columns 1-16 retain their original names, order and values. Preserve string identifiers. Join on `(dataset_version, road_id)` with version `v1` and validate the directed endpoints, segment and edge key. Require one match per directed road. Consumers with a strict 16-column header should keep using the original CSV or explicitly select the first 16 columns after verifying the enhanced header. The V1 join example below checks the original delivery.

| Column | Text field | Values and interpretation |
|---|---|---|
| 17 | `dominant_hazard` | `flood` or `landslide` for the greater unrounded score, `tie` for exact equality, `unknown` for missing evidence |
| 18 | `high_susceptibility_hazards` | `both`, `flood`, `landslide`, `neither` or `unknown` |

Apply the lower bound of each individual raster's High class to that hazard's existing edge maximum. Flood qualifies at or above 0.564453125 and landslide at or above 0.5. Notebook 07 assigns equality to the higher class. These are separate comparisons. A flood score of 0.53 and a landslide score of 0.51 give `flood` and `landslide`, respectively. Use unrounded scores and keep the original combined maximum.

Unknown coverage or either missing score makes both labels `unknown`. Preserve null scores. For partial coverage, interpret only the valid portion. The two maxima can occur on different portions of the road. `both` gives no evidence of simultaneous events. Dominance describes model scores only. Neither label quantifies physical severity, calibrated event probability or travel safety.

The same fields appear in `GET /roads/example`, detail feature `properties.published_assessment`, and both assessment objects in `POST /roads/assess`. The summary retains the original `integration_fields` and adds `enhanced_publication` with the extended schema, thresholds and counts when installed. Member 3 application acceptance remains unverified.

## Integration status

Standalone Component 01 checks used the approved Component 02 V1 GeoJSON and verified the 16-field directed handoff below. Component 03 acceptance is still pending. Its locally cached routing branch describes raster and polygon inputs. Confirm the directed CSV join and treatment of partial and unknown coverage with that team before testing the combined application. No end-to-end group run has been verified.

The 28 December 2026 review used locally cached branch references that may differ from the latest remote state. Git found no common ancestor between the Component 01 branch and the cached Component 02 road-network branch. Their root README, exclusions, Python requirements and several frontend files differ, including the package manifest, lockfile and styles. Confirm ancestry and agree on shared file ownership before integration. These overlaps are coordination risks. No merge was attempted and no conflicts were confirmed.

For the standalone API, configure [V1 deployment paths](ARTIFACT_SETUP.md#portable-v1-deployment) before startup. The authenticated local files must belong to the same release. Historical producer paths remain provenance. Consumers continue to join the original 16 fields by directed V1 identity.

## Ownership

| Team | Responsibility |
|---|---|
| Component 02 | Deliver the versioned directed network, authoritative IDs, geometry, topology, direction and access semantics. Supply change mappings for future versions. |
| Component 01 | Preserve delivered edge identity and geometry, assess relative susceptibility, report coverage and maintain versioned provenance. |
| Component 03 | Validate the join before consumption, enforce topology, access and vehicle constraints with Component 02, and choose how coverage uncertainty and hazard scores affect routing. |

## Release files

The research input is `data/component2/c2_sabaragamuwa_roads_v1.geojson` under the research source root. Use the exact version token `v1`. All three published road files are under `outputs/original_research/road_hazard_assessment/component02_v1/` relative to the selected artifact root.

| File | Bytes | SHA-256 |
|---|---:|---|
| c2_sabaragamuwa_roads_v1.geojson | 735157911 | `30f316b182d570a38d64b70bd7735ae3b4ad240bb3c9ae5da0fca0861af6af9a` |
| road_susceptibility_v1.gpkg | 357044224 | `114c4c989a332850776b7136e7f45d420bbca55e8a536450d161f3e65ebaa32e` |
| component03_road_susceptibility_v1.csv | 154603571 | `8fc87e5d1cf815f4d07d7ae7032a0ba30584f88e836ade5458fde976b91780c0` |
| reproducibility.json | 3733 | `01bd698c1260131852c08f8494eca18e5b24ca25f8851ba2d191deff2704b981` |

For batch integration use the GeoJSON, CSV and manifest. Keep the GeoPackage for GIS review, geometry comparison and the local road service. It contains the original properties and geometry plus assessment fields in layer `road_hazard_v1`. Its local `fid` is not the cross-component identifier. The manifest records the source and both output digests. Verify the manifest itself against the separately supplied digest above. Local absolute paths in the manifest describe the producer's machine. On another machine resolve the corresponding files and check their digests. Do not edit the signed-off manifest to move it.

### Component 02 source

The V1 GeoJSON FeatureCollection contains 599,077 directed LineStrings and 297,581 distinct node IDs across both endpoints. Coordinates are [longitude, latitude] in WGS84 degrees, stored in the GeoPackage as EPSG:4326. Endpoint coordinates match the first and last vertex exactly. All delivered V1 lines have two vertices and geometry_source = endpoints. Preserve the full vertex sequence in any future publication. Exposure follows delivered geometry and may differ from an unsimplified physical alignment.

The feature-level `id` equals `properties.road_id`. All V1 IDs follow `C2_<source>_<target>_<edge_key>`. Preserve the supplied string. Some node strings include a minus sign and exceed JavaScript's safe integer range. Never parse them as floating-point numbers. All current keys are the string `"0"`. Future parallel edges may have different keys.

Notebook 08 requires a uniform property schema and JSON types throughout the source. Preserve all 44 properties in this release. The following lists distinguish the scoring requirements from attributes that other consumers may still need.

- Required nonempty strings are `road_id`, `segment_id`, `source`, `target`, `edge_key` and `dataset_version`. Also required are numeric `source_lon`, `source_lat`, `target_lon`, `target_lat` and a positive finite `length` supplied as a numeric string in metres. Required geometry is a finite, ordered, two-dimensional LineString with at least two vertices and positive projected length.
- Other text properties are `osmid`, `highway`, `oneway`, `bridge`, `tunnel`, `layer`, `maxspeed`, `lanes`, `ref`, `name`, `junction`, `access`, `motor_vehicle`, `vehicle`, `service`, `oneway_osm`, `oneway_normalized`, `direction_source`, `motor_vehicle_access_status`, `original_source`, `original_target`, `original_edge_key`, `original_osmid`, `pairing_status`, `road_origin`, `parent_road_id`, `repair_type`, `direction` and `geometry_source`. Values can be empty. For example, `oneway` is text.
- Other booleans are `in_largest_weak_component`, `included_in_current_visualization`, `is_repaired` and `is_synthetic`. These and other non-scoring attributes are retained in the GeoPackage. The CSV is a scoring side table and cannot replace the transport network.

Follow the ordered `source` → `target` relationship. There are 299,050 reverse pairs sharing a segment ID and 977 single forward edges. Keep both members of each pair. Never synthesize a reverse for a single. Segment, OSM identifier, index, road name, unordered node pair and geometry alone are unsafe join keys. Even identical hazard scores on opposite directions do not establish equal access or travel time.

## Published CSV schema

Columns below are in file order. CSV has no intrinsic types. Read the text fields losslessly. Numeric fields correspond to GeoPackage REAL values. Only the three scores are nullable in this handoff.

| Column | Logical type and units | Meaning |
|---|---|---|
| road_id | text | Unique directed ID within the version |
| segment_id | text | Delivered segment grouping, shared across a reverse pair |
| source | text | Starting node ID |
| target | text | Ending node ID |
| edge_key | text | Directed edge discriminator |
| dataset_version | text | Exact token v1 for this publication |
| length_geodesic_m | float64, m | Numeric value of Component 02 length |
| length_projected_m | float64, m | Total projected polyline length in EPSG:32644 |
| valid_in_study_m | float64, m | In-boundary length with valid scores |
| unknown_in_study_m | float64, m | In-boundary length without valid scores |
| outside_study_m | float64, m | Length beyond the study polygon |
| valid_length_fraction | float64, 0–1 | Valid length divided by total projected length, capped at 1 |
| coverage_status | text | full, partial or unknown |
| flood_score | nullable float64, 0–1 | Maximum flood score on valid positive-length intersections |
| landslide_score | nullable float64, 0–1 | Maximum landslide score on those intersections |
| combined_score | nullable float64, 0–1 | Maximum of the two road scores |

The sum of the three projected portions equals total projected length within `1e-6 + 1e-10 * length_projected_m` metres. Do not compare this sum to geodesic length. Shared raster boundaries belong to the east and south cells. Point-only contacts contribute no length. Traversal is on the native 30 m grid after clipping to the study polygon.

| Status | Rule and interpretation |
|---|---|
| full | Positive valid length and unknown plus outside length within tolerance. A stored fraction slightly below 1 can still be full. |
| partial | Positive valid length and unknown plus outside length above tolerance. Each score describes only the assessed portion. |
| unknown | Zero valid length. All three scores are empty CSV fields, SQL NULL in the GeoPackage and JSON null in the API. The fraction is legitimately zero. |

### Scientific interpretation

The scores describe relative spatial susceptibility. They are not calibrated occurrence probabilities, predictions of event timing, closure observations or guarantees of safe travel. The combined raster takes the larger score per valid cell. Each road score takes the hazard maximum over the assessed part. Taking the larger road maximum agrees with the maximum of the fused raster. Hazard maxima can occur in different cells. A short intersection can determine the score. Multiplying a score by the valid fraction would silently change the published meaning.

Of 599,077 directed edges, 595,043 have scores (99.3266%). Valid projected length is 17,233,182.468 of 17,447,089.127 m (98.7740%). Edge coverage counts a partially assessed edge once. Length coverage counts only its valid metres. Reverse directions contribute separately to these totals. They are not unique physical kilometres.

Component 03 must explicitly decide whether to restrict, flag or otherwise handle unassessed and partially assessed edges, how to communicate coverage uncertainty, and how to combine scores with travel time and other objectives. Keep original scores and coverage beside any later policy fields. Missing coverage cannot justify a zero hazard assumption. Verify current closures, direction and vehicle eligibility independently. In V1, 885 edges are marked excluded_by_filter and 515,351 have unknown motor vehicle status. Even full coverage does not override an exclusion. Weak connectivity does not establish directed reachability.

## Read-only Python join

Run from the workspace root with Python 3.13 in the project virtual environment. This example verifies release digests, consumes one exact ID match per CSV row and retains only four example results. It streams this particular V1 GeoJSON layout and stores a compact lookup in memory. Consumers using another reader should keep IDs as text and enforce equivalent one-to-one and two-sided completeness checks. Do not depend on row order.

```python
from pathlib import Path
import csv
import hashlib
import json
import math

network = Path("data/component2/c2_sabaragamuwa_roads_v1.geojson")
bundle = Path("outputs/original_research/road_hazard_assessment/component02_v1")
manifest = bundle / "reproducibility.json"
table = bundle / "component03_road_susceptibility_v1.csv"

def require(ok, message):
    if not ok:
        raise ValueError(message)

def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

require(digest(manifest) == "01bd698c1260131852c08f8494eca18e5b24ca25f8851ba2d191deff2704b981",
        "Unrecognized V1 publication")
meta = json.loads(manifest.read_bytes())
require(meta["dataset_version"] == "v1", "Wrong version")
require(digest(network) == "30f316b182d570a38d64b70bd7735ae3b4ad240bb3c9ae5da0fca0861af6af9a",
        "Wrong V1 source")
entry = next(x for x in meta["outputs"] if x["filename"] == table.name)
require(digest(table) == entry["sha256"], "CSV digest mismatch")

identity = ("segment_id", "source", "target", "edge_key", "dataset_version")
remaining = {}
# This pinned GeoJSON has one feature per line inside its features array.
with network.open(encoding="utf-8-sig") as stream:
    require(next(stream).strip() == '{"type":"FeatureCollection","features":[', "Layout")
    for line in stream:
        if line.strip() == "]}":
            break
        feature = json.loads(line.strip().removesuffix(","))
        p = feature["properties"]
        rid = p["road_id"]
        require(feature["id"] == rid and rid not in remaining and
                p["dataset_version"] == "v1", "Invalid source ID or version")
        remaining[rid] = tuple(p[k] for k in identity)
require(len(remaining) == meta["directed_edges"], "Unexpected input count")

wanted = {"C2_3484230373_3484230294_0", "C2_3484230294_3484230373_0",
          "C2_-141256193133730630_912270527_0", "C2_2081182847_2081182883_0"}
examples = {}
score_keys = ("flood_score", "landslide_score", "combined_score")
with table.open(newline="", encoding="utf-8-sig") as stream:
    reader = csv.DictReader(stream)
    require(reader.fieldnames == meta["integration_fields"], "Unexpected CSV schema")
    for row in reader:
        rid = row["road_id"]
        require(remaining.pop(rid, None) == tuple(row[k] for k in identity),
                f"Duplicate, unmatched or inconsistent edge {rid}")
        scores = tuple(None if row[k] == "" else float(row[k]) for k in score_keys)
        status = row["coverage_status"]
        fraction = float(row["valid_length_fraction"])
        require(0 <= fraction <= 1, rid)
        if status == "unknown":
            require(scores == (None, None, None) and fraction == 0, rid)
        else:
            require(status in ("full", "partial") and fraction > 0 and
                    all(v is not None and math.isfinite(v) and 0 <= v <= 1 for v in scores)
                    and scores[2] == max(scores[:2]), rid)
        if rid in wanted:
            examples[rid] = (status, fraction, scores)
require(not remaining and examples.keys() == wanted, "Missing V1 edges")
for rid, result in examples.items():
    print(rid, result)
```

### Verified lookups

| Directed road_id | Status | Valid fraction | Flood | Landslide | Combined |
|---|---|---:|---:|---:|---:|
| C2_3484230373_3484230294_0 | full | ≈1 | .827569 | .272039 | .827569 |
| C2_3484230294_3484230373_0 | full | ≈1 | .827569 | .272039 | .827569 |
| C2_-141256193133730630_912270527_0 | partial | .908480 | .608869 | .328403 | .608869 |
| C2_2081182847_2081182883_0 | unknown | 0 | null | null | null |

The partial example covers 567.319 m of 624.471 projected metres. The remaining 57.151 m is unknown inside the study polygon. The unknown example has 728.353 m unknown inside. These rounded displays do not replace the full-precision CSV.

## Local service

Use a running service only after checking its readiness. If the ports are free, start from the project root in separate PowerShell terminals.

```powershell
.\.venv\Scripts\python.exe -B -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

```powershell
Set-Location frontend
npm.cmd run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

For an optional local preview use `npm.cmd run build` then `npm.cmd run preview -- --host 127.0.0.1 --port 4173 --strictPort` from frontend. The default API base is http://127.0.0.1:8000. Configure VITE_API_BASE before development startup or a build, then rebuild for changed preview settings. Browser CORS permits HTTP origins localhost and 127.0.0.1 on ports 5173 and 4173, with GET and POST and JSON Content-Type. Another team origin requires explicit configuration and testing. These settings are for local use. [Interactive API documentation](http://127.0.0.1:8000/docs)

### API contract

All paths below use the same API base. Query coordinates must be finite WGS84 degrees. Longitude is in [−180,180] and latitude in [−90,90]. Road GETs use the active publication and expose no version selector. Validate metadata and hashes before combining responses with offline files.

| Method and path | Request and response |
|---|---|
| GET /health | No parameters. Liveness returns {"status":"ok"}. |
| GET /validation/summary | No parameters. Inspect ready, passed, total, checks and scope. HTTP 200 alone is insufficient. The current release has six checks with check, status and optional detail. Allow time for initial integrity checks. |
| GET /hazards/metadata | Returns bundle, layers, study_bounds_wgs84, raster, tiles, legend, fusion and grid_boundary_ownership. The native grid is EPSG:32644, 2978 × 4311 at 30 m. XYZ display tiles are EPSG:3857. |
| GET /hazards/location | Required lon and lat. Returns lon, lat, status, cell, scores, bundle and resolution_m. Scores use flood, landslide and multi_hazard. valid returns numeric values. unknown_in_study and outside_study return null scores. cell may be null, otherwise includes zero-based row and column, CRS and centre coordinates. |
| GET /roads/network/metadata | Returns available, dataset_version, directed_edges, bounds_wgs84, geometry_crs, distance_crs, geopackage_sha256, assessment_source, recommended_min_zoom (16) and query limits. |
| GET /roads/network/bbox | Required west, south, east, north with west < east and south < north. Maximum span 0.05° on either axis. Optional limit 1–1500, default 1500. Oversized or over-budget query returns zoom_in. |
| GET /roads/network/nearby | Required lon, lat. Optional radius_m in (0,500], default 75. Optional limit 1–100, default 100. Adds distance_m in projected metres and sorts by distance then road ID. Over-budget returns narrow_search. |
| GET /roads/network/detail | Required road_id text, 1–160 characters. Returns a GeoJSON Feature with delivered geometry, selection properties, length_geodesic_m, geopackage_sha256 and nested published_assessment in properties. |
| POST /roads/assess | JSON body with non-whitespace road_id of length 1–160 and dataset_version exactly v1. Returns road, live_assessment, intersection_diagnostics, published_assessment, comparison, provenance, timing_ms and interpretation. |

Both search endpoints return a GeoJSON FeatureCollection with features, status, returned_count, dataset_version and geopackage_sha256. Each feature exposes road_id, segment_id, source, target, edge_key, dataset_version, name and highway. The index candidate ceiling is 6,000. An empty ok result differs from zoom_in or narrow_search. Reduce the viewport or radius and retry those signals. Search is for selection, not network export.

The assessment objects retain the nine CSV fields from length_projected_m through combined_score and append dominant_hazard and high_susceptibility_hazards. The published object also includes source = published_notebook_08, distinct from the starting node in road.properties.source. The returned road feature carries the geodesic length. Diagnostics include unique_in_grid_cells, unique_valid_cells, unique_masked_cells, clipped_line_parts, native_resolution_m and grid_boundary_ownership. Compare using matches, lengths_match, fraction_matches, scores_match_exactly, coverage_matches, length_tolerance_m, fraction_tolerance and live_minus_published. Investigate a false comparison before using the result. Provenance includes method, scoring_crs, road_manifest_sha256, road_geopackage_sha256, susceptibility_bundle and rasters. Timing includes calculation and request in ms.

**Errors.** Missing directed IDs return 404. Invalid fields, missing version or unsupported POST version return 422. Unavailable or inconsistent publications can return 503. The JSON detail can be text or a list of validation errors. Handle transport errors separately. Never turn a failed request into a zero score. Discard stale responses after a selection or version change.

### Python API example

```python
import json
from urllib.parse import urlencode
from urllib.request import Request, urlopen

base = "http://127.0.0.1:8000"

def get(path, **params):
    url = base + path + ("?" + urlencode(params) if params else "")
    with urlopen(url, timeout=120) as response:
        return json.load(response)

print(get("/health"))
ready = get("/validation/summary")
if not ready["ready"] or ready["passed"] != ready["total"]:
    raise RuntimeError(ready["checks"])

network_info = get("/roads/network/metadata")
if network_info["dataset_version"] != "v1":
    raise RuntimeError("Unexpected network")
rid = "C2_-141256193133730630_912270527_0"
feature = get("/roads/network/detail", road_id=rid)
props = feature["properties"]
if (props["road_id"] != rid or props["dataset_version"] != "v1" or
        props["geopackage_sha256"] != network_info["geopackage_sha256"]):
    raise RuntimeError("Inconsistent detail")
print(props["published_assessment"])

body = json.dumps({"road_id": rid, "dataset_version": "v1"}).encode()
request = Request(base + "/roads/assess", data=body,
                  headers={"Content-Type": "application/json"})
with urlopen(request, timeout=120) as response:
    result = json.load(response)
edge = result["road"]["properties"]
if (edge["road_id"] != rid or edge["dataset_version"] != "v1" or
        result["provenance"]["road_geopackage_sha256"] != props["geopackage_sha256"]
        or not result["comparison"]["matches"]):
    raise RuntimeError("Review assessment identity, publication or comparison")
print(result["live_assessment"])
print(get("/hazards/location", lon=80.65164185288731, lat=6.709289142140273)["scores"])
print(get("/roads/network/nearby", lon=80.2116326, lat=7.2420527, radius_m=150)["status"])
print(get("/roads/network/bbox", west=80.2086326, east=80.2146326,
          south=7.2390527, north=7.2450527)["returned_count"])
```

## Provenance chain

Notebook 08 records the source GeoJSON, projected study boundary, Notebook 07 manifest and three continuous rasters in `input_sha256`. Keep the boundary identity when changing its location. Map inputs are in `outputs/original_research/susceptibility/step_15_final_seed42/`. Use continuous rasters for assessment. The classified images and preview tiles are for presentation.

| Input | SHA-256 |
|---|---|
| Study boundary | `5817d6b89fad0e405f7c1b49f4deba7e43585713d1d98c629740281073cbb794` |
| Mapping reproducibility.json | `b4d6d3ce696ab0a7b882aa23eb427d7618271320d814b57fc0a762fa3602472d` |
| flood_continuous.tif | `984df22448ad74e9b94467ae1e8cb0572e767ea0f4611c29326566a9e3e0a158` |
| landslide_continuous.tif | `3267a574db4184b09cbaf964dab6e956d6eb6812b4ff218d070ae50ef17186ad` |
| multi_hazard_continuous.tif | `35eabc8ce613122347b4faa5913f041a6eae051ba5c20f3e06fe41246f916855` |
| Common mask digest | `d8447a1cfb13e4183247a458794f69e305d0a4257360096d6de96bd54e5bf994` |

## Future V2 migration checklist

V1 is the only verified baseline. This checklist does not assert that V2 exists.

1. Component 02 supplies an approved versioned delivery, checksum, schema, CRS and migration map covering unchanged, changed, added, removed, split and merged edges. Request stable IDs for unchanged edges. Document both old and new directed identities and reasons for changes.
2. Compare each ID, ordered endpoint pair, key, direction, complete vertex sequence, length and source metadata. A reused ID alone is insufficient. Recheck vehicle restrictions and connectivity separately, even for unchanged geometry.
3. Component 01 reassesses new, geometrically changed, split, merged, reversed or otherwise uncertain edges on the approved continuous rasters and boundary. Reuse prior results only when unchanged identity, geometry, scoring inputs and method are verified and reuse is approved. Retire removed IDs from the active release. Never average old maxima across a split. A road-only update does not require model retraining.
4. Publish a separate versioned bundle, preserve V1, and record migration and source hashes, raster provenance, methodology and coverage changes. Update the V1-specific backend validation, paths and request schema under separate approval. Do not relabel old results.
5. Component 03 reruns the complete join against the new network, including reverse and null checks. Require agreement between active API metadata, files and returned version. Invalidate indexes, client selections, caches and outstanding requests on cutover. Key future caches by version and publication digest. Switch consumers together only after joint acceptance and preserve a rollback path.
