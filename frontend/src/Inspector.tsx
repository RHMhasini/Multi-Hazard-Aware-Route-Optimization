import { useState } from 'react'
import type { EventRow } from './Healing'

const reasons:Record<string,[string,string]>={
  boundary_clip:['Boundary clip','The candidate touches a clipped endpoint or leaves the study area.'],
  heading:['Incompatible heading','The turn exceeds the allowed continuation angle.'],
  shared_osm_vertex:['Shared OSM vertex','These ways already share a mapped node. There is insufficient evidence for a second junction.'],
  layer_conflict:['Layer conflict','The source ways have different vertical levels.'],
  review_unconfirmed:['No independent confirmation','The QGIS review did not establish a connection.'],
  incomplete_source:['Incomplete source','A node or way is missing in the source extract.'],
  motor_vehicle_override:['Restored OSM way','The motor vehicle tag permits driving despite the general access restriction. V3 retains the original way geometry.'],
  source_segment_restored:['Gap resolved','The original OSM way contains this exact segment. It was omitted from V2 by the access filter.'],
  no_common_identity:['No shared road identity','The segments lack a matching OSM way, road name or reference. Check road continuity against independent imagery.'],
  excluded_way_end:['Excluded route','An endpoint also touches a way outside the driving network. Check access and vehicle restrictions.'],
  boundary:['Boundary endpoint','The network ends at a study boundary. Check the adjoining area before connecting it.'],
  protected_endpoint:['Protected endpoint','Access restrictions or a driveway may explain this endpoint. Check local access before any change.'],
  missing_elevation:['Missing grade information','Layer, bridge or tunnel information is incomplete. Confirm that the roads meet at the same level.'],
  grade_separation:['Possible grade separation','Bridge, tunnel or layer tags suggest different levels. A crossing alone does not establish a junction.'],
  road_class_change:['Different road types','The road classes differ. Check whether a transition and vehicle access are supported.'],
  review_uncertain:['Inconclusive QGIS review','The recorded imagery review did not confirm a connection. A second source or field observation is needed.'],
  near_vertex:['Existing vertex nearby','The crossing is too close to an existing vertex for a reliable automatic split.'],
  marked_dead_end:['Marked dead end','The source identifies a road end or turning area.'],
}
const title=(s:string)=>s.replaceAll('_',' ')
function exportReview(rows:EventRow[],scope:string){
  const features=rows.map(r=>({
    type:'Feature',geometry:{type:'Point',coordinates:[(r.points[0][1]+r.points[1][1])/2,(r.points[0][0]+r.points[1][0])/2]},
    properties:{scope,id:r.id,kind:r.kind,decision:r.decision,reason:r.reason,rejection_type:r.rejection_type,checks:r.checks,screening_reason:r.screening_reason,manual:r.manual,from_id:r.u,to_id:r.v,
      way:r.way,gap_m:r.kind==='access_filter'?null:r.distance,length_m:r.distance,turn_deg:r.turn,elevation:r.elevation,lat_a:r.points[0][0],lon_a:r.points[0][1],lat_b:r.points[1][0],lon_b:r.points[1][1]}
  }))
  const link=document.createElement('a')
  link.href=URL.createObjectURL(new Blob([JSON.stringify({type:'FeatureCollection',features})],{type:'application/geo+json'}))
  link.download=scope+'-review.geojson'
  link.click()
  setTimeout(()=>URL.revokeObjectURL(link.href),1000)
}

