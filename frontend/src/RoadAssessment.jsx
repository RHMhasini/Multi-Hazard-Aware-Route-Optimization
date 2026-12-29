import { useEffect, useRef, useState } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import "./HazardMap.css";
import "./RoadAssessment.css";
import { studyView } from "./studyView.js";

const NETWORK = "/roads/network";
const HAZARDS = { flood: "Flood", landslide: "Landslide", multi_hazard: "Combined" };
const CATEGORIES = [
  ["dominant_hazard", "Dominant hazard"],
  ["high_susceptibility_hazards", "High susceptibility hazards"],
];
const LABELS = {
  flood: "Flood", landslide: "Landslide", both: "Flood and Landslide",
  tie: "Tie", neither: "Neither", unknown: "Unknown",
};
const SCORE_FIELDS = { flood_score: "Flood", landslide_score: "Landslide", combined_score: "Combined" };
const LENGTH_FIELDS = {
  length_projected_m: "Projected length",
  valid_in_study_m: "Valid in study area",
  unknown_in_study_m: "Unknown in study area",
  outside_study_m: "Outside study area",
};
const number = (value, places = 4) => value == null ? "Unavailable" : value.toFixed(places);
const query = (path, params) => path + "?" + new URLSearchParams(params);

async function request(base, path, signal, body) {
  const options = body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {};
  let response;
  try {
    response = await fetch(base + path, { ...options, signal });
  } catch (error) {
    if (signal.aborted) throw error;
    throw new Error("The local assessment service could not be reached.");
  }
  const data = await response.json();
  if (!response.ok) {
    throw new Error(typeof data.detail === "string" ? data.detail : "The service rejected the request.");
  }
  return data;
}

function edgeArrow(feature, map) {
  // Use the longest displayed segment so the arrow follows the delivered vertex order.
  const coords = feature.geometry.coordinates.map(([lon, lat]) => L.latLng(lat, lon));
  let segment;
  let longest = 0;
  for (let i = 1; i < coords.length; i++) {
    const a = map.project(coords[i - 1], 18);
    const b = map.project(coords[i], 18);
    const length = a.distanceTo(b);
    if (length > longest) {
      longest = length;
      segment = [a, b];
    }
  }
  if (!segment) return null;
  const [a, b] = segment;
  const angle = Math.atan2(b.y - a.y, b.x - a.x) * 180 / Math.PI;
  const icon = L.divIcon({ className: "road-arrow-icon", iconSize: [20, 20], iconAnchor: [10, 10],
    html: '<span style="transform:rotate(' + angle + 'deg)"></span>' });
  return L.marker(map.unproject(a.add(b).divideBy(2), 18), { icon, interactive: false, keyboard: false });
}

