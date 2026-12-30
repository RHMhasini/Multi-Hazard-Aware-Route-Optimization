import { useEffect, useState } from 'react'
import { CircleMarker, MapContainer, Polyline, ScaleControl } from 'react-leaflet'
type Pt=[number,number]
export type EventRow={trial?:{method:string;geometry:Pt[][];origin:string;destination:string;before_m:number|null;after_m:number};screening_reason?:string;rejection_type?:string;checks?:{ways:string[];blocks:string[];angle_limit:number};name?:string;way?:string;oneway?:boolean;route_before_m?:number|null;route_after_m?:number;terrain_m?:number[];decision?:string;confidence?:string;turn?:number;elevation?:string;inferred?:boolean;manual?:string;id:string;u:string;v:string;kind:string;reason:string;status:string;points:Pt[];roads:Pt[][];updated?:Pt[][];retained?:Pt[][];distance:number}
type Stats={nodes:number;edges:number;weak:number;strong:number;dangling:number;sinks:number}
type Score={precision:number|null;recall:number;f1:number}
export type Run={scanned?:number;trials?:number;geometry_counts?:Record<string,number>;processed?:number;reassessed?:number;additional_repairs?:number;rejection_types?:Record<string,number>;v4_decision_s?:number;version?:string;terrain_samples?:number;source_ways?:number;changed_edges?:number;previous_candidates?:number;new_gap_repairs?:number;decisions?:Record<string,number>;reachability?:{tested:number;before:number;after:number};recovery?:{trials:number;after:number;before:number};events:EventRow[];scope:string;source:string;before:Stats;after:Stats;through_export_s:number;through_healing_s:number;classification:Record<string,number>;topo:Record<string,Record<string,Score>>;reference:{ready:boolean;verified:number;total:number;role:string}[]}

