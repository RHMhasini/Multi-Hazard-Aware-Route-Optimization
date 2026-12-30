import { Inspector } from './Inspector'
import type { Run, EventRow } from './Healing'
type Screening = {candidates:number;repaired_gaps:number;rejected:number;uncertain:number;protected:number;restored_ways:number;restored_edges:number;gaps_on_restored_ways:number}
import { useEffect, useRef, useState } from 'react'
import L from 'leaflet'
import type { FeatureCollection } from 'geojson'

type Vertex = [string, number, number, number]
type Road = [number, number, string, string, string, number, string, string, string, string, string, string|null]
type Dataset = {nodes:Vertex[],edges:Road[],stats:{nodes:number,edges:number},candidates:number,marked_ends?:number,decisions?:Record<string,number>,repairs:number}
const classes = [
  ['Motorway / Trunk','#fb524d',2.6],['Primary','#408cff',2.1],
  ['Secondary','#bc6bff',1.8],['Tertiary','#24cf82',1.35],
  ['Residential / Unclassified','#9aadc6',0.73],['Service roads','#586e87',0.6],
] as const
const repairColor = '#ffda36'
const layers = ['Road segments','Junctions (zoom ≥ 14)','Boundaries','Restored roads']
const fmt = (n:number)=>n.toLocaleString('en-US')
function group(r:Road){
  const h=r[2].split('_')[0]
  return ['motorway','trunk'].includes(h)?0:h==='primary'?1:h==='secondary'?2:h==='tertiary'?3:h==='service'?5:4
}
function prepare(data:Dataset, bounds:FeatureCollection, scope:string){
  const boundary=bounds.features.filter(f=>scope==='province'?f.properties?.district:f.properties?.district===scope)
  if(!boundary.length) throw Error('District boundary unavailable')
  const groups=classes.map(()=>[] as Road[])
  const counts=classes.map(()=>0 as number)
  const repairs:Road[]=[]
  for(const r of data.edges){
    const i=group(r)
    groups[i].push(r)
    counts[i]+=r[11]?2:1
    if(r[9]) repairs.push(r)
  }
  const points=data.nodes.map(([,lon,lat])=>L.CRS.EPSG3857.latLngToPoint(L.latLng(lat,lon),0))
  return {data,boundary,groups,counts,repairs,points}
}
type Graph=ReturnType<typeof prepare>

