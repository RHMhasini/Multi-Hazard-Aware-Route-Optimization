import { useEffect, useRef, useState } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import markerImage from "leaflet/dist/images/marker-icon.png";
import markerRetina from "leaflet/dist/images/marker-icon-2x.png";
import markerShadow from "leaflet/dist/images/marker-shadow.png";
import "./HazardMap.css";
import { studyView } from "./studyView.js";

const LABELS = { flood: "Flood", landslide: "Landslide", multi_hazard: "Combined" };
const STATUS = {
  valid: "Valid coverage",
  unknown_in_study: "Unknown in-study coverage",
  outside_study: "Outside study area",
};
const DISPLAY_LIMIT = 85.05112878;

async function request(apiBase, path, signal) {
  const response = await fetch(apiBase + path, { signal });
  const body = await response.json();
  if (!response.ok) throw new Error(typeof body.detail === "string" ? body.detail : "The assessment service could not complete the request.");
  return body;
}

function StudyMap({ apiBase, metadata, boundary, layer, opacity, selection, onSelect }) {
  const container = useRef(null);
  const view = useRef(null);
  const tiles = useRef(null);
  const marker = useRef(null);
  const clickHandler = useRef(onSelect);
  const [tileState, setTileState] = useState({});

  useEffect(() => { clickHandler.current = onSelect; }, [onSelect]);

  useEffect(() => {
    const { min_zoom: minZoom, max_zoom: maxZoom } = metadata.tiles;
    const map = L.map(container.current, { minZoom, maxZoom, zoomSnap: 0.25 });
    // The outline is context only. Clicks pass through to the map.
    const study = L.geoJSON(boundary, {
      interactive: false,
      style: { color: "#244d48", weight: 1.8, fill: false },
    }).addTo(map);
    const bounds = study.getBounds();
    const overview = studyView(map, bounds, container.current);
    L.control.scale({ imperial: false, maxWidth: 120 }).addTo(map);
    map.on("click", ({ latlng }) => {
      const { lat, lng } = latlng.wrap();
      clickHandler.current(lat, lng);
    });
    view.current = { map, bounds, reset: overview.reset };
    return () => {
      overview.dispose();
      map.remove();
      view.current = null;
      marker.current = null;
    };
  }, [metadata, boundary]);

  useEffect(() => {
    const { map, bounds } = view.current;
    const url = metadata.tiles.template.replace("{layer}", layer);
    const active = L.tileLayer(apiBase + url, {
      bounds, noWrap: true, className: "susceptibility-tiles", minZoom: metadata.tiles.min_zoom,
      maxZoom: metadata.tiles.max_zoom, tileSize: metadata.tiles.size,
      attribution: "Notebook 07 susceptibility",
    });
    let failed = false;
    active.on("loading", () => { failed = false; setTileState({ layer, state: "loading" }); });
    active.on("tileerror", () => { failed = true; setTileState({ layer, state: "error" }); });
    active.on("load", () => { if (!failed) setTileState({ layer, state: "ready" }); });
    tiles.current = active;
    active.addTo(map);
    return () => {
      // Remove the layer first so Leaflet can unregister its map listeners.
      active.remove();
      active.off();
      tiles.current = null;
    };
  }, [apiBase, metadata, boundary, layer]);

  useEffect(() => { tiles.current?.setOpacity(opacity); }, [opacity, layer, metadata, boundary]);

  useEffect(() => {
    const { map } = view.current;
    if (marker.current) {
      marker.current.remove();
      marker.current = null;
    }
    if (!selection || Math.abs(selection.lat) > DISPLAY_LIMIT) return;
    const point = L.latLng(selection.lat, selection.lon);
    const icon = L.icon({ iconUrl: markerImage, iconRetinaUrl: markerRetina, shadowUrl: markerShadow,
      iconSize: [25, 41], iconAnchor: [12, 41], shadowSize: [41, 41] });
    marker.current = L.marker(point, { icon, alt: "Selected location", interactive: false }).addTo(map);
    if (!map.getBounds().contains(point)) map.panTo(point);
  }, [selection, metadata, boundary]);

  return (
    <section className="paper hazard-map-card" aria-label="Susceptibility map">
      <div className="hazard-map-heading">
        <h3>Ratnapura and Kegalle</h3>
        <button type="button" className="button secondary"
          onClick={() => view.current.reset()}>
          Reset to study area
        </button>
      </div>
      <div className="hazard-map-canvas" ref={container} aria-label="Interactive map of the study area" />
      {tileState.layer === layer && tileState.state === "loading" && <p className="notice" role="status">Loading susceptibility tiles…</p>}
      {tileState.layer === layer && tileState.state === "error" &&
        <p className="notice error" role="alert">Some map tiles could not load. Location analysis is still available if the assessment service responds.</p>}
      <div className="hazard-legend">
        <strong>Relative susceptibility score</strong>
        <div className="hazard-ramp" aria-hidden="true" />
        <div className="hazard-ticks"><span>0</span><span>0.25</span><span>0.50</span><span>0.75</span><span>1</span></div>
        <div className="hazard-keys">
          <span><i className="hazard-unknown" />Unknown in study area</span>
          <span><i className="hazard-outside" />Outside study area · transparent</span>
        </div>
      </div>
    </section>
  );
}

