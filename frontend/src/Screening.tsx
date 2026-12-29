import { useEffect, useState } from 'react'
import { CircleMarker, MapContainer, Polyline, ScaleControl, Tooltip, ZoomControl, useMap } from 'react-leaflet'
import './Screening.css'

type Point = [number,number]
type Row = {
  id:string; label?:string; distance:number; angle:number|null; turn:number
  status:string; u:string; v:string; points:Point[]; roads:Point[][]
  review:string; original?:string; reasons:string[]; missing:string[]
  directions:string[]; repaired?:boolean; method?:string
}
type Result = { items:Row[]; repairs:number; nodes:number; edges:number; seconds:number }
type Mode = 'province'|'simulation'
const pretty=(value:string)=>value.replaceAll('_',' ')
const display=(r:Row)=>r.repaired?'repaired':r.status
const tone=(r:Row)=>r.repaired?'#087a62':r.status==='rejected'?'#b44150':'#cf6417'
const meters=(r:Row)=>r.distance.toFixed(2)+' m'
const api='/api/experiment/'

function Fit({item}:{item:Row}){
  const map=useMap()
  useEffect(()=>{
    const [a,b]=item.points
    function focus(){
      map.invalidateSize()
      map.setView([(a[0]+b[0])/2,(a[1]+b[1])/2],item.distance<7?22:item.distance<15?21:map.getSize().x<450?19:20,{animate:false})
    }
    focus()
    const observer=new ResizeObserver(focus)
    observer.observe(map.getContainer())
    return ()=>observer.disconnect()
  },[map,item])
  return null
}

function Canvas({item,after}:{item:Row;after:boolean}){
  const [roads,setRoads]=useState(true)
  const [points,setPoints]=useState(true)
  const healed=after&&item.repaired
  const [a,b]=item.points
  return <div className="canvas">
    <MapContainer center={a} zoom={18} minZoom={17} maxZoom={22} attributionControl={false} zoomControl={false} className="street-map">
      <Fit item={item}/>
      <ScaleControl position="bottomleft" imperial={false}/>
      <ZoomControl position="topright"/>
      {roads&&<Polyline key={item.id} positions={item.roads} pathOptions={{color:'#506c82',weight:4,lineCap:'round'}}/>}
      <Polyline key={String(healed)+item.id} positions={[a,b]} pathOptions={{weight:healed?8:5,color:healed?'#008767':'#db6c21',dashArray:healed?undefined:'6 7'}}>
        <Tooltip>{healed?'Repaired link':'Possible gap'} · {meters(item)}</Tooltip>
      </Polyline>
      {points&&item.points.map((p,i)=><CircleMarker key={i} center={p} radius={6} pathOptions={{fillColor:'#fff',fillOpacity:1,color:healed?'#008767':'#c95c12',weight:3}}>
        <Tooltip direction={p[1] < item.points[1-i][1]?'left':'right'} offset={[p[1] < item.points[1-i][1]?-9:9,0]} permanent>{i?'B':'A'}</Tooltip>
      </CircleMarker>)}
    </MapContainer>
    <div className="layers">
      <label><input type="checkbox" checked={roads} onChange={()=>setRoads(!roads)}/> Roads</label>
      <label><input type="checkbox" checked={points} onChange={()=>setPoints(!points)}/> Endpoints</label>
      <span><i style={{background:healed?'#008767':'#db6c21'}}/> {healed?'Repair':'Gap'}</span>
    </div>
    <small className="credit">{item.label?'Synthetic layout · Test only':'Local network · 500 m · © OpenStreetMap contributors'}</small>
  </div>
}

