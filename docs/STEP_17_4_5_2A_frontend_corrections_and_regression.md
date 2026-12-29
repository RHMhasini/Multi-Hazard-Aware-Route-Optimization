# STEP 17.4.5.2A — Frontend corrections and final regression

21 December 2026 · Component 01 · Local Windows workspace · V1 directed road baseline

**Corrected local build — PASS. Existing default IPv4 session — CONDITIONAL PASS pending restart approval.** Both Chrome development and production-preview sessions reached the updated six-check API on IPv6 loopback port 8000. The owner-managed IPv4 listener is still running older code. Production deployment readiness is **NOT TESTED**.

## Existing process and test isolation

The project’s Uvicorn listener at 127.0.0.1:8000 was PID 28360, with launcher PID 25092. The command line used this workspace’s .venv Python and `-B -m uvicorn backend.main:app --host 127.0.0.1 --port 8000`. It reported four checks before and after the work. Vite PID 27000 was listening on 127.0.0.1:5173. Neither existing process was terminated. Manual approval was requested for the backend restart and had not arrived at report time.

The corrected local verification ran a separate instance of the same FastAPI application on [::1]:8000. The application’s existing VITE_API_BASE configuration selected this address. Chrome 159.0.8154.59 headless used localhost:5173 on IPv6 for development and 127.0.0.1:4173 for preview. Scenarios used isolated browser profiles, normal CORS enforcement, DOM controls, real map pointer events and local published files. No test port is embedded in application code. The shipped default remains http://127.0.0.1:8000. Test servers have exited.

## Findings and changes

| Issue | Reproduction before editing | Correction and observed result | Status |
|---|---|---|---|
| Preview API access | Existing policy admitted only port 5173. OPTIONS for 127.0.0.1:4173 returned 400 Disallowed CORS origin. Previous browser report recorded the blocked GET. | Added both loopback hostnames on 4173. Restricted allowed methods to GET and POST and configured Content-Type for JSON. All four allowed origins returned 200 with the exact origin on POST preflight. localhost:4199 returned 400 without an allow-origin header. Chrome preview read the API and posted assessments. | PASS |
| Responsive tables | Reproduced the 763 px phone and 981 px tablet page widths. The single 1fr grid track inherited a minimum based on content width, allowing tables to expand their parent. | Changed the narrow workflow track to minmax(0, 1fr). Existing table wrappers now scroll locally. No page overflow suppression, column removal or cell truncation. | PASS |
| Model interpretation | Model Evaluation said importance panels were planned. | Added separate native importance charts inside the existing section using the two feature endpoints. All 22 exact values, predictor names, units, methods and bar widths verified at every size. | PASS |
| Text | The catalogue contained a literal question mark in “Exact line?cell intersection”. Two pending messages had literal trailing question marks. | Stage 08 now says “Exact intersections between road lines and raster cells capture short crossings.” Home and validation use an ellipsis. Preserved query delimiters and original notebook outputs. All four edited files decoded as UTF-8 with zero replacement characters. | PASS |
| Active default listener | Old process reports 4/4, lacks the new preview policy. | Updated instance verified 6/6 on the same port via IPv6. No manual restart permission received for IPv4. | NOT TESTED for the corrected instance at 127.0.0.1:8000 |

Normalizing surrounding whitespace and trailing slashes on VITE_API_BASE avoids duplicate path separators. The charts use semantic definition lists with text values and decorative CSS bars. Each model is sorted independently. The longest bar is the maximum within that model. The interface explains the methods cannot be directly compared and do not establish causality. No scientific values were recalculated or rounded for the chart labels.

## Responsive evidence

Reviewed the [previous report](STEP_17_4_5_2_frontend_verification.md), [overflow capture](step_17_4_5_2_evidence/overflow.png) and [dialog](step_17_4_5_2_evidence/dialog.png). Each row below covers 29 tables and 14 figures across all eight stages. The browser compared table text with API cells, checked figure decoding, matched item identity and output hashes, exercised enlarge and close, and moved every overflowing inline wrapper horizontally.

