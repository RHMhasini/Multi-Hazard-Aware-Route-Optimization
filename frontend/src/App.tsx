import 'leaflet/dist/leaflet.css'
import { NetworkGraph } from './NetworkGraph'

import './network.css'

export default function App() {
  return (
    <main className="min-h-screen bg-slate-100">
      <header className="border-b border-slate-200 bg-white px-6 py-3 shadow-sm">
        <div className="flex items-center flex-wrap justify-between gap-3">
          <div>
            <div className="text-[10px] font-bold tracking-[.18em] text-blue-600">COMPONENT 2</div>
            <h1 className="text-xl font-bold text-slate-950">Sabaragamuwa Province — Road Network Graph</h1>
          </div>
        </div>
      </header>
      <section className="px-4 py-4 sm:px-6">
        <NetworkGraph/>
      </section>
    </main>
  )
}
