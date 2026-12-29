import { useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import Healing from './Healing'
import Screening from './Screening'

export default function ResearchResults({scope}:{scope:string}) {
  const dialog=useRef<HTMLDialogElement>(null)
  const [view,setView]=useState(scope)
  const [open,setOpen]=useState(false)
  function show(){
    setView(scope)
    setOpen(true)
    dialog.current?.showModal()
  }
  return <>
    <button className="rn-results" aria-haspopup="dialog" onClick={show}>
      Research Results <span aria-hidden="true">↗</span>
    </button>
    {createPortal(
      <dialog className="research-panel" ref={dialog} aria-labelledby="results-title"
        onClose={event=>{if(!event.currentTarget.open)setOpen(false)}}>
        <header>
          <h2 id="results-title">Research Results</h2>
          <select aria-label="Research analysis" value={view} onChange={e=>setView(e.target.value)}>
            <optgroup label="Repair decisions · V2">
              <option value="Ratnapura">Ratnapura · Repair decisions</option>
              <option value="Kegalle">Kegalle · Repair decisions</option>
              <option value="province">Both districts · Repair decisions</option>
            </optgroup>
            <optgroup label="Candidate screening · V1">
              <option value="pairs">Both districts · Candidate review</option>
            </optgroup>
            <optgroup label="Synthetic tests">
              <option value="fixture">Synthetic · Healing tests</option>
              <option value="simulation">Synthetic · Repair simulation</option>
            </optgroup>
          </select>
          <button aria-label="Close research results" onClick={()=>dialog.current?.close()}>×</button>
        </header>
        {open&&<div key={view} className="analysis-body">
          {view==='pairs'||view==='simulation'
            ? <Screening mode={view==='pairs'?'province':'simulation'}/>
            : <Healing scope={view}/>}
        </div>}
      </dialog>,document.body)}
  </>
}
