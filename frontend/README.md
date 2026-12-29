# Component 01 browser application

This React application displays published flood and landslide susceptibility and requests location and directed road assessments from FastAPI. It reads saved research evidence through the API. Model training and GIS preprocessing run outside the browser.

## Start locally

Use Node.js 22.14.0 as the tested reference. The [package scripts](package.json) and [lockfile](package-lock.json) use React and React DOM 19.3.1, Vite 8.3.4, Leaflet 1.9.4 and Oxlint 1.88.0.

1. Follow the [root startup guide](../README.md) to prepare the [required publications](../docs/ARTIFACT_SETUP.md) and start the backend. Check [readiness](http://127.0.0.1:8000/validation/summary) for six passes.
2. From this directory in PowerShell, run `npm.cmd ci` for a fresh installation only. It replaces the local dependency tree. Reuse the installed dependencies on the verified machine.
3. Run the development server and open [the application](http://127.0.0.1:5173/).

```powershell
npm.cmd run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

[App.jsx](src/App.jsx) trims whitespace and trailing slashes from `VITE_API_BASE`. Leave it unset for the default `http://127.0.0.1:8000`. Vite resolves the value during development startup or build. Restart development or rebuild the preview after an intentional change. The API permits browser origins on localhost and 127.0.0.1 using ports 5173 and 4173.

## Inspect a location or road

- **Home** (`#home`) shows the study area, published combined preview and road version. Use the navigation to switch pages.
- **Interactive Hazard Map** (`#maps`) lets you toggle flood, landslide and combined layers, adjust opacity, pan, zoom or reset. Click the map to fill the coordinate fields or enter WGS84 latitude and longitude. Request the assessment. Zoom changes the display scale. The underlying cell remains 30 × 30 m. Interior missing data and locations outside the boundary have distinct messages and unavailable scores.
- **Road Assessment** (`#roads`) loads directed lines automatically at zoom 16 or closer when the viewport is small enough. Click a road or enter coordinates and choose **Find Nearby Roads**. The form starts at 25 m. Use a positive radius up to 500 m. Select a candidate and check its highlighted line, arrow, source and target. If you already have a directed V1 ID, paste it into **Find Road**. Names are labels only.
- Select **Assess Road** to compute scores. Read valid, unknown and outside lengths alongside the maxima. Expand the published comparison and technical details to inspect agreement and provenance. Selecting a different edge clears earlier results. A partial score applies only to assessed portions. Unknown means unavailable.
- **About the System** (`#about`) presents eight stages with 29 saved tables and 14 figures. Select an item to enlarge it. The model view uses mean outer-fold metrics. Each model has 11 predictors with a separate bar scale. LightGBM counts splits and Random Forest reports impurity contributions. Compare ranks within a model. The validation view displays the six backend checks.

On narrow screens the cards stack and wide tables scroll inside their containers. The [post-cleanup browser checks](../docs/REPOSITORY_MAINTENANCE_SUMMARY.md) cover five CSS viewport sizes from 360 to 1440 pixels in Chrome. This is browser emulation, without a physical-device certification.

## Lint, build and preview

Run from the frontend directory. Preview serves the generated `dist/` assets and still needs the local API.

```powershell
npm.cmd run lint
npm.cmd run build
npm.cmd run preview -- --host 127.0.0.1 --port 4173 --strictPort
```

Open [the preview](http://127.0.0.1:4173/). A local preview does not establish production readiness.

## Troubleshooting

| Symptom | Check |
|---|---|
| API unreachable or browser blocks access | Check [health](http://127.0.0.1:8000/health), the configured base, IPv4 binding and permitted frontend origin. Check whether the requested port is already in use. |
| Health succeeds but layers, scores or evidence fail | Inspect readiness and restore the matching trusted release, boundary and saved notebooks. A missing file and a legitimate unknown score are different conditions. |
| No roads or too many candidates | Zoom further in, move inside the study area or reduce the radius. Dense searches can return a narrowing instruction. |
| Wrong direction or missing ID | Check the exact string ID and version. Reverse edges are separate. Use the current V1 network and matching assessment release. |
| Saved evidence or comparison differs | Record the failing stage or road ID and check publication digests. Avoid editing the catalogue, scientific data or notebook outputs to suppress the warning. |

Use the [integration contract](../docs/COMPONENT_01_INTEGRATION_GUIDE.md) for request examples. Scores cannot determine vehicle access, closure or route safety.
