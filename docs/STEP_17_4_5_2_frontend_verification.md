# STEP 17.4.5.2 — Final frontend verification

21 December 2026 · Component 01 · Ratnapura and Kegalle · V1 directed road publication

**Verdict — CONDITIONAL PASS for local demonstration on an allowed origin.** Home, mapping, live V1 road assessment and the research viewer worked with the corrected backend. Withhold unconditional frontend sign-off. Default preview origin 4173 cannot read the API, a wide evidence table breaks smaller layouts, and the Model Evaluation screen does not show feature importance. No corrections were made.

## Environment and method

- Windows, Node 22.14.0, Vite 8.3.4, installed React/Leaflet project, Python project .venv, Chrome 159.0.8154.59 headless in disposable profiles. Used Node and Chrome DevTools Protocol with normal browser CORS enforcement. No dependency installation.
- The pre-existing IPv4 processes at 127.0.0.1 ports 5173 and 8000 were left running. The latter returned ready true with **four** checks. It is unsuitable for verifying the approved six-check implementation. Initial strict-port launches reported collisions. Those existing processes were excluded from corrected-backend results.
- Started fresh Uvicorn instances from backend.main:app on 127.0.0.1:18000. Built a temporary production bundle with the existing VITE_API_BASE setting pointing there. Used localhost:5173 on IPv6 loopback for the allowed origin, with Chrome resolving localhost to ::1. Also tested 127.0.0.1:4173. The application served on 5173 used its production assets until the separate development smoke test. All verification servers were stopped. Anyone using the pre-existing port 8000 should verify the active process before relying on its readiness response.
- Five CSS viewports at device scale 1. Used Chrome input events for keyboard, map clicks and dragging. Used DOM controls and native input events for forms and navigation. Collected browser network, console, DOM and frame timing observations. All positive cases used local API responses. A browser test wrapper observed response copies, delayed selected responses and supplied isolated errors. The disconnect experiment used a process-local pause at the first raster cell and logged the actual backend cancellation checkpoint. No frontend or backend source file was edited.
- Results cover one browser engine, representative interactions and four directed roads. They do not establish production capacity, exhaustive network-wide live validation or final Component 02/03 integration.

## Startup, build and home

Commands from frontend using separate temporary output directories to preserve the existing dist folder

```powershell
npm.cmd run lint
npm.cmd run build -- --outDir "$env:TEMP\c01preview17452"
$env:VITE_API_BASE = "http://127.0.0.1:18000"
npm.cmd run build -- --outDir "$env:TEMP\c01preview17452b"
```

The browser harness launched the installed Vite executable directly using the equivalent of the following commands in separate processes. The API environment setting applied to development and to the second build.

```powershell
node node_modules/vite/bin/vite.js --host 127.0.0.1 --port 5191 --strictPort
node node_modules/vite/bin/vite.js preview --outDir "$env:TEMP\c01preview17452b" --host 127.0.0.1 --port 4173 --strictPort
node node_modules/vite/bin/vite.js preview --outDir "$env:TEMP\c01preview17452b" --host ::1 --port 5173 --strictPort
node node_modules/vite/bin/vite.js --host ::1 --port 5173 --strictPort
```

| Case | Expected | Observed | Status |
|---|---|---|---|
| Lint and dependency resolution | Exit 0, installed dependencies sufficient | Oxlint exit 0. No missing dependency or install | PASS |
| Production build | Bundle and copy map assets | Restricted first attempt failed with EPERM reading preview PNGs. With read access, both builds passed in 526 and 329 ms, 27 modules. Vite warned external output would be preserved. JS 417.79 kB, gzip 128.83 kB, CSS 41.06 kB | PASS |
| Development server | Start and retrieve corrected API data on allowed origin | Vite started on 5191 for startup isolation. Allowed-origin dev restart ready in 367 ms. Home V1 and flood tiles loaded from corrected service | PASS |
| Production static serving | Load HTML, styles, JS and previews | Preview served on both origins. All three bundled PNG hashes matched frontend/public/maps. Home shows only the combined preview, decoded width 1280 px | PASS |
| Default preview API access | Browser can read published data | Chrome blocked /roads/summary from 127.0.0.1:4173 with MissingAllowOriginHeader. Home displayed version unavailable. Reproduced against corrected backend. Backend CORS allows localhost and 127.0.0.1 on 5173 only | FAIL |
| Supported origin | Browser can read API, no unexpected exceptions | Production and development on localhost:5173 loaded. No unexpected runtime exceptions or failed requests in the normal cases. Deliberate 404, blocked tiles, aborted requests and 4173 failure were recorded separately | PASS |
| Navigation and primary links | Four destinations and both Home actions work | Home, Interactive Hazard Map, Road Assessment and About reachable. Both action links opened their expected pages | PASS |
| Description, version and safety | Identify study area and limits | Ratnapura and Kegalle, Component 02 V1, gray unknown coverage, screening alongside official guidance, no closure or safe-travel guarantee | PASS |

