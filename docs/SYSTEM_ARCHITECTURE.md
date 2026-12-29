# Component 01 system architecture

The system publishes a fixed research baseline and serves read-only assessments. The application performs new spatial calculations on the approved data. A live request does not ingest current weather, train an estimator or write back to the release.

## 1. Offline research workflow

```mermaid
flowchart TD
    GIS["QGIS preparation and external GIS products"] --> R["01 Raster validation"]
    DMC["DMC occurrence inventories"] --> I["02 Inventory validation"]
    GIS --> I
    R --> I
    I --> P["03 Presence sampling"]
    P --> D["04 Background sampling and modelling tables"]
    R --> D
    X["Aligned HAND and experimental factors"] --> F["05 Flood training"]
    X --> L["06 Landslide training"]
    D --> F
    D --> L
    F --> M["07 Continuous maps, maximum fusion and classes"]
    L --> M
    R --> M
    X --> M
    M --> H["08 Directed road assessment"]
    V["V1 GeoJSON and study boundary"] --> H
    H --> O["GeoPackage, CSV and release record"]
```

The [workflow](RESEARCH_WORKFLOW.md) describes sampling, model selection and limitations. The mapping manifest links trained estimators and evaluation records. The road manifest links the boundary, source network, mapping manifest and three continuous layers. Classified layers are display products. Readiness verifies all six raster files.

## 2. Local application

```mermaid
flowchart LR
    subgraph Browser
        UI["React pages and Leaflet"]
        PNG["Static preview PNG"] --> UI
    end
    subgraph API
        A["FastAPI on Uvicorn"]
        A --> M["Model and validation handlers"]
        A --> E["Research evidence reader"]
        A --> H["Hazard map service"]
        A --> R["Road network and live assessment"]
        R --> H
    end
    UI -->|HTTP JSON and images| A
    M --> B["Training bundles and publication records"]
    E --> N["Catalogue and saved notebooks"]
    H --> G["Projected boundary and continuous grids"]
    R --> V["Indexed road GeoPackage and manifest"]
    A --> C["Published CSV summary and examples"]
```

[main.py](../backend/main.py) combines service routers, liveness, readiness, evaluation metrics and road summaries. The six readiness checks cover both model bundles separately, the V1 road release, mapping provenance, live spatial dependencies and saved evidence. Health alone cannot establish artifact readiness.

- [artifact_hash.py](../backend/artifact_hash.py) supports shared file checksums. Services use file signatures to detect changes and validate release dependencies. Avoid replacing files during a request.
- [research_evidence.py](../backend/research_evidence.py) resolves [catalogue](../backend/research_catalogue.json) selectors using notebook cell identity or a fingerprint, source hash, execution evidence, output index, media type and saved payload hash. It returns parsed table content or PNG data. Independent publication linkage requires the separate release checks.
- [generate_map_previews.py](../src/component_1_hazard_susceptibility/generate_map_previews.py) is an offline utility. It validates continuous raster sources before rendering public PNGs. Interactive tiles do not depend on the Home preview.
- [App.jsx](../frontend/src/App.jsx) provides hash navigation and API access. [HazardMap.jsx](../frontend/src/HazardMap.jsx) and [RoadAssessment.jsx](../frontend/src/RoadAssessment.jsx) share [studyView.js](../frontend/src/studyView.js). Request cancellation and current-selection checks prevent delayed responses from replacing newer selections.

### Operational file identities

[Artifact resolution](../backend/artifact_paths.py) captures the process configuration at import. The source release pins the SHA-256 of the [inventory](../backend/v1_artifact_inventory.json) with LF line endings. Protect the source and inventory together and restrict deployment writes to trusted operators. The selectable artifact root supplies payloads only.

Each role binds a release path, size and SHA-256. Historical Windows keys are normalized as text and matched by key fingerprint within the relevant authenticated manifest. Missing or ambiguous matches fail. Model reference strings must also match the approved relative paths. No historical string is opened as a file.

