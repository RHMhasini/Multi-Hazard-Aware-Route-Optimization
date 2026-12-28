from common import *
def read(n):return json.loads((OUT/(n+'.json')).read_text())
b=read('baseline')
d=read('detection_time')
a=read('id_audit')
s=read('controlled')
edits=list(table(OUT/'topology_delta.csv'))
assert len(edits)==4 and all(all(int(r[k])==0 for k in ['added_nodes','lost_nodes','added_edges','lost_edges','duplicate_keys']) for r in edits)
metrics=[b['raw']]+[dict(b['raw'],graph=r['stage']) for r in edits]+[b['simplified']]
save('graph_metrics',metrics)
dump('graph_metrics',metrics)
save('connectivity_analysis',[{k:r[k] for k in ['graph','weak','strong','largest_weak','largest_strong','dangling','isolated','loops','parallel_excess']} for r in metrics])
reach=[dict(graph=r['graph'],population='all',reachable=r['reachable'],possible=r['possible']) for r in metrics]
for key in ['raw','simplified']:
    reach.append(dict(graph=key,population='common',reachable=b[key+'_common'],possible=b['common_nodes']*(b['common_nodes']-1)))
for r in reach:r['percent']=round(100*r['reachable']/r['possible'],6)
save('reachability_results',reach)
c=sqlite3.connect((D/'qgis/v1/ground_truth/c2_ground_truth_v1.gpkg').as_uri()+'?mode=ro',uri=True)
c.row_factory=sqlite3.Row
reviews=[dict(r) for r in c.execute("select candidate_id,distance_m,heading_deviation_deg,review_status,manual_classification,actual_connection,confidence from candidate_reviews where automated_status='needs_review' order by distance_m")]
save('manual_review_snapshot',reviews)
assert len(reviews)==6 and all(r['manual_classification']=='uncertain' for r in reviews)
cuts=list(table(OUT/'removed_links.csv'))
assert len(cuts)==100 and all('missing_semantic_attributes' in r['reasons'] for r in cuts)
grid=list(table(OUT/'sensitivity.csv'))
assert len(grid)==42 and max(int(r['eligible']) for r in grid)==0
for r in grid:r['removed_pairs_passing_geometry_of_100']=sum(float(k['distance_m'])<=int(r['distance_m']) and float(k['angle'])<=int(r['angle_deg']) for k in cuts)
save('threshold_comparison',grid)
assert b['changed_pairs']==0 and a['verified_ids']==599077 and d['matched_v1']==40
assert integrity('hashes_after')==read('hashes_before')
def md(rows):
    return '\n'.join(['| '+' | '.join(map(str,line))+' |' for line in [list(rows[0]),['---']*len(rows[0])]+[list(r.values()) for r in rows]])
summary=[dict(stage=r['graph'],nodes=r['nodes'],edges=r['edges'],weak=r['weak'],strong=r['strong'],ends=r['dangling'],reach=str(q['percent'])+'%') for r,q in zip(metrics,reach)]
scores=[{k:round(v,4) if isinstance(v,float) else v for k,v in r.items()} for r in s['scores']]
selected=[dict(m=r['distance_m'],degrees=r['angle_deg'],pairs=r['total'],review=r['needs_review'],eligible=r['eligible'],cut_links_passing=r['removed_pairs_passing_geometry_of_100']) for r in grid if r['angle_deg']=='45' or r['distance_m']=='20' and r['angle_deg'] in ['30','60']]
report=f"""# Component 2 | Sabaragamuwa road graph evaluation

**Decision.** Keep Shared V1 as the development baseline. The tested pipeline made no real repairs. The six manually reviewed candidates remain unresolved. Measured connectivity was unchanged. The evidence does not establish physical road accuracy or suitability for emergency dispatch.

## 1. Graph integrity and directed reachability

{md(summary)}

Raw, cleaned, direction-normalized, topology-repaired and shared GraphML files have identical node IDs and directed (source, target, key) multisets. We used this exact equality to reuse raw structural metrics. Attributes can differ. The largest weak and strong components contain 293,043 and 293,031 nodes. There are zero isolated nodes, self-loops or duplicate edge keys in V1. The 8,106 endpoints have one distinct non-self neighbor across both directions. Legitimate dead ends are included. The observed change in endpoint count is zero. Reduction among confirmed repairable stubs is undefined because none was independently confirmed.

Reachability counts all ordered pairs of distinct nodes via transitive closure on the strongly connected component graph. V1 reaches {b['raw']['reachable']:,} of {b['raw']['possible']:,} pairs. This measures existence of a directed path. It ignores traffic, access legality, turn restrictions, hazard closures and vehicle class.

### Component 1 compatibility

Verified {a['verified_ids']:,} unique road IDs mapped to {a['segments']:,} segment IDs across GraphML, the roads GeoJSON, road ID CSV and segment mapping CSV. No missing or mismatched IDs. All five published export hashes match metadata. Six local V1 files including metadata matched before and after. The external consumer was not run.

## 2. OSMnx baseline

OSMnx {b['osmnx']} default simplify_graph ran on raw directed topology with coordinates. We omitted edge attributes for this unweighted test. Node count fell by {100*(1-b['common_nodes']/b['raw']['nodes']):.2f}%. The simplified graph contains 60 self-loops and 320 parallel edges beyond the first edge per ordered pair. These can reflect distinct paths collapsed between junctions.

**Matched comparison.** Among {b['common_nodes']:,} retained nodes, both graphs reach {b['raw_common']:,} of {reach[-1]['possible']:,} ordered pairs ({reach[-1]['percent']}%). Exactly {b['changed_pairs']} pairs changed reachability. The all-node percentages use different populations. No connectivity advantage over simplification was demonstrated.

### Wall time in seconds

| Operation | Seconds |
|---|---:|
| OSMnx simplification only | {b['simplification_s']:.3f} |
| V1 GeoJSON load, graph construction and coordinate projection | {d['load_projection_s']:.3f} |
| Existing detector on loaded V1, 20 m and 45 degrees | {d['default_s']:.3f} |
| Detector on perturbed V1 | {read('removal_test')['runtime_s']:.3f} |
| Controlled fixture detection | {s['detect_s']:.4f} |
| Controlled approval and repair call | {s['repair_s']:.4f} |

Single local runs with different inputs and workloads. Do not sum them as full pipeline latency. Historical metadata records 477.4 s for extraction and 823.47 s for shared dataset generation. The proposal's full compilation target below 60 s is unverified.

## 3. Sensitivity

{md(selected)}

The default 20 m and 45° run reproduced all 40 V1 IDs and statuses. Of 47 close pairs, seven already had an edge. Of 40 remaining pairs, 34 were rejected and six required review. All six imagery checks remained uncertain. None supplies a binary truth label.

We enumerated candidate pairs once at 30 m and 180° using the existing detector and EPSG:5235 headings, then applied distance and angle cutoffs to its reported values for 42 combinations. The default was independently cross-checked. No combination produced eligible pairs. The last column counts known removals passing geometry in the experiment below. Its sample is restricted to gaps up to 20 m. Greater review volume does not establish higher accuracy. Keep defaults exploratory.

## 4. Synthetic experiments

### A. Removed V1 links

Seed 23144712. In memory we removed both directions of 100 bidirectional links, each 2–20 m between degree-two nodes. Sampled start nodes were at least 100 m apart. The damaged graph had 8,306 endpoints. All 100 deleted pairs entered the candidate list. Of these, 68 reached review and 32 were rejected. All lacked one or more required semantic attributes. Zero were eligible. No repairs were applied. This measures recovery of stored V1 links within the search radius. Physical truth and precision remain unknown.

### B. Controlled positive and negative cases

144 isolated four-node fixtures cover six distances (3, 8, 13, 18, 23, 28 m) and six angles (0, 15, 30, 44, 55, 70°). We removed 72 directed links, half with missing access evidence. The 72 negative controls comprise 36 grade-separated pairs and 36 intentionally independent road ends. The latter share observable attributes with genuine gaps. Some cases deliberately exceed the detection limits.

{md(scores)}

Screened means eligible or needs review. Eligible means the geometry and tag checks passed. Under these balanced synthetic conditions, 16 of 72 genuine gaps qualified and 16 of 72 negative controls also qualified. Without approvals the repair function added zero edges. Supplying known positive labels for all 48 in-range true pairs restored 16 of 72 overall and all 16 eligible true links. No reverse edges or negative links were added. The zero false connection rate after approval depends on perfect approval labels. It cannot estimate autonomous precision.

Endpoints went from 432 to 576 after damage and 544 after approved repair. This removed 32 of 144 induced endpoints (22.22%). Blockers include missing tag evidence, geometry thresholds and visually indistinguishable disconnected ends.

## Interpretation and reproducibility

The manual sample is incomplete and purposive. Independent reference roads and a full TOPO benchmark are still needed to assess the proposed TOPO precision, recall and F1 targets. No significance claim is supported. Prioritize independent labels for rejected and uncertain pairs before tuning. Keep review separate from deployment approval.

Run run_all.py with the project root as its argument using the project virtual environment. The scripts use the current local V1 schema and expected counts as guards. Use normal Python mode with assertions enabled. Outputs are written next to the scripts. The CSV files expose pair-level results, the 42 threshold settings, identity checks and exact reachability denominators. Python {sys.version.split()[0]}, NetworkX {b['nx']}, OSMnx {b['osmnx']}.
"""
(OUT/'evaluation_report.md').write_text(report,encoding='utf8')
print('Validated and written')
