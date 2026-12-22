import { useCallback, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";
import type { LucideIcon } from "lucide-react";
import {
  AlertCircle, AlertTriangle, ArrowRight, BadgeCheck, BarChart3, Bell,
  Check, CheckCircle2, ChevronDown, ChevronRight, Clock3, Database,
  FileCheck2, GitBranch, HardDrive, LayoutDashboard, Loader2, LockKeyhole,
  Menu, Network, RefreshCw, Search, Server, Settings2, ShieldCheck,
  Sparkles, Terminal, Workflow, X, Zap,
} from "lucide-react";
import {
  Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer,
  Tooltip, XAxis, YAxis,
} from "recharts";
import { api, apiBaseUrl } from "./api";
import type { Incident, ValidationResult } from "./types";

type View = "Overview" | "Incidents" | "Investigation" | "Data lineage" | "Remediation" | "Settings";

const navigation: { label: View; icon: typeof LayoutDashboard }[] = [
  { label: "Overview", icon: LayoutDashboard },
  { label: "Incidents", icon: AlertTriangle },
  { label: "Investigation", icon: Sparkles },
  { label: "Data lineage", icon: GitBranch },
  { label: "Remediation", icon: ShieldCheck },
];

const severityOrder = { critical: 0, high: 1, medium: 2, low: 3 };
const chartColors = ["#f26b6b", "#f2b45d", "#4bb9a8", "#7e8da8", "#7d8bff"];

function formatNumber(value: number | undefined) {
  return new Intl.NumberFormat("en-IN").format(value ?? 0);
}

function formatDate(value?: string) {
  if (!value) return "—";
  const date = new Date(value);
  return Number.isNaN(date.getTime())
    ? value
    : date.toLocaleString("en-IN", { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" });
}

function SeverityPill({ severity }: { severity: string }) {
  return <span className={`severity-pill severity-${severity.toLowerCase()}`}><span />{severity}</span>;
}

function EmptyState({ onRun, busy }: { onRun: () => void; busy: boolean }) {
  return (
    <div className="empty-state">
      <div className="empty-orbit"><div className="empty-orbit-inner"><Search size={28} /></div></div>
      <span className="eyebrow">READY TO INVESTIGATE</span>
      <h2>No investigation has been run yet</h2>
      <p>Start an analysis to let DATASLEUTH inspect the synthetic financial datasets, trace evidence and map downstream impact.</p>
      <button className="button button-primary" onClick={onRun} disabled={busy}>
        {busy ? <Loader2 className="spin" size={16} /> : <Zap size={16} />}
        {busy ? "Investigating..." : "Run first investigation"}
      </button>
    </div>
  );
}

function MetricCard({
  label, value, note, icon: Icon, tone = "cyan",
}: {
  label: string; value: string; note: string; icon: LucideIcon; tone?: string;
}) {
  return (
    <div className="metric-card">
      <div className={`metric-icon tone-${tone}`}><Icon size={18} /></div>
      <div className="metric-label">{label}</div>
      <div className="metric-value">{value}</div>
      <div className="metric-note">{note}</div>
    </div>
  );
}

function SectionHeading({ eyebrow, title, subtitle, right }: {
  eyebrow: string; title: string; subtitle?: string; right?: ReactNode;
}) {
  return (
    <div className="section-heading">
      <div><div className="eyebrow">{eyebrow}</div><h2>{title}</h2>{subtitle && <p>{subtitle}</p>}</div>
      {right}
    </div>
  );
}

export default function App() {
  const [view, setView] = useState<View>("Overview");
  const [incident, setIncident] = useState<Incident | null>(null);
  const [history, setHistory] = useState<Incident[]>([]);
  const [apiOnline, setApiOnline] = useState<boolean | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [validation, setValidation] = useState<ValidationResult | null>(null);
  const [approver, setApprover] = useState("");
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [searchText, setSearchText] = useState("");

  const refreshHistory = useCallback(async () => {
    const items = await api.listIncidents(20);
    setHistory(items);
    return items;
  }, []);

  useEffect(() => {
    let active = true;
    async function initialise() {
      try {
        await api.health();
        if (!active) return;
        setApiOnline(true);
        const items = await refreshHistory();
        if (active && items.length > 0) setIncident(items[0]);
      } catch (err) {
        if (active) {
          setApiOnline(false);
          setError(err instanceof Error ? err.message : "Unable to reach the API.");
        }
      }
    }
    void initialise();
    return () => { active = false; };
  }, [refreshHistory]);

  const runInvestigation = async () => {
    setBusy(true);
    setError("");
    setValidation(null);
    try {
      const result = await api.runInvestigation();
      setIncident(result);
      setHistory((previous) => [result, ...previous.filter((item) => item.incident_id !== result.incident_id)]);
      setView("Overview");
      setApiOnline(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Investigation could not be completed.");
    } finally {
      setBusy(false);
    }
  };

  const selectIncident = async (item: Incident) => {
    setIncident(item);
    setValidation(null);
    setView("Overview");
    setSidebarOpen(false);
    try {
      const latest = await api.getIncident(item.incident_id);
      setIncident(latest);
    } catch {
      // The incident already exists in local state; keep the list item visible.
    }
  };

  const validate = async () => {
    if (!incident) return;
    setBusy(true);
    setError("");
    try {
      const result = await api.validate(incident.incident_id);
      setValidation(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Validation preview failed.");
    } finally {
      setBusy(false);
    }
  };

  const approve = async () => {
    if (!incident || approver.trim().length < 2) return;
    setBusy(true);
    setError("");
    try {
      const result = await api.approve(incident.incident_id, approver.trim());
      setIncident(result);
      setHistory((previous) => previous.map((item) => item.incident_id === result.incident_id ? result : item));
      setApprover("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Approval could not be recorded.");
    } finally {
      setBusy(false);
    }
  };

  const anomalies = incident?.anomalies ?? [];
  const sortedAnomalies = useMemo(
    () => [...anomalies].sort((a, b) => severityOrder[a.severity] - severityOrder[b.severity]),
    [anomalies],
  );
  const categoryData = useMemo(() => {
    const counts = new Map<string, number>();
    anomalies.forEach((item) => counts.set(item.category, (counts.get(item.category) ?? 0) + 1));
    return Array.from(counts, ([name, value]) => ({ name: name.replaceAll("_", " "), value }));
  }, [anomalies]);
  const visibleHistory = history.filter((item) =>
    item.incident_id.toLowerCase().includes(searchText.toLowerCase()) ||
    item.severity.toLowerCase().includes(searchText.toLowerCase()),
  );

  const openView = (next: View) => { setView(next); setSidebarOpen(false); };

  return (
    <div className="app-shell">
      <aside className={`sidebar ${sidebarOpen ? "sidebar-open" : ""}`}>
        <div className="brand-lockup">
          <div className="brand-mark"><Search size={21} strokeWidth={2.4} /></div>
          <div><div className="brand-name">DATASLEUTH<span>AI</span></div><div className="brand-caption">FINANCIAL DATA INTELLIGENCE</div></div>
          <button className="icon-button mobile-close" onClick={() => setSidebarOpen(false)} aria-label="Close menu"><X size={18} /></button>
        </div>

        <div className="workspace-switcher">
          <div className="workspace-avatar">FS</div>
          <div className="workspace-copy"><strong>Financial Services</strong><span>Demo workspace</span></div>
          <ChevronDown size={15} />
        </div>

        <div className="nav-label">WORKSPACE</div>
        <nav className="side-nav">
          {navigation.map(({ label, icon: Icon }) => (
            <button key={label} className={`nav-item ${view === label ? "nav-active" : ""}`} onClick={() => openView(label)}>
              <Icon size={17} /><span>{label}</span>
              {label === "Incidents" && history.length > 0 && <span className="nav-count">{history.length}</span>}
            </button>
          ))}
        </nav>
        <div className="nav-label incidents-label">RECENT INVESTIGATIONS</div>
        <div className="recent-list">
          {history.length === 0 ? <div className="recent-empty">No investigations yet</div> : history.slice(0, 5).map((item) => (
            <button key={item.incident_id} className={`recent-item ${incident?.incident_id === item.incident_id ? "recent-active" : ""}`} onClick={() => void selectIncident(item)}>
              <span className={`recent-dot dot-${item.severity}`} />
              <span className="recent-text"><strong>{item.title}</strong><small>{formatDate(item.created_at)}</small></span>
            </button>
          ))}
        </div>
        <div className="sidebar-bottom">
          <div className="sidebar-status">
            <span className={`status-light ${apiOnline ? "status-online" : apiOnline === false ? "status-offline" : ""}`} />
            <span>API {apiOnline ? "connected" : apiOnline === false ? "disconnected" : "checking"}</span>
            <span className="status-version">v0.1.0</span>
          </div>
          <button className={`nav-item ${view === "Settings" ? "nav-active" : ""}`} onClick={() => openView("Settings")}><Settings2 size={17} /><span>Settings</span></button>
          <div className="profile-row"><div className="profile-avatar">DS</div><div><strong>Data Engineering</strong><span>Workspace operator</span></div><ChevronDown size={15} /></div>
        </div>
      </aside>

      {sidebarOpen && <button className="mobile-scrim" onClick={() => setSidebarOpen(false)} aria-label="Close navigation" />}

      <main className="main-area">
        <header className="topbar">
          <div className="topbar-left">
            <button className="icon-button mobile-menu" onClick={() => setSidebarOpen(true)} aria-label="Open menu"><Menu size={20} /></button>
            <div className="breadcrumb">DATASLEUTH <ChevronRight size={13} /> <strong>{view}</strong></div>
          </div>
          <div className="topbar-actions">
            <div className={`connection-chip ${apiOnline ? "connection-good" : "connection-muted"}`}><span />{apiOnline ? "Systems operational" : apiOnline === false ? "API unavailable" : "Connecting"}</div>
            <button className="icon-button notification-button" aria-label="Notifications"><Bell size={17} /><i /></button>
            <div className="topbar-divider" />
            <div className="topbar-date"><Clock3 size={14} /> {new Date().toLocaleDateString("en-IN", { day: "2-digit", month: "short", year: "numeric" })}</div>
          </div>
        </header>

        <div className="page-content">
          {error && <div className="error-banner"><AlertCircle size={17} /><span>{error}</span><button onClick={() => setError("")}><X size={16} /></button></div>}

          {view === "Overview" && (
            <>
              <div className="page-title-row">
                <div><div className="eyebrow">INTELLIGENCE OVERVIEW / FINANCIAL DATA</div><h1>Data reliability command center</h1><p>Detect anomalies, investigate root causes and understand downstream business exposure.</p></div>
                <div className="title-actions">
                  <button className="button button-quiet" onClick={() => void refreshHistory().then((items) => items[0] && setIncident(items[0])).catch((err) => setError(err.message))}><RefreshCw size={15} /> Refresh</button>
                  <button className="button button-primary" onClick={() => void runInvestigation()} disabled={busy || apiOnline === false}>
                    {busy ? <Loader2 size={16} className="spin" /> : <Zap size={16} />}{busy ? "Running agents..." : "Run investigation"}
                  </button>
                </div>
              </div>

              {!incident ? <EmptyState onRun={() => void runInvestigation()} busy={busy} /> : <>
                <div className="active-incident-strip">
                  <div className="active-indicator"><span className="pulse-dot" /> LATEST INVESTIGATION</div>
                  <div className="active-incident-name">{incident.title}</div>
                  <div className="active-incident-meta"><SeverityPill severity={incident.severity} /><span>{formatDate(incident.created_at)}</span><span className="mono-id">{incident.incident_id.slice(0, 8).toUpperCase()}</span></div>
                </div>

                <div className="metrics-grid">
                  <MetricCard label="Anomalies detected" value={formatNumber(anomalies.length)} note="Across configured quality rules" icon={AlertTriangle} tone="red" />
                  <MetricCard label="Affected row signals" value={formatNumber(Number(incident.metrics.affected_rows_sum ?? 0))} note="Anomaly counts may overlap" icon={Database} tone="amber" />
                  <MetricCard label="Downstream assets" value={formatNumber(incident.impacts.length)} note="Tables, dashboards and models" icon={Network} tone="purple" />
                  <MetricCard label="Root-cause hypotheses" value={formatNumber(incident.hypotheses.length)} note="Evidence-backed suggestions" icon={Sparkles} tone="green" />
                </div>

                <section className="panel agent-trace-panel">
                  <div className="panel-heading">
                    <div><h3>Autonomous agent execution</h3><p>LangGraph state transitions, retrieval, tool-assisted reasoning and quality gates</p></div>
                    <span className="trace-counter">{incident.agent_trace?.length ?? 0} workflow steps</span>
                  </div>
                  <div className="agent-trace-list">
                    {(incident.agent_trace ?? []).map((step, index) => (
                      <div className="agent-trace-item" key={step.step_id}>
                        <div className="trace-index">{String(index + 1).padStart(2, "0")}</div>
                        <div className="trace-step-copy">
                          <div><strong>{step.agent}</strong><span>{step.action}</span></div>
                          <p>{step.details}</p>
                        </div>
                        <div className="trace-step-meta">
                          <span className={`trace-status trace-${step.status.replaceAll("_", "-")}`}>{step.status.replaceAll("_", " ")}</span>
                          <small>{step.duration_ms} ms</small>
                        </div>
                      </div>
                    ))}
                  </div>
                  <div className="trace-footer">
                    <span>Qdrant memory: {String(incident.metrics.memory_status ?? "not reported").replaceAll("_", " ")}</span>
                    <span>Similar findings retrieved: {formatNumber(Number(incident.metrics.similar_incidents_retrieved ?? 0))}</span>
                    <span>Plan review: {incident.plan_review?.passed === true ? "passed" : "requires review"}</span>
                  </div>
                </section>

                <div className="dashboard-grid">
                  <section className="panel category-panel">
                    <div className="panel-heading"><div><h3>Anomaly distribution</h3><p>Detected signals grouped by quality category</p></div><span className="panel-icon"><BarChart3 size={17} /></span></div>
                    {categoryData.length ? <div className="chart-wrap">
                      <ResponsiveContainer width="100%" height={226}>
                        <BarChart data={categoryData} margin={{ top: 12, right: 8, left: -18, bottom: 4 }}>
                          <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e9edf2" />
                          <XAxis dataKey="name" tick={{ fill: "#718096", fontSize: 11 }} axisLine={false} tickLine={false} />
                          <YAxis allowDecimals={false} tick={{ fill: "#9aa5b4", fontSize: 11 }} axisLine={false} tickLine={false} />
                          <Tooltip cursor={{ fill: "#f5f8fa" }} contentStyle={{ border: "1px solid #e8edf2", borderRadius: 10, fontSize: 12 }} />
                          <Bar dataKey="value" name="Signals" radius={[5, 5, 0, 0]} barSize={34}>
                            {categoryData.map((_, index) => <Cell key={index} fill={chartColors[index % chartColors.length]} />)}
                          </Bar>
                        </BarChart>
                      </ResponsiveContainer>
                    </div> : <div className="chart-empty">No anomalies detected in this run.</div>}
                    <div className="chart-footer"><span><i className="legend-dot legend-red" />Quality signals</span><span>{categoryData.length} categories</span></div>
                  </section>

                  <section className="panel severity-panel">
                    <div className="panel-heading"><div><h3>Severity assessment</h3><p>Priority distribution for this investigation</p></div><span className="panel-icon"><ShieldCheck size={17} /></span></div>
                    <div className="severity-summary">
                      {(["critical", "high", "medium", "low"] as const).map((level) => {
                        const count = anomalies.filter((item) => item.severity === level).length;
                        const ratio = anomalies.length ? (count / anomalies.length) * 100 : 0;
                        return <div className="severity-row" key={level}><div className="severity-row-label"><SeverityPill severity={level} /><strong>{count}</strong></div><div className="severity-track"><span className={`severity-fill fill-${level}`} style={{ width: `${ratio}%` }} /></div></div>;
                      })}
                    </div>
                    <div className="severity-note"><ShieldCheck size={15} /> Findings are deterministic; root causes remain hypotheses until verified.</div>
                  </section>
                </div>

                <section className="panel findings-panel">
                  <div className="panel-heading"><div><h3>Priority findings</h3><p>Highest-severity data quality signals from the latest run</p></div><button className="text-button" onClick={() => setView("Incidents")}>View all findings <ArrowRight size={14} /></button></div>
                  {sortedAnomalies.length ? <div className="table-scroll"><table className="data-table"><thead><tr><th>Finding</th><th>Dataset</th><th>Category</th><th>Severity</th><th>Affected rows</th></tr></thead><tbody>
                    {sortedAnomalies.slice(0, 5).map((item) => <tr key={item.anomaly_id}><td><strong>{item.title}</strong><small>{item.metric}</small></td><td><span className="dataset-tag"><Database size={12} />{item.dataset}</span></td><td className="capitalize">{item.category}</td><td><SeverityPill severity={item.severity} /></td><td className="numeric">{formatNumber(item.affected_rows)}</td></tr>)}
                  </tbody></table></div> : <div className="no-findings"><CheckCircle2 size={18} /> No configured data quality rules were breached.</div>}
                </section>
              </>}
            </>
          )}

          {view === "Incidents" && (
            <>
              <SectionHeading eyebrow="INVESTIGATION REGISTER" title="Incident history" subtitle="Browse saved financial data investigations and inspect their findings." right={<button className="button button-primary" onClick={() => void runInvestigation()} disabled={busy}><Zap size={15} /> New investigation</button>} />
              <section className="panel">
                <div className="list-toolbar"><div className="search-field"><Search size={15} /><input value={searchText} onChange={(e) => setSearchText(e.target.value)} placeholder="Search by incident ID or severity..." /></div><span className="result-count">{visibleHistory.length} incidents</span></div>
                {visibleHistory.length ? <div className="table-scroll"><table className="data-table"><thead><tr><th>Incident</th><th>Created</th><th>Severity</th><th>Anomalies</th><th>Status</th><th /></tr></thead><tbody>
                  {visibleHistory.map((item) => <tr key={item.incident_id} className="clickable-row" onClick={() => void selectIncident(item)}><td><strong>{item.title}</strong><small className="mono-id">{item.incident_id}</small></td><td>{formatDate(item.created_at)}</td><td><SeverityPill severity={item.severity} /></td><td>{item.anomalies.length}</td><td><span className={`state-pill ${item.status === "approved" ? "state-approved" : "state-open"}`}>{item.status}</span></td><td><ChevronRight size={16} className="muted-icon" /></td></tr>)}
                </tbody></table></div> : <div className="blank-panel"><FileCheck2 size={28} /><strong>No incidents found</strong><span>Run an investigation to create the first incident record.</span></div>}
              </section>
            </>
          )}

          {view === "Investigation" && (
            <>
              <SectionHeading eyebrow="ROOT CAUSE INTELLIGENCE" title="Investigation workbench" subtitle="Review the hypotheses and evidence behind the latest findings." />
              {!incident ? <EmptyState onRun={() => void runInvestigation()} busy={busy} /> : <>
                <div className="context-banner"><Sparkles size={17} /><div><strong>{incident.hypotheses.length} root-cause hypotheses generated</strong><span>Confidence scores are heuristic ranking signals, not calibrated probabilities.</span></div></div>
                <div className="hypothesis-list">{incident.hypotheses.map((hypothesis, index) => <article className="panel hypothesis-card" key={hypothesis.title}>
                  <div className="hypothesis-top"><div className="hypothesis-number">0{index + 1}</div><div className="hypothesis-title"><h3>{hypothesis.title}</h3><span>{hypothesis.status.replaceAll("_", " ")}</span></div><div className="confidence-score"><strong>{Math.round(hypothesis.confidence * 100)}%</strong><span>match strength</span></div></div>
                  <p className="hypothesis-description">{hypothesis.explanation}</p>
                  <div className="evidence-columns"><div><h4><CheckCircle2 size={14} /> Supporting evidence</h4>{hypothesis.evidence_for.length ? hypothesis.evidence_for.map((e, i) => <div className="evidence-item" key={i}>{e}</div>) : <div className="evidence-muted">No supporting evidence attached.</div>}</div><div><h4><AlertCircle size={14} /> Unknown / contradicting</h4>{hypothesis.evidence_against.length ? hypothesis.evidence_against.map((e, i) => <div className="evidence-item evidence-caveat" key={i}>{e}</div>) : <div className="evidence-muted">No counter-evidence recorded.</div>}</div></div>
                </article>)}</div>
                {!incident.hypotheses.length && <div className="blank-panel"><Sparkles size={28} /><strong>No hypotheses available</strong><span>Run an investigation to generate root-cause hypotheses.</span></div>}
              </>}
            </>
          )}

          {view === "Data lineage" && (
            <>
              <SectionHeading eyebrow="DOWNSTREAM EXPOSURE" title="Data lineage map" subtitle="Explore downstream assets reachable from datasets with detected anomalies." />
              {!incident ? <EmptyState onRun={() => void runInvestigation()} busy={busy} /> : <>
                <div className="lineage-summary"><div><span className="lineage-big">{incident.impacts.length}</span><span>downstream assets</span></div><div><span className="lineage-big">{new Set(incident.impacts.map((asset) => asset.distance)).size}</span><span>lineage depths</span></div><div><span className="lineage-big">{new Set(incident.impacts.map((asset) => asset.asset_type)).size}</span><span>asset types</span></div></div>
                <section className="panel lineage-panel"><div className="panel-heading"><div><h3>Impact propagation</h3><p>Assets reached through the configured lineage registry</p></div><span className="panel-icon"><Network size={17} /></span></div>
                  {incident.impacts.length ? <div className="lineage-tree">{incident.impacts.slice().sort((a,b) => a.distance-b.distance).map((asset) => <div className="lineage-node-row" key={asset.asset}><div className="lineage-connect"><span className="lineage-node-dot" /><span className="lineage-line" /></div><div className="lineage-node"><div className="lineage-asset-icon"><Database size={16} /></div><div className="lineage-asset-copy"><strong>{asset.asset}</strong><span>{asset.asset_type.replaceAll("_", " ")} · Level {asset.distance}</span></div><div className="lineage-row-count">{formatNumber(asset.estimated_affected_rows)}<small>row signals</small></div></div></div>)}</div> : <div className="blank-panel"><GitBranch size={28} /><strong>No downstream lineage found</strong><span>The current lineage registry has no paths for the affected source datasets.</span></div>}
                  <div className="lineage-footnote"><AlertCircle size={14} /> Impact row estimates may overlap across anomalies and should not be interpreted as unique records.</div>
                </section>
              </>}
            </>
          )}

          {view === "Remediation" && (
            <>
              <SectionHeading eyebrow="CONTROLLED RESPONSE" title="Remediation center" subtitle="Review recommendations, validate a read-only preview and record human approval." />
              {!incident ? <EmptyState onRun={() => void runInvestigation()} busy={busy} /> : <>
                <div className="context-banner context-warning"><LockKeyhole size={17} /><div><strong>Human approval required</strong><span>DATASLEUTH never executes the SQL snippets below or modifies production data.</span></div></div>
                <div className="remediation-list">{incident.remediation.map((action, index) => <article className="panel remediation-card" key={index}>
                  <div className="remediation-head"><div className="action-number">{String(index + 1).padStart(2, "0")}</div><div className="remediation-title"><h3>{action.action}</h3><span>{action.rationale}</span></div><span className={`risk-pill risk-${action.risk.toLowerCase()}`}>{action.risk} risk</span></div>
                  {action.sql_preview && <div className="sql-block"><div><Terminal size={14} /> SQL REVIEW SNIPPET <span>NOT EXECUTED</span></div><pre>{action.sql_preview}</pre></div>}
                </article>)}</div>
                <div className="remediation-bottom-grid">
                  <section className="panel validation-panel"><div className="panel-heading"><div><h3>Validation preview</h3><p>Compare read-only dataset snapshots</p></div><span className="panel-icon"><FileCheck2 size={17} /></span></div>
                    <p className="muted-paragraph">The validator checks the configured datasets on copies. No SQL is executed and no source rows are changed.</p>
                    <button className="button button-secondary" onClick={() => void validate()} disabled={busy}><RefreshCw size={15} className={busy ? "spin" : ""} /> Run validation preview</button>
                    {validation && <div className="validation-result"><div className="validation-success"><CheckCircle2 size={16} />{validation.message}</div><div className="validation-stats"><span>Actions reviewed <strong>{validation.actions_reviewed}</strong></span><span>Mode <strong>{validation.mode}</strong></span></div><details><summary>View row-count comparison</summary><pre>{JSON.stringify({ before: validation.row_counts_before, after: validation.row_counts_after }, null, 2)}</pre></details></div>}
                  </section>
                  <section className="panel approval-panel"><div className="panel-heading"><div><h3>Human approval</h3><p>Record an accountable review decision</p></div><span className="panel-icon"><BadgeCheck size={17} /></span></div>
                    {incident.status === "approved" ? <div className="approved-state"><div className="approved-check"><Check size={19} /></div><strong>Approval recorded</strong><span>Reviewed by {incident.approved_by || "Reviewer"}</span><small>{formatDate(incident.approved_at || undefined)}</small></div> : <><label className="field-label" htmlFor="approver">Reviewer name</label><input id="approver" className="text-input" value={approver} onChange={(e) => setApprover(e.target.value)} placeholder="Enter reviewer name" /><button className="button button-primary full-button" onClick={() => void approve()} disabled={busy || approver.trim().length < 2}><ShieldCheck size={15} /> Record approval</button><span className="approval-footnote">This records a local review state only. It does not run remediation.</span></>}
                  </section>
                </div>
              </>}
            </>
          )}

          {view === "Settings" && (
            <>
              <SectionHeading eyebrow="SYSTEM CONFIGURATION" title="Platform settings" subtitle="Runtime connectivity and deployment configuration." />
              <div className="settings-grid">
                <section className="panel settings-card"><div className="settings-heading"><div className="settings-icon"><Server size={18} /></div><div><h3>API connection</h3><p>FastAPI service health</p></div><span className={`state-pill ${apiOnline ? "state-approved" : "state-open"}`}>{apiOnline ? "Connected" : "Unavailable"}</span></div><div className="setting-row"><span>API base URL</span><code>{apiBaseUrl}</code></div><div className="setting-row"><span>Health endpoint</span><code>{apiBaseUrl}/health</code></div><div className="setting-row"><span>API framework</span><strong>FastAPI</strong></div><button className="button button-secondary" onClick={() => void api.health().then(() => setApiOnline(true)).catch(() => setApiOnline(false))}><RefreshCw size={14} /> Check connection</button></section>
                <section className="panel settings-card"><div className="settings-heading"><div className="settings-icon settings-icon-purple"><Workflow size={18} /></div><div><h3>Agent workflow</h3><p>Investigation orchestration</p></div><span className="state-pill state-approved">Ready</span></div><div className="setting-row"><span>Orchestrator</span><strong>LangGraph</strong></div><div className="setting-row"><span>Detection</span><strong>Rule-based + thresholds</strong></div><div className="setting-row"><span>Reasoning layer</span><strong>PydanticAI + Groq</strong></div><div className="setting-row"><span>Vector memory</span><strong>Qdrant + FastEmbed</strong></div><div className="setting-row"><span>Approval model</span><strong>Human-in-the-loop</strong></div></section>
                <section className="panel settings-card"><div className="settings-heading"><div className="settings-icon settings-icon-amber"><HardDrive size={18} /></div><div><h3>Data & persistence</h3><p>Storage configuration</p></div></div><div className="setting-row"><span>Demo data</span><strong>Synthetic financial records</strong></div><div className="setting-row"><span>Local database</span><strong>SQLite</strong></div><div className="setting-row"><span>Hosted database</span><strong>Supabase PostgreSQL</strong></div><div className="setting-row"><span>Vector memory</span><strong>Qdrant Cloud / local</strong></div><p className="settings-note">Serverless files are ephemeral. Use a hosted PostgreSQL database for incident history across deployments and function instances.</p></section>
                <section className="panel settings-card"><div className="settings-heading"><div className="settings-icon settings-icon-green"><LockKeyhole size={18} /></div><div><h3>Environment variables</h3><p>Configure in Vercel project settings</p></div></div><div className="env-row"><code>GROQ_API_KEY</code><span>Secret · backend</span></div><div className="env-row"><code>DATASLEUTH_LLM_ENABLED</code><span>true / false</span></div><div className="env-row"><code>DATABASE_URL</code><span>PostgreSQL connection</span></div><div className="env-row"><code>VITE_API_BASE_URL</code><span>/api · frontend</span></div><p className="settings-note">Never expose provider credentials with the VITE_ prefix. Browser-exposed variables are public.</p></section>
              </div>
            </>
          )}

          <footer className="page-footer"><div><span className="footer-brand-mark"><Search size={13} /></span><strong>DATASLEUTH AI</strong><span>Autonomous Financial Data Investigation</span></div><div><span className="footer-status"><i /> Synthetic data environment</span><span>·</span><span>v0.1.0</span></div></footer>
        </div>
      </main>
    </div>
  );
}
