import Recovery from './Recovery'
import { useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import Healing from './Healing'
import Screening from './Screening'

export default function ResearchResults({scope,version}:{scope:string;version:string}) {
  const dialog=useRef<HTMLDialogElement>(null)
  const [view,setView]=useState(scope)
  const [open,setOpen]=useState(false)
  function show(key:string){
    setView(key)
    setOpen(true)
    dialog.current?.showModal()
  }
  return <>
    <button className="demo-btn" aria-haspopup="dialog" onClick={()=>show('recovery')}>
      <svg width="15" height="15" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><path d="M4 2 14 8 4 14Z"/></svg>Repair demo
    </button>
    <button className="demo-btn" aria-haspopup="dialog" onClick={()=>show('v5/province')}>Endpoint scan</button>
    <button className="rn-results" aria-haspopup="dialog" onClick={()=>show(version==='v2'?scope:version+'/'+scope)}>
      Research Results <span aria-hidden="true">↗</span>
    </button>
    {createPortal(
      <dialog className="research-panel" ref={dialog} aria-labelledby="results-title"
        onClose={event=>{if(!event.currentTarget.open)setOpen(false)}}>
        <header>
          <h2 id="results-title">Research Results</h2>
          <select aria-label="Research analysis" value={view} onChange={e=>setView(e.target.value)}>
            <option value="v5/province">Province · V5 endpoint scan</option>
            <optgroup label="V4 · Final decisions">
              <option value="v4/Ratnapura">Ratnapura · V4</option>
              <option value="v4/Kegalle">Kegalle · V4</option>
              <option value="v4/province">Both districts · V4</option>
            </optgroup>
            <optgroup label="V3 · Motor vehicle access">
              <option value="v3/Ratnapura">Ratnapura · V3</option>
              <option value="v3/Kegalle">Kegalle · V3</option>
              <option value="v3/province">Both districts · V3</option>
            </optgroup>
            <optgroup label="Repair decisions · V2">
              <option value="Ratnapura">Ratnapura · Repair decisions</option>
              <option value="Kegalle">Kegalle · Repair decisions</option>
              <option value="province">Both districts · Repair decisions</option>
            </optgroup>
            <optgroup label="Candidate screening · V1">
              <option value="pairs">Both districts · Candidate review</option>
            </optgroup>
            <optgroup label="Controlled test">
              <option value="recovery">Both districts · Gap recovery</option>
            </optgroup>
            <optgroup label="Synthetic tests">
              <option value="fixture">Synthetic · Healing tests</option>
              <option value="simulation">Synthetic · Repair simulation</option>
            </optgroup>
          </select>
          <button aria-label="Close research results" onClick={()=>dialog.current?.close()}>×</button>
        </header>
        {open&&<div key={view} className="analysis-body">
          {view==='recovery'?<Recovery/>:view==='pairs'||view==='simulation'
            ? <Screening mode={view==='pairs'?'province':'simulation'}/>
            : <Healing scope={view}/>}
        </div>}
      </dialog>,document.body)}
  </>
}