function RoadMap({ base, setup, overlay, selected, point, searchArea, candidates, onPoint }) {
  const canvas = useRef(null);
  const view = useRef(null);
  const pointCallback = useRef(onPoint);
  const [mapStatus, setMapStatus] = useState("");
  const [failedOverlay, setFailedOverlay] = useState("");
  useEffect(() => { pointCallback.current = onPoint; }, [onPoint]);

  useEffect(() => {
    const { area, network, hazard } = setup;
    const map = L.map(canvas.current, { minZoom: hazard.tiles.min_zoom, maxZoom: 20, zoomSnap: 0.25 });
    const bounds = L.geoJSON(area, { interactive: false, style: { color: "#244d48", weight: 2, fill: false } })
      .addTo(map).getBounds();
    const roads = L.geoJSON(null, {
      style: { color: "#34485a", weight: 4, bubblingMouseEvents: false },
      onEachFeature: (_, layer) => {
        layer.on("click", (event) => {
          L.DomEvent.stopPropagation(event);
          pointCallback.current(event.latlng.wrap(), true);
        });
      },
    }).addTo(map);
    const highlight = L.geoJSON(null, { interactive: false, style: { color: "#fa650a", weight: 6 } }).addTo(map);
    const candidateLines = L.geoJSON(null, {
      interactive: false, style: { color: "#007c78", weight: 5, opacity: 0.85 },
    }).addTo(map);
    const marker = L.layerGroup().addTo(map);
    const direction = L.layerGroup().addTo(map);
    const searchRadius = L.layerGroup().addTo(map);
    L.control.scale({ imperial: false }).addTo(map);
    const overview = studyView(map, bounds, canvas.current);
    map.on("click", ({ latlng }) => pointCallback.current(latlng.wrap(), false));
    view.current = { map, bounds, highlight, marker, candidateLines, direction, searchRadius, reset: overview.reset };

    let timer, active;
    function cancel() {
      clearTimeout(timer);
      active?.abort();
    }
    function update() {
      cancel();
      roads.clearLayers();
      const viewport = map.getBounds();
      const west = Math.max(-180, viewport.getWest());
      const east = Math.min(180, viewport.getEast());
      const south = viewport.getSouth();
      const north = viewport.getNorth();
      if (map.getZoom() < network.recommended_min_zoom ||
          east - west > network.max_bbox_span_degrees_per_axis || north - south > network.max_bbox_span_degrees_per_axis) {
        setMapStatus("Zoom in to display selectable roads.");
        return;
      }
      if (west >= east || !viewport.intersects(L.latLngBounds([
        [network.bounds_wgs84[1], network.bounds_wgs84[0]], [network.bounds_wgs84[3], network.bounds_wgs84[2]],
      ]))) {
        setMapStatus("No V1 roads in this view.");
        return;
      }
      setMapStatus("Loading roads in this view…");
      timer = setTimeout(async () => {
        const controller = new AbortController();
        active = controller;
        try {
          const data = await request(base, query(NETWORK + "/bbox", { west, south, east, north,
            limit: network.max_bbox_features }), controller.signal);
          if (controller.signal.aborted) return;
          if (data.status === "zoom_in") setMapStatus("Too many roads in this view. Zoom in further.");
          else {
            roads.addData(data);
            candidateLines.bringToFront();
            highlight.bringToFront();
            setMapStatus(data.returned_count ? data.returned_count.toLocaleString() + " directed edges in this view" : "No V1 roads in this view.");
          }
        } catch (error) {
          if (!controller.signal.aborted) setMapStatus(error.message);
        }
      }, 220);
    }
    map.on("movestart zoomstart", cancel);
    map.on("moveend", update);
    update();
    return () => {
      cancel();
      overview.dispose();
      map.off("moveend", update);
      map.off("movestart zoomstart", cancel);
      map.remove();
      view.current = null;
    };
  }, [base, setup]);

  useEffect(() => {
    if (!overlay) return;
    const { map, bounds } = view.current;
    const tiles = setup.hazard.tiles;
    const layer = L.tileLayer(base + tiles.template.replace("{layer}", overlay), {
      bounds, noWrap: true, className: "susceptibility-tiles", minZoom: tiles.min_zoom, maxNativeZoom: tiles.max_zoom,
      maxZoom: map.getMaxZoom(), tileSize: tiles.size, opacity: 0.72,
      attribution: "Notebook 07 susceptibility",
    });
    layer.on("loading", () => setFailedOverlay(""));
    layer.on("tileerror", () => setFailedOverlay(overlay));
    layer.addTo(map);
    return () => { layer.remove(); layer.off(); };
  }, [base, overlay, setup]);

  useEffect(() => {
    const { map, highlight, direction } = view.current;
    highlight.clearLayers();
    direction.clearLayers();
    if (selected) {
      highlight.addData(selected);
      highlight.bringToFront();
      map.fitBounds(highlight.getBounds(), { padding: [26, 26], maxZoom: 18, animate: false });
      const arrow = edgeArrow(selected, map);
      if (arrow) arrow.addTo(direction);
    }
  }, [selected, setup]);

  useEffect(() => {
    const { marker } = view.current;
    marker.clearLayers();
    if (point && Math.abs(point.lat) <= 85.05112878) {
      L.circleMarker(point, { radius: 5, color: "#17253b", fillColor: "white", fillOpacity: 1, interactive: false }).addTo(marker);
    }
  }, [point, setup]);

  useEffect(() => {
    const { map, searchRadius } = view.current;
    if (!searchArea || Math.abs(searchArea.lat) > 85.05112878) return;
    const circle = L.circle([searchArea.lat, searchArea.lon], {
      radius: searchArea.radius, color: "#145982", weight: 2, fillOpacity: 0.08, interactive: false,
    }).addTo(searchRadius);
    map.fitBounds(circle.getBounds(), { padding: [30, 30], maxZoom: 19, animate: false });
    return () => searchRadius.removeLayer(circle);
  }, [searchArea, setup]);

  useEffect(() => {
    const { candidateLines, highlight } = view.current;
    candidateLines.clearLayers();
    candidateLines.addData(candidates);
    candidateLines.bringToFront();
    highlight.bringToFront();
  }, [candidates, setup]);

  return <section className="paper road-map-card" aria-label="V1 road map">
    <div className="hazard-map-heading">
      <h3>Ratnapura and Kegalle</h3>
      <button type="button" className="button secondary" onClick={() => view.current.reset()}>Reset to study area</button>
    </div>
    <div className="hazard-map-canvas road-map-canvas" ref={canvas} aria-label="Interactive V1 road map" />
    <p className="muted" role="status">{mapStatus}</p>
    {searchArea && <p className="muted">Blue circle: {searchArea.radius} m search radius. Teal lines show returned candidates.</p>}
    {selected && <p className="muted">Orange line and arrow: selected source-to-target edge.</p>}
    {overlay && failedOverlay === overlay && <p role="alert" className="notice error">Some susceptibility tiles could not load.</p>}
    {overlay && <div className="hazard-legend">
      <strong>Relative susceptibility score</strong>
      <div className="hazard-ramp" />
      <div className="hazard-ticks"><span>0</span><span>0.25</span><span>0.50</span><span>0.75</span><span>1</span></div>
      <div className="hazard-keys"><span><i className="hazard-unknown" />Unknown in study area</span>
        <span><i className="hazard-outside" />Outside study area · transparent</span></div>
      <p className="muted">Zooming in enlarges the same susceptibility raster cells.</p>
    </div>}
  </section>;
}

