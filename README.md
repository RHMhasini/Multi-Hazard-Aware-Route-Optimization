# Multi-Hazard-Aware Emergency Logistics Route Optimization
## Component 2 — Road Network Graph Construction / Automated Road-Network Topology Refinement

### Project Overview
This project is part of a larger research initiative: **Multi-Hazard-Aware Emergency Logistics Route Optimization for Sabaragamuwa Province**. The wider project focuses on delivering resilient routing solutions under multi-hazard emergency conditions (e.g., landslides and floods).

### Component 2 Responsibilities
Component 2 is specifically responsible for constructing and refining a robust, routing-ready directed road graph from OpenStreetMap (OSM) data. Its primary role is to extract geospatial road network data, resolve topological defects, ensure valid network connectivity, and export clean graph representations for downstream routing modules.

> **Note on Component Boundary:** Multi-hazard risk calculation belongs strictly to **Component 1** and is **not** implemented in Component 2.

### Planned Pipeline
The planned high-level processing pipeline consists of:

1. **OSM Extraction** — Downloading and parsing OpenStreetMap road network data.
2. **Road Filtering & Cleaning** — Isolating drivable ways and pruning non-routable segments.
3. **Direction Normalization** — Standardizing one-way, two-way, and roundabout lane orientations.
4. **Initial Graph Construction** — Assembling a Directed Multigraph (`networkx.MultiDiGraph`).
5. **Topology Defect Detection & Inspection** — Identifying disconnected components, dangling nodes, and angular anomalies.
6. **Topology Refinement & Healing** — Conservative, approval-gated directed connector repairs with layer/bridge/tunnel semantic preservation; proximity alone never authorizes a repair.

Function 2 adds only an explicitly approved directed connector. A synthetic connector
must provide string-valued `layer`, `bridge`, `tunnel`, `oneway_normalized`, and
`direction_source` attributes. The direction source must be
`component2_explicit_approval`; OSM identity fields such as `osmid`, `highway`,
road names, and physical geometry are not invented. Candidate evidence and the
exact candidate-report file SHA-256 are retained in repair provenance. Unknown,
duplicate, malformed, rejected, or unapproved manifest entries are never applied.

7. **Validation & Evaluation** — Quantifying network graph metrics and structural correctness.
8. **Graph Export** — Exporting routing-ready artifacts in GraphML and GeoJSON formats.

*(Note: The algorithms and pipelines outlined above represent the planned research methodology; implementation is carried out progressively across project steps.)*

### Project Structure
```text
road_network_graph/
├── src/
│   └── road_network/       # Core source package
├── scripts/                # Utility and verification scripts
├── tests/                  # Unit and integration tests
├── data/
│   ├── raw/                # Raw geospatial data
│   ├── intermediate/       # Filtered / transformed data(preprocess data)
│   └── processed/          # Cleaned graph data
├── outputs/
│   ├── graphs/             # GraphML exports
│   ├── geojson/            # GeoJSON geometries
│   ├── maps/               # Visualizations and renders
│   └── evaluation/         # Metrics and evaluation reports
├── docs/                   # Documentation
├── notebooks/              # Exploration and research notebooks
├── .gitignore
├── README.md
└── requirements.txt
```

### Environment Setup
1. Requires **Python 3.13.x**.
2. Create and activate a virtual environment (`.venv`).
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Verify environment:
   ```bash
   python scripts/verify_environment.py
   ```

### Frontend Environment

The React frontend is isolated under `frontend/` and does not share dependencies
with the Python backend. It uses React, TypeScript, Vite, Tailwind CSS, and
Leaflet/React-Leaflet for the future map surface:

```bash
cd frontend
npm install
npm run dev
```

Run the read-only Component 2 API from the repository root in a second terminal
using the project virtual environment. Start it from this checkout so its
source-relative data paths resolve to this repository:

```bash
\.venv\Scripts\python.exe scripts\c2_api.py
```