[Home screenshot](step_17_4_5_2_evidence/home.png)

## Interactive Hazard Map

| Case | Expected | Observed | Status |
|---|---|---|---|
| Initial extent and boundary | Fit both districts | Desktop boundary 294 × 429 px inside 731 × 549 px map including borders. Fitted again on resize and reset | PASS |
| Layers, legend and opacity | Flood, landslide and combined imagery with continuous 0–1 scale | All loaded. Ticks 0, 0.25, 0.50, 0.75 and 1. Unknown and transparent outside distinguished. 45% control produced opacity 0.45 | PASS |
| Zoom, drag and reset | Map responds and returns to overview | Zoom changed visible path dimensions, drag moved it 84 px and reset restored 294 × 429 extent. Results label 30 × 30 m native resolution. No claim of increased native detail. Road overlay text explicitly says zoom enlarges the same cells | PASS |
| Coordinate entry | Match backend at latitude 6.709289142140273, longitude 80.65164185288731 | Valid, row 2536 column 1868. Displayed flood 0.0696, landslide 0.3357, combined 0.3357, matching four-decimal API values | PASS |
| Interior unknown | Preserve nulls at 6.4759915390478575, 80.82110790353377 | Unknown in-study coverage, row 3396 column 2492, three Unavailable values | PASS |
| Outside | Distinct status at 0, 0 | Outside study area, three Unavailable values | PASS |
| Map click | Populate coordinates and assess on Analyze Location | Valid click at row 2538 column 1864 gave 0.5186 / 0.5659 / 0.5659. Overview center click also exercised an outside point. Both matched API | PASS |
| Invalid and delayed inputs | Range validation and visible loading | Latitude 91 rejected. Delayed lookup displayed Reading native raster scores | PASS |
| Unavailable service | Show actionable errors and recover | Injected 503 for metadata showed unavailable and Retry map. Retry loaded flood. Location error displayed. Nine intentionally blocked landslide tiles produced a warning distinguishing location availability | PASS |

[Desktop map](step_17_4_5_2_evidence/hazard.png) · [393 px map](step_17_4_5_2_evidence/mapmobile.png)

## Road Assessment

| Case | Expected | Observed | Status |
|---|---|---|---|
| Overview and viewport | Suppress network below supported zoom, query local view at level 16 or closer | Zoom-in prompt at overview. 75 m search fitted a local area and rendered 39 directed paths for 39 API features, limit 1500 | PASS |
| Dense and oversized queries | Preserve query limits and explain excessive density | 500 m nearby returned narrow_search and smaller-radius instruction. Simulated bbox zoom_in showed zoom-in instruction. Radius 501 rejected. No real 6,000-candidate overflow forced | PASS |
| Exact 0.05° frontend boundary | Match corrected backend tolerance | Leaflet did not produce an exact threshold in the browser tests. RoadAssessment.jsx still compares spans directly with >. Potential boundary discrepancy requires a targeted check | NOT TESTED |
| Nearby, direct click and selection | Search without an ID, choose a directed candidate | 7.2420527 N, 80.2116326 E, 75 m returned 17 candidates. Actual pointer click on a rendered road returned 14. Selected C2_3464794530_5764078202_0 from the list | PASS |
| Exact ID and reverse | Preserve source and target, highlight and point in the correct direction | Forward and reverse IDs exchanged endpoints. Orange path present. Arrow rotations 41.1097° and −138.89° differed by 180° | PASS |
| Coverage, lengths and diagnostics | Match live results, valid percentage, all four lengths and intersection counts | All four sampled responses agreed at displayed precision. Partial case showed 27 visited, 25 valid, 2 masked and 1 in-study part | PASS |
| Published comparison | Compare live values against saved V1 | All four API comparison flags true. Expanded partial table showed equal scores, lengths, class and valid percentage. GeoPackage SHA-256 matched the publication manifest and independent read-only SQLite lookup agreed on all four records | PASS |
| Provenance and copy | Show eight matching hashes and provide copy feedback | Technical values matched response provenance. Manifest copy reported Copied. Road ID copy exercised text-selection fallback. System clipboard contents were not read | PASS |
| Invalid ID and empty search | Distinguish absent ID and empty area | Nonexistent ID returned 404 with V1 explanation. 0, 0 at 75 m returned no V1 roads | PASS |
| Loading and error recovery | Prevent repeat assessment, display errors and retry setup | Assess disabled during paused traversal. Isolated 503 messages visible for assessment and network metadata. Retry restored the map | PASS |

