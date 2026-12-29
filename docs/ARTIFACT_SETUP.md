# Preparing a Component 01 V1 installation

A source checkout is only one part of this installation. Obtain the authorized working source and trusted release files from the project owner. Some source and evidence remained untracked at validation time. The original DMC inventory, large spatial files and trained binaries require separate handling. Do not upload restricted data, share local path inventories publicly or load untrusted joblib files.

## Choose the scope

| Goal | Required material |
|---|---|
| Run all pages and pass readiness | Current backend and frontend source, dependency specifications, public assets, the runtime table below and the external boundary. Keep the saved notebook outputs. |
| Run the published regression suite | Runtime set, backend tests, Python environment and available loopback socket. Keep the full publication together for audit. |
| Verify the handoff | Add the exact source GeoJSON, versioned delivery and [integration guide](COMPONENT_01_INTEGRATION_GUIDE.md). |
| Investigate or reproduce the research | Both tables, original GIS sources, complete sidecars, processed inputs, environment and guarded publication history. Preserve the approved releases before any separate experiment. |

Git status codes describe the audited workspace before documentation changes. **T** tracked, **M** tracked with local changes, **U** untracked and eligible for review, **I** ignored. A U or M entry may be missing or different at HEAD. File hashes identify the validated bytes. Ordinary Git commits intentionally omit large local payloads. Eligibility is not permission to publish a file.

## Runtime requirements

Start with the complete [backend](../backend/) and [frontend](../frontend/) source, including the deployed kernel, catalogue, package lock, public assets and [Python requirements](../requirements.txt). The API reads published model metadata and estimators, all six raster files for validation, the versioned road bundle and the eight saved notebooks. The browser uses the combined static preview on Home. Interactive requests use continuous raster values and the published network GeoPackage. The source GeoJSON is essential for reproducing the V1 delivery but is not queried for each road.

**Default boundary with both variables absent** - use the EPSG:32644 polygon file at `../dataset/ratnapura_kegalle_boundary_utm.gpkg` relative to the source root. Its size is 192,512 bytes and its SHA-256 is `5817d6b89fad0e405f7c1b49f4deba7e43585713d1d98c629740281073cbb794`.

### Portable V1 deployment

Use the trusted [source inventory](../backend/v1_artifact_inventory.json) to provision 19 files (571,843,320 bytes). Keep the exact hierarchy for four flood files, four landslide files, seven map files and three road files. The nineteenth file is the boundary. The catalogue and eight saved notebooks stay with the application source. The full research inputs and original network GeoJSON are separate from these operational files.

| Process setting | Behavior |
|---|---|
| Neither variable set | Resolve `models/` and `outputs/` from the source root and `dataset/` from its parent. |
| `C01_ARTIFACT_ROOT` set | Resolve all three directories under that absolute local root. |
| `C01_STUDY_BOUNDARY` set | Use this absolute file for the boundary with either root choice. |

In a new PowerShell terminal at the source root, substitute the local deployment path and use the approved Python environment.

