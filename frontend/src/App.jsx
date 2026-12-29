import { useEffect, useRef, useState } from "react";
import "./App.css";
import HazardMap from "./HazardMap.jsx";
import RoadAssessment from "./RoadAssessment.jsx";

const API_BASE = (import.meta.env.VITE_API_BASE?.trim() || "http://127.0.0.1:8000").replace(/\/+$/, "");
const TITLE = "Multi-Hazard Susceptibility & Road Assessment System";
const PLACE = "Sabaragamuwa Province, Sri Lanka";
const PAGES = [
  ["home", "Home"],
  ["maps", "Interactive Hazard Map"],
  ["roads", "Road Assessment"],
  ["about", "About the System"],
];

async function load(path, signal) {
  const response = await fetch(API_BASE + path, { signal });
  if (!response.ok) {
    const payload = await response.json().catch(() => null);
    throw new Error(typeof payload?.detail === "string" ? payload.detail : "Could not load this information.");
  }
  return response.headers.get("content-type")?.includes("image/png")
    ? response.blob()
    : response.json();
}

function useResource(path) {
  const [result, setResult] = useState({});
  useEffect(() => {
    if (!path) return undefined;
    const controller = new AbortController();
    let objectUrl;
    load(path, controller.signal)
      .then((value) => {
        if (controller.signal.aborted) return;
        if (value instanceof Blob) {
          objectUrl = URL.createObjectURL(value);
          setResult({ path, data: { imageUrl: objectUrl } });
        } else {
          setResult({ path, data: value });
        }
      })
      .catch((error) => {
        if (!controller.signal.aborted) setResult({ path, error: error.message });
      });
    return () => {
      controller.abort();
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [path]);
  return result.path === path ? result : {};
}

const number = (value) => value?.toLocaleString() ?? "—";
const percent = (value) => typeof value === "number" ? value.toFixed(2) + "%" : "—";
const decimal = (value) => typeof value === "number" ? value.toFixed(3) : "—";

function ResourceNotice({ resource, pending }) {
  return resource.error
    ? <p className="notice error" role="alert">{resource.error}</p>
    : !resource.data && <p className="notice" role="status">{pending}</p>;
}

function ModelCard({ name, resource }) {
  const model = resource.data;
  const metrics = [
    ["Accuracy", "Accuracy"], ["F1", "F1"], ["ROC-AUC", "ROC_AUC"],
    ["Precision", "Precision"], ["Recall", "Recall"],
  ];
  return (
    <article className="paper model-card">
      <p className="section-label">{name}</p>
      <ResourceNotice resource={resource} pending="Loading published model results…" />
      {model && <>
        <h3>{model.selected_model}</h3>
        <p className="muted">{model.predictor_configuration} · {model.ordered_predictors.length} predictors</p>
        <p className="model-context">{model.cv_design.outer_folds} outer spatial folds · {number(model.cohort_size)} samples</p>
        <dl className="metric-grid">
          {metrics.map(([label, key]) => <div key={key}>
            <dt>{label}</dt><dd>{decimal(model.evaluation.selected.mean[key])}</dd>
          </div>)}
        </dl>
      </>}
    </article>
  );
}

function Home() {
  const roads = useResource("/roads/summary");
  const version = roads.data?.dataset_version;
  return (
    <>
      <section className="overview-hero home-hero" aria-labelledby="home-title">
        <div className="hero-copy">
          <p className="section-label">Ratnapura and Kegalle</p>
          <h2 id="home-title">Explore flood and landslide susceptibility</h2>
          <p>Inspect mapped susceptibility by location or assess it along a directed road edge in the study area.</p>
          <div className="home-actions">
            <a className="button primary" href="#maps">Explore the Hazard Map</a>
            <a className="button secondary" href="#roads">Assess a Road</a>
          </div>
          <p className="network-version">
            {version ? <>Road network: Component 02 <strong>{version.toUpperCase()}</strong></> :
              roads.error ? "Verified road network version unavailable." : "Checking the published road network version…"}
          </p>
        </div>
        <figure className="hero-map">
          <img src="/maps/multi_hazard_max.png" alt="Published combined relative susceptibility map for Ratnapura and Kegalle. Gray represents unknown coverage." />
          <figcaption>Published combined susceptibility preview</figcaption>
        </figure>
      </section>
      <section className="paper home-guidance" aria-labelledby="reading-scores">
        <h3 id="reading-scores">How to read a susceptibility score</h3>
        <p>Higher scores indicate greater relative susceptibility within the model. On this preview, gray indicates no mapped score. The interactive map distinguishes unknown coverage inside the study area from areas outside it. Use these results for screening alongside current conditions and official guidance. They do not predict road closures or guarantee safe travel.</p>
      </section>
    </>
  );
}

function ModelSummary() {
  const flood = useResource("/models/flood");
  const landslide = useResource("/models/landslide");
  return (
      <section className="dashboard-section" aria-labelledby="model-summary-title">
        <div className="section-intro">
          <h2 id="model-summary-title">Selected susceptibility models</h2>
          <p>Mean outer spatial cross-validation scores for the selected configurations.</p>
        </div>
        <div className="model-grid">
          <ModelCard name="Flood" resource={flood} />
          <ModelCard name="Landslide" resource={landslide} />
        </div>
      </section>
  );
}

function ImportanceCard({ hazard, name }) {
  const resource = useResource("/features/" + hazard);
  const data = resource.data;
  const rows = data?.available && Array.isArray(data.features)
    ? [...data.features].sort((a, b) => b.importance - a.importance) : [];
  const maximum = rows[0]?.importance || 1;
  return (
    <article className="paper importance-card" aria-labelledby={hazard + "-importance"}>
      <h3 id={hazard + "-importance"}>{name}</h3>
      <ResourceNotice resource={resource} pending={`Loading ${name.toLowerCase()} feature importance…`} />
      {data && (rows.length ? <>
        <p>{data.method}</p>
        <p className="muted">Units · {data.units}</p>
        <dl className="importance-list">
          {rows.map(({ predictor, importance }) => (
            <div key={predictor}>
              <dt>{predictor}</dt>
              <dd>
                {importance}
                <span aria-hidden="true" className="importance-track">
                  <span style={{ width: (100 * importance / maximum) + "%" }} />
                </span>
              </dd>
            </div>
          ))}
        </dl>
      </> : <p role="status">{data.reason || "Feature importance is unavailable for this model."}</p>)}
    </article>
  );
}

function RoadSummary() {
  const roads = useResource("/roads/summary");
  const summary = roads.data;
  return (
      <section className="dashboard-section paper coverage-card" aria-labelledby="coverage-summary-title">
        <div className="section-intro">
          <h2 id="coverage-summary-title">Published road coverage</h2>
          <p>Edge coverage counts edges with a score. Length coverage measures the valid share of total projected directed-edge length.</p>
        </div>
        <ResourceNotice resource={roads} pending="Loading published V1 road results…" />
        {summary && <>
          <dl className="metric-grid road-metrics">
            <div><dt>Directed edges</dt><dd>{number(summary.total_edges)}</dd></div>
            <div><dt>Scored edges</dt><dd>{percent(summary.edge_coverage_percent)}</dd></div>
            <div><dt>Valid road length</dt><dd>{percent(summary.projected_length_coverage_percent)}</dd></div>
          </dl>
          <ul className="coverage-counts">
            {["full", "partial", "unknown"].map((status) =>
              <li key={status}><span className={`status-dot ${status}`} />{status} <strong>{number(summary.coverage_counts[status])}</strong></li>)}
          </ul>
        </>}
      </section>
  );
}

function ValidationSummary() {
  const validation = useResource("/validation/summary");
  return (
    <section className="dashboard-section paper">
      <h3>Publication and integration validation</h3>
      <p>These checks concern artifact integrity and integration consistency.</p>
      <ResourceNotice resource={validation} pending="Checking published artifacts…" />
      {validation.data && <ul className="validation-list">
        {validation.data.checks.map((check) => <li key={check.check}>
          <strong>{check.status}</strong> {check.check}{check.detail && <p>{check.detail}</p>}
        </li>)}
      </ul>}
    </section>
  );
}

function EvidenceContent({ data, label }) {
  if (data.imageUrl) return <img className="evidence-image" src={data.imageUrl} alt={label} />;
  return (
    <div className="table-scroll" tabIndex={0} aria-label={label}>
      <table>
        <caption className="sr-only">{label}</caption>
        <tbody>
          {data.rows.map((row, i) => <tr key={i}>
            {row.map((cell, j) => {
              const Tag = cell.header ? "th" : "td";
              return <Tag key={j} rowSpan={cell.rowspan} colSpan={cell.colspan}>{cell.text}</Tag>;
            })}
          </tr>)}
        </tbody>
      </table>
    </div>
  );
}

function EvidenceViewer({ item }) {
  const evidence = useResource(`/research/evidence/${item.id}`);
  const dialog = useRef(null);
  const provenance = item.provenance;
  return (
    <section className="evidence-view" aria-live="polite">
      <div className="evidence-heading">
        <div>
          <h3>{item.label}</h3>
          <p className="muted">{provenance.notebook} · cell {provenance.cell_number} · output {provenance.output_number}</p>
        </div>
        {evidence.data && <button className="button secondary" onClick={() => dialog.current.showModal()}>Enlarge</button>}
      </div>
      <p className="evidence-note">{provenance.label}</p>
      <ResourceNotice resource={evidence} pending="Loading saved evidence…" />
      {evidence.data && <EvidenceContent data={evidence.data} label={item.label} />}
      <details className="provenance">
        <summary>Provenance details</summary>
        <dl>
          <dt>Cell identifier</dt><dd>{provenance.cell_id}</dd>
          <dt>Saved output SHA-256</dt><dd>{provenance.output_sha256}</dd>
        </dl>
      </details>
      {evidence.data && <dialog ref={dialog} className="evidence-dialog" aria-label={item.label}>
        <div className="evidence-heading">
          <h2>{item.label}</h2>
          <form method="dialog"><button className="button secondary">Close</button></form>
        </div>
        <EvidenceContent data={evidence.data} label={item.label} />
      </dialog>}
    </section>
  );
}

function Workflow() {
  const index = useResource("/research/stages");
  const stages = index.data?.stages ?? [];
  const [selected, setSelected] = useState(null);
  const [evidenceId, setEvidenceId] = useState(null);
  const stageId = selected ?? stages[0]?.id;
  const stageResource = useResource(stageId ? `/research/stages/${stageId}` : null);
  const stage = stageResource.data;
  const stageIndex = stages.findIndex((item) => item.id === stageId);
  const evidence = stage?.evidence.find((item) => item.id === evidenceId);

  function selectStage(id) {
    setSelected(id);
    setEvidenceId(null);
  }

  return (
    <>
      <div className="page-intro">
        <p className="section-label">Completed research evidence</p>
        <h2>Research Workflow</h2>
        <p>Follow the eight notebooks from raster validation to the published V1 handoff.</p>
      </div>
      <ResourceNotice resource={index} pending="Loading notebook stages…" />
      {stages.length > 0 && <div className="workflow-layout">
        <nav className="paper stage-navigation" aria-label="Notebook stages">
          <ol>
            {stages.map((item) =>
              <li key={item.id}>
                <button onClick={() => selectStage(item.id)} aria-current={stageId === item.id ? "step" : undefined}>
                  <span>{item.id}</span>{item.title}
                </button>
              </li>
            )}
          </ol>
        </nav>
        <div className="stage-body">
          <ResourceNotice resource={stageResource} pending="Loading stage evidence and methodology…" />
          {stage && <article className="paper stage-card" aria-labelledby="stage-title">
            <p className="section-label">Notebook {stage.id}</p>
            <h3 id="stage-title">{stage.title}</h3>
            <p className="stage-objective">{stage.objective}</p>
            <div className="research-flow" aria-label="Research process">
              <span>Inputs</span><b aria-hidden="true">→</b><span>Processing</span><b aria-hidden="true">→</b>
              <span>Outputs</span><b aria-hidden="true">→</b><span>Validation</span>
            </div>
            <div className="method-grid">
              <section><h4>Input datasets</h4><ul>{stage.inputs.map((input) => <li key={input}>{input}</li>)}</ul></section>
              <section><h4>Methodology and processing</h4><ol>{stage.steps.map((step) => <li key={step}>{step}</li>)}</ol></section>
            </div>
            <section className="method-justification"><h4>Methodological justification</h4><p>{stage.justification}</p></section>
            <section className="stage-evidence">
              <h4>Actual outputs and validation evidence</h4>
              <div className="evidence-options">
                {stage.evidence.map((item) => <button key={item.id}
                  className="button secondary evidence-option" aria-pressed={item.id === evidenceId}
                  onClick={() => setEvidenceId(item.id)}>
                  <span>{item.kind === "figure" ? "Figure" : "Table"}</span>{item.label}
                </button>)}
              </div>
              {evidence && <EvidenceViewer key={evidence.id} item={evidence} />}
            </section>
            <div className="stage-notes">
              <section><h4>Limitations</h4><p>{stage.limitations}</p></section>
              <section><h4>Output connection</h4><p>{stage.handoff}</p></section>
            </div>
          </article>}
          <div className="stage-controls">
            <button className="button secondary" disabled={stageIndex <= 0}
              onClick={() => selectStage(stages[stageIndex - 1].id)}>← Previous</button>
            <span>{stageIndex + 1} of {stages.length}</span>
            <button className="button secondary" disabled={stageIndex >= stages.length - 1}
              onClick={() => selectStage(stages[stageIndex + 1].id)}>Next →</button>
          </div>
        </div>
      </div>}
    </>
  );
}

const ABOUT_SECTIONS = [
  ["workflow", "Research Workflow"],
  ["models", "Model Evaluation"],
  ["methodology", "Methodology"],
  ["integration", "Validation and Integration"],
];

function About() {
  const [section, setSection] = useState("workflow");
  return (
    <>
      <div className="page-intro">
        <p className="section-label">Completed research</p>
        <h2>About the System</h2>
        <p>Review how the susceptibility maps and road assessment were produced and validated.</p>
      </div>
      <nav className="about-navigation" aria-label="About sections">
        {ABOUT_SECTIONS.map(([id, label]) => <button key={id} className="button secondary"
          aria-pressed={id === section} onClick={() => setSection(id)}>{label}</button>)}
      </nav>
      {section === "workflow" && <Workflow />}
      {section === "models" && <>
        <ModelSummary />
        <p className="interpretation">The selected metrics summarize outer spatial validation on development data. The saved training evidence is available under Research Workflow.</p>
        <section className="dashboard-section" aria-labelledby="importance-title">
          <div className="section-intro">
            <h2 id="importance-title">Feature importance</h2>
            <p>Each chart ranks predictors within the final fitted model. The longest bar marks that model’s highest value. Split counts and impurity contributions are not directly comparable. Neither method establishes causation.</p>
          </div>
          <div className="model-grid importance-grid">
            <ImportanceCard hazard="flood" name="Flood" />
            <ImportanceCard hazard="landslide" name="Landslide" />
          </div>
        </section>
      </>}
      {section === "methodology" && <section className="dashboard-section paper">
        <h3>Assessment methodology</h3>
        <ul className="method-list">
          <li>Flood and landslide estimators score the common valid raster grid. The combined map takes the larger of the two continuous scores at each valid cell.</li>
          <li>Road assessment uses each delivered directed geometry and measures positive-length intersections with raster cells inside the study area.</li>
          <li>Partial road scores describe the valid portion of the edge. Unknown coverage remains unscored.</li>
        </ul>
        <p>Susceptibility describes relative patterns. Event probabilities, real-time road closures and route safety are outside the scope of these results.</p>
      </section>}
      {section === "integration" && <><RoadSummary /><ValidationSummary /></>}
    </>
  );
}

function currentPage() {
  const hash = window.location.hash.slice(1);
  return PAGES.some(([id]) => id === hash) ? hash : "home";
}

function App() {
  const [page, setPage] = useState(currentPage);
  useEffect(() => {
    const handleHash = () => {
      setPage(currentPage());
      window.scrollTo(0, 0);
    };
    window.addEventListener("hashchange", handleHash);
    return () => window.removeEventListener("hashchange", handleHash);
  }, []);
  return (
    <div className="research-app">
      <a className="skip-link" href="#main-content" onClick={(event) => {
        event.preventDefault();
        document.getElementById("main-content").focus();
      }}>Skip to content</a>
      <aside className="app-sidebar">
        <a className="sidebar-brand" href="#home"><span>COMPONENT 01</span>Hazard Assessment</a>
        <nav aria-label="Main navigation">
          {PAGES.map(([id, label]) =>
            <a href={`#${id}`} key={id} aria-current={id === page ? "page" : undefined}>{label}</a>)}
        </nav>
      </aside>
      <div className="app-content">
        <header className="app-header"><h1>{TITLE}</h1><p>{PLACE}</p></header>
        <main id="main-content" tabIndex={-1}>
          {page === "home" ? <Home /> : page === "about" ? <About /> :
            page === "maps" ? <HazardMap apiBase={API_BASE} /> : <RoadAssessment apiBase={API_BASE} />}
        </main>
      </div>
    </div>
  );
}

export default App;