### Representative published comparisons

Scores are ordered flood / landslide / combined. Lengths are projected / valid / unknown inside / outside in metres. Reverse edges share the same geometry and do not provide independent geographic coverage.

| V1 road ID | Class | Displayed scores | Lengths | Valid | Status |
|---|---|---|---|---:|---|
| C2_3484230373_3484230294_0 | Full | .8276 / .2720 / .8276 | 3658.296 / 3658.296 / 0 / 0 | 100.00% | PASS |
| C2_3484230294_3484230373_0 | Full | .8276 / .2720 / .8276 | 3658.296 / 3658.296 / 0 / 0 | 100.00% | PASS |
| C2_-141256193133730630_912270527_0 | Partial | .6089 / .3284 / .6089 | 624.471 / 567.319 / 57.151 / 0 | 90.85% | PASS |
| C2_2081182847_2081182883_0 | Unknown | Unavailable for all three | 728.353 / 0 / 728.353 / 0 | 0.00% | PASS |

[Nearby roads](step_17_4_5_2_evidence/nearby.png) · [Partial comparison](step_17_4_5_2_evidence/road.png) · [Mobile provenance](step_17_4_5_2_evidence/roadmobile.png)

## About the System

| Case | Expected | Observed | Status |
|---|---|---|---|
| Methodology and limits | Explain training, maps and road calculations without probability or safety claims | Eight workflow stages, maximum fusion, positive-length traversal, partial and unknown coverage, exploratory spatial CV and safety limitations displayed | PASS |
| Evidence controls | All selectors render, enlarge and close | Eight stages, 43/43 items, 29 tables and 14 figures. Matched request ID, label, saved output hash in DOM and table row count or decoded figure. Opened and closed all dialogs. Escape closed the mobile dialog | PASS |
| Model metrics | Match API means to three decimals | Accuracy/F1/ROC-AUC/precision/recall for LightGBM .720/.699/.778/.754/.652 and Random Forest .753/.754/.780/.749/.765. All ten matched | PASS |
| Feature importance | Present model-specific importance values | Model Evaluation says importance panels are planned. No dedicated display, no importance selector by title and no feature endpoint consumption on this page | FAIL |
| Readiness | Display corrected publication checks | API ready true. Six PASS rows rendered including authoritative boundary/live network and saved evidence. UI lists individual checks without a separate aggregate ready badge | PASS |
| Copy quality | Legible methodology and loading messages | Stage 08 shows “Exact line?cell intersection”. Home and validation pending strings also end with literal question marks | FAIL |

The evidence viewer explicitly distinguishes saved notebook evidence from independently linked current outputs. No end-to-end Component 02 or 03 integration was verified.

[Six readiness checks](step_17_4_5_2_evidence/validation.png) · [Mobile research figure](step_17_4_5_2_evidence/figuremobile.png)

## Request races and cancellation

| Case | Expected | Observed | Status |
|---|---|---|---|
| Switch roads during assessment | Cancel old work and show latest road | Paused the full edge at first raster lookup. Selecting the partial edge aborted the browser request. Server logged the real cancellation checkpoint. Only the partial result appeared | PASS |
| Rapid layers | Only final tiles remain | Landslide, flood and combined changes 30 ms apart left complete combined tiles at 45% opacity | PASS |
| Repeated locations and nearby | Prevent delayed responses from replacing new results | Delayed first responses by 850 ms. Earlier signals aborted. New valid raster point and new empty nearby search remained visible | PASS |
| Rapid viewport movement | Keep latest directed paths | Delayed 39-edge viewport was aborted. Final viewport had exactly 37 drawn paths for 37 returned records | PASS |
| Navigation during request | Discard pending response | Left for Home while an assessment response was delayed. Signal aborted and no road result returned to Home | PASS |

These checks establish behavior for the exercised sequences. Cancellation remains cooperative. A single native call or shared initialization can finish before the next checkpoint.

## Responsive layout and keyboard