| CSS viewport | Stage 08 document width before → after | Stage 08 wrapper / content px | Locally scrollable tables | Items passed | Importance values passed |
|---|---:|---:|---:|---:|---:|
| 1440 × 900 | 1425 → 1425 | 789 / 789 | 11 | 43/43 | 22/22 |
| 1366 × 768 | 1351 → 1351 | 721 / 721 | 12 | 43/43 | 22/22 |
| 768 × 1024 | 981 → 753 | 434 / 689 | 17 | 43/43 | 22/22 |
| 393 × 852 | 763 → 378 | 290 / 689 | 24 | 43/43 | 22/22 |
| 360 × 800 | 763 → 345 | 257 / 689 | 25 | 43/43 | 22/22 |

**PASS** — 215 item/viewport combinations with no document overflow. The 15 px difference from viewport width is the browser scrollbar. On the smallest screen, Enlarge moved from x=655 to x=223 with a width of 78 px. Chart rows fit without horizontal scrolling. The desktop cards remain side by side, stacking at 1080 px and below.

[360 px evidence](step_17_4_5_2A_evidence/table360.png) · [Tablet evidence](step_17_4_5_2A_evidence/table768.png) · [Desktop charts](step_17_4_5_2A_evidence/importance1440.png) · [Phone chart](step_17_4_5_2A_evidence/importance360.png)

## Functional regression

| Test | Expected and actual | Status |
|---|---|---|
| Home and navigation | Four existing pages reachable, published combined preview decoded at 1280 px width and V1 displayed | PASS |
| About and metrics | All ten displayed values matched the selected outer spatial CV means at three decimals. Accuracy, F1, ROC-AUC, precision and recall were .720/.699/.778/.754/.652 for flood and .753/.754/.780/.749/.765 for landslide | PASS |
| Flood importance | GET /features/flood returned LightGBM split-count importance in splits. All 11 DOM values matched, led by Aspect 490, Elevation 421 and HAND_m 388 | PASS |
| Landslide importance | GET /features/landslide returned Random Forest impurity-based relative contributions. All 11 DOM values matched, led by TRI 0.16067407091589314 | PASS |
| Importance fallback | Delayed response showed loading. Simulated 503 and available=false responses showed error and unavailable explanations respectively | PASS |
| Readiness | Six PASS rows and ready true in both modes, including active boundary/network and saved evidence | PASS |
| Hazard map | Flood, landslide and combined tiles loaded. Rapid changes retained only the final combined layer, opacity 45%. Zoom, drag, reset, map click and responsive sizing worked | PASS |
| Locations | At 6.709289142140273 N, 80.65164185288731 E scores were .0696/.3357/.3357. Interior masked point 6.4759915390478575 N, 80.82110790353377 E and exterior 0,0 showed distinct statuses with three Unavailable values each | PASS |
| Road selection | 75 m search gave 17 candidates, map click gave 14, selection worked. Nearby overflow, empty area and invalid ID gave appropriate feedback. Viewport paths matched 39 then 55 returned records | PASS |
| Cancellation | A process-local pause at the first raster lookup allowed a real browser road switch. The backend cancellation checkpoint fired, and only the newly selected partial edge appeared. Delayed nearby and location responses were discarded. Leaving during assessment cleared the result | PASS |
| Errors and console | No unexpected exceptions or failed requests. Negative controls included a deliberate nonexistent ID 404, nine blocked tiles, delayed requests and isolated 503s. Recovery and loading messages displayed. Development navigation produced five cancelled requests | PASS |

[Development readiness](step_17_4_5_2A_evidence/development.png) · [Production-preview readiness](step_17_4_5_2A_evidence/preview.png)

### Representative browser road results

Each result matched its live API values, all four coverage lengths, percentage, raster diagnostics, eight provenance values and the Notebook 08 comparison. The expanded comparison displayed the match. The two opposite directions had reversed source and target and arrow rotations about 180° apart.

| Directed V1 road | Coverage | Flood / landslide / combined | Result |
|---|---|---|---|
| C2_3484230373_3484230294_0 | Full | .8276 / .2720 / .8276 | PASS |
| C2_3484230294_3484230373_0 | Full | .8276 / .2720 / .8276 | PASS |
| C2_-141256193133730630_912270527_0 | Partial, 90.85% valid | .6089 / .3284 / .6089 | PASS |
| C2_2081182847_2081182883_0 | Unknown | All unavailable, null in API | PASS |

These four browser cases and the eleven representative backend fixtures do not constitute exhaustive live network assessment. Results describe relative susceptibility. Final group integration and real-time operational routing were outside this stage.

## Commands and measurements

From the project root, the backend command was

```powershell
.\.venv\Scripts\python.exe -B -u -m unittest discover -s backend/tests -v
```

**PASS** — 17 passed, 0 failed, 0 errors, 0 skipped in 21.350 s. Previous corrective backend suite took 20.967 s. Expected warnings came from temporary missing and inconsistent artifact fixtures.

Frontend commands from frontend in an isolated shell

```powershell
npm.cmd run lint
npm.cmd run build -- --outDir "$env:TEMP\c01preview17452a_final"
$env:VITE_API_BASE = "http://[::1]:8000/"
npm.cmd run build -- --outDir "$env:TEMP\c01preview17452a_ipv6"
```

**PASS** — Oxlint exit 0. Vite 8.3.4 transformed 27 modules. Default and isolated builds took 529 and 332 ms. JS 419.40 kB, gzip 129.25 kB. CSS 41.63 kB, gzip 12.44 kB. The external output directory warning was expected. The existing dist folder was preserved. For browser verification the harness used Vite’s local executable with strict ports, preview on 127.0.0.1:4173 and development on ::1:5173, with the API environment setting above.

| Local observation, ms | Previous | Current |
|---|---:|---:|
| Home load event / first contentful paint | 126 / 264 | 127 / 228 |
| Home V1 summary JSON | 10217 | 7859 |
| Landslide / combined / cached flood switch | 629 / 879 / 29 | 593 / 464 / 28 |
| Nearby JSON / displayed candidates | 23 / 45 | 15 / 41 |
| First selected road JSON / observed result | 66 / 99 | 57 / 117 |
| Repeat road JSON / observed result | 39 / 62 | 41 / 67 |
| Desktop evidence display min / median / max | 28 / 48 / 112 | 30 / 48 / 83 |
| Validation JSON / six rendered checks | 5765 / 5795 | 2996 / 3033 |
| Flood / landslide importance JSON | Unavailable in UI | 2264 / 2603 |

The first and repeat road calculations took 38.42 and 30.11 ms within backend requests of 46.36 and 34.27 ms. Network setup was already initialized. Browser result observation includes automation polling, JSON decoding and scheduling. Evidence timing includes two animation frames. The flood loading test delayed delivery after the JSON copy was received. Single-run cache states and test order vary. These samples do not establish production performance.

## Standard local startup

Use the following once the approved project listener is available or the corresponding port is free. Do not start a second copy on an occupied address. From the workspace root in a backend terminal

```powershell
.\.venv\Scripts\python.exe -B -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

From another terminal, verify the process returns ready true with six passing checks. Then start the development server if needed.

```powershell
Invoke-RestMethod http://127.0.0.1:8000/validation/summary
Set-Location frontend
npm.cmd run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

For the production bundle preview from a separate clean terminal at the workspace root

```powershell
Set-Location frontend
npm.cmd run build
npm.cmd run preview -- --host 127.0.0.1 --port 4173 --strictPort
```

Open http://127.0.0.1:5173 or http://127.0.0.1:4173. VITE_API_BASE can supply a different public API root before starting Vite or building. Rebuild when changing the preview bundle’s API root. Future group deployment requires explicit approval of its frontend origin, network configuration and deployment testing. Keep credentials out of Vite variables.

## File accounting and limits

Edited backend/main.py, backend/research_catalogue.json, frontend/src/App.jsx and frontend/src/App.css. Created this report and six linked PNG captures in docs/step_17_4_5_2A_evidence/. The two temporary build directories, Chrome profiles and three c01frontend_*.cjs verification harnesses were created under user TEMP. Vite may refresh its local cache. No dependency, scoring algorithm, research notebook, dataset, model, raster or scientific manifest was added or changed. The existing four pages were preserved. No Git staging, commits or pushes.

**Publication integrity — PASS.** Before and after, SHA-256 of the sorted JSON dictionary of absolute file paths to SHA-256 digests for 65 files was identical. Coverage included model and map publications, V1 road outputs, notebooks, study boundary and recorded source/input files. The installation-specific aggregate was `72b03bf7d73ac4f3df3685c089b2af83ebcc54cdb003a0bac5e00f796a8c3ffb`.

**NOT TESTED** — physical devices, screen readers, other engines, long-duration load, hosted infrastructure and the updated application on the occupied IPv4 listener. The isolated test backend was closed. Await manual approval before restarting the owner-managed listener or advancing to another stage.
