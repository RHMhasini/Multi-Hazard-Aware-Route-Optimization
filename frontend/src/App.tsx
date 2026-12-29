import { useState } from 'react'
import 'leaflet/dist/leaflet.css'
import Healing from './Healing'
import Screening from './Screening'
import { NetworkGraph } from './NetworkGraph'

import './network.css'

export default function App() {
  const [lab,setLab] = useState('map')
  return (
    <main className="min-h-screen bg-slate-100">
      <header className="border-b border-slate-200 bg-white px-6 py-3 shadow-sm">
        <div className="flex items-center flex-wrap justify-between gap-3">
          <div>
            <div className="text-[10px] font-bold tracking-[.18em] text-blue-600">COMPONENT 2</div>
            <h1 className="text-xl font-bold text-slate-950">Sabaragamuwa Province — Road Network Graph</h1>
          </div>
          <nav className="nav67">
            <button aria-pressed={lab==='map'} onClick={()=>setLab('map')}>Full network</button>
            <button aria-pressed={lab==='heal'} onClick={()=>setLab('heal')}>Auto healing</button>
            <button aria-pressed={lab==='screen'} onClick={()=>setLab('screen')}>Topology review</button>
          </nav>
        </div>
      </header>
      <section className="px-4 py-4 sm:px-6">
        {lab==='map' ? <NetworkGraph/> : <div className="mx-auto max-w-[1600px]">{lab==='heal' ? <Healing/> : <Screening/>}</div>}
      </section>
    </main>
  )
}