const fmt=(s:string)=>s.replaceAll('_',' ')
const pc=(n:number|null)=>n===null?'n/a':(n*100).toFixed(1)+'%'
function Results({run}:{run:Run}){
  const [after,toggle]=useState(run.scope!=='fixture')
  const [idx,pick]=useState(0)
  const [filter,select]=useState(run.version==='v5'&&run.trials?'trial':'all')
  const scan=run.version==='v5'
  const final=scan||run.version==='v4'
  const prior=scan?'/api/v4/':'/api/v2/'
  const v3=final||run.version==='v3'
  const base=v3?'/api/'+run.version+'/':'/api/v2/'
  const fixture=run.scope==='fixture'
  const list=run.events.filter(e=>filter==='trial'?!!e.trial:(filter==='all'&&(!final||e.kind!=='access_filter'))||(filter==='ways'?e.kind==='access_filter':e.kind!=='access_filter'&&(e.status===filter||e.decision===filter)))
  const row=list[idx]
  const display=after?run.after:run.before
  const fixes=run.events.filter(e=>e.status==='repaired').length
  const geometry=row?.updated??row?.trial?.geometry
  const changed=geometry&&after
  const way=row?.kind==='access_filter'
  const pos=way&&row.updated?row.updated[0]:row?.points
  const file=(v3&&!after?prior:base)+run.scope+'/'+(fixture&&!after?'input':'network')
  return <>
    <div className="run-heading">
      <span>{fixture?'Synthetic demonstration':scan?'V5 · Province endpoint scan':final?'V4 · Final decisions':v3?'OSM network · V3 experimental':'OSM network · V2 experimental'}</span>
      <b>{fixture?'Test geometry only. Scores do not measure real-world accuracy.':scan?'Experimental proposals are excluded from routing.':'Real network results'}</b>
    </div>
    <div className="score-strip">
      <div><small>{fixture?'Test cases':'Detected candidates'}</small><strong>{run.previous_candidates??run.events.length}</strong>{final?<small>{run.processed} processed · {run.decisions?.rejected} rejected</small>:<small>{run.decisions?.uncertain??0} uncertain · {run.decisions?.rejected??0} rejected · {run.decisions?.marked_dead_end??0} marked ends</small>}</div>
      <div><small>{fixture?'Successful test repairs':'Gaps repaired'}</small><strong>{run.new_gap_repairs??fixes}</strong><small>{fixes?'After healing':'No eligible connection'}</small></div>
      {fixture?<div><small>Synthetic TOPO F1</small><strong>{pc(run.topo.synthetic.before.f1)} → {pc(run.topo.synthetic.after.f1)}</strong><small>Before and after</small></div>:
      run.reachability&&<div><small>Reachable pairs / tested</small><strong>{run.reachability.after} / {run.reachability.tested}</strong><small>{run.reachability.before} reachable before</small></div>}
      <div><small>{scan?'V5 rescan with export':final?'V3 runtime including export':'Runtime including export'}</small><strong>{run.through_export_s.toFixed(2)} s</strong><small>{run.through_healing_s.toFixed(2)} s through healing</small></div>
    </div>
    {scan&&<div className="trial-banner"><div><b>{run.scanned?.toLocaleString()} unresolved endpoints scanned · {run.trials} isolated trials</b>
      <small>{run.geometry_counts?.interior_crossings} crossings · {run.geometry_counts?.undershoot} undershoots · {run.geometry_counts?.near_vertex} near vertices · {run.geometry_counts?.small_components} small components · {run.geometry_counts?.submetre_segments} sub-metre segments</small>
      <small>Trials test geometry only. Independent verification is pending. V4 repairs remain in the baseline.</small></div>
      <a href={base+run.scope+'/trials.geojson'} download>Trial geometry ↓</a><a href={base+run.scope+'/audit.json'} download>Scan ↓</a></div>}
    {final&&!scan&&<div className="trial-banner"><div><b>{run.reassessed} reassessed · {run.additional_repairs} additional repairs</b>
      <small>Rejected by rule {run.rejection_types?.rule??0} · Insufficient evidence {run.rejection_types?.safety??0} · Decision stage {run.v4_decision_s?.toFixed(2)} s (excludes source scan and export). Decision coverage is separate from accuracy.</small></div></div>}
    {v3&&!scan&&<div className="trial-banner"><div><b>{run.source_ways} OSM ways restored · {run.changed_edges} directed edges added</b>
      <small>Motor vehicle access corrections include any resolved gaps. Terrain coverage {run.terrain_samples}/{run.previous_candidates} · <a href="https://registry.opendata.aws/terrain-tiles/">Mapzen Terrain Tiles via AWS</a>. Independent accuracy pending.</small></div>
      <a href={base+run.scope+'/audit.json'} download>Download audit ↓</a></div>}
    {run.recovery&&<div className="trial-banner"><div><b>Controlled gap test · held-out samples</b>
      <small>One segment removed from each isolated OSM sample. These repairs are excluded from the real network count.</small></div>
      <strong>{run.recovery.after} / {run.recovery.trials} · {run.recovery.trials?pc(run.recovery.after/run.recovery.trials):'N/A'}</strong></div>}
    {!!run.reference.length&&<div className="trial-banner"><div><b>Reference verification</b><small>{run.reference.map((t,i)=>'Tile '+(i+1)+' · '+fmt(t.role)+' '+t.verified+'/'+t.total).join('    /    ')}</small></div>
      <strong>{run.reference.reduce((n,r)=>n+r.verified,0)} / {run.reference.reduce((n,r)=>n+r.total,0).toLocaleString()}</strong></div>}
    <details className="comparison">
      <summary>Network metrics · Before and after</summary>
      <table>
        <thead><tr><th>Metric</th><th>Before</th><th>After</th></tr></thead>
        <tbody>{(Object.keys(run.before) as (keyof Stats)[]).map(key=>
          <tr key={key}><td>{{nodes:'Nodes',edges:'Directed edges',weak:'Weak components',strong:'Strong components',dangling:'Endpoints',sinks:'Sink nodes'}[key]}</td>
            <td>{run.before[key].toLocaleString()}</td><td>{run.after[key].toLocaleString()}</td></tr>)}</tbody>
      </table>
    </details>
    {fixture&&<section className="figures">{Object.entries({'Nodes':display.nodes,'Directed edges':display.edges,'Weak components':display.weak,'Endpoints':display.dangling,'Applied repairs':after?fixes:0}).map(([k,v])=><div key={k}><small>{k}</small><strong>{v.toLocaleString()}</strong></div>)}</section>}
    <div className="bench"><aside className="queue">
      <h2>Decisions <small>{list.length} shown</small></h2>
      <select aria-label="Decision" value={filter} onChange={e=>{select(e.target.value);pick(0)}}>
        <option value="all">All decisions</option><option value="repaired">Repaired gaps</option>{scan&&<option value="trial">Geometry trials only</option>}{v3&&!scan&&<option value="ways">Restored OSM ways</option>}{!final&&<option value="blocked">All blocked</option>}
        <option value="rejected">Rejected connections</option>
        {!final&&<option value="uncertain">Uncertain</option>}
        {!final&&<option value="marked_dead_end">Marked dead ends</option>}
      </select>
      <div className="rows">{list.map((r,i)=><button key={r.id} aria-pressed={idx===i} onClick={()=>{pick(i);if(fixture)toggle(false)}}>
        {r.id}<b>{r.distance.toFixed(2)} m</b><small><i style={{background:r.updated?'#008767':'#b54d23'}}/>{r.trial?'Trial · '+r.trial.method:fmt(r.reason||r.status)}</small>
      </button>)}</div>
    </aside>
    {row?<section className="inspector">
      <div className="cap"><div><small>Automatic topology healing</small><h2>{fmt(row.id)}</h2></div>
        <div className="switch"><button aria-pressed={!after} onClick={()=>toggle(false)}>Before</button><button aria-pressed={after} onClick={()=>toggle(true)}>{row.trial?'Trial':'After'}</button></div>
      </div>
      <div className="canvas">
        <MapContainer key={row.id} className="street-map" bounds={way?pos:undefined} boundsOptions={{padding:[25,25]}} center={way?undefined:[(pos[0][0]+pos[1][0])/2,(pos[0][1]+pos[1][1])/2]} zoom={way?undefined:row.trial?18:row.distance<5?20:19} minZoom={way?9:18} maxZoom={23} attributionControl={false}>
          <ScaleControl imperial={false}/>
          <Polyline key={'road'+after} positions={changed?(row.retained??row.roads):row.roads} pathOptions={{color:'#486680',weight:4}}/>
          {changed?<Polyline key="repaired" positions={geometry!} pathOptions={{color:row.trial?'#9253dc':'#008767',weight:6}}/>:
          <Polyline key="gap" positions={pos} pathOptions={{color:'#e36620',dashArray:'6 6',weight:5}}/>}
          {!changed&&[pos[0],pos[pos.length-1]].map((p,i)=><CircleMarker key={i} center={p} radius={5} pathOptions={{color:'#b54d23',fillColor:'#fff',fillOpacity:1}}/>)}
          {changed&&row.kind==='junction'&&<CircleMarker center={pos[0]} radius={6} pathOptions={{color:'#008767',fillColor:'#fff',fillOpacity:1}}/>}
        </MapContainer>
        <small className="credit">{fixture?'Synthetic layout':'Local view · © OpenStreetMap contributors'}</small>
      </div>
      <div className="reason"><b>{!after?'Input geometry':changed&&row.trial?'Unverified trial · '+row.trial.method:changed?(row.way?'OSM source restored':'Repaired · '+row.kind):'Blocked · '+fmt(row.reason)}</b>
      {row.trial&&<p>Trial only · {row.trial.origin} → {row.trial.destination} · {row.trial.before_m??'Unreachable'} → {row.trial.after_m} m. Excluded from the exported graph.</p>}
      {row.checks&&<p>Source ways {row.checks.ways.join(', ')} · {row.checks.blocks.map(t=>t==='missing_elevation'?'Missing layer, bridge or tunnel tags':fmt(t)).join(' · ')||'Checks passed'}</p>}
      {row.name&&<p>{row.name} · OSM {row.way} · {row.oneway?'One way':'Two way'} · Motor vehicle access allowed</p>}
      {row.route_after_m!=null&&<p>Route distance · V2 → V3: {row.route_before_m??'Unreachable'} → {row.route_after_m} m</p>}
      {row.decision&&<p>{fmt(row.decision)} · Evidence: {row.inferred?'same-way inference':row.confidence}
        {row.turn!=null&&' · Max turn '+row.turn+'°'}{row.elevation&&' · Node elevation: '+row.elevation}
        {row.manual&&' · QGIS: '+fmt(row.manual)}</p>}
      <p>Blue — existing roads · Orange — candidate · {row.trial?'Purple — unverified trial':'Green — updated segments'}</p>
      {row.inferred&&<small>Estimated from matching OSM way and geometry. Physical connection unverified.</small>}
      <small>{row.u} {row.oneway?'→':'↔'} {row.v} · {pos[0].map(n=>n.toFixed(6)).join(', ')}</small>
      </div>
    </section>:<p className="empty">No decisions in this category.</p>}
    </div>
    <div className="reason">
      <b>Endpoint classification · after healing</b>
      <p>{Object.entries(run.classification).map(([key,n])=>fmt(key)+' '+n.toLocaleString()).join(' · ')}</p>
      <b>Directed TOPO · {fixture?'synthetic':'independent reference'}</b>
      {!Object.keys(run.topo).length&&<p>{run.reference.length?'No complete, verified independent reference tile. Accuracy is unavailable.':'See the province run for independent validation.'}</p>}
      {Object.entries(run.topo).map(([name,scores])=><div key={name}>{Object.entries(scores).map(([stage,s])=><p key={stage}>{name} / {stage} · Precision {pc(s.precision)} · Recall {pc(s.recall)} · F1 {pc(s.f1)}</p>)}</div>)}
    </div>
    <footer><div><b>{fixture?'Synthetic':scan?(after?'V5 rescan':'V4 baseline'):v3?(after?(final?'V4 final':'V3 experimental'):'V2 baseline'):'V2 experimental'} · {(v3||fixture)&&!after?'before':'after'} graph</b>
    <small>{display.strong} strong components · {display.sinks} sink nodes in the {after?'after':'before'} view</small></div>
    <a download href={file+'.graphml'}>GraphML</a><a download href={file+'.geojson'}>GeoJSON</a><a download href={(v3&&!after?prior:base)+run.scope+'/ends.json'}>Endpoints</a></footer>
  </>
}
export default function Healing({scope}:{scope:string}){
 const [reply,set]=useState<{key:string;run?:Run;error?:string}>()
 useEffect(()=>{
   const c=new AbortController()
   fetch(/^v[345]\//.test(scope)?'/api/'+scope:'/api/v2/'+scope,{signal:c.signal}).then(async r=>{
     const value=await r.json()
     if(!r.ok)throw Error(value.error)
     set({key:scope,run:value})
   }).catch(e=>{if(!c.signal.aborted)set({key:scope,error:String(e)})})
   return ()=>c.abort()
 },[scope])
 return <div className="screening">
   {reply?.key!==scope?<p role="status">Loading results…</p>:reply.run?<Results key={scope} run={reply.run}/>:<p role="alert">{reply.error}</p>}
 </div>
}
