# Component 01 · Flood and Landslide Susceptibility Modelling and Road-Level Hazard Assessment using Machine Learning

Part of **Multi-Hazard-Aware Emergency Logistics Route Optimization for Sabaragamuwa Province, Sri Lanka**.

Emergency logistics planners need to know where a road crosses susceptible terrain and how much of the road has usable evidence. Component 01 estimates relative flood and landslide susceptibility in **Ratnapura and Kegalle**. It publishes continuous maps, measures exposure along directed roads and provides a local application for inspecting the results.

Component 02 supplies the V1 road network. Component 01 preserves its directed identifiers and returns coverage, lengths and scores for Component 03. The receiving team decides how to handle access restrictions, missing evidence and routing costs. Component 01 does not optimize routes.

**V1 status — accepted with warnings for local research.** The [final validation](docs/STEP_17_4_5_5_final_system_validation.md) and [maintenance and post-cleanup results](docs/REPOSITORY_MAINTENANCE_SUMMARY.md) describe the tested scope. A Git clone alone cannot run the complete application. Obtain the authorized source revision and [required artifacts](docs/ARTIFACT_SETUP.md) first.

## Research design

1. Align terrain and hydrological factors to a 30 m projected DEM grid. Check the Disaster Management Centre (DMC) flood polygons and landslide points against the study boundary and valid predictor cells.
2. Sample flood presences across the inventory, retain eligible landslide locations and draw separate, reproducible pseudo-absences outside exclusion buffers. Compare classifiers using spatially separated folds.
3. Refit each selected model on its full cohort. Score eligible cells with ten terrain and hydrological predictors plus height above nearest drainage (HAND). Keep the higher continuous score for the combined map. Approximate Jenks natural breaks provide five display classes per layer.
4. Intersect each projected road with the study area and raster grid. Take each hazard's maximum over valid intersections of positive length, then the higher of those maxima. Record valid, masked and exterior lengths separately.

### Selected models

The table uses **mean outer spatial cross-validation metrics** from the published training records. Each fold has equal weight. Both models use Terrain + HAND.

| Hazard | Estimator | Predictors | Samples | Outer folds | Accuracy | Precision | Recall | F1 | ROC-AUC |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Flood | LightGBM | 11 | 2,000 | 5 | 72.00% | 75.45% | 65.20% | 69.86% | 0.7778 |
| Landslide | Random Forest | 11 | 154 | 4 | 75.26% | 74.90% | 76.48% | 75.43% | 0.7796 |

Pooled out-of-fold metrics combine all held-out rows before scoring. The [research workflow](docs/RESEARCH_WORKFLOW.md) reports these separately. Mean outer F1 informed model selection, so these are development estimates. Full-data refits produce the maps and supply no additional independent performance estimate.

### Directed road coverage