function CanvasMap({active,review,graph,visible,selected,select,onZoom,onRoadCount}:{active:EventRow|null,review:boolean,graph:Graph,visible:boolean[],selected:Road|null,select:(r:Road|null)=>void,onZoom:(z:number)=>void;onRoadCount:(n:number)=>void}){
  const container=useRef<HTMLDivElement>(null)
  const mapRef=useRef<L.Map|null>(null)
  const fit=useRef(()=>{})
  useEffect(()=>{
    const el=container.current!
    const map=L.map(el,{zoomSnap:0.05,zoomAnimation:false, minZoom:5,maxZoom:21,attributionControl:false})
    mapRef.current=map
    L.control.attribution({prefix:false}).addAttribution('© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>').addTo(map)
    const bounds=L.geoJSON(graph.boundary).getBounds()
    let fitted=true
    map.on('dragstart zoomstart',()=>{fitted=false})
    fit.current=()=>{map.fitBounds(bounds,{paddingTopLeft:[54,20],paddingBottomRight:[20,20],animate:false});fitted=true}
    fit.current()
    const resize=new ResizeObserver(()=>{map.invalidateSize();if(fitted) fit.current()})
    resize.observe(el)
    return ()=>{resize.disconnect();map.remove();mapRef.current=null}
  },[graph])
  useEffect(()=>{
    const map=mapRef.current!
    if(!active){fit.current();return}
    map.invalidateSize()
    const [a,b]=active.points
    const color=active.status==='repaired'?repairColor:'#ff9667'
    const pane=map.getPane('evidence')||map.createPane('evidence')
    pane.style.zIndex='440'
    pane.style.pointerEvents='none'
    const layer=L.layerGroup().addTo(map)
    const style={pane:'evidence',interactive:false,color}
    if(active.kind==='access_filter'&&active.updated){
      L.polyline(active.updated,{...style,weight:6}).addTo(layer)
      map.fitBounds(L.latLngBounds(active.updated[0]),{padding:[42,42],maxZoom:19,animate:false})
    }else L.polyline([a,b],{...style,weight:4,dashArray:active.status==='repaired'?'':'5 5'}).addTo(layer)
    for(const p of [a,b]) L.circleMarker(p,{...style,weight:3,fillColor:'#091627',radius:6,fillOpacity:1}).addTo(layer)
    if(active.kind!=='access_filter')map.setView([(a[0]+b[0])/2,(a[1]+b[1])/2],active.distance<6?20:18.5,{animate:false})
    return ()=>{layer.remove()}
  },[active,graph])
  useEffect(()=>{
    const map=mapRef.current!
    const outline=L.geoJSON(graph.boundary,{interactive:false,style:{color:'#ecf4ff',weight:1.65,fillColor:'#101b30',fillOpacity:1}})
    if(visible[2]) outline.addTo(map)
    const canvas=L.DomUtil.create('canvas','',map.getContainer())
    canvas.style.cssText='position:absolute;inset:0;z-index:410;pointer-events:none'
    const ctx=canvas.getContext('2d')!
    const {points,groups,data,repairs}=graph
    const xs=new Float64Array(points.length),ys=new Float64Array(points.length)
    let frame=0
    function draw(){
      frame=0
      const z=map.getZoom(),scale=map.getZoomScale(z,0)
      onZoom(z)
      const {x:w,y:h}=map.getSize(),dpr=Math.min(devicePixelRatio,2)
      if(canvas.width!==Math.round(w*dpr)||canvas.height!==Math.round(h*dpr)){
        canvas.width=Math.round(w*dpr);canvas.height=Math.round(h*dpr)
      }
      canvas.style.width=w+'px';canvas.style.height=h+'px'
      ctx.setTransform(dpr,0,0,dpr,0,0)
      ctx.clearRect(0,0,w,h)
      const origin=map.getPixelBounds().min!
      for(let i=0;i<points.length;i++){
        xs[i]=points[i].x*scale-origin.x
        ys[i]=points[i].y*scale-origin.y
      }
      const factor=Math.max(.7,Math.min(2.8,1+(z-10)*.22))
      ctx.lineCap='round'
      function stroke(list:Road[],color:string,width:number){
        ctx.strokeStyle=color;ctx.lineWidth=width
        ctx.beginPath()
        let n=0
        for(const r of list){
          const a=r[0],b=r[1],x=xs[a],y=ys[a],u=xs[b],v=ys[b]
          if((x<0&&u<0)||(x>w&&u>w)||(y<0&&v<0)||(y>h&&v>h)) continue
          ctx.moveTo(x,y);ctx.lineTo(u,v)
          if(++n%4000===0){ctx.stroke();ctx.beginPath()}
        }
        ctx.stroke()
      }
      if(visible[0]) for(let i=groups.length-1;i>=0;i--){
        if(visible[i+4]) stroke(groups[i],classes[i][1],classes[i][2]*factor)
      }
      function dot(i:number,color:string,radius:number){
        ctx.fillStyle=color
        ctx.beginPath();ctx.arc(xs[i],ys[i],radius,0,2*Math.PI);ctx.fill()
      }
      if(visible[1]&&z>=14) data.nodes.forEach((n,i)=>{
        if(n[3]>=3&&xs[i]>=0&&xs[i]<=w&&ys[i]>=0&&ys[i]<=h) dot(i,'#f8fafc',3)
      })
      if(visible[3]){
        const viewport=L.bounds([0,0],[w,h])
        const inView=new Set<string>()
        for(const r of repairs){
          if(r[9]==='access_filter' && L.LineUtil.clipSegment(
            L.point(xs[r[0]],ys[r[0]]),L.point(xs[r[1]],ys[r[1]]),viewport))inView.add(r[10])
        }
        onRoadCount(inView.size)
        stroke(repairs,'#111927',7)
        stroke(repairs,repairColor,4)
        for(const r of repairs){dot(r[0],repairColor,2.5);dot(r[1],repairColor,2.5)}
      }
      if(selected){stroke([selected],'#07101f',8);stroke([selected],'#ffed70',5)}
    }
    function drawNow(){cancelAnimationFrame(frame);draw()}
    function redraw(){if(!frame) frame=requestAnimationFrame(draw)}
    function click(e:L.LeafletMouseEvent){
      if(review)return
      const {x,y}=e.containerPoint
      let nearest:Road|null=null,best=81
      for(let i=0;i<groups.length;i++) for(const r of groups[i]){
        if(!(visible[0]&&visible[i+4])&&!(visible[3]&&r[9])) continue
        const a=r[0],b=r[1],dx=xs[b]-xs[a],dy=ys[b]-ys[a],px=x-xs[a],py=y-ys[a]
        const t=Math.max(0,Math.min(1,(px*dx+py*dy)/(dx*dx+dy*dy||1)))
        const distance=(px-t*dx)**2+(py-t*dy)**2
        if(distance<best){best=distance;nearest=r}
      }
      select(nearest)
    }
    draw()
    map.on('move',redraw).on('moveend resize zoomend',drawNow).on('click',click)
    return ()=>{
      cancelAnimationFrame(frame)
      map.off('move',redraw).off('moveend resize zoomend',drawNow).off('click',click)
      outline.remove();canvas.remove()
    }
  },[graph,visible,selected,select,onZoom,onRoadCount,review])
  return <div className="rn-view">
    <div ref={container} className="rn-map"/>
    <div className="map-label">{active?'Candidate · '+active.id:review?'Select a candidate':'Click a road for details'}</div>
    <button className="rn-fit" onClick={()=>fit.current()} title="Fit entire area" aria-label="Fit entire area">⛶</button>
  </div>
}

