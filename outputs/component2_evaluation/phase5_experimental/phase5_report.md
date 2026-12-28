# Phase 5 | Road gap screening in Sabaragamuwa

**Recommendation.** Use the guarded policy for an experimental review queue only. Keep the shared V1 graph and the production approval process unchanged. The wider search finds more simulated gaps, but also flags more independent road ends.

## 1. Three policies on the same graph

| Measure | Original | Expanded | Guarded |
|---|---:|---:|---:|
| Distance / heading limit | 20 m / 45° | 30 m / 60° | 30 m / 60° |
| Province pairs within range after removing existing edges | 40 | 111 | 111 |
| Province pairs sent to review | 6 | 27 | 10 |
| Eligible province pairs | 0 | 0 | 0 |
| Original 100 removed links screened in | 68 | 86 | 85 |
| New 200 removed links screened in | 86 | 170 | 169 |
| New sample screening recall | 43% | 85% | 84.5% |

The guarded policy also limits each turn through the connector to 60°, requires a feasible incoming and outgoing direction, and routes class mismatches or ambiguous tags to review. Conflicts remain blocked. Missing evidence is recorded by field and cannot authorize a repair. The original repair function still requires explicit approval.

Most of the recall gain came from widening the thresholds. The extra guard reduced the expanded provincial queue by 17 of 27 while losing one screened link on each removal set. Two original unresolved pairs remain in the ten-pair queue. Eight are new to that queue. Excluded candidates have no confirmed physical label.

## 2. Paired removal tests

Replayed the original 100 removals with identical original statuses. The additional sample used seed 50317 and 200 bidirectional links of 2–30 m between degree-two nodes, with start nodes at least 100 m apart and separated from the replay starts. Selection was independent of model scores. Both directed edges were removed in memory. These are stored links, without external verification of driveability.

On the new set, the guarded policy gained 83 links and lost 0 relative to the original. The original 20 m radius excluded 67 links by construction. The result depends on this distance distribution. No negative labels exist in the removal sets, so precision cannot be estimated from them.

## 3. Controlled cases

| Screening measure | Original | Expanded | Guarded |
|---|---:|---:|---:|
| True positives / 72 | 32 | 60 | 60 |
| False positives / 72 | 16 | 30 | 30 |
| Precision | 66.67% | 66.67% | 66.67% |
| Recall | 44.44% | 83.33% | 83.33% |
| F1 | 53.33% | 74.07% | 74.07% |
| False positive rate | 22.22% | 41.67% | 41.67% |
| Restored with perfect approvals / 72 | 16 | 30 | 30 |

The original 144 cases were replayed with exact row checks. Screening counts both eligible and review statuses. Independent dead ends and genuine gaps can have identical geometry and tags. Of 60 eligible guarded pairs, 30 were false positives. No automatic edits occurred. Known positive approvals restored 30 of 72 directed gaps with zero negative links added. This relies on correct approvals. The induced endpoint reduction is 60 of 144, or 41.67%.

**Missing access experiment.** Revealing the artificially hidden access tag in the controlled fixtures increased approved recovery from 30 to 60 of 72. This is a separate counterfactual with extra evidence. No real missing tag was filled. Treating unknown access as permission could produce invalid routes.

**Stress test.** An additional 144 designed negatives included lateral offsets, incompatible travel directions, access restrictions, tunnel conflicts and grade separation. Original, expanded and guarded screening flagged 16, 30 and 0 respectively. These deliberately targeted checks are separate from the replay. They do not estimate field accuracy.

## 4. Limitations and next decision

The thresholds are exploratory. Neither the six uncertain imagery reviews nor these simulations supply an independent TOPO benchmark. No province-wide improvement in routability or physical road accuracy is established. The guarded policy is unsuitable for automatic deployment on this evidence. Verify the ten flagged pairs independently and sample rejected pairs before adoption.

## 5. Reproduction

Run run_all.py with the project virtual-environment Python and road_network_graph directory as the first argument. Keep the Phase 1–4 automated_evaluation directory alongside this folder. The scripts overwrite only their generated results in this folder. Use normal Python with assertions enabled. Source graph and QGIS files are read-only inputs. All six V1 file hashes matched before and after.

province_summary.csv includes elapsed seconds per detector call, excluding loading. cut_results.csv contains paired removal results. candidate_audit.csv includes connector turns and missing attributes. review_queue.csv lists ten provisional candidates. scores.csv separates screening, eligibility, approval and the extra evidence scenario. stress.csv contains designed negative controls.