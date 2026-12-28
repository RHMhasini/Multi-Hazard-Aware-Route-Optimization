from common import *
import html
def read(name):return list(table(OUT/(name+'.csv')))
assert json.loads((OUT/'before.json').read_text())==json.loads((OUT/'after.json').read_text())
p=read('province_summary')
a=read('candidate_audit')
cuts=read('cut_results')
s=read('scores')
assert [(int(r['tp']),int(r['fp'])) for r in s]==[(32,16),(16,16),(16,0)]+[(60,30),(30,30),(30,0)]*2+[(60,30),(60,30),(60,0)]
assert [sum(r['status'] in ('eligible','needs_review') for r in read('stress') if r['policy']==p0) for p0 in ['original','expanded','guarded']]==[16,30,0]
assert len(p)==9 and len(cuts)==900 and len(read('stress'))==432 and len(read('paired_cases'))==576
old={r['id'] for r in a if r['policy']=='original' and r['status']=='needs_review'}
queue=[dict(r,previous='uncertain' if r['id'] in old else 'new_to_queue') for r in a if r['policy']=='guarded' and r['status']=='needs_review']
save('review_queue',queue)
assert len(queue)==10 and sum(r['id'] in old for r in queue)==2
def series(group,k):return [int(r[k]) for r in p if r['group']==group]
assert series('new200','screened')==[86,170,169] and series('replay100','screened')==[68,86,85]
assert series('V1','review')==[6,27,10] and series('V1','n')==[40,111,111] and series('new200','missed')==[67,0,0]
assert all(r['eligible']=='0' for r in p)
def cases(group,pol):return {(r['u'],r['v']) for r in cuts if r['group']==group and r['policy']==pol and r['status']=='needs_review'}
gains=cases('new200','guarded')-cases('new200','original')
lost=cases('new200','original')-cases('new200','guarded')
lines=['''# Phase 5 | Road gap screening in Sabaragamuwa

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

Replayed the original 100 removals with identical original statuses. The additional sample used seed 50317 and 200 bidirectional links of 2–30 m between degree-two nodes, with start nodes at least 100 m apart and separated from the replay starts. Selection was independent of model scores. Both directed edges were removed in memory. These are stored links, without external verification of driveability.''',
f'On the new set, the guarded policy gained {len(gains)} links and lost {len(lost)} relative to the original. The original 20 m radius excluded 67 links by construction. The result depends on this distance distribution. No negative labels exist in the removal sets, so precision cannot be estimated from them.',
'''## 3. Controlled cases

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

province_summary.csv includes elapsed seconds per detector call, excluding loading. cut_results.csv contains paired removal results. candidate_audit.csv includes connector turns and missing attributes. review_queue.csv lists ten provisional candidates. scores.csv separates screening, eligibility, approval and the extra evidence scenario. stress.csv contains designed negative controls.''']
body='\n\n'.join(lines)
(OUT/'phase5_report.md').write_text(body,encoding='utf8')
page=['<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Phase 5 | Screening</title><style>body{font:16px/1.6 system-ui;color:#19384a;margin:4% auto;padding:0 5%;max-width:900px}h1,h2{line-height:1.25}h2{margin-top:2em}table{width:100%;border-collapse:collapse;font-size:93%}th,td{padding:7px;border-bottom:1px solid #cedcdf;text-align:right}td:first-child,th:first-child{text-align:left}th{background:#17485a;color:white}tr:nth-child(even){background:#eef6f7}p{margin:1em 0}b{color:#00695e}table,section{break-inside:avoid}h2{break-after:avoid}i{display:inline-block;height:12px;margin:0 8px}section{padding:16px;background:#f2f6f8;margin:1em 0}</style>']
inside=False
for l in body.splitlines()+['']:
    if l.startswith('|'):
        tag='td' if inside else 'th'
        if not inside:page.append('<table>');inside=True
        if '---' not in l:page.append('<tr>'+''.join(f'<{tag}>{html.escape(t)}</{tag}>' for t in l.strip('|').split('|'))+'</tr>')
        continue
    if inside:page.append('</table>');inside=False
    if not l:continue
    tag='h1' if l.startswith('# ') else 'h2' if l.startswith('## ') else 'p'
    page.append('<'+tag+'>'+re.sub(r'\*\*(.*?)\*\*',r'<b>\1</b>',html.escape(l.lstrip('# ')))+'</'+tag+'>')
    if l.startswith('**Recommendation'):
        page.append('<section><b>Original and guarded screening on 144 controlled cases</b>')
        for label,x,y in [('True positives',32,60),('False positives',16,30)]:
            page.append('<br>'+label+' out of 72')
            for name,n,color in [('Original',x,'#677d90'),('Guarded',y,'#078275' if label.startswith('True') else '#bb521d')]:
                page.append(f'<div>{name}<i style="background:{color};width:{n*0.85}%"></i>{n}</div>')
        page.append('</section>')
(OUT/'phase5_report.html').write_text('\n'.join(page),encoding='utf8')
print(len(gains),len(lost))