export function Inspector({initialFilter,rows,scope,active,pick,close}:{initialFilter:'ways'|'all';rows:EventRow[],scope:string,active:EventRow|null,pick:(r:EventRow|null)=>void,close:()=>void}){
  const [filter,setFilter]=useState<string>(initialFilter)
  const [query,search]=useState('')
  const final=scope.endsWith('v4')
  const list=rows.filter(r=>((filter==='all'&&r.kind!=='access_filter')||(filter==='ways'?r.kind==='access_filter':r.kind!=='access_filter'&&r.decision===filter))&&[r.id,r.name,r.u,r.v,r.reason,r.kind].join(' ').toLowerCase().replaceAll('_',' ').includes(query.toLowerCase().trim()))
  const i=active?list.indexOf(active):-1
  const reason=active&&reasons[active.reason]
  return <aside className="rn-details inspection">
    <header>{filter==='ways'?'Restored roads':'Candidate review'}<button aria-label="End review" onClick={close}>×</button></header>
    <section>
      <select aria-label="Candidate status" value={filter} onChange={e=>{setFilter(e.target.value);pick(null)}}>
        <option value="all">All candidates</option>{!final&&<option value="uncertain">Uncertain</option>}<option value="rejected">Rejected</option>
        <option value="repaired">Repaired gaps</option>{(final||scope.endsWith('v3'))&&<option value="ways">Restored OSM roads</option>}{!final&&<option value="marked_dead_end">Marked dead end</option>}
      </select>
      <input type="search" aria-label="Search candidate" value={query} placeholder="Find ID, node or reason" onChange={e=>{search(e.target.value);pick(null)}}/>
      <div className="stepper">
        <button disabled={i<=0} onClick={()=>pick(list[i-1])}>← Prev</button>
        <span>{i<0?list.length+' found':(i+1)+' / '+list.length}</span>
        <button disabled={i>=list.length-1} onClick={()=>pick(list[i+1])}>Next →</button>
      </div>
      {active&&<div className="evidence" aria-live="polite">
        <button className="back-list" onClick={()=>pick(null)}>← All matches</button>
        <strong>{active.id} <em data-state={active.decision}>{title(active.decision||active.status)}</em></strong>
        <b>{reason?.[0]||title(active.reason||active.status)}</b>
        <div>{reason?.[1]||active.checks?.blocks.map(title).join(' · ')||'See Research Results for this decision.'}</div>
        {active.rejection_type&&<small>{active.rejection_type==='safety'?'Safety rejection · evidence insufficient':'Rule rejection · constraint failed'}</small>}
        {active.checks&&<><p>Checks · {active.checks.blocks.map(title).join(' · ')||'Passed'}</p>
          <small>OSM ways · {active.checks.ways.join(', ')} · Heading limit {active.checks.angle_limit}°</small></>}
        {active.name&&<p>{active.name} · OSM {active.way}<b>{active.oneway?'One way':'Both directions'}</b></p>}
        {active.route_after_m!=null&&<p>Route distance · V2 → V3<b>{active.route_before_m??'Unreachable'} → {active.route_after_m} m</b></p>}
        {active.terrain_m&&<small>Terrain {active.terrain_m.join('–')} m · Mapzen</small>}
        <dl>{[[active.kind==='access_filter'?'Way length':'Gap',active.distance.toFixed(2)+' m'],['Max turn',active.turn==null?'—':active.turn+'°'],['Elevation',active.elevation||'Unknown'],['QGIS',active.manual||'No linked review'],['Source',active.u],['Target',active.v]].map(([k,v])=><div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}</dl>
        <small>{active.points[0].map(x=>x.toFixed(6)).join(', ')}</small>
      </div>}
    </section>
    {!active&&<div className="case-list">
      {list.map(r=><button key={r.id} onClick={()=>pick(r)}>
        <span>{r.id} <em data-state={r.decision}>{title(r.decision||r.status)}</em></span>
        <small>{r.kind==='access_filter'?r.name:reasons[r.reason]?.[0]||title(r.reason||r.status)} · {r.distance.toFixed(2)} m</small>
      </button>)}
      {!list.length&&<p>No matching candidates. Change the filter or search.</p>}
    </div>}
    <button className="export-cases" disabled={!list.length} onClick={()=>exportReview(list,scope)}>Export {list.length} points · GeoJSON ↓</button>
  </aside>
}