[Component 01 release 1.1](docs/COMPONENT_01_INTEGRATION_GUIDE.md#component-01-release-11-for-member-3) adds the dominant hazard and the hazards reaching their individual High thresholds to road assessments and a separate 18-column handoff. The Component 02 network remains V1. See [deployment and hashes](docs/ARTIFACT_SETUP.md#component-01-road-delivery-11) for the optional delivery files.

| V1 coverage | Edges | Meaning |
|---|---:|---|
| Full | 594,559 | Valid coverage along the edge within numerical tolerance |
| Partial | 484 | Scores apply to the valid portion only |
| Unknown | 4,034 | No assessed length. All three scores are null |
| **Total** | **599,077** | **595,043 scored (99.33%)** |

Valid assessed length is 17,233,182.468 of 17,447,089.127 projected metres (**98.77%**). Opposite directions count separately, so the total cannot be interpreted as unique physical road length. An unknown score must never be replaced with zero.

## Application

| Page | What to inspect |
|---|---|
| Home | Study area, combined map preview, V1 network version and navigation |
| Interactive Hazard Map | Flood, landslide and combined layers. Select a point or enter coordinates to read the native cell and coverage status |
| Road Assessment | Load local roads at sufficient zoom, select a nearby directed edge or look up an exact ID. Compare a live assessment with the publication |
| About the System | Saved notebook tables and figures, outer-fold metrics, feature importance, methodology and validation checks |

See the [frontend guide](frontend/README.md) for interaction and troubleshooting. Road-name and location-name search are unavailable.

## Repository and data boundaries

| Path | Role and availability |
|---|---|
| [notebooks/component_1/](notebooks/component_1/) | Eight research notebooks with saved outputs needed by the evidence viewer |
| [backend/](backend/) and [backend/tests/](backend/tests/) | FastAPI application, extracted traversal kernel, evidence catalogue and regression suite |
| [frontend/](frontend/) | React source, package lock and public preview maps. Local dependencies and build output are ignored |
| [src/component_1_hazard_susceptibility/](src/component_1_hazard_susceptibility/) | Kernel extraction and map preview utilities |
| [docs/](docs/) | Research, architecture, integration and verification records |
| `qgis/`, `data/processed/`, `data/original_research/` | Local GIS projects, processed inventories, aligned factors, sampled data and provenance |
| `models/original_research/`, `outputs/original_research/` | Fitted estimators, evaluation records, raster and directed road releases |
| `data/component2/` | Approved V1 source network supplied separately |

The working baseline includes tracked changes and untracked source. Check the release contents before relying on a checkout. Large payloads are ignored. Original DMC files, DEM derivatives and the study boundary also depend on authorized storage outside this tree. See the [artifact inventory](docs/ARTIFACT_SETUP.md) for the distinction between source, local payloads and external resources.

## Windows setup and startup

The verified Windows environment used Python 3.13.7 and Node.js 22.14.0. The DMC project records QGIS 3.44.13. Jupyter notebooks contain the offline research. [requirements.txt](requirements.txt) pins the Python application and modelling stack, including FastAPI, Uvicorn, Rasterio, GeoPandas, Shapely, PyProj, Pyogrio, scikit-learn, LightGBM, XGBoost and CatBoost. The [frontend lockfile](frontend/package-lock.json) resolves React 19.3.1, Vite 8.3.4 and Leaflet 1.9.4.

For a **new authorized installation**, open PowerShell at the repository root. Use a separate environment for a fresh install. Skip installation on the preserved working system.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Push-Location frontend
npm.cmd ci
Pop-Location
```

The 21 pinned packages cover application, modelling and scientific dependencies, including SciPy, IPython and IPykernel. In VS Code, select the project virtual environment (`.venv`) as the notebook kernel. Supply external GIS inputs and published artifacts separately. Installation on a clean machine has not been independently verified.

The API reads the approved V1 artifacts from the source tree by default. To run a separate deployment, set `$env:C01_ARTIFACT_ROOT = 'D:\C01 Release\artifacts'` in the API terminal before startup. Place the approved boundary under its `dataset` directory or set `C01_STUDY_BOUNDARY` to its absolute path. Restart after changes. See [artifact setup](docs/ARTIFACT_SETUP.md) for the default sibling boundary, trust checks and relocation test.

Restore and verify the [runtime files and boundary](docs/ARTIFACT_SETUP.md) before startup. Leave saved notebook outputs intact. No notebook execution is required to serve the publication.

**Terminal 1** — start the API from the root.

```powershell
.\.venv\Scripts\python.exe -B -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

**Terminal 2** — check liveness and readiness, then start the frontend.

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
$validation = Invoke-RestMethod http://127.0.0.1:8000/validation/summary
$validation | Select-Object ready, passed, total
$validation.checks
Set-Location frontend
npm.cmd run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

Expect health status `ok`, `ready=true` and six passing checks. First validation reads large publications and may take several seconds. Visit [the application](http://127.0.0.1:5173/) or [API documentation](http://127.0.0.1:8000/docs). If already running, verify the existing services before starting another instance.

### Regression checks

From a separate PowerShell session at the root, with the complete local publication in place, run the following. The build regenerates ignored frontend output.

```powershell
.\.venv\Scripts\python.exe -B -u -m unittest discover -s backend/tests -v
Push-Location frontend
npm.cmd run lint
npm.cmd run build
Pop-Location
```

The last verified regression passed 17 tests. See the [system architecture](docs/SYSTEM_ARCHITECTURE.md) for request flows and the [integration guide](docs/COMPONENT_01_INTEGRATION_GUIDE.md) for directed keys, CSV schema, error handling and API examples.

## Interpretation and safety

DMC attribution comes from the project owner. Event dates, mapping procedures and inventory completeness remain uncertain. Background samples can contain unrecorded events. Only 77 landslide observations were eligible, mostly in Kegalle. Spatial dependence and selection on development folds limit generalization beyond these data.

Scores express relative susceptibility. They cannot establish calibrated event probabilities, real-time disaster forecasts, current closures or safe passage. Partial and unknown edges require explicit downstream treatment. Check vehicle access, network connectivity, current field conditions and official guidance separately. Independent external scientific validation, end-to-end group integration and production deployment have not been demonstrated.