The API serves `/api/health`, `/api/summary`, `/api/boundaries`,
`/api/candidates`, `/api/reviews`, `/api/metrics`, the read-only audit routes
`/api/pipeline-status`, `/api/graph-comparison`, `/api/semantic-audit`,
`/api/repaired-links`, `/api/exports`, and bounded
`/api/roads?bbox=minLon,minLat,maxLon,maxLat` requests. Roads are derived from
the direction-normalized OSM graph using real endpoint coordinates. The
dashboard does not load GraphML; `/api/exports/{artifact_id}` streams only
explicitly allowlisted, validated artifacts. The frontend displays candidate
evidence and repair counts from the existing reports, and cannot approve or
apply repairs. The API rejects malformed or overly broad road requests. See
[`docs/component2-audit-api.md`](docs/component2-audit-api.md) for audit,
identity, cache, semantic evidence, repair-link, and export contracts.
The normalized GraphML road network is a local generated artifact and is not
included in a fresh checkout. The API and frontend can start using the commands
above, but road requests need
`data/intermediate/c2_sabaragamuwa_direction_normalized_graph.graphml`. The
raw PBF cache is also excluded; provide it at `cache/sri-lanka-latest.osm.pbf`
before running the extraction and graph-processing scripts to recreate the
network.

The dashboard initially selects Ratnapura and Kegalle. District road and
candidate requests use the verified polygons in
`data/raw/c2_sabaragamuwa_district_boundaries.geojson`, while the existing
Sabaragamuwa Province boundary remains the maximum study-area limit. The local
dataset is a reproducible two-district subset of geoBoundaries `gbOpen LKA
ADM2`, retrieved on 2026-10-13 from the pinned
[source GeoJSON](https://github.com/wmgeolab/geoBoundaries/raw/9469f09/releaseData/gbOpen/LKA/ADM2/geoBoundaries-LKA-ADM2.geojson).
It is attributed to geoBoundaries, with boundary source OpenStreetMap /
Wambacher, boundary vintage 2017, and CRS EPSG:4326. Only these two district
polygons are included for this prototype; the boundaries are administrative
reference data and may not reflect later revisions.
The geoBoundaries gbOpen release is provided under [CC BY 4.0](https://github.com/wmgeolab/geoBoundaries/blob/9469f09/LICENSE).
The listed OpenStreetMap source data is available under the [ODbL 1.0](https://www.openstreetmap.org/copyright).
Credit geoBoundaries and OpenStreetMap / Wambacher when reusing these boundaries.
The unchanged province polygon was obtained through the project's OSM Nominatim
geocoding step; its extraction date is recorded as 2026-10-07 in the OSM
metadata file. It uses CRS84 coordinates and OpenStreetMap attribution.

The map fits the authoritative province boundary on load and masks the
surrounding basemap in the browser using a polygon with the province exterior
rings as holes. This is a visual mask: the Leaflet tile layer may still request
tiles outside the province viewport, and the source raster tiles are not
server-clipped. Road and candidate vector geometries are intersected with the
province and selected district polygons before they are returned by the API.

#### Selected-area graph metrics contract

`GET /api/metrics?districts=Ratnapura,Kegalle` reports graph counts for the
selected district polygon union and province-wide totals. `districts` accepts
`Ratnapura`, `Kegalle`, both comma-separated, or an empty value for an empty
selection. If omitted, it defaults to both available districts. Unknown names
or repeated `districts` query parameters return HTTP 400 using the API error
shape `{"error":"...","code":"bad_request"}`. If the local graph is
unavailable, this route returns HTTP 503 with code `graph_unavailable`.

The response has `selected_districts`, `spatial_policy`, `province_wide`, and
`selected_area` fields. Counts are named by scope: province totals use
`node_count` and `directed_edge_count`; selected-area edges use
`induced_directed_edge_count`. `weakly_connected_component_count` is computed
on each corresponding directed graph's undirected connectivity. For an empty
selected graph, this count is zero.

Node inclusion uses the selected polygon union's boundary-inclusive `covers`
predicate on each node's EPSG:4326 coordinate. Selected-area edges form the
induced directed multigraph: both endpoint nodes must be included. Directed
edge records retain their MultiDiGraph keys and parallel edges count
separately. `endpoint_split_directed_edge_count` reports directed edge records
with exactly one endpoint inside. It is not a spatial crossing count. The
GraphML stores node coordinates but no edge geometry, so
`geometric_boundary_crossing_directed_edge_count` is `null`; crossings are not
estimated by drawing straight lines between nodes.

These induced-subgraph edge totals are not counts of all road segments whose
geometries intersect a district. An edge with an endpoint outside the selected
polygon is excluded from the induced graph even if its actual road geometry
would enter or cross the polygon. The endpoint-split count exposes those
records without claiming where their geometry lies. `/api/metrics` uses the
cached local GraphML graph, not map viewport bounds or rendered GeoJSON feature
counts. There is no locality selection because validated locality polygons
are not available.

### Component 2 candidate review workflow

`outputs/component2_evaluation/c2_topology_candidate_reviews.json` is a separate,
versioned human-review dataset for the candidates in
`c2_topology_candidates.json`. The initial artifact contains one record for each
of the 40 candidates; all records are explicitly `unreviewed` with a null
classification. It records the source report's exact-byte SHA-256 and preserves
each candidate's automated status. It does not change the automated candidate
report.

To initialize a new review dataset for a candidate report, use
`python -m src.road_network.c2_candidate_review --init --candidate-report
<path> --output <new-path>`. Initialization refuses to overwrite an existing
file. To validate an edited dataset against its source report, use
`python -m src.road_network.c2_candidate_review --validate --candidate-report
<path> --output <review-path>`. Keep the source candidate report unchanged while
reviewing; any byte change invalidates the stored source hash and requires
reinitializing or explicitly reconciling the review dataset.

Each review record retains the stable candidate ID and original automated
status separately from `review_state` and the optional human `classification`
(`likely_gap`, `legitimate_endpoint`, or `uncertain`). Unreviewed records use a
null classification. A reviewed record must include a non-empty decision,
supporting evidence entries (`evidence_type`, `description`, `reference`), and
recorded limitations. Reviewer ID and ISO 8601 review time are optional and are
never filled by the system. The validation command rejects missing/duplicate
candidate records, altered automated statuses, malformed evidence, invalid
classifications, and source-report hash mismatches.

The read-only dashboard endpoint `GET /api/reviews` validates and serves these
records. Selecting a candidate connection displays its automated status and
human review state separately, along with available evidence and limitations.
Review records are annotations only: there is no review editing route, no
conversion to repair approvals, and no graph mutation. A `likely_gap` label is
not a confirmed defect or authorization to repair. The current dataset contains
no independent review decisions; researchers must add them based on recorded
evidence before using it as a ground-truth evaluation set.


### Shared V1 direction-normalized development baseline

From the repository root, with the normalized GraphML available, run

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe scripts\c2_generate_shared_dataset.py
```

The generator preserves all directed edges, including disconnected and restricted
roads. It reloads staged outputs and compares topology, attributes, identifiers,
geometry and cross-file mappings before publishing `data/shared/v1/`. Run it
again to verify the same release without replacing it. Review the JSON and
Markdown reports at `outputs/component2_evaluation/c2_road_id_validation_report.*`.
PASS covers structural integrity. Topology healing and independent routing
validation remain separate research steps.

Component 3 uses the GraphML and stored `C2_{original_source}_{original_target}_{original_edge_key}`
road IDs. Component 1 uses physical GeoJSON and the segment-to-road CSV.
Segment IDs hash ordered original endpoints, OSM way, direction-independent
shape and an ambiguity discriminator with SHA-256. Only an unambiguous
opposite pair with matching evidence and bidirectional semantics shares an ID.
Unresolved edges keep separate IDs for review. Preserve IDs across later edits
within this lineage. Fresh extractions may produce different IDs.
See the [V1 integration guide](docs/component2-shared-dataset-v1.md) for
the schema, risk join and migration policy.

### Part A · QGIS preparation

With the immutable V1 release present, initialize the independent, unverified
editor workspace and generate the EPSG:5235 diagnostics from the project root.

```powershell
.\.venv\Scripts\python.exe scripts\c2_prepare_qgis_dataset.py --init-ground-truth
```

Omit `--init-ground-truth` for analysis refreshes. Existing editor data is
preserved in either mode. See `data/qgis/v1/` for the main analysis package,
three proposed tile workspaces, styles and separate ground truth file.
Check `outputs/component2_evaluation/qgis_v1/` for validation and historical
comparisons. Keep algorithm suggestions hidden during independent verification.
See the [Part A guide](docs/component2-qgis-dataset-preparation.md) for
sampling, thresholds, evidence requirements and workspace protection.

### Open downloaded dataset(This is GraphMl file- based on XML)
show 20 lines in the dataset run this command in the terminal --> head -20 "data/raw/c2_sabaragamuwa_raw_drive_network.graphml"

### about raws and columns
node columns(297,581 rows) :
id - OSM node ID
x - longitude
Y - latitude

Edges (599,077 rows) : 
highway - primary, residential
name - Colombo Road
oneway - yes, no, -1
oneway_normalized - forward, bidirectional
maxspeed - 50
bridge - yes
tunnel - yes
access - private, no
length - 245.3 (metres)