Map dimensions are measured client areas in CSS pixels. The last column is document width with Stage 08 Verified V1 publication open. A narrower document can reflect the browser scrollbar.

| Viewport | Hazard map | Road map | Home, maps and roads | Workflow document width | Workflow result |
|---|---:|---:|---|---:|---|
| 1440 × 900 | 729 × 547 | 665 × 547 | PASS | 1425 | PASS |
| 1366 × 768 | 661 × 466 | 597 × 466 | PASS | 1351 | PASS |
| 768 × 1024 | 480 × 623 | 476 × 623 | PASS | 981 | FAIL |
| 393 × 852 | 322 × 388 | 318 × 388 | PASS | 763 | FAIL |
| 360 × 800 | 289 × 388 | 285 × 388 | PASS | 763 | FAIL |

- **FAIL — inline table overflow.** At 360 px the page was 345 px wide before the Stage 08 publication table opened. It became 763 px wide. The 317 px workflow container acquired a 749 px grid track, and the table and its scroll wrapper both measured 689 px. Enlarge began at x=655. The 307 px modal itself fit and scrolled internally. The issue reproduces without opening provenance. The single 1fr track under 1080 px is a likely contributor. The tested Stage 05 figure fit on phone and tablet.
- **PASS — sampled navigation and controls.** Four main links remained present at every width. No page overflow on Home, maps or roads. Long road IDs and technical hashes wrapped. Tab reached Skip to content, brand and Home with a 3 px visible outline. The dialog focused Close and accepted Escape.
- **NOT TESTED — full accessibility and physical devices.** Figure labels are small at 257 px displayed width. Manual checks should cover touch selection, pinch zoom, screen-reader alternatives for road lines, keyboard-only navigation through every form and evidence item, 200% text scaling and clipboard permissions in a normal browser.

[360 px overflow](step_17_4_5_2_evidence/overflow.png) · [Enlarged table](step_17_4_5_2_evidence/dialog.png)

## Performance

Local browser observations in milliseconds. Resource timing measures request duration. JSON timing includes receipt and decoding a cloned response. Display estimates use DOM readiness and two animation frames where available, or the stated polling observation. They include browser scheduling and do not isolate pure paint or transport time. Backend calculation is a subset of request time.

| Case | Browser observation | Request or server detail |
|---|---|---|
| Initial production Home | Load event 125.7, first contentful paint 264 | V1 summary JSON available at 10,216.9 after its request started. The shell rendered much sooner than the dataset version |
| Hazard switches | Landslide 629, combined 879, repeat flood 29 | Sampled landslide tile requests 113–233 and combined 151–308. Repeated flood benefited from caching |
| Road viewport | 299 from nearby submit to sampled frame with 39 paths | Bbox started after 234, including debounce. Bbox JSON 16.5 |
| Nearby search | 45 to candidate display | JSON 23 |
| First full assessment after selection | 99 to result | JSON 66, backend 54.16, calculation 47.65 |
| Same edge repeated | 62 to result | JSON 39, backend 33.21, calculation 30.19 |
| 43 evidence items | Click to displayed content min/median/max 28/48/112 | Resource durations 3/10/63 |
| Validation display | 5795 to six rendered checks | JSON 5765. Road summary and models had been requested earlier |

**PASS for measured interactions.** No performance budget was supplied. The first assessment is cold for the assessment action only. Home, network setup, map metadata and exact ID lookup already initialized shared dependencies. **NOT TESTED** — a completely cold backend POST via the normal UI, throttled networks, sustained traffic and cross-browser timings.

## Follow-up and files

Recommended manual checks before sign-off, in order

1. Verify the intended deployment origin and check the active backend returns all six readiness checks. Repeat preview navigation and data access on that origin.
2. Reproduce Stage 08 → Verified V1 publication at tablet and phone widths. Inspect each wide table and reach Enlarge without scrolling the whole page horizontally.
3. Review missing importance information, wording, and readability with the research owner. Verify the live V1 road workflow on a touch device and a second browser engine.

Created this report and the ten linked Chrome PNG captures under docs/step_17_4_5_2_evidence/. Temporary builds c01preview17452 and c01preview17452b, five c01frontend_*.cjs browser harnesses and isolated c01web-* profiles/captures were created under the user TEMP folder. Vite reported dependency re-optimization in its local cache. The original dist directory was preserved. No application source, published research artifact, notebook, model or V1 dataset was edited. No packages installed, Git staging, commits or pushes. Pre-existing working-tree edits were preserved.

Verification stops at STEP 17.4.5.2 pending manual approval.
