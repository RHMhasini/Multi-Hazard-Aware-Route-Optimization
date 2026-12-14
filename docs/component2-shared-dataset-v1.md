# Component 2 shared road network V1

This direction-normalized development baseline gives hazard analysis and routing a common set of identifiers. It retains disconnected fragments, restricted roads, boundary clips and very short edges. No topology repairs were applied. Connectivity, legal access and field suitability require independent review before operational use.

## Release layout

Run `.\.venv\Scripts\python.exe scripts/c2_generate_shared_dataset.py` from the repository root with the pinned dependencies installed. Keep the exact source `data/intermediate/c2_sabaragamuwa_direction_normalized_graph.graphml`. The source digest in the manifest identifies the extraction. A new OSM download can change way boundaries, endpoint IDs, clipping and edge keys.

Under `data/shared/v1/` the release contains these files.

File | Consumer and purpose
--- | ---
`c2_sabaragamuwa_road_network_v1.graphml` | Component 3 full NetworkX MultiDiGraph
`c2_sabaragamuwa_roads_v1.geojson` | Directed geometry with feature ID equal to road_id
`c2_sabaragamuwa_road_ids_v1.csv` | Directed attribute lookup
`c2_sabaragamuwa_physical_segments_v1.geojson` | Component 1 physical geometry with feature ID equal to segment_id
`c2_segment_road_mapping_v1.csv` | Both components use this to expand segment scores to roads
`c2_dataset_metadata_v1.json` | Version, UTC creation, counts, limitations, SHA-256 and bytes for the five payloads

Keep the manifest with each transfer. Recompute the listed hashes before joining. The manifest excludes its own digest. The generator reads the staged graph back, compares source fingerprints, recomputes identities and checks the complete ordered GeoJSON and CSV records before publishing the directory. A repeat build verifies an existing release and leaves it intact. Check `outputs/component2_evaluation/c2_road_id_validation_report.json` and its Markdown counterpart for the latest run. PASS covers file integrity and structural preservation only.

## Identity and direction

* `road_id` is `C2_{original_source}_{original_target}_{original_edge_key}`. For example, `C2_5764078202_3464794530_0` identifies one traversal. Use stored string IDs throughout the lineage. Spreadsheet number conversion can corrupt long negative clipping IDs.
* `osmid` is an OSM way ID shared by potentially many consecutive segments. Never join hazards on this field alone.
* `segment_id` is `C2_SEG_` plus the lowercase SHA-256 hex digest of a UTF-8 compact JSON array of lexicographically smaller endpoint, larger endpoint, original way string, shape, and discriminator. Shape is the lexicographically smaller of the LineString coordinate sequence and its reverse, or an empty array for absent geometry. The discriminator is empty except for ambiguous records where it equals road_id. Python JSON uses ASCII escapes and no separator spaces.
* For a nonempty way and different endpoints, exactly two opposite edges with matching shape evidence and bidirectional semantics form a pair. Key equality plays no role. No geometry is stored in this unsimplified source, so the original consecutive node pair and way supply the evidence. A single observation has one stored traversal, which alone cannot prove a legal one-way restriction. Missing ways, loops, conflicting direction evidence in a pair and indistinguishable parallel candidates remain separate ambiguous features. Review these before aggregating lengths or exposure. The ambiguous count measures affected directed records. Exact shape comparison can leave geometry variants separate.
* Where a way and endpoint pair has both supplied and missing geometries, every candidate in that group stays ambiguous. A missing shape could match more than one observed path. Explicit one-way evidence on either direction also prevents pairing. The manifest counts each ambiguous road once in `ambiguous_pairings` and includes its provisional ID in `unique_segment_ids`. Use `resolved_segments` to exclude these records.
* Follow stored source to target even for `oneway_normalized=reverse`. The extractor already oriented the edge relative to the OSM way. Physical feature orientation has no routing meaning.

## Attribute dictionary

Field | Meaning
--- | ---
`source`, `target`, `edge_key` | Current directed identifiers, structural in GraphML
`original_source`, `original_target`, `original_edge_key`, `original_osmid` | Immutable strings captured at V1 assignment
`road_id`, `segment_id`, `road_ids` | Directed key, physical key and array of corresponding directed keys on physical features
`direction` | Mapping and directed export order by string endpoint IDs, ascending, descending or loop
`pairing_status` | paired, single or ambiguous
`x`, `y`, `source_lon`, `source_lat`, `target_lon`, `target_lat` | WGS 84 EPSG:4326 decimal degrees. GeoJSON order is longitude then latitude
`geometry_source` | original for a supplied LineString or endpoints for a reconstructed straight line
`length` | Source geodesic length in metres. Convert source strings to floats for arithmetic
`highway`, `service`, `name`, `ref`, `lanes`, `maxspeed` | Original road class, subtype, name, reference, lane and speed tags. Retain source units and qualifiers
`bridge`, `tunnel`, `layer`, `junction` | Source structure, vertical ordering and junction evidence
`oneway`, `oneway_osm`, `oneway_normalized`, `direction_source` | Extraction flag, original tag, normalized classification and reason
`access`, `vehicle`, `motor_vehicle` | Source access tags. Missing or empty means unknown
`in_largest_weak_component` | Both endpoints belong to the largest weak component
`motor_vehicle_access_status` | excluded_by_filter, explicit_yes for eligible edges tagged motor_vehicle=yes, otherwise unknown
`included_in_current_visualization` | Largest component plus existing motor filter, with coordinates checked on export
`road_origin`, `dataset_version` | osm and v1, including edges touching synthetic clipping nodes
`is_repaired`, `is_synthetic`, `repair_type`, `parent_road_id` | false, false, none and empty string in V1

