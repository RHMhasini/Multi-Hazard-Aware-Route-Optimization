# Component 01 repository maintenance summary

Component 01 estimates relative flood and landslide susceptibility for Ratnapura and Kegalle and assesses directed road edges. The repository audit traced the inputs, code, saved evidence and publications needed to reproduce V1. Component 02 supplies the approved road network. Component 01 publishes a versioned handoff for Component 03. Network construction and route optimization remain with their respective teams.

## What the audit preserved

The dependency review followed notebook inputs and exports, application and test references, publication records and GIS project dependencies. It distinguished the active eight-notebook workflow from earlier processing scripts, superseded datasets and outputs. Alternative predictor configurations, sampling experiments and model comparisons remain part of the research evidence.

Before cleanup, the team recorded relative paths, sizes and SHA-256 digests and verified the preserved copies against the originals. The main preservation inventory covered 254 entries. A separate copy of the preservation report brought the verified total to 255. Detailed operational audit records and recovery mappings are preserved separately with the project owner.

The approved cleanup removed 37 files on 22 December 2026. Historical copies were verified for 30 files. The other seven were generated Python bytecode. No directories were removed. The earlier road handoff and mixed-purpose GIS project were retained for comparison and recovery. Two generated SVGs matched the public assets byte for byte. They stayed in place pending a check for active use. Historical copies are outside the active scoring workflow.

## Historical post-cleanup results

| Check | Recorded result |
|---|---|
| Research snapshot | 65 of 65 files matched |
| Publication digests | 108 of 108 references matched across flood (20), landslide (30), mapping (50) and roads (8). A file can appear in several checks. |
| Backend | 17 tests passed in 32.195 seconds. All 21 operations and six readiness checks passed. |
| Live assessment | 11 directed edges matched the publication, covering three full, four partial and four unknown cases. This was a sample of the network. |
| Browser | 215 of 215 checks passed across five emulated Chrome viewports from 360 to 1440 pixels wide. Each covered 29 tables and 14 figures. |

See the [system validation record](STEP_17_4_5_5_final_system_validation.md) for the original validation scope. The results above describe the later cleanup regression. They do not establish physical-device compatibility or exhaustive live traversal.

## Current V1 safeguards

Git exclusions cover the large local inputs, modelling datasets, model binaries, published raster and road payloads, recovery directories, environments, credentials and temporary files. The [exact-path attributes](../.gitattributes) disable text conversion on 19 hash-sensitive files. Preserve their bytes, including saved notebook outputs. Review staged content separately because ignore rules do not affect tracked history and text attributes do not disable every possible filter.

The 28 December 2026 documentation review reconfirmed the 19 protected files, 65-file snapshot, 108 publication checks and 43 catalogue fingerprints. All 37 retired paths remained absent. The review checked integrity without rerunning training, exports or the historical browser suite.

## Recovery and limits

Obtain the approved external GIS inputs and publications through the authorized group. Follow the [artifact setup guide](ARTIFACT_SETUP.md). Verify the trusted manifest, sizes and digests before copying and verify the destination again. Apply approved supplements and the removal record so older copies cannot overwrite subsequent work or reintroduce obsolete files.

Some readiness checks depend on recorded absolute paths. External GIS dependencies include temporary resources that need independent preservation. Same-drive backups remain vulnerable to disk failure. Clean-machine restoration, Component 03 acceptance and end-to-end group integration remain unverified. Keep detailed research evidence within the authorized group.