The API checks local file identities before cached readers run. It verifies the exact bytes passed to the estimator loader independently of the supplied model manifest. Existing scientific checks, stability checks and cache limits remain in effect. Keep deployment directories stable during requests. Use [artifact setup](ARTIFACT_SETUP.md#portable-v1-deployment) to switch releases or move the boundary. The saved catalogue is required at import and the notebooks are read from the source tree.

## 3. Live location assessment

```mermaid
flowchart TD
    P["Click or WGS84 lon and lat"] --> V{"Coordinates valid?"}
    V -->|No| E["HTTP 422"]
    V -->|Yes| T["Project to EPSG 32644"]
    T --> B{"Intersects study area?"}
    B -->|No| O["outside_study with null scores"]
    B -->|Yes| C["Locate native raster cell"]
    C --> D{"Valid common coverage?"}
    D -->|No| U["unknown_in_study with null scores"]
    D -->|Yes| S["valid with flood, landslide and combined values"]
```

[hazard_map.py](../backend/hazard_map.py) verifies the boundary and common raster geometry. It reads the native cell for a point. The map separately requests 256 × 256 RGBA tiles at XYZ zoom 8–15. Leaflet can enlarge those tiles. Neither zoom nor opacity changes a score. A service failure is distinct from a successful response with unavailable coverage.

## 4. Live directed road assessment

```mermaid
flowchart TD
    B["Viewport or nearby query"] --> S["Select a directed edge"]
    I["Exact road ID"] --> S
    S --> D["Read V1 detail and published reference"]
    D --> P["POST road_id and dataset_version"]
    P --> V["Validate version, release and exact geometry"]
    V --> G["Project, clip and traverse native grid"]
    G --> L["Accumulate valid, masked and outside lengths"]
    L --> Q{"Any valid length?"}
    Q -->|Yes| M["Hazard maxima and combined maximum"]
    Q -->|No| N["Unknown coverage and null scores"]
    M --> C["Compare with published edge"]
    N --> C
    C --> R["Return diagnostics, coverage, provenance and timing"]
```

[road_network.py](../backend/road_network.py) uses the published GeoPackage for local spatial queries and exact ID lookup. [road_assessment.py](../backend/road_assessment.py) reads the selected edge afresh and uses [notebook08_kernel.py](../backend/notebook08_kernel.py). The [extractor](../src/component_1_hazard_susceptibility/extract_notebook08_kernel.py) parses cells `road-hazard-02` and `road-hazard-06` without running them. Its default mode compares the extracted source with the deployed module. Kernel changes require review against Notebook 08.

The browser sends a V1 ID and version. The backend supplies geometry from the verified release. The response compares exact scores, coverage, lengths and valid fraction. Unknown scores stay null. Cooperative cancellation checks can stop ongoing traversal. A shared initialization or native call can finish before the next checkpoint.

## 5. Cross-component contract

```mermaid
flowchart LR
    C2["Component 02"] -->|Directed V1 GeoJSON| N["Component 01 Notebook 08"]
    M["Component 01 maps and boundary"] --> N
    N --> G["GeoPackage for spatial services"]
    N --> T["Versioned CSV and provenance"]
    G --> A["Component 01 API"]
    T --> A
    T -.->|Intended exact ID join| C3["Component 03 consumer"]
```

Preserve string IDs, ordered endpoints and edge key. A missing join key is a data fault. A matched edge with null scores has unknown coverage. Component 03 must define access, penalties and fallback behavior. The dashed link describes the intended handoff. The receiving application has not been tested end to end.

## API index

The application registers 20 GET operations and one POST. See the [integration guide](COMPONENT_01_INTEGRATION_GUIDE.md) for contract examples and [local OpenAPI UI](http://127.0.0.1:8000/docs) for parameters.

| Method | Path | Purpose |
|---|---|---|
| GET | `/` | Service identification |
| GET | `/health` | Liveness |
| GET | `/validation/summary` | Six artifact and service checks |
| GET | `/models/flood` | Flood model and spatial evaluation |
| GET | `/models/landslide` | Landslide model and spatial evaluation |
| GET | `/features/flood` | LightGBM split counts |
| GET | `/features/landslide` | Random Forest impurity contributions |
| GET | `/research/stages` | Workflow index |
| GET | `/research/stages/{stage_id}` | Stage description and selectors |
| GET | `/research/evidence/{evidence_id}` | Saved table or figure |
| GET | `/hazards/metadata` | Grid, bundle and tile settings |
| GET | `/hazards/study-area` | WGS84 study geometry |
| GET | `/hazards/tiles/{layer}/{z}/{x}/{y}.png` | flood, landslide or multi_hazard tile |
| GET | `/hazards/location` | Native-cell assessment |
| GET | `/roads/summary` | Publication coverage and length totals |
| GET | `/roads/example` | Published example by coverage |
| GET | `/roads/network/metadata` | Version, geometry, limits and release digest |
| GET | `/roads/network/bbox` | Directed viewport features |
| GET | `/roads/network/nearby` | Nearby candidates by projected distance |
| GET | `/roads/network/detail` | Exact directed ID and published values |
| POST | `/roads/assess` | Recalculate and compare one V1 edge |

The viewport limit is 0.05° per axis, 1,500 returned features and 6,000 indexed candidates. A dense query can return `zoom_in`. Nearby searches allow a positive radius up to 500 m and at most 100 results. The API default radius is 75 m. The browser starts with 25 m. A dense search can return `narrow_search`. Missing directed IDs return 404, invalid inputs or unsupported POST versions return 422 and unavailable or inconsistent artifacts can return 503.