The existing `scripts/export_roads_geojson.py` filter uses its highway allowlist, rejects vehicle or motor_vehicle equal to no and excludes its restricted access values. Missing tags can pass this heuristic. Neither inclusion nor explicit_yes guarantees lawful access for a specific vehicle. Use the master for joins and keep any routing exclusions separate. Empty CSV fields represent absent or empty values. Read IDs as strings and preserve empty strings. GraphML stores the original scalar types, including text that resembles numbers and booleans.

## Coverage of the supplied baseline

For source SHA-256 `d20538e1b51a2e2cb867265187026e37902f08d276a3786baf6d46c8102fc562`, the 297,581 nodes form 196 weak and 222 strong components.

Selection | Directed records | Excluded from master count
--- | ---: | ---:
Complete master | 599,077 | 0
Motor filter across all components | 598,192 | 885
Largest weak component alone | 590,389 | 8,688
Both filters, matching the existing frontend file count | 589,536 | 9,541

The two exclusion sets overlap. The visualization flag reproduces the static exporter policy. All 589,536 flagged endpoint pairs matched the existing frontend file in order, including repeated pairs. The frontend file has no permanent keys, so use V1 files for joins. Counts describe this source only and are computed again during generation.

The 598,100 bidirectional records form 299,050 pairs. The other 977 records are normalized forward one-way edges. This gives 300,027 physical features with no unresolved pairing under the V1 rules. Every line uses the two endpoint coordinates. Inspect short clips and possible elevation differences at crossings before interpreting exposure.

## Component 1

Intersect hazards once per resolved physical feature. Retain segment_id and dataset version in the score table. Flag ambiguous features for review. Use an appropriate projected CRS for metric spatial operations. This streaming example reads the supplied GeoJSON one feature at a time.

```python
from pathlib import Path
from src.road_network.c2_dataset_validation import features

root = Path("data/shared/v1")
for feature in features(root / "c2_sabaragamuwa_physical_segments_v1.geojson"):
    if feature["properties"]["pairing_status"] == "ambiguous":
        continue  # Hold for separate review before aggregating exposure.
    segment_id = feature["id"]
    line = feature["geometry"]
    road_ids = feature["properties"]["road_ids"]
```

## Component 3 and the risk join

Use the directed multigraph and retain parallel keys. The following example assumes a separately supplied V1 score file with one row per scored segment. Missing scores remain unknown. Reject duplicate scores and foreign segment IDs.

```python
from pathlib import Path
import pandas as pd
from src.road_network.c2_shared_dataset import read_graph

root = Path("data/shared/v1")
graph = read_graph(root / "c2_sabaragamuwa_road_network_v1.graphml")
mapping = pd.read_csv(root / "c2_segment_road_mapping_v1.csv", dtype=str, keep_default_na=False)
scores = pd.read_csv("segment_risk_v1.csv", dtype={"segment_id": str})
if not scores.segment_id.isin(mapping.segment_id).all():
    raise ValueError("Unknown segment")
joined = mapping.merge(scores[["segment_id", "risk"]], on="segment_id",
                       how="left", validate="many_to_one")
risk = joined.set_index("road_id", verify_integrity=True)["risk"].to_dict()
for u, v, key, edge in graph.edges(keys=True, data=True):
    edge["risk"] = risk[edge["road_id"]]
```

The streaming reader returns a NetworkX MultiDiGraph with string keys. On machines with enough RAM, `nx.read_graphml(path, force_multigraph=True, edge_key_type=str)` also works. Keep risk enrichment separate from the immutable release.

## Proposed V2 migration

Carry stored road and segment IDs through unchanged and snapped edges, preserving original provenance. Record geometry changes and reassess affected scores. Use `connector_id` with a permanent approval identifier and directed endpoints for a new `C2_REPAIR_…` connector. Keep repair evidence and synthetic origin separate from clipping. Use `split_lineage(parent, position)` for children numbered from one in parent traversal order, such as `_S1` and `_S2`. Assign new physical IDs consistently across reverse children. Retire replaced parents. Never recycle deleted IDs. Allocate a fresh merged ID and record every contributing parent.

Proposed `road_id_changes.csv` header

```csv
old_road_id,new_road_id,old_segment_id,new_segment_id,change_type,parent_road_id,dataset_version,geometry_changed,requires_risk_recalculation
```

Use one row per old-to-new relationship, empty old IDs for additions and empty new IDs for removals. The V1 assignment routine is for baseline edges only. Future migration must explicitly carry or allocate lineage before export.

© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). Source data under the [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Retain attribution and license information with shared data.