function Details({road:r,nodes,close}:{road:Road,nodes:Vertex[],close:()=>void}){
  return <aside className="rn-details">
    <header>Road Segment<button onClick={close} aria-label="Close road details">×</button></header>
    <section>
      <strong><i style={{background:r[9]?repairColor:classes[group(r)][1]}}/>{r[2].replaceAll('_',' ')}</strong>
      <dl>{[['Name',r[3]||r[4]||'Unnamed road'],['Ref',r[4]||'—'],['Length',r[5].toFixed(1)+' m'],['Max speed',r[6]||'—'],['Direction',r[7]],['OSM way',r[10]||'—'],['Repair',r[9]?.replaceAll('_',' ')||'—']].map(([k,v])=><div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}</dl>
      {[r[0],r[1]].map((id,i)=><p key={i}>{i?'Target':'Source'} node <b>{nodes[id][0]}</b>{nodes[id][2].toFixed(6)}, {nodes[id][1].toFixed(6)}</p>)}
      <p>Road ID<b>{r[8]}</b>{r[11]&&<>Reverse ID<b>{r[11]}</b></>}</p>
    </section>
  </aside>
}

function District({scope,change,version,setVersion}:{scope:string;version:string;setVersion:(s:string)=>void;change:(v:string)=>void}){
  const [review,inspect]=useState<'all'|'ways'|null>(null)
  const [inView,setInView]=useState(0)
  const [active,pick]=useState<EventRow|null>(null)
  const [run,setRun]=useState<(Run & {screening:Screening})|null>(null)
  const [graph,setGraph]=useState<Graph|null>(null)
  const [error,setError]=useState('')
  const [selected,select]=useState<Road|null>(null)
  const [zoom,setZoom]=useState(0)
  const [visible,setVisible]=useState<boolean[]>(()=>Array(10).fill(true))
  useEffect(()=>{
    const controller=new AbortController()
    async function get(path:string){
      const res=await fetch('/api/'+path,{signal:controller.signal})
      if(!res.ok) throw Error('Cannot load '+path+' ('+res.status+')')
      return res.json()
    }
    Promise.all([get((version==='v2'?'district-map/':version+'-map/')+scope),get('boundaries'),get(version+'/'+scope)])
      .then(([data,bounds,results])=>{
        if(controller.signal.aborted)return
        if((results.previous_candidates??results.events.length)!==data.candidates)throw Error('Map and review data are out of sync. Refresh after export.')
        if(version==='v4' && (results.processed!==data.candidates || results.new_gap_repairs!==data.repairs || results.decisions.repaired+results.decisions.rejected!==data.candidates)) throw Error('Incomplete V4 decisions')
        const stats:Screening=results.screening
        const prepared=prepare(data,bounds,scope)
        const ways=new Set(prepared.repairs.filter(r=>r[9]==='access_filter').map(r=>r[10]))
        if(stats.candidates!==data.candidates || stats.repaired_gaps!==data.repairs || ways.size!==stats.restored_ways)
          throw Error('Screening counts do not match the map.')
        setRun(results)
        setGraph(prepared)
      })
      .catch(e=>{if(!controller.signal.aborted)setError(e.message)})
    return ()=>controller.abort()
  },[scope,version])
  const d=graph?.data
  const check=(i:number)=><input type="checkbox" checked={visible[i]} onChange={()=>{
    setVisible(visible.map((v,j)=>i===j?!v:v));select(null)
  }}/>
  const stats=run?.screening
  function openReview(filter:'all'|'ways'|null){
    inspect(filter);pick(null);select(null)
  }
  const [full,setFull]=useState(false)
  useEffect(()=>{
    const update=()=>setFull(!!document.fullscreenElement)
    document.addEventListener('fullscreenchange',update)
    return ()=>document.removeEventListener('fullscreenchange',update)
  },[])
  return <>
    <header className="app-heading">
      <svg className="brand" viewBox="0 0 40 40" fill="none" aria-hidden="true">
        <rect width="40" height="40" rx="11" fill="#2563eb"/>
        <path d="M9 29 19 12 30 26 9 29" stroke="#b6d7ff" strokeWidth="2.2"/>
        <g fill="white">{[[9,29],[19,12],[30,26]].map(([x,y])=><circle key={x} cx={x} cy={y} r="3.6"/>)}</g>
      </svg>
      <div><small>Component 2 · Sabaragamuwa Province</small><h1>Road Network Graph</h1></div>
      <div className="app-actions">
        {document.fullscreenEnabled&&<button title={full?'Exit full screen':'Full screen'} aria-label="Toggle full screen" onClick={()=>full?document.exitFullscreen():document.documentElement.requestFullscreen()}>⛶</button>}
      </div>
    </header>
    <div className="rn">
    <aside className="rn-tools">
      <section>
        <div className="version-select">{['v2','v3','v4'].map(v=><button key={v} onClick={()=>setVersion(v)} aria-pressed={version===v}>{v==='v4'?'V4 · Final':v==='v3'?'V3 · OSM':'V2 · Base'}</button>)}</div>
        <select aria-label="District" value={scope} onChange={e=>change(e.target.value)}>
          <option value="province">Both districts</option>
          <option value="Ratnapura">Ratnapura District</option>
          <option value="Kegalle">Kegalle District</option>
        </select>
        <div className="rn-stats">{Object.entries({Nodes:d?.stats.nodes,'Directed edges':d?.stats.edges}).map(([label,value])=><div key={label}>{label}<b>{value==null?'…':fmt(value)}</b></div>)}</div>
      </section>
      <section className="screen-summary">
        <h3>Topology screening</h3>
        <div className="screen-row"><span>Candidate gaps</span><b>{stats?.candidates??'…'}</b></div>
        <div className="screen-row outcome"><span>Repaired</span><b>{stats?.repaired_gaps??'…'}</b></div>
        <div className="screen-row outcome"><span>Rejected</span><b>{stats?.rejected??'…'}</b></div>
        {!!stats?.uncertain&&<div className="screen-row outcome"><span>Uncertain</span><b>{stats.uncertain}</b></div>}
        {!!stats?.protected&&<div className="screen-row outcome"><span>Protected</span><b>{stats.protected}</b></div>}
        <button className="review-btn" disabled={!run} onClick={()=>openReview(review?null:'all')}>{review?'Exit review':'Review candidates'} <span>{review?'×':'→'}</span></button>
        {version!=='v2'&&<div className="restoration">
          <button disabled={!stats?.restored_ways} onClick={()=>openReview('ways')}>
            <span>Restored OSM roads</span><b>{stats?.restored_ways??'…'} {stats?.restored_ways?'↗':''}</b>
          </button>
          {stats&&<small>{stats.restored_edges} directed edges added{stats.gaps_on_restored_ways>0&&<> · {stats.gaps_on_restored_ways} {stats.gaps_on_restored_ways===1?'gap resolved':'gaps resolved'}</>}</small>}
        </div>}
      </section>
      <section><h3>Layers</h3>{layers.map((label,i)=><label key={label}>{check(i)}{i===3&&<i style={{background:repairColor}}/>}{label}{i===3&&stats&&<small>{visible[i]?inView:0}/{stats.restored_ways} in view</small>}</label>)}</section>
      <section><h3>Road types</h3>{classes.map(([label,color],i)=><label key={label}>{check(i+4)}<i style={{background:color}}/>{label}<small>{graph&&fmt(graph.counts[i])}</small></label>)}</section>
      <footer>OSM · {version.toUpperCase()} experimental<br/>{graph?fmt(graph.data.edges.length)+' segments · Zoom '+zoom.toFixed(1):'V2 road network'}</footer>
    </aside>
    {graph?<CanvasMap review={!!review} active={active} graph={graph} visible={visible} selected={selected} select={select} onZoom={setZoom} onRoadCount={setInView}/>:<div className="rn-status" role="status">{error||'Loading road network…'}</div>}
    {review&&run&&<Inspector initialFilter={review} rows={run.events} active={active} scope={scope+'-'+version} pick={pick} close={()=>{openReview(null)}}/>}
    {graph&&selected&&<Details road={selected} nodes={graph.data.nodes} close={()=>select(null)}/>}
  </div></>
}

export function NetworkGraph(){
  const [scope,setScope]=useState('province')
  const [version,setVersion]=useState('v4')
  return <District key={scope+version} version={version} setVersion={setVersion} scope={scope} change={setScope}/>
}
