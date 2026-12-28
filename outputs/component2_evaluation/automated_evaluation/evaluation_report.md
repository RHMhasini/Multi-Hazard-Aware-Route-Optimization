# Component 2 | Sabaragamuwa road graph evaluation

**Decision.** Keep Shared V1 as the development baseline. The tested pipeline made no real repairs. The six manually reviewed candidates remain unresolved. Measured connectivity was unchanged. The evidence does not establish physical road accuracy or suitability for emergency dispatch.

## 1. Graph integrity and directed reachability

| stage | nodes | edges | weak | strong | ends | reach |
| --- | --- | --- | --- | --- | --- | --- |
| raw | 297581 | 599077 | 196 | 222 | 8106 | 96.970003% |
| cleaned | 297581 | 599077 | 196 | 222 | 8106 | 96.970003% |
| direction_normalized | 297581 | 599077 | 196 | 222 | 8106 | 96.970003% |
| topology_repaired | 297581 | 599077 | 196 | 222 | 8106 | 96.970003% |
| shared | 297581 | 599077 | 196 | 222 | 8106 | 96.970003% |
| OSMnx | 20669 | 45932 | 196 | 203 | 8134 | 94.405809% |

Raw, cleaned, direction-normalized, topology-repaired and shared GraphML files have identical node IDs and directed (source, target, key) multisets. We used this exact equality to reuse raw structural metrics. Attributes can differ. The largest weak and strong components contain 293,043 and 293,031 nodes. There are zero isolated nodes, self-loops or duplicate edge keys in V1. The 8,106 endpoints have one distinct non-self neighbor across both directions. Legitimate dead ends are included. The observed change in endpoint count is zero. Reduction among confirmed repairable stubs is undefined because none was independently confirmed.

Reachability counts all ordered pairs of distinct nodes via transitive closure on the strongly connected component graph. V1 reaches 85,870,966,055 of 88,554,153,980 pairs. This measures existence of a directed path. It ignores traffic, access legality, turn restrictions, hazard closures and vehicle class.

### Component 1 compatibility

Verified 599,077 unique road IDs mapped to 300,027 segment IDs across GraphML, the roads GeoJSON, road ID CSV and segment mapping CSV. No missing or mismatched IDs. All five published export hashes match metadata. Six local V1 files including metadata matched before and after. The external consumer was not run.

## 2. OSMnx baseline

OSMnx 2.1.1 default simplify_graph ran on raw directed topology with coordinates. We omitted edge attributes for this unweighted test. Node count fell by 93.05%. The simplified graph contains 60 self-loops and 320 parallel edges beyond the first edge per ordered pair. These can reflect distinct paths collapsed between junctions.

**Matched comparison.** Among 20,669 retained nodes, both graphs reach 403,289,242 of 427,186,892 ordered pairs (94.405809%). Exactly 0 pairs changed reachability. The all-node percentages use different populations. No connectivity advantage over simplification was demonstrated.

### Wall time in seconds

| Operation | Seconds |
|---|---:|
| OSMnx simplification only | 20.017 |
| V1 GeoJSON load, graph construction and coordinate projection | 14.189 |
| Existing detector on loaded V1, 20 m and 45 degrees | 2.216 |
| Detector on perturbed V1 | 2.067 |
| Controlled fixture detection | 0.0601 |
| Controlled approval and repair call | 0.0055 |

Single local runs with different inputs and workloads. Do not sum them as full pipeline latency. Historical metadata records 477.4 s for extraction and 823.47 s for shared dataset generation. The proposal's full compilation target below 60 s is unverified.

## 3. Sensitivity

| m | degrees | pairs | review | eligible | cut_links_passing |
| --- | --- | --- | --- | --- | --- |
| 5 | 45 | 1 | 1 | 0 | 0 |
| 10 | 45 | 9 | 3 | 0 | 13 |
| 15 | 45 | 20 | 4 | 0 | 42 |
| 20 | 30 | 40 | 6 | 0 | 43 |
| 20 | 45 | 40 | 6 | 0 | 68 |
| 20 | 60 | 40 | 8 | 0 | 86 |
| 25 | 45 | 69 | 8 | 0 | 68 |
| 30 | 45 | 111 | 16 | 0 | 68 |

The default 20 m and 45° run reproduced all 40 V1 IDs and statuses. Of 47 close pairs, seven already had an edge. Of 40 remaining pairs, 34 were rejected and six required review. All six imagery checks remained uncertain. None supplies a binary truth label.

We enumerated candidate pairs once at 30 m and 180° using the existing detector and EPSG:5235 headings, then applied distance and angle cutoffs to its reported values for 42 combinations. The default was independently cross-checked. No combination produced eligible pairs. The last column counts known removals passing geometry in the experiment below. Its sample is restricted to gaps up to 20 m. Greater review volume does not establish higher accuracy. Keep defaults exploratory.

## 4. Synthetic experiments

### A. Removed V1 links

Seed 23144712. In memory we removed both directions of 100 bidirectional links, each 2–20 m between degree-two nodes. Sampled start nodes were at least 100 m apart. The damaged graph had 8,306 endpoints. All 100 deleted pairs entered the candidate list. Of these, 68 reached review and 32 were rejected. All lacked one or more required semantic attributes. Zero were eligible. No repairs were applied. This measures recovery of stored V1 links within the search radius. Physical truth and precision remain unknown.

### B. Controlled positive and negative cases

144 isolated four-node fixtures cover six distances (3, 8, 13, 18, 23, 28 m) and six angles (0, 15, 30, 44, 55, 70°). We removed 72 directed links, half with missing access evidence. The 72 negative controls comprise 36 grade-separated pairs and 36 intentionally independent road ends. The latter share observable attributes with genuine gaps. Some cases deliberately exceed the detection limits.

| stage | tp | fn | fp | tn | precision | recall | f1 | false_positive_rate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| screened | 32 | 40 | 16 | 56 | 0.6667 | 0.4444 | 0.5333 | 0.2222 |
| eligible | 16 | 56 | 16 | 56 | 0.5 | 0.2222 | 0.3077 | 0.2222 |
| repaired | 16 | 56 | 0 | 72 | 1.0 | 0.2222 | 0.3636 | 0.0 |

Screened means eligible or needs review. Eligible means the geometry and tag checks passed. Under these balanced synthetic conditions, 16 of 72 genuine gaps qualified and 16 of 72 negative controls also qualified. Without approvals the repair function added zero edges. Supplying known positive labels for all 48 in-range true pairs restored 16 of 72 overall and all 16 eligible true links. No reverse edges or negative links were added. The zero false connection rate after approval depends on perfect approval labels. It cannot estimate autonomous precision.

Endpoints went from 432 to 576 after damage and 544 after approved repair. This removed 32 of 144 induced endpoints (22.22%). Blockers include missing tag evidence, geometry thresholds and visually indistinguishable disconnected ends.

## Interpretation and reproducibility

The manual sample is incomplete and purposive. Independent reference roads and a full TOPO benchmark are still needed to assess the proposed TOPO precision, recall and F1 targets. No significance claim is supported. Prioritize independent labels for rejected and uncertain pairs before tuning. Keep review separate from deployment approval.

Run run_all.py with the project root as its argument using the project virtual environment. The scripts use the current local V1 schema and expected counts as guards. Use normal Python mode with assertions enabled. Outputs are written next to the scripts. The CSV files expose pair-level results, the 42 threshold settings, identity checks and exact reachability denominators. Python 3.13.15, NetworkX 3.7, OSMnx 2.1.1.