```powershell
$env:C01_ARTIFACT_ROOT = 'D:\C01 Release\artifacts'
# Optional separate boundary
# $env:C01_STUDY_BOUNDARY = 'D:\Study Area\ratnapura_kegalle_boundary_utm.gpkg'
python -B -m unittest discover -s backend/tests -v
python -B -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

The API reads process settings once. Restart after changing them. [.env.example](../.env.example) documents the variables. The backend does not load dotenv files. Omit unused variables entirely. Empty values, relative paths, Windows network paths, traversal, links, junctions and unapproved files fail validation. Configuration errors can prevent startup. Missing or mismatched publications fail the relevant checks without a search of the original locations.

Verify `GET /validation/summary` reports six passes, then repeat with an independently copied layout in a fresh process. Test both layouts with the same source. Verify that the selected root supplies every operational file. A successful health response alone only indicates liveness. Keep negative tests on disposable copies. Restore trusted bytes if checks fail. Never edit historical keys, rewrite manifests or regenerate outputs to relocate a release.

The runtime table also lists source evidence. Keep those paths source-relative.

| Repository-relative file | Git | Bytes | SHA-256 |
|---|:---:|---:|---|
| `backend/research_catalogue.json` | U | 25479 | `f80d4543ae664cc6bc39c1eca8f7216144f2cae3b6346816a5c7d40fbef7ed6d` |
| `frontend/public/maps/multi_hazard_max.png` | M | 1356533 | `0c9b5c6252b551e8b7aa5f662381ad348cbff76e9bac78e50047249725483256` |
| `models/original_research/flood/step_13_15_2_seed42/flood_model.joblib` | I | 416884 | `b8fa7dd3c7762b6e388dc4e3120deec47a77477beef22ec94d16e10417a316a2` |
| `models/original_research/flood/step_13_15_2_seed42/outer_folds.csv` | U | 99603 | `ec94f54787291cb93d3263fd9d0fba3f8f11318eb146830024bc218c025e5571` |
| `models/original_research/flood/step_13_15_2_seed42/reproducibility.json` | U | 7145 | `2861d23d99fdfb3d0c132498ad43418f84919181a2e5a3fe44ec69b03ca65a98` |
| `models/original_research/flood/step_13_15_2_seed42/spatial_cv_fold_metrics.csv` | U | 6317 | `edabbacd6cdabf16ebc8159eb6bd27ee5ba69210bfce764ab113284fdd67e861` |
| `models/original_research/landslide/step_14_2_seed42/landslide_model.joblib` | I | 663113 | `4d63ab8e197d4a9006d1ea815cd344caffd61e15b39d5df3520880dd8524ff7d` |
| `models/original_research/landslide/step_14_2_seed42/outer_folds.csv` | U | 6701 | `86b6335f55b6bcd42ce8f21903f6c98db66e9d4792925fd219e7395ca67e3b7b` |
| `models/original_research/landslide/step_14_2_seed42/reproducibility.json` | U | 8346 | `42fa4f7c9e1b7491ee558b13d308ce72bc27e055b2abb73fa43ba1e1fbdaf33a` |
| `models/original_research/landslide/step_14_2_seed42/spatial_cv_fold_metrics.csv` | U | 5439 | `93bf2b71e779a5eee880551963d3594ab3194566bbe402afbbe22c049436ac16` |
| `notebooks/component_1/01_raster_validation.ipynb` | M | 2585236 | `4a9062a81dc8387d3c39977cdbf3895e90b814ad1a3c2b1955234bd2af60921e` |
| `notebooks/component_1/02_inventory_validation.ipynb` | M | 935273 | `7bc6610cb1855ef4ca722acdf8859430f7647f9cba703b0db79f6bdc1b59f054` |
| `notebooks/component_1/03_presence_sampling.ipynb` | M | 767543 | `87dc4b7a95670ea398bea2e48f18bcfcf041327d7b381ce91ebb51ed04c069b0` |
| `notebooks/component_1/04_dataset_preparation.ipynb` | M | 822239 | `ab211d0a6ee8ce8676476e83116e4dff3f7b7ac88c6d3968af8dddf91c228af4` |
| `notebooks/component_1/05_flood_model_training.ipynb` | M | 1005609 | `90540ca305e8eb9d9a53cac6953c1728c55198cae8f40f8c7a8abb57ed445dc5` |
| `notebooks/component_1/06_landslide_model_training.ipynb` | M | 960356 | `d2d04c22731d4c0487b937f4cb988bf45808cd07663407613d19e538dcf89901` |
| `notebooks/component_1/07_susceptibility_mapping.ipynb` | M | 11944994 | `8a437ceabf3651ef95e74bfa78550155df17ac48b7f24fb21cd6f8296c233847` |
| `notebooks/component_1/08_road_hazard_assessment.ipynb` | U | 4574557 | `40a01ca299567b76fc8b57ca665a0cadac5fe73cb6a3a8b91c0413dff23f9459` |
| `outputs/original_research/road_hazard_assessment/component02_v1/component03_road_susceptibility_v1.csv` | I | 154603571 | `8fc87e5d1cf815f4d07d7ae7032a0ba30584f88e836ade5458fde976b91780c0` |
| `outputs/original_research/road_hazard_assessment/component02_v1/reproducibility.json` | U | 3733 | `01bd698c1260131852c08f8494eca18e5b24ca25f8851ba2d191deff2704b981` |
| `outputs/original_research/road_hazard_assessment/component02_v1/road_susceptibility_v1.gpkg` | I | 357044224 | `114c4c989a332850776b7136e7f45d420bbca55e8a536450d161f3e65ebaa32e` |
| `outputs/original_research/susceptibility/step_15_final_seed42/flood_classified.tif` | I | 1739920 | `e89f009bf33deacd5bc0fbd3c13397fa303409eadd23032f2778d6feda30c9d3` |
| `outputs/original_research/susceptibility/step_15_final_seed42/flood_continuous.tif` | I | 18245981 | `984df22448ad74e9b94467ae1e8cb0572e767ea0f4611c29326566a9e3e0a158` |
| `outputs/original_research/susceptibility/step_15_final_seed42/landslide_classified.tif` | I | 1393299 | `49c4a5571754345a80fdc89ba9c33ad64d6f7501a73653a788832dd7eb0773f2` |
| `outputs/original_research/susceptibility/step_15_final_seed42/landslide_continuous.tif` | I | 17799123 | `3267a574db4184b09cbaf964dab6e956d6eb6812b4ff218d070ae50ef17186ad` |
| `outputs/original_research/susceptibility/step_15_final_seed42/multi_hazard_classified.tif` | I | 1712340 | `d379e7a43e0d4a05fa6f25f6fcd6448f9e21694f8db2d96ec047d7414cb90bc8` |
| `outputs/original_research/susceptibility/step_15_final_seed42/multi_hazard_continuous.tif` | I | 17880991 | `35eabc8ce613122347b4faa5913f041a6eae051ba5c20f3e06fe41246f916855` |
| `outputs/original_research/susceptibility/step_15_final_seed42/reproducibility.json` | M | 14078 | `b4d6d3ce696ab0a7b882aa23eb427d7618271320d814b57fc0a762fa3602472d` |

## Component 01 road delivery 1.1

Provision all three delivery files under `outputs/road_hazard/c01_1_1_component02_v1/` in the selected artifact root. See [Member 3 field definitions](COMPONENT_01_INTEGRATION_GUIDE.md#component-01-release-11-for-member-3). The batch delivery is separate from the 19 original V1 files.

| File | Bytes | SHA-256 |
|---|---:|---|
| `component03_road_susceptibility_c01_1_1.csv` | 163342185 | `5c758177e8ff37c5595b9a6925bea7911f7ef99fae7054fff216c1547daa97c7` |
| `road_susceptibility_c01_1_1.gpkg` | 399667200 | `8413ab6f7e7ffb4e15671fccad3341cc646197ed80d7ec7fee3ab27f4ccfd242` |
| `reproducibility.json` | 3926 | `f1733d88599d7b3688f91fe69117cdb479324b51485641992805bc4fd8fc3caf` |

The API verifies the manifest against a source pin with LF line endings, then checks both payloads during road summary and readiness validation. Keep the complete directory stable. A partial or damaged installation fails those checks. A deployment started without this directory still derives the two API fields directly from verified original scores. Its summary reports a null enhanced publication. Require the reported release `1.1` before batch handoff.

The [publisher](../backend/publish_roads.py) reads the approved V1 source files via the same environment settings. For an authorized rebuild only, run `python -B -m backend.publish_roads <new-output-root>` with a separate empty destination. It copies the GeoPackage and appends attributes, then extends each original CSV line. It refuses an existing destination. Recheck all identities before distributing any new build. A fresh timestamp changes the manifest identity. Keep the authenticated release intact.

## Research, comparison and handoff inputs

These files complete the local research record. The selected prediction tables and charts support independent evaluation review. The other two public previews are preserved products. Neither optional display assets nor the source GIS project should be confused with files needed for a readiness response.

| Repository-relative file | Git | Bytes | SHA-256 |
|---|:---:|---:|---|
| `data/component2/c2_sabaragamuwa_roads_v1.geojson` | I | 735157911 | `30f316b182d570a38d64b70bd7735ae3b4ad240bb3c9ae5da0fca0861af6af9a` |
| `data/original_research/modelling/step_12_3_seed42/flood_modelling.csv` | I | 420312 | `cf8a2f21af27f2b01464e9bee9f7e810cf8bbe5f112fd1b3fba2c9e41e618194` |
| `data/original_research/modelling/step_12_3_seed42/flood_sample_metadata.csv` | I | 558140 | `75bc9aef273cd18adfb0ffc3db911767b217c9d4e1689d77ff95785c2a17ee6c` |
| `data/original_research/modelling/step_12_3_seed42/landslide_modelling.csv` | I | 31850 | `960f9c7131c2565129f0a615f20167984d6f885a6f2792e82c28dc8f76dedf2f` |
| `data/original_research/modelling/step_12_3_seed42/landslide_sample_metadata.csv` | I | 53388 | `baf8b819263b1519de3778a9d0a92888d57aef63d204e783ab3106b3e76691cd` |
| `data/original_research/presence/step_11_8_seed42/dmc_flood_presence_n1000_seed42.gpkg` | I | 442368 | `390e39dde7906854f2783a9444b06b4c068030cc8f338826809ed19a3c3243ed` |
| `data/original_research/presence/step_11_8_seed42/dmc_landslide_presence_n77.gpkg` | I | 139264 | `781c71bd62ded42a3f8fe2f184c9e9c3e9930a5e2a4d6f70e87c12d01d6cf108` |
| `data/original_research/processed/asf_hand/2021_v1/step_13_13_3/HAND_ASF_GLO30_2021_Aligned_30m.tif` | I | 17745355 | `50acadc2a22deba41584d204b329697c08ab0a19aa287d5bb26064e7e8268fc3` |
| `data/original_research/processed/asf_hand/2021_v1/step_13_13_3/HAND_ASF_GLO30_2021_Aligned_30m_Preview.png` | U | 2045555 | `bb2e5d7062e688cd1c4f466083713b7621d887075947fb3dd7ca6c49c9ea4f6b` |
| `data/original_research/processed/asf_hand/2021_v1/step_13_13_3/preprocessing_provenance.json` | U | 43681 | `f647e5cb8ccaed20e76972487826217480dda87e95122ff9711c10e4e7e8cf05` |
| `data/original_research/processed/esa_worldcover/2021_v200/step_13_11_3/LULC_ESA_WorldCover_2021_Dominant_30m.tif` | I | 238107 | `9a98ffb8a376212b6795518f6f60508cf2a788b96c139cd1695b93ec69d964d8` |
| `data/original_research/processed/esa_worldcover/2021_v200/step_13_11_3/LULC_ESA_WorldCover_2021_Dominant_30m_Preview.png` | U | 233648 | `94a0e0bc91a9310654d585b4f5f57c786000857f8b163b65a57bfb83acbd014a` |
| `data/original_research/processed/esa_worldcover/2021_v200/step_13_11_3/preprocessing_provenance.json` | U | 35406 | `fdaf28e27fb2604b7410d4d2172d24c5fd3648293ee545117fc0f82a28e46e17` |
| `data/original_research/raw/asf_hand/2021_v1/Copernicus_DSM_COG_10_N06_00_E080_00_HAND.tif` | I | 71575259 | `b6fb614136558f9eec2594c2f60376c705ee0c3ccab10a9e787a946bbbb6c474` |
| `data/original_research/raw/asf_hand/2021_v1/Copernicus_DSM_COG_10_N07_00_E080_00_HAND.tif` | I | 74217427 | `c30ccc89ed77329c8ccd1300a3635688a952095cff94b6deb95352b3ab1f3260` |
| `data/original_research/raw/asf_hand/2021_v1/source_provenance.json` | U | 26347 | `daa4241c2c23d442688d07f2824a65d306fdf9e44b2e4df7d1811792d5678274` |
| `data/original_research/raw/esa_worldcover/2021_v200/ESA_WorldCover_10m_2021_v200_N06E078_Map.tif` | I | 34407738 | `a2de57f330a5a2e36014a3d0e86e8538f3b014d6ed8d7070165a2288a8e4b899` |
| `data/original_research/raw/esa_worldcover/2021_v200/source_provenance.json` | U | 4397 | `22cabcbc678b18b9e3ee8e5a8937dbd2cd03977cee14218fea2f8b870933fcba` |
| `data/processed/DMC_Flood_7461_Unique.gpkg` | I | 8253440 | `f060dc677905858a3675c5679397059c340c4fbc85028a92dd63e0f11e322030` |
| `data/processed/DMC_Flood_7990_Fixed.gpkg` | I | 8515584 | `a3feb95509b207e23c1eb2f3c5d383e56b9b48eff0408a8ade8dbbcd169b27e8` |
| `data/processed/DMC_Flood_Final.gpkg` | I | 8253440 | `6214d1917a9c2c931c1b774ad019682542cce3878fa7ecc1537a559a18da8679` |
| `data/processed/DMC_Landslide_79.gpkg` | I | 135168 | `38b65695b2aed27506d5bbab16fa4b091caf385bfdaac4502d8d1bce6fe294f0` |
| `data/processed/Rainfall_2020_2024_Aligned_30m.tif` | I | 51378858 | `13d644f9f7167f635f8bb4b41b76126945fe9063f6e17defac0a938e9a227198` |
| `data/processed/Rainfall_2020_2024_Final_30m.tif` | I | 51405584 | `1cb7edb00e56683967c6562507ac59e2fdca3f35d61a42fe496153a692c40983` |
| `frontend/public/maps/flood_susceptibility.png` | M | 1435380 | `fe4f2f3c09794676e1e18401c5777e49f83ed9863b644fda6773a42df19fec2a` |
| `frontend/public/maps/landslide_susceptibility.png` | M | 1299026 | `983c26c323d490551dce9cce1a9206147b6a56173c49702fa18097f69986a1e3` |
| `models/original_research/flood/step_13_15_2_seed42/confusion_matrix.png` | U | 35068 | `bd933f5c7fb57c53432c8546b6b646dc117eb4fd53ee7ff0cf9565798d2d404e` |
| `models/original_research/flood/step_13_15_2_seed42/model_comparison.png` | U | 59030 | `db5f108aa9148ee776989eb956742f97b55596bd256ac9541369c2b83bda01da` |
| `models/original_research/flood/step_13_15_2_seed42/selected_spatial_cv_predictions.csv` | U | 154007 | `941d5b553116486828a2126c89193e2c906c4331cfc46ec141433dfd7305e610` |
| `models/original_research/landslide/step_14_2_seed42/selected_spatial_cv_predictions.csv` | U | 12388 | `1d9af2174b111e3453fbc041dd674cb5c65aa70d999ec1f32d6179d520379656` |
| `qgis/Multi_Hazard_DMC_Final.qgz` | U | 778823 | `13052236b802a140dcfba3a2d65d947afa1783cfd567351c2af9bb77db1f0526` |

### Source and dependency map

- **DMC and GIS.** Keep the original Sabaragamuwa_Flood, Sabaragamuwa_Landslide and Sabaragamuwa shapefile families with geometry, index, attributes, CRS, encoding, spatial index and metadata sidecars. Processed GeoPackages document the repair, deduplication and clipping sequence. Keep the aligned rainfall auxiliary metadata `data/processed/Rainfall_2020_2024_Aligned_30m.tif.aux.xml` with its raster. It is untracked GIS metadata.
- **Elevation and hydrology.** Preserve the Copernicus source and clean DEM, projected unfilled DEM, filled reference, D8 products, stream network, district geometry, GADM and the original rainfall product. These are external GIS resources. The grid is 2,978 × 4,311 at 30 m. The required terrain and drainage inputs below are relative to the repository root in the validated layout.
- **Experiments.** ASF and ESA source_provenance.json files record tile origin and licensing. Each preprocessing_provenance.json records alignment, checks and preview evidence. Keep the HAND input and WorldCover alternative even though WorldCover was not selected. Preserve rainfall for the original mask and alternative comparisons.
- **Samples.** Notebook 03 publishes the two presence files. Notebook 04 publishes labelled modelling tables and separate metadata, including the pseudo-absence records. Preserve string IDs and original row order. The flood presence file needs its own digest verification.
- **Fits and maps.** Notebooks 05 and 06 supply estimator parameters, feature order, folds and predictions. Notebook 07 records upstream hashes, including the flood fold-metrics CSV, and sizes and hashes for its six TIFFs. Notebook 08 records the V1 GeoJSON, mapping manifest, boundary and continuous raster digests. Its CSV and GeoPackage are one release. A different graph cannot inherit these assessments.
- **Recovery and evidence.** Keep the protected prior publication directories, pre-export records and saved evidence intact. The local preservation manifest identifies their locations, exact sizes and hashes. They are recovery resources, separate from the active runtime folders. The saved notebook catalogue depends on cell identities and output contents. Do not strip outputs or resave notebooks as a setup step.

### External analysis grids

| Relative path outside Git | Bytes | SHA-256 |
|---|---:|---|
| `../03_Flood_Factors/ratnapura_kegalle_distance_to_streams_final_grid_30m.tif` | 51378876 | `0552e078c600cdabfe8e0fa8eef8dbe539d2f44f4572ba7e68802ae4b31c6b8b` |
| `../03_Flood_Factors/ratnapura_kegalle_drainage_density_final_grid_30m.tif` | 51378876 | `fe3fe0ab741f101ef20717d6e0dc443a6fa792ac0f8568ae981cb8d57e868896` |
| `../04_Terrain_Factors/ratnapura_kegalle_aspect_degrees.tif` | 51378876 | `c67c92e398741e94724dad7801fd2c2a08e8c0d264745e75ea505b2d6d58a00e` |
| `../04_Terrain_Factors/ratnapura_kegalle_flow_accumulation_ML_ready_30m.tif` | 51379288 | `dd70c11b8f8dc3331e8b3b348f4c3aae827c2b4c96c51eead3d957adc6774909` |
| `../04_Terrain_Factors/ratnapura_kegalle_profile_curvature_nodata_9999.tif` | 51382180 | `4899f2815274e6f4d3ea4c18c148ac4b417a5c378468acdea8e730eff2c823e7` |
| `../04_Terrain_Factors/ratnapura_kegalle_slope_degrees.tif` | 51378876 | `2fe558ba081f4f02ebca0dcca8ffc2abc9957047d2eab321ee70eca4d8cd2988` |
| `../04_Terrain_Factors/ratnapura_kegalle_tangential_curvature_nodata_9999.tif` | 51382180 | `a4ea70f4824e46ffc1e5e5ac156208723244e5ee71df28cbae5baaa94ff1c52c` |
| `../04_Terrain_Factors/ratnapura_kegalle_TRI.tif` | 51378876 | `0613c41eafe9b8fc6abe917b54cbb7c98476cb7fc700325bc049e3c25a7dff05` |
| `../04_Terrain_Factors/ratnapura_kegalle_TWI_final_grid_30m.tif` | 51378876 | `acad521577e217f39142b7c73f51ddfdc479eab7c603b3d7acfefce44ea637f0` |
| `../ratnapura_kegalle_DEM_filled.tif` | 51405094 | `370598a23f7d308dcf926312b4d49a660757727223acaf24f023b8fab88b1f2f` |

Open the DMC QGIS project only with the authorized GIS source layout. The project has 41 inspected local layer references. Three dependencies live under a temporary processing tree in that layout. Protect the following layers from system cleanup.

- `../Temp/processing_nBwpRg/6067b578fd334170ba7c5281528e0c11/direction.tif` (3422230 bytes, SHA-256 `c106cd65a6f0365d74dbad4115d3450b2615ee2afe5fd0be123c562136ac0a66`)
- `../Temp/processing_nBwpRg/07ffad1e04044f328b722615a8cb0507/stream_raster.tif` (1140862 bytes, SHA-256 `0aad44f242e0520ae6c92aea378e1cfc7ee7f06faffba951dda92b471b9ec855`)
- `../Temp/processing_nBwpRg/878d2eb4be334571a69d0f4fb949a176/stream_vector.gpkg` (4321280 bytes, SHA-256 `a80b3ff1d41a1c502887c12dc88cd156b7f585ba5c877518b05c8fc1a0a69289`)

The project owner keeps private source mappings and detailed operational records separately. See the [maintenance summary](REPOSITORY_MAINTENANCE_SUMMARY.md) for the preservation scope. The separate mixed historical GIS project and earlier Component 03 handoff remain on hold. They are not part of the active scoring pipeline.

## Verify and restore

1. Obtain the authorized release and trusted digest inventory. For local recovery, request the original preservation manifest, verified supplements and approved removal list from the owner. Keep every referenced directory available. Apply later approved versions and exclude retired paths. Do not blindly restore retired files, older READMEs or previous local instructions over the current tree.
2. Check each required backup path, byte count and SHA-256 before copying. Restore into a separate empty location using the manifest's relative repository, GIS and profile mappings. Keep originals intact. Verify each destination again. Reconcile external paths before starting services. Authorized users can check an individual file from the repository root with the following read-only example.

```powershell
$file = 'outputs/original_research/road_hazard_assessment/component02_v1/component03_road_susceptibility_v1.csv'
(Get-Item -LiteralPath $file).Length
(Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash
```

3. Compare the result to the table and the approved road record. Repeat for the other files. Read the manifest's source and input hashes as well as output hashes. A digest copied from an untrusted bundle does not establish its origin. The local 65-file aggregate also encodes absolute paths, so use original keys for a restoration comparison.
4. Follow the [Windows startup instructions](../README.md). Check [health](http://127.0.0.1:8000/health) and [readiness](http://127.0.0.1:8000/validation/summary). Require six passes and run the published regression suite. Check that a sample directed ID matches the published comparison and that unknown coverage yields null scores.
5. On failure, record the file, expected and actual hash and affected readiness check. Check line endings, version mixing, omitted notebook outputs and path resolution. Obtain a verified replacement under the owner's recovery procedure. Do not regenerate scientific products as a repair.

A complete clean-machine replay has not been demonstrated. The original GIS operations, local paths, notebook execution history and same-drive preservation limits remain relevant. See [research workflow](RESEARCH_WORKFLOW.md) and [architecture](SYSTEM_ARCHITECTURE.md).
