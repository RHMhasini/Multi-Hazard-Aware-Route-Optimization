import { useEffect, useState } from 'react'

type Sample={index:number;u:string;v:string;points:[number,number][];length:number;restored:boolean;reason:string}

function Geometry({sample,after}:{sample:Sample;after:boolean}){
  const points=sample.points.map(([lat,lon])=>[lon*Math.cos(sample.points[1][0]*Math.PI/180),-lat])
  const xs=points.map(p=>p[0]),ys=points.map(p=>p[1])
  const mid=(v:number[])=>(Math.min(...v)+Math.max(...v))/2
  const scale=Math.min(350/(Math.max(...xs)-Math.min(...xs)),200/(Math.max(...ys)-Math.min(...ys)))
  const [a,u,v,b]=points.map(([x,y])=>[210+(x-mid(xs))*scale,135+(y-mid(ys))*scale])
  const fixed=after&&sample.restored
  return <div>
    <h3>{after?'After healing':'Before healing'}</h3>
    <svg viewBox="0 0 420 270" role="img" aria-label={fixed?'Two-way link restored':'Missing two-way link'}>
      <path d={'M'+a+' L'+u+' M'+v+' L'+b} stroke="#81b7ff" strokeWidth="5" strokeLinecap="round"/>
      <path d={'M'+u+' L'+v} stroke={fixed?'#33dfaa':'#ffb955'} strokeWidth={fixed?6:3} strokeDasharray={fixed?'':'4 5'}/>
      {[u,v].map(([x,y],i)=><circle key={i} cx={x} cy={y} r={4} fill="#0c1829" strokeWidth="2" stroke={fixed?'#33dfaa':'#ffb955'}/>)}
    </svg>
    <b>{fixed?'Connection restored':after?'Connection still missing':'Removed segment · '+sample.length.toFixed(2)+' m'}</b>
  </div>
}

export default function Recovery(){
  const [rows,setRows]=useState<Sample[]>([])
  const [status,setStatus]=useState('Loading test geometry…')
  const [filter,choose]=useState('restored')
  const [index,pick]=useState(0)
  useEffect(()=>{
    const controller=new AbortController()
    fetch('/api/v2/province/recovery.json',{signal:controller.signal}).then(async res=>{
      if(!res.ok)throw Error('Controlled test data unavailable. Run the V2 province evaluation.')
      const {samples}=await res.json()
      if(!controller.signal.aborted){setRows(samples);setStatus('No test samples available.')}
    }).catch(e=>{if(!controller.signal.aborted)setStatus(e.message)})
    return ()=>controller.abort()
  },[])
  if(!rows.length)return <p role="status">{status}</p>
  const restored=rows.filter(s=>s.restored)
  const list=filter==='all'?rows:filter==='restored'?restored:rows.filter(s=>!s.restored)
  const sample=list[index]
  return <section className="screening replay">
    <div className="run-heading"><span>Controlled gap test · Both districts</span><b>Recorded experiment · OSM geometry</b></div>
    <div className="score-strip">
      <div><small>Held-out samples</small><strong>{rows.length}</strong></div>
      <div><small>Restored</small><strong>{restored.length}</strong></div>
      <div><small>Unresolved</small><strong>{rows.length-restored.length}</strong></div>
      <div><small>Recovery rate</small><strong>{(restored.length/rows.length*100).toFixed(1)}%</strong></div>
    </div>
    <p className="trial-banner">One two-way segment was removed from each isolated four-node sample. The original network remains unchanged.</p>
    <div className="trial-controls">
      <select aria-label="Recovery outcome" value={filter} onChange={e=>{choose(e.target.value);pick(0)}}>
        <option value="restored">Restored ({restored.length})</option>
        <option value="missed">Unresolved ({rows.length-restored.length})</option>
        <option value="all">All samples</option>
      </select>
      <button disabled={!index} onClick={()=>pick(index-1)}>← Prev</button>
      <b>{list.length?index+1:0} / {list.length}</b>
      <button disabled={index+1>=list.length} onClick={()=>pick(index+1)}>Next →</button>
    </div>
    {sample?<><div className="trial-maps">
      <Geometry sample={sample} after={false}/><Geometry sample={sample} after/>
    </div>
    <div className="trial-banner"><b>Sample {sample.index} · {sample.u} ↔ {sample.v}</b>
    {sample.restored?'Two-way reachability restored':'Blocked · '+sample.reason.replaceAll('_',' ')}</div>
    <small>Blue lines show retained roads. The dashed line marks the removed link. Green shows restored connectivity. Geometry © OpenStreetMap contributors.</small></>:<p>No samples in this group.</p>}
  </section>
}