function CopyValue({ value, label }) {
  const [message, setMessage] = useState("");
  const text = useRef(null);
  return <span className="road-copy">
    <code ref={text}>{value}</code>
    <button type="button" className="button secondary" aria-label={"Copy " + label}
      onClick={async () => {
        try {
          await navigator.clipboard.writeText(value);
          setMessage("Copied");
        } catch {
          if (!text.current) return;
          const range = document.createRange();
          range.selectNodeContents(text.current);
          const selection = window.getSelection();
          selection.removeAllRanges();
          selection.addRange(range);
          setMessage("Text selected. Use your device copy command.");
        }
      }}>Copy</button>
    {message && <span role="status">{message}</span>}
  </span>;
}

function AssessmentResult({ data }) {
  const live = data.live_assessment;
  const published = data.published_assessment;
  const comparison = data.comparison;
  const diag = data.intersection_diagnostics;
  const provenance = data.provenance;
  const components = Object.entries(LENGTH_FIELDS).slice(1);
  return <div className="road-result" aria-live="polite">
    <h3>Road Assessment Results</h3>
    <p>Live assessment: {live.coverage_status} coverage</p>
    <div className="road-scores">
      {Object.entries(SCORE_FIELDS).map(([key, label]) => <article key={key}>
        <h4>{label} susceptibility</h4>
        <strong>{number(live[key])}</strong>
        {live[key] != null && <meter min="0" max="1" value={live[key]} aria-label={label + " relative susceptibility"} />}
        <span>Relative score on a 0&ndash;1 scale</span>
      </article>)}
    </div>
    <div className="road-interpretation">
      {CATEGORIES.map(([key, label]) => (
        <p key={key}>{label}: <strong>{LABELS[live[key]] ?? "Unavailable"}</strong></p>
      ))}
    </div>
    {live.coverage_status !== "unknown" && <p className="muted">
      Dominance compares unrounded scores. High susceptibility starts at 0.564453125 for flood
      and 0.5 for landslide. The two maxima may occur on different parts of the road.
      {live.high_susceptibility_hazards === "both" && " This does not imply simultaneous events."}
    </p>}
    <p><strong>{number(100 * live.valid_length_fraction, 2)}% valid length</strong></p>
    <div className="road-coverage-bar" aria-hidden="true">
      {components.map(([key]) => <span key={key} className={key}
        style={{ flexGrow: live[key] }} />)}
    </div>
    <dl>
      {Object.entries(LENGTH_FIELDS).map(([key, label]) =>
        <div key={key}><dt>{label}</dt><dd>{number(live[key], 3)} m</dd></div>)}
    </dl>
    {live.coverage_status === "partial" && <p>Scores and hazard labels describe only the valid assessed portion of this edge.</p>}
    {live.coverage_status === "unknown" && <p>No valid susceptibility score is available for this edge.</p>}
    <p>{diag.unique_in_grid_cells} intersected grid cells · {diag.unique_valid_cells} valid · {diag.unique_masked_cells} masked · {diag.clipped_line_parts} in-study line parts</p>
    <details className="road-validation">
    <summary>Live Assessment vs Published Notebook 08</summary>
    <p className={comparison?.matches === true ? "notice" : "notice error"}>
      {comparison?.matches === true ? "Live result matches the published reference." :
        comparison?.matches === false ? "Live result differs from the published reference." : "Comparison unavailable."}
    </p>
    <table className="road-comparison">
      <thead><tr><th>Measure</th><th>Live</th><th>Published</th></tr></thead>
      <tbody>
        {Object.entries(SCORE_FIELDS).map(([key, label]) =>
          <tr key={key}><th scope="row">{label}</th><td>{number(live[key])}</td><td>{number(published?.[key])}</td></tr>)}
        {Object.entries(LENGTH_FIELDS).map(([key, label]) =>
          <tr key={key}><th scope="row">{label} (m)</th><td>{number(live[key], 3)}</td><td>{number(published?.[key], 3)}</td></tr>)}
        {CATEGORIES.map(([key, label]) => (
          <tr key={key}><th scope="row">{label}</th><td>{LABELS[live[key]] ?? "Unavailable"}</td>
            <td>{LABELS[published?.[key]] ?? "Unavailable"}</td></tr>
        ))}
        <tr><th scope="row">Coverage</th><td>{live.coverage_status}</td><td>{published?.coverage_status ?? "Unavailable"}</td></tr>
        <tr><th scope="row">Valid length</th><td>{number(live.valid_length_fraction * 100, 2)}%</td>
          <td>{published?.valid_length_fraction == null ? "Unavailable" : number(published.valid_length_fraction * 100, 2) + "%"}</td></tr>
      </tbody>
    </table>
    </details>
    <details className="road-technical">
      <summary>Calculation and publication details</summary>
      <p>{diag.native_resolution_m.join(" × ")} m native resolution · {provenance.scoring_crs}</p>
      <p>Native grid traversal counts positive-length intersections. Shared grid lines belong to the east and south cells.</p>
      <p>Calculation {number(data.timing_ms.calculation, 2)} ms · Backend request {number(data.timing_ms.request, 2)} ms</p>
      <p>Susceptibility run {provenance.susceptibility_bundle.run}</p>
      <dl>{[
        ["Road manifest", provenance.road_manifest_sha256],
        ["Road GeoPackage", provenance.road_geopackage_sha256],
        ["Susceptibility manifest", provenance.susceptibility_bundle.manifest_sha256],
        ["Study area", provenance.susceptibility_bundle.study_area_sha256],
        ["Common valid mask", provenance.susceptibility_bundle.common_mask_sha256],
        ...provenance.rasters.map((item) => [item.filename, item.sha256]),
      ].map(([label, value]) => <div key={label}><dt>{label}</dt><dd><CopyValue value={value} label={label + " hash"} /></dd></div>)}</dl>
      {comparison && <p>Coverage {comparison.coverage_matches ? "matches" : "differs"} &middot;
        Scores {comparison.scores_match_exactly ? "match exactly" : "differ"} &middot;
        Lengths {comparison.lengths_match ? "within tolerance" : "outside tolerance"} &middot;
        Valid fraction {comparison.fraction_matches ? "within tolerance" : "outside tolerance"}.</p>}
      {comparison?.live_minus_published && <p>Largest absolute length difference {Math.max(...Object.entries(comparison.live_minus_published)
        .filter(([key]) => key.endsWith("_m")).map(([, value]) => Math.abs(value))).toExponential(2)} m.</p>}
    </details>
  </div>;
}