export default function HazardMap({ apiBase }) {
  const [setup, setSetup] = useState({});
  const [attempt, setAttempt] = useState(0);
  const [layer, setLayer] = useState("flood");
  const [opacity, setOpacity] = useState(1);
  const [latitude, setLatitude] = useState("");
  const [longitude, setLongitude] = useState("");
  const [selection, setSelection] = useState(null);
  const [assessment, setAssessment] = useState({});
  const activeRequest = useRef(null);

  useEffect(() => {
    const controller = new AbortController();
    Promise.all([
      request(apiBase, "/hazards/metadata", controller.signal),
      request(apiBase, "/hazards/study-area", controller.signal),
    ]).then(([metadata, boundary]) => {
      if (!controller.signal.aborted) setSetup({ metadata, boundary });
    }).catch(() => {
      if (!controller.signal.aborted) setSetup({ error: true });
    });
    return () => controller.abort();
  }, [apiBase, attempt]);

  useEffect(() => () => activeRequest.current?.abort(), []);

  function clearResult() {
    activeRequest.current?.abort();
    activeRequest.current = null;
    setAssessment({});
  }

  function selectFromMap(lat, lon) {
    clearResult();
    setLatitude(String(lat));
    setLongitude(String(lon));
    setSelection({ lat, lon });
  }

  function edit(setValue, value) {
    clearResult();
    setSelection(null);
    setValue(value);
  }

  async function analyze(event) {
    event.preventDefault();
    clearResult();
    const lat = Number(latitude);
    const lon = Number(longitude);
    if (!latitude.trim() || !longitude.trim() || !Number.isFinite(lat) || !Number.isFinite(lon) ||
        Math.abs(lat) > 90 || Math.abs(lon) > 180) {
      setAssessment({ error: "Enter a latitude from -90 to 90 and a longitude from -180 to 180." });
      return;
    }
    setSelection({ lat, lon });
    const controller = new AbortController();
    activeRequest.current = controller;
    setAssessment({ loading: true });
    const query = new URLSearchParams({ lat, lon });
    try {
      const result = await request(apiBase, "/hazards/location?" + query, controller.signal);
      if (activeRequest.current === controller) setAssessment({ result });
    } catch (error) {
      if (activeRequest.current === controller) {
        setAssessment({ error: error instanceof TypeError ? "The assessment service is unavailable. Try again when it is running." : error.message });
      }
    }
  }

  const result = assessment.result;
  return (
    <>
      <header className="page-intro hazard-intro">
        <h2>Interactive Hazard Map</h2>
        <p>Click the map or enter WGS84 coordinates to assess a location in Ratnapura and Kegalle.</p>
      </header>
      <div className="hazard-layout">
        <div className="hazard-display">
          <div className="hazard-controls">
            <fieldset>
              <legend>Susceptibility layer</legend>
              {Object.entries(LABELS).map(([key, label]) =>
                <label key={key}><input type="radio" name="hazard-layer" value={key}
                  checked={layer === key} onChange={() => setLayer(key)} /> {label}</label>)}
            </fieldset>
            <label className="hazard-opacity">Layer opacity <output>{Math.round(opacity * 100)}%</output>
              <input type="range" min="0" max="1" step="0.05" value={opacity}
                onChange={(event) => setOpacity(Number(event.target.value))} /></label>
          </div>
          {setup.metadata ? <StudyMap apiBase={apiBase} metadata={setup.metadata} boundary={setup.boundary}
            layer={layer} opacity={opacity} selection={selection} onSelect={selectFromMap} /> :
            <div className="paper hazard-map-unavailable">
              {setup.error ? <>
                <p className="notice error" role="alert">The published map is unavailable. Check the local backend and try again.</p>
                <button className="button secondary" onClick={() => { setSetup({}); setAttempt(attempt + 1); }}>Retry map</button>
              </> : <p className="notice" role="status">Verifying map layers and loading the study boundary…</p>}
            </div>}
        </div>
        <section className="paper hazard-assessment" aria-labelledby="location-assessment">
          <h3 id="location-assessment">Location assessment</h3>
          <form noValidate onSubmit={analyze}>
            <label>Latitude <input type="number" step="any" value={latitude}
              onChange={(event) => edit(setLatitude, event.target.value)} /></label>
            <label>Longitude <input type="number" step="any" value={longitude}
              onChange={(event) => edit(setLongitude, event.target.value)} /></label>
            <button className="button primary" type="submit">Analyze Location</button>
          </form>
          {selection && <p className="muted">Selected: {selection.lat.toFixed(6)}, {selection.lon.toFixed(6)}
            {Math.abs(selection.lat) > DISPLAY_LIMIT && " · Beyond the displayable map latitude."}</p>}
          {assessment.loading && <p className="notice" role="status">Reading native raster scores…</p>}
          {assessment.error && <p className="notice error" role="alert">{assessment.error}</p>}
          {result && <div className="hazard-result" aria-live="polite">
            <h4>{STATUS[result.status]}</h4>
            <dl>{Object.entries(LABELS).map(([key, label]) => <div key={key}>
              <dt>{label}</dt><dd>{result.scores[key] == null ? "Unavailable" : result.scores[key].toFixed(4)}</dd>
            </div>)}</dl>
            <p className="muted">{result.resolution_m.join(" × ")} m native resolution
              {result.cell && <> · row {result.cell.row}, column {result.cell.column} (0-based)</>}</p>
            <p className="muted">Notebook 07 · {result.bundle.run} · <code title={result.bundle.manifest_sha256}>{result.bundle.manifest_sha256.slice(0, 12)}</code></p>
          </div>}
          <p className="interpretation">Scores express relative susceptibility. They do not give event probabilities or guarantee road safety. Combined uses the larger of the two hazard scores.</p>
        </section>
      </div>
    </>
  );
}
