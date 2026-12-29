import { useEffect, useState } from 'react'
import { CircleMarker, MapContainer, Polyline, ScaleControl } from 'react-leaflet'
type Pt=[number,number]
type EventRow={id:string;u:string;v:string;kind:string;reason:string;status:string;points:Pt[];roads:Pt[][];updated?:Pt[][];retained?:Pt[][];distance:number}
type Stats={nodes:number;edges:number;weak:number;strong:number;dangling:number;sinks:number}
type Score={precision:number|null;recall:number;f1:number}
type Run={events:EventRow[];scope:string;source:string;before:Stats;after:Stats;through_export_s:number;through_healing_s:number;classification:Record<string,number>;topo:Record<string,Record<string,Score>>;reference:{ready:boolean}[]}
const base='/api/v2/'
const fmt=(s:string)=>s.replaceAll('_',' ')
const pc=(n:number|null)=>n===null?'n/a':(n*100).toFixed(1)+'%'
function Results({run}:{run:Run}){
  const [after,toggle]=useState(true)
  const [idx,pick]=useState(0)
  const [filter,select]=useState('all')
  const fixture=run.scope==='fixture'
  const list=run.events.filter(e=>filter==='all'||e.status===filter)
  const row=list[idx]
  const display=after?run.after:run.before
  const fixes=run.events.filter(e=>e.status==='repaired').length
  const changed=row?.updated&&after
  const pos=row?.points
  const file=base+run.scope+'/'+(fixture&&!after?'input':'network')
  return <>
    <p className="notice">{fixture?'Synthetic test · Known layouts only. Scores do not measure provincial accuracy.':'Experimental V2 · '+run.source+' · Not validated for operational routing.'} {run.through_healing_s.toFixed(2)} s through healing · {run.through_export_s.toFixed(2)} s including export</p>
    <details className="comparison">
      <summary>Network metrics · Before and after</summary>
      <table>
        <thead><tr><th>Metric</th><th>Before</th><th>After</th></tr></thead>
        <tbody>{(Object.keys(run.before) as (keyof Stats)[]).map(key=>
          <tr key={key}><td>{{nodes:'Nodes',edges:'Directed edges',weak:'Weak components',strong:'Strong components',dangling:'Endpoints',sinks:'Sink nodes'}[key]}</td>
            <td>{run.before[key].toLocaleString()}</td><td>{run.after[key].toLocaleString()}</td></tr>)}</tbody>
      </table>
    </details>
    <section className="figures">{Object.entries({'Nodes':display.nodes,'Directed edges':display.edges,'Weak components':display.weak,'Endpoints':display.dangling,'Applied repairs':after?fixes:0}).map(([k,v])=><div key={k}><small>{k}</small><strong>{v.toLocaleString()}</strong></div>)}</section>
    <div className="bench"><aside className="queue">
      <h2>Decisions <small>{list.length} shown</small></h2>
      <select aria-label="Decision" value={filter} onChange={e=>{select(e.target.value);pick(0)}}>
        <option value="all">All decisions</option><option value="repaired">Repaired</option><option value="blocked">Blocked</option>
      </select>
      <div className="rows">{list.map((r,i)=><button key={r.id} aria-pressed={idx===i} onClick={()=>pick(i)}>
        {r.id}<b>{r.distance.toFixed(2)} m</b><small><i style={{background:r.updated?'#008767':'#b54d23'}}/>{fmt(r.reason||r.status)}</small>
      </button>)}</div>
    </aside>
    {row?<section className="inspector">
      <div className="cap"><div><small>Automatic topology healing</small><h2>{fmt(row.id)}</h2></div>
        <div className="switch"><button aria-pressed={!after} onClick={()=>toggle(false)}>Before</button><button aria-pressed={after} onClick={()=>toggle(true)}>After</button></div>
      </div>
      <div className="canvas">
        <MapContainer key={row.id} className="street-map" center={[(pos[0][0]+pos[1][0])/2,(pos[0][1]+pos[1][1])/2]} zoom={row.distance<5?20:19} minZoom={18} maxZoom={23} attributionControl={false}>
          <ScaleControl imperial={false}/>
          <Polyline key={'road'+after} positions={changed?(row.retained??row.roads):row.roads} pathOptions={{color:'#486680',weight:4}}/>
          {changed?<Polyline key="repaired" positions={row.updated!} pathOptions={{color:'#008767',weight:6}}/>:
          <Polyline key="gap" positions={pos} pathOptions={{color:'#e36620',dashArray:'6 6',weight:5}}/>}
          {!changed&&pos.map((p,i)=><CircleMarker key={i} center={p} radius={5} pathOptions={{color:'#b54d23',fillColor:'#fff',fillOpacity:1}}/>)}
          {changed&&row.kind==='junction'&&<CircleMarker center={pos[0]} radius={6} pathOptions={{color:'#008767',fillColor:'#fff',fillOpacity:1}}/>}
        </MapContainer>
        <small className="credit">{fixture?'Synthetic layout':'Local view · © OpenStreetMap contributors'}</small>
      </div>
      <div className="reason"><b>{!after?'Input geometry':changed?'Repaired · '+row.kind:'Blocked · '+fmt(row.reason)}</b>
      <p>Blue — existing roads · Orange — candidate · Green — updated segments</p>
      <small>{row.u} ↔ {row.v} · {pos[0].map(n=>n.toFixed(6)).join(', ')}</small>
      </div>
    </section>:<p className="empty">No decisions in this category.</p>}
    </div>
    <div className="reason">
      <b>Endpoint classification</b>
      <p>{Object.entries(run.classification).map(([key,n])=>fmt(key)+' '+n.toLocaleString()).join(' · ')}</p>
      <b>Directed TOPO · {fixture?'synthetic':'independent reference'}</b>
      {!Object.keys(run.topo).length&&<p>{run.reference.length?'No complete, verified independent reference tile. Accuracy is unavailable.':'See the province run for independent validation.'}</p>}
      {Object.entries(run.topo).map(([name,scores])=><div key={name}>{Object.entries(scores).map(([stage,s])=><p key={stage}>{name} / {stage} · Precision {pc(s.precision)} · Recall {pc(s.recall)} · F1 {pc(s.f1)}</p>)}</div>)}
    </div>
    <footer><div><b>{fixture?'Synthetic':'V2 experimental'} · {fixture&&!after?'before':'after'} graph</b>
    <small>{display.strong} strong components · {display.sinks} sink nodes in the {after?'after':'before'} view</small></div>
    <a download href={file+'.graphml'}>GraphML</a><a download href={file+'.geojson'}>GeoJSON</a><a download href={base+run.scope+'/ends.json'}>Endpoints</a></footer>
  </>
}
export default function Healing({scope}:{scope:string}){
 const [reply,set]=useState<{key:string;run?:Run;error?:string}>()
 useEffect(()=>{
   const c=new AbortController()
   fetch(base+scope,{signal:c.signal}).then(async r=>{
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