export default function RoadAssessment({ apiBase }) {
  const [setup, setSetup] = useState(null);
  const [setupError, setSetupError] = useState("");
  const [retry, setRetry] = useState(0);
  const [overlay, setOverlay] = useState("");
  const [roadId, setRoadId] = useState("");
  const [lat, setLat] = useState("");
  const [lon, setLon] = useState("");
  const [radius, setRadius] = useState("25");
  const [point, setPoint] = useState(null);
  const [searchArea, setSearchArea] = useState(null);
  const [candidates, setCandidates] = useState([]);
  const [selected, setSelected] = useState(null);
  const [search, setSearch] = useState({});
  const [assessment, setAssessment] = useState({});
  const selectionRequest = useRef(null);
  const assessmentRequest = useRef(null);

  useEffect(() => {
    const controller = new AbortController();
    Promise.all([
      request(apiBase, NETWORK + "/metadata", controller.signal),
      request(apiBase, "/hazards/study-area", controller.signal),
      request(apiBase, "/hazards/metadata", controller.signal),
    ]).then(([network, area, hazard]) => {
      if (!controller.signal.aborted) setSetup({ network, area, hazard });
    }).catch((error) => { if (!controller.signal.aborted) setSetupError(error.message); });
    return () => controller.abort();
  }, [apiBase, retry]);

  useEffect(() => () => {
    selectionRequest.current?.abort();
    assessmentRequest.current?.abort();
  }, []);

  function clearSelection() {
    selectionRequest.current?.abort();
    assessmentRequest.current?.abort();
    setAssessment({});
    setSelected(null);
    setSearch({});
    setCandidates([]);
    setPoint(null);
    setSearchArea(null);
  }

  async function select(path, isNearby) {
    const controller = new AbortController();
    selectionRequest.current = controller;
    setSearch({ loading: true });
    try {
      const data = await request(apiBase, path, controller.signal);
      if (controller.signal.aborted) return;
      if (isNearby) {
        setCandidates(data.features);
        const message = data.status === "narrow_search" ? "Too many directed edges. Use a smaller search radius." :
          data.returned_count ? "Choose a directed edge from the candidates below." : "No V1 roads within this radius.";
        setSearch({ message });
      } else {
        setSelected(data);
        setSearch({});
      }
    } catch (error) {
      if (!controller.signal.aborted) setSearch({ error: error.message });
    }
  }

  function nearby(latitude, longitude, metres) {
    clearSelection();
    setRoadId("");
    const y = Number(latitude);
    const x = Number(longitude);
    const r = Number(metres);
    if (String(latitude).trim() === "" || String(longitude).trim() === "" || !Number.isFinite(y) ||
        !Number.isFinite(x) || Math.abs(y) > 90 || Math.abs(x) > 180) {
      setSearch({ error: "Enter a WGS84 latitude from -90 to 90 and longitude from -180 to 180." });
      return;
    }
    if (!Number.isFinite(r) || r <= 0 || r > setup.network.max_nearby_radius_m) {
      setSearch({ error: "Use a positive radius of at most " + setup.network.max_nearby_radius_m + " m." });
      return;
    }
    setPoint({ lat: y, lng: x });
    setSearchArea({ lat: y, lon: x, radius: r });
    void select(query(NETWORK + "/nearby", { lat: y, lon: x, radius_m: r,
      limit: setup.network.max_nearby_features }), true);
  }

  function mapPoint(coordinates, onRoad) {
    clearSelection();
    setRoadId("");
    setLat(String(coordinates.lat));
    setLon(String(coordinates.lng));
    setPoint(coordinates);
    if (onRoad) nearby(coordinates.lat, coordinates.lng, radius);
  }

  function exact(id) {
    if (!id.trim()) {
      clearSelection();
      setSearch({ error: "Enter an exact V1 road ID." });
      return;
    }
    clearSelection();
    setRoadId(id.trim());
    void select(query(NETWORK + "/detail", { road_id: id.trim() }), false);
  }

  async function assess() {
    assessmentRequest.current?.abort();
    const controller = new AbortController();
    assessmentRequest.current = controller;
    const { road_id, dataset_version } = selected.properties;
    setAssessment({ loading: true });
    try {
      const data = await request(apiBase, "/roads/assess", controller.signal, { road_id, dataset_version });
      if (controller.signal.aborted) return;
      if (data.road.properties.road_id !== road_id || data.road.properties.dataset_version !== dataset_version) {
        throw new Error("The response identity differs from the selected edge.");
      }
      setAssessment({ data });
    } catch (error) {
      if (!controller.signal.aborted) setAssessment({ error: error.message });
    }
  }

  return <>
    <header className="page-intro">
      <h2>Road Assessment</h2>
      <p>Select a directed V1 road edge to assess susceptibility along its geometry.</p>
    </header>
    {!setup ? <div className="paper road-panel">
      {setupError ? <><p role="alert" className="notice error">{setupError}</p>
        <button type="button" className="button secondary" onClick={() => { setSetupError(""); setRetry(retry + 1); }}>Retry</button></> :
        <p role="status">Loading the road publication and study boundary…</p>}
    </div> : <div className="road-layout">
      <div className="road-map-column">
        <label className="road-overlay">Susceptibility overlay
          <select value={overlay} onChange={(event) => setOverlay(event.target.value)}>
            <option value="">None</option>
            {Object.entries(HAZARDS).map(([name, label]) => <option key={name} value={name}>{label}</option>)}
          </select>
        </label>
        <RoadMap base={apiBase} setup={setup} overlay={overlay}
          selected={selected} point={point} searchArea={searchArea} candidates={candidates} onPoint={mapPoint} />
        <p className="muted">V1 directed roads · {setup.network.directed_edges.toLocaleString()} published edges. Zoom to level {setup.network.recommended_min_zoom} or closer to view local roads.</p>
      </div>
      <section className="paper road-panel" aria-label="Select and assess a road">
        <h3>Find a road</h3>
        <form className="road-id-form" onSubmit={(event) => { event.preventDefault(); exact(roadId); }}>
          <label>Exact road ID<input value={roadId} maxLength={160} onChange={(event) => {
            clearSelection(); setRoadId(event.target.value);
          }} /></label>
          <button className="button secondary" type="submit">Find Road</button>
        </form>
        <form className="road-coordinates" noValidate onSubmit={(event) => {
          event.preventDefault(); nearby(lat, lon, radius);
        }}>
          <p>Click a road to list nearby directions, or click the map to fill in coordinates.</p>
          <div className="road-coordinate-fields">
            <label>Latitude<input type="number" step="any" value={lat} onChange={(event) => {
              clearSelection(); setLat(event.target.value);
            }} /></label>
            <label>Longitude<input type="number" step="any" value={lon} onChange={(event) => {
              clearSelection(); setLon(event.target.value);
            }} /></label>
            <label>Radius (m)<input type="number" step="any" value={radius}
              onChange={(event) => { clearSelection(); setRadius(event.target.value); }} /></label>
          </div>
          <button className="button secondary" type="submit">Find Nearby Roads</button>
        </form>
        {search.loading && <p role="status">Finding roads…</p>}
        {search.error && <p className="notice error" role="alert">{search.error}</p>}
        {search.message && <p role="status">{search.message}</p>}
        {candidates.length > 0 && <ul className="road-candidates" aria-label="Directed road candidates">
          {candidates.map(({ properties: props }) => <li key={props.road_id}>
            <button type="button" className="button secondary" onClick={() => exact(props.road_id)}>
              <strong>{props.name || "Unnamed road"}</strong>
              <span>{props.highway || "Unclassified"} &middot; {number(props.distance_m, 1)} m away</span>
              <span>Source {props.source} &rarr; Target {props.target}</span>
              <span className="muted">{props.road_id}</span>
            </button>
          </li>)}
        </ul>}
        {selected && <div className="road-selected">
          <h4>{selected.properties.name || "Unnamed road"}</h4>
          <dl>{[
            ["Road ID", selected.properties.road_id], ["Highway", selected.properties.highway],
            ["Source", selected.properties.source], ["Target", selected.properties.target],
            ["Dataset", selected.properties.dataset_version],
            ["Geodesic length", number(selected.properties.length_geodesic_m, 3) + " m"],
          ].map(([key, value]) => <div key={key}><dt>{key}</dt><dd>{key === "Road ID" ? <CopyValue key={value} value={value} label="road ID" /> : value ?? "Unavailable"}</dd></div>)}</dl>
          <button className="button primary" type="button" disabled={assessment.loading} onClick={assess}>Assess Road</button>
        </div>}
        {assessment.loading && <p role="status">Calculating intersections with the native raster grid…</p>}
        {assessment.error && <p className="notice error" role="alert">{assessment.error}</p>}
      </section>
      {assessment.data && <section className="paper road-results-panel" aria-label="Road assessment results">
        <AssessmentResult data={assessment.data} />
        <p className="interpretation">Use these relative susceptibility scores for screening. They do not predict road closures or guarantee safe travel.</p>
      </section>}
    </div>}
  </>;
}
