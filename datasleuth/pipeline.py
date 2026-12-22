"""End-to-end investigation entry point and incident lifecycle."""
from pathlib import Path
from uuid import uuid4
import pandas as pd
from config import DATA_DIR, DB_PATH
from datasleuth.database import IncidentStore
from datasleuth.demo_data import generate_demo_data
from datasleuth.models import Incident, Severity
from datasleuth.workflow import run_agent_workflow


DATA_FILES = ["transactions", "customers", "loans", "pipeline_logs", "asset_lineage"]


def load_datasets(data_dir: Path = DATA_DIR, generate_if_missing: bool = True) -> dict[str, pd.DataFrame]:
    if not all((data_dir / f"{name}.csv").exists() for name in DATA_FILES):
        if not generate_if_missing:
            missing = [name for name in DATA_FILES if not (data_dir / f"{name}.csv").exists()]
            raise FileNotFoundError(f"Missing datasets in {data_dir}: {missing}")
        generate_demo_data(data_dir)
    return {name: pd.read_csv(data_dir / f"{name}.csv") for name in DATA_FILES}


def _severity(anomalies) -> Severity:
    if any(a.severity == Severity.CRITICAL for a in anomalies):
        return Severity.CRITICAL
    if any(a.severity == Severity.HIGH for a in anomalies):
        return Severity.HIGH
    if anomalies:
        return Severity.MEDIUM
    return Severity.LOW


def run_investigation(data_dir: Path = DATA_DIR, store: IncidentStore | None = None) -> Incident:
    """Load data, invoke the multi-agent graph, and persist its incident and trace."""
    datasets = load_datasets(data_dir)
    incident_id = str(uuid4())
    state = run_agent_workflow(datasets, incident_id=incident_id)
    anomalies = state.get("anomalies", [])
    plan_review = state.get("plan_review", {})
    similar_count = len(state.get("similar_incidents", []))
    incident = Incident(
        incident_id=incident_id,
        title="Financial data quality investigation",
        severity=_severity(anomalies),
        summary=(
            f"Detected {len(anomalies)} data-quality signal(s) across "
            f"{len({a.dataset for a in anomalies})} dataset(s). "
            "Root causes are hypotheses and require engineering verification."
        ),
        anomalies=anomalies,
        hypotheses=state.get("hypotheses", []),
        impacts=state.get("impacts", []),
        remediation=state.get("remediation", []),
        agent_trace=state.get("agent_trace", []),
        plan_review=plan_review,
        validation=state.get("validation"),
        metrics={
            "transactions_rows": len(datasets.get("transactions", [])),
            "customers_rows": len(datasets.get("customers", [])),
            "loans_rows": len(datasets.get("loans", [])),
            "anomaly_count": len(anomalies),
            "affected_rows_sum": sum(a.affected_rows for a in anomalies),
            "agent_workflow": "LangGraph",
            "reasoning_framework": "PydanticAI",
            "vector_database": "Qdrant",
            "similar_incidents_retrieved": similar_count,
            "memory_status": state.get("memory_status", "unknown"),
            "memory_write_status": state.get("memory_write_status", "unknown"),
            "reasoning_status": state.get("reasoning_status", "unknown"),
            "reasoning_detail": state.get("reasoning_detail", ""),
            "plan_review_passed": bool(plan_review.get("passed", False)),
            "plan_attempts": int(state.get("plan_attempts", 0)),
        },
    )
    if store is not None:
        store.save(incident)
    return incident


def validate_incident(incident: Incident, data_dir: Path = DATA_DIR) -> dict:
    """Re-run the read-only validation preview for a stored incident."""
    from datasleuth.agents import validate_remediation_preview
    datasets = load_datasets(data_dir)
    result = validate_remediation_preview(datasets, incident.remediation)
    if incident.plan_review.get("missing_categories"):
        result["passed"] = False
        result["message"] = (
            "Read-only preview completed, but the plan critic found uncovered categories: "
            + ", ".join(incident.plan_review["missing_categories"])
        )
    return result


def get_store() -> IncidentStore:
    return IncidentStore(DB_PATH)
