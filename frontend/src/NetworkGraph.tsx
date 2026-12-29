import ResearchResults from './ResearchResults'
import { useEffect, useRef, useState } from 'react'
import L from 'leaflet'
import type { FeatureCollection } from 'geojson'

type Vertex = [string, number, number, number]
type Road = [number, number, string, string, string, number, string, string, string, string, string, string|null]
type Dataset = {nodes:Vertex[],edges:Road[],stats:{nodes:number,edges:number},candidates:number,repairs:number}
const classes = [
  ['Motorway / Trunk','#fb524d',2.6],['Primary','#408cff',2.1],
  ['Secondary','#bc6bff',1.8],['Tertiary','#24cf82',1.35],
  ['Residential / Unclassified','#9aadc6',0.73],['Service roads','#586e87',0.6],
] as const
const amber = '#ffb630'
const layers = ['Road segments','Junctions (zoom ≥ 14)','Boundaries','Automatic repairs']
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

function CanvasMap({graph,visible,selected,select,onZoom}:{graph:Graph,visible:boolean[],selected:Road|null,select:(r:Road|null)=>void,onZoom:(z:number)=>void}){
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
        stroke(repairs,amber,5)
        for(const r of repairs){dot(r[0],amber,4);dot(r[1],amber,4)}
      }
      if(selected){stroke([selected],'#07101f',8);stroke([selected],'#ffed70',5)}
    }
    function drawNow(){cancelAnimationFrame(frame);draw()}
    function redraw(){if(!frame) frame=requestAnimationFrame(draw)}
    function click(e:L.LeafletMouseEvent){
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
  },[graph,visible,selected,select,onZoom])
  return <div className="rn-view">
    <div ref={container} className="rn-map"/>
    <button className="rn-fit" onClick={()=>fit.current()} title="Fit entire area" aria-label="Fit entire area">⛶</button>
  </div>
}

function Details({road:r,nodes,close}:{road:Road,nodes:Vertex[],close:()=>void}){
  return <aside className="rn-details">
    <header>Road Segment<button onClick={close} aria-label="Close road details">×</button></header>
    <section>
      <strong><i style={{background:r[9]?amber:classes[group(r)][1]}}/>{r[2].replaceAll('_',' ')}</strong>
      <dl>{[['Name',r[3]||r[4]||'Unnamed road'],['Ref',r[4]||'—'],['Length',r[5].toFixed(1)+' m'],['Max speed',r[6]||'—'],['Direction',r[7]],['OSM way',r[10]||'—'],['Repair',r[9]||'—']].map(([k,v])=><div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}</dl>
      {[r[0],r[1]].map((id,i)=><p key={i}>{i?'Target':'Source'} node <b>{nodes[id][0]}</b>{nodes[id][2].toFixed(6)}, {nodes[id][1].toFixed(6)}</p>)}
      <p>Road ID<b>{r[8]}</b>{r[11]&&<>Reverse ID<b>{r[11]}</b></>}</p>
    </section>
  </aside>
}

function District({scope,change}:{scope:string,change:(v:string)=>void}){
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
    Promise.all([get('district-map/'+scope),get('boundaries')])
      .then(([data,bounds])=>{if(!controller.signal.aborted)setGraph(prepare(data,bounds,scope))})
      .catch(e=>{if(!controller.signal.aborted)setError(e.message)})
    return ()=>controller.abort()
  },[scope])
  const d=graph?.data
  const check=(i:number)=><input type="checkbox" checked={visible[i]} onChange={()=>{
    setVisible(visible.map((v,j)=>i===j?!v:v));select(null)
  }}/>
  return <div className="rn">
    <aside className="rn-tools">
      <section>
        <h2>Sabaragamuwa Province</h2>
        <small>OSM directed graph · V2</small>
        <select aria-label="District" value={scope} onChange={e=>change(e.target.value)}>
          <option value="Ratnapura">Ratnapura District</option>
          <option value="Kegalle">Kegalle District</option>
          <option value="province">Both districts</option>
        </select>
        <div className="rn-stats">{Object.entries({Nodes:d?.stats.nodes,Edges:d?.stats.edges,Candidates:d?.candidates,Repairs:d?.repairs}).map(([label,n])=><div key={label}>{label}<b>{n==null?'…':fmt(n)}</b></div>)}</div>
      </section>
      <section><h3>Layers</h3>{layers.map((label,i)=><label key={label}>{check(i)}{i===3&&<i style={{background:amber}}/>}{label}</label>)}</section>
      <section><h3>Road types</h3>{classes.map(([label,color],i)=><label key={label}>{check(i+4)}<i style={{background:color}}/>{label}<small>{graph&&fmt(graph.counts[i])}</small></label>)}</section>
      <ResearchResults scope={scope}/>
      <footer>{graph?fmt(graph.data.edges.length)+' segments · Zoom '+zoom.toFixed(1):'V2 road network'}</footer>
    </aside>
    {graph?<CanvasMap graph={graph} visible={visible} selected={selected} select={select} onZoom={setZoom}/>:<div className="rn-status" role="status">{error||'Loading road network…'}</div>}
    {graph&&selected&&<Details road={selected} nodes={graph.data.nodes} close={()=>select(null)}/>}
  </div>
}

export function NetworkGraph(){
  const [scope,setScope]=useState('Ratnapura')
  return <District key={scope} scope={scope} change={setScope}/>
}