function Workspace({data,mode,policy}:{data:Result;mode:Mode;policy:string}){
  const sim=mode==='simulation'
  const [query,search]=useState('')
  const [filter,select]=useState(sim?'all':'needs_review')
  const [id,pick]=useState('')
  const [after,compare]=useState(true)
  const [reset,resetMap]=useState(0)
  const list=data.items.filter(r=>(filter==='all'||display(r)===filter)&&
    [r.id,r.u,r.v,r.label||'',r.review].join(' ').toLowerCase().includes(query.trim().toLowerCase()))
    .sort((a,b)=>a.distance-b.distance)
  const row=list.find(r=>r.id===id)??list[0]
  const count=(s:string)=>data.items.filter(r=>r.status===s).length
  const file=sim?(after?'after':'before'):'v1'
  const url=(ext:string)=>api+file+'.'+ext+'?policy='+policy
  function download(){
    const out={type:'FeatureCollection',features:list.map(({points,roads,...properties})=>({
      type:'Feature',properties:{...properties,mode,policy,feature_kind:'screening_pair',context_segments:roads.length},
      geometry:{type:'LineString',coordinates:points.map(([y,x])=>[x,y])}
    }))}
    const a=document.createElement('a')
    a.href=URL.createObjectURL(new Blob([JSON.stringify(out)],{type:'application/geo+json'}))
    a.download=mode+'-'+policy+'-pairs.geojson'
    a.click()
    setTimeout(()=>URL.revokeObjectURL(a.href),1000)
  }
  return <>
    <section className="figures">
      {[[sim?'Test cases':'Candidate pairs',data.items.length],['Needs review',count('needs_review')],['Rejected',count('rejected')],['Eligible',count('eligible')],[sim?'Test repairs':'Real repairs',data.repairs]].map(([title,val])=>
        <div key={title}><small>{title}</small><strong>{val}</strong></div>)}
    </section>
    {sim&&<p className="notice">Synthetic test only · Three known gaps have reference approvals. The other five cases test rejection or missing approval. No provincial roads are modified.</p>}
    <div className="bench">
      <aside className="queue">
        <h2>{sim?'Test cases':'Review queue'} <small>{list.length} shown</small></h2>
        <input className="search" aria-label="Search candidates" placeholder="Search ID, node or review" value={query} onChange={e=>search(e.target.value)}/>
        <select aria-label="Filter status" value={filter} onChange={e=>select(e.target.value)}>
          <option value="all">All statuses</option>
          {Array.from(new Set(data.items.map(display))).map(s=><option key={s} value={s}>{pretty(s)}</option>)}
        </select>
        <div className="rows">
          {list.map(r=><button key={r.id} aria-pressed={r.id===row?.id} onClick={()=>{pick(r.id);resetMap(v=>v+1)}}>
            <span>{r.label??r.id.slice(-8)}<b>{meters(r)}</b></span>
            <small><i style={{background:tone(r)}}/>{pretty(display(r))}{r.review==='uncertain'?' · uncertain':''}</small>
          </button>)}
          {!row&&<p>No matching pairs</p>}
        </div>
      </aside>
      {row?<section className="inspector">
        <div className="cap">
          <div><small>{sim?'Synthetic case':'Candidate ID'}</small><h2>{row.label??row.id}</h2></div>
          {sim&&<div className="switch">{['Before','After'].map((s,i)=><button key={s} aria-pressed={after===Boolean(i)} onClick={()=>compare(Boolean(i))}>{s}</button>)}</div>}
          <button onClick={()=>resetMap(v=>v+1)}>Recenter</button>
        </div>
        <Canvas key={reset} item={row} after={after}/>
        <div className="facts">
          {Object.entries({'Gap':meters(row),'Deviation':row.angle==null?'Unknown':row.angle.toFixed(1)+'°','Max turn':row.turn.toFixed(1)+'°','Review':pretty(row.review)}).map(([k,v])=><div key={k}><small>{k}</small><b>{v}</b></div>)}
        </div>
        <div className="reason">
          <b>{sim&&row.repaired?(after?'Repaired · '+pretty(row.method||''):'Before repair · disconnected'):pretty(row.status)}</b>
          {row.original&&<span> · Original screening — {pretty(row.original)}</span>}
          <p>{row.repaired?'The synthetic reference permits a directed connection from A to B.':row.status==='eligible'?'No verified direction approval. The endpoints remain separate.':row.reasons.filter(reason=>!row.missing.includes(reason)).map(pretty).join(' · ')}</p>
          {row.missing.length>0&&<p>Missing tags — {row.missing.join(', ')}</p>}
          <small>A {row.u} &nbsp; B {row.v} &nbsp; · &nbsp; {row.points[0].map(x=>x.toFixed(6)).join(', ')}</small>
        </div>
      </section>:<section className="empty">Clear your search or change the status filter.</section>}
    </div>
    <footer>
      <div><b>{sim?'Synthetic · '+file:'Shared V1 · unchanged'}</b><small>{data.nodes.toLocaleString()} nodes · {(data.edges+(sim&&after?data.repairs:0)).toLocaleString()} directed edges · {data.seconds}s {sim?'simulation':'screening'}</small></div>
      <a href={url('graphml')} download>GraphML {!sim&&'· 695 MB'}</a>
      <a href={url('geojson')} download>GeoJSON {!sim&&'· 735 MB'}</a>
      <button disabled={!list.length} onClick={download}>Export {list.length} pairs ↓</button>
    </footer>
  </>
}

export default function Screening(){
  const [mode,change]=useState<Mode>('province')
  const [policy,switchPolicy]=useState('guarded')
  const [version,refresh]=useState(0)
  const key=mode+'?policy='+policy+'&run='+version
  const [result,set]=useState<{key:string;data?:Result;error?:string}>()
  useEffect(()=>{
    const ctrl=new AbortController()
    fetch(api+key,{signal:ctrl.signal}).then(async response=>{
      if(!response.headers.get('content-type')?.includes('application/json'))throw Error('Start the local API on port 8000.')
      const body=await response.json()
      if(!response.ok)throw Error(body.error||'Request failed')
      if(!ctrl.signal.aborted)set({key,data:body})
    }).catch(e=>{if(!ctrl.signal.aborted)set({key,error:String(e)})})
    return ()=>ctrl.abort()
  },[key])
  return <div className="screening">
    <div className="bar">
      <div className="switch">{(['province','simulation'] as const).map(m=><button key={m} aria-pressed={mode===m} onClick={()=>change(m)}>{m==='province'?'Province':'Repair simulation'}</button>)}</div>
      <select value={policy} aria-label="Screening policy" onChange={e=>switchPolicy(e.target.value)}>
        <option value="guarded">Guarded · 30 m / 60°</option><option value="original">Original · 20 m / 45°</option>
      </select>
      <button onClick={()=>refresh(v=>v+1)}>{mode==='province'?'Refresh':'Run again'}</button>
    </div>
    {result?.key!==key?<p role="status">Loading network…</p>:result.data?<Workspace key={key} data={result.data} mode={mode} policy={policy}/>:<p role="alert">{result.error}</p>}
  </div>
}
