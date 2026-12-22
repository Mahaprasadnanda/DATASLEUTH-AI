"""Streamlit dashboard for DATASLEUTH AI."""
import pandas as pd
import streamlit as st
from datasleuth.database import IncidentStore
from datasleuth.pipeline import run_investigation, validate_incident
from config import DB_PATH, DATA_DIR

st.set_page_config(page_title="DATASLEUTH AI", page_icon="🔎", layout="wide")

st.markdown("""
<style>
    .block-container {padding-top: 2rem; padding-bottom: 3rem;}
    .hero {padding: 1.5rem 1.7rem; border-radius: 14px; background: linear-gradient(120deg,#10243a,#155e75); color: white; margin-bottom: 1.2rem;}
    .hero h1 {color: white; margin: 0;}
    .hero p {color: #d8edf4; margin: .3rem 0 0 0;}
    .small-muted {color: #8b96a5; font-size: .85rem;}
</style>
<div class="hero">
  <h1>🔎 DATASLEUTH AI</h1>
  <p>Autonomous Financial Data Investigation & Resolution Agent · Detect. Investigate. Explain. Resolve.</p>
</div>
""", unsafe_allow_html=True)

store = IncidentStore(DB_PATH)
if "incident_id" not in st.session_state:
    st.session_state.incident_id = None
if "incident" not in st.session_state:
    st.session_state.incident = None

with st.sidebar:
    st.header("Investigation controls")
    st.caption("Uses reproducible synthetic banking data.")
    if st.button("▶ Run investigation", type="primary", use_container_width=True):
        with st.spinner("Agents are analysing datasets and evidence..."):
            incident = run_investigation(DATA_DIR, store)
            st.session_state.incident = incident
            st.session_state.incident_id = incident.incident_id
    st.divider()
    history = store.list(20)
    st.subheader("Recent incidents")
    for item in history:
        if st.button(f"{item.severity.value.upper()} · {item.created_at.strftime('%d %b %H:%M')}", key=item.incident_id, use_container_width=True):
            st.session_state.incident = item
            st.session_state.incident_id = item.incident_id

incident = st.session_state.incident
if incident is None:
    st.info("Run an investigation from the sidebar to analyse the synthetic financial datasets.")
    st.subheader("What DATASLEUTH investigates")
    c1, c2, c3 = st.columns(3)
    c1.metric("Data quality", "Completeness", "Nulls and missing fields")
    c2.metric("Pipeline health", "Volume", "Batch drops and log clues")
    c3.metric("Business impact", "Lineage", "Downstream assets")
    st.stop()

st.caption(f"Incident ID: {incident.incident_id} · Created: {incident.created_at.strftime('%Y-%m-%d %H:%M UTC')}")
m1, m2, m3, m4 = st.columns(4)
m1.metric("Severity", incident.severity.value.upper())
m2.metric("Anomalies", len(incident.anomalies))
m3.metric("Impacted assets", len(incident.impacts))
m4.metric("Affected rows (signal sum)", f"{incident.metrics.get('affected_rows_sum', 0):,}")
st.write(incident.summary)

tabs = st.tabs(["Anomalies", "Root cause analysis", "Business impact", "Remediation & approval"])
with tabs[0]:
    if incident.anomalies:
        rows = [{
            "Severity": a.severity.value.upper(), "Category": a.category,
            "Finding": a.title, "Dataset": a.dataset, "Metric": a.metric,
            "Affected rows": a.affected_rows, "Observed": a.observed, "Expected": a.expected
        } for a in incident.anomalies]
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        for anomaly in incident.anomalies:
            with st.expander(f"{anomaly.severity.value.upper()} · {anomaly.title}"):
                st.write(anomaly.description)
                for evidence in anomaly.evidence:
                    st.markdown(f"- {evidence}")
    else:
        st.success("No configured data-quality rules were breached.")
with tabs[1]:
    st.caption("Confidence is a heuristic rule-match score, not a statistically calibrated probability.")
    for hypothesis in incident.hypotheses:
        with st.expander(f"{hypothesis.title} · {hypothesis.confidence:.0%}", expanded=True):
            st.write(hypothesis.explanation)
            st.markdown("**Evidence supporting**")
            for item in hypothesis.evidence_for:
                st.markdown(f"- {item}")
            st.markdown("**Evidence still missing / contradicting**")
            for item in hypothesis.evidence_against:
                st.markdown(f"- {item}")
with tabs[2]:
    if incident.impacts:
        st.dataframe(pd.DataFrame([i.model_dump() for i in incident.impacts]), use_container_width=True, hide_index=True)
        st.warning("Affected-row figures are conservative signal totals and may overlap across anomalies; they are not unique customer or transaction counts.")
    else:
        st.info("No downstream lineage paths were found for the detected datasets.")
with tabs[3]:
    for action in incident.remediation:
        st.markdown(f"**{action.action}**")
        st.write(action.rationale)
        st.caption(f"Risk: {action.risk} · Human approval required")
        if action.sql_preview:
            st.code(action.sql_preview, language="sql")
    if st.button("Run read-only validation preview"):
        st.session_state.validation = validate_incident(incident, DATA_DIR)
    validation = st.session_state.get("validation")
    if validation:
        st.success(validation["message"])
        st.json(validation)
    st.divider()
    if incident.status == "approved":
        st.success(f"Recommendation approved by {incident.approved_by} at {incident.approved_at}.")
    else:
        approver = st.text_input("Approver name", key="approver")
        if st.button("Approve recommendation", disabled=len(approver.strip()) < 2):
            approved = store.approve(incident.incident_id, approver.strip())
            st.session_state.incident = approved
            st.success("Approval recorded in the local audit store. No SQL was executed.")
            st.rerun()

st.caption("DATASLEUTH AI is a demonstration prototype. Never connect it to production financial systems or upload sensitive data.")
