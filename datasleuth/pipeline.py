"""End-to-end investigation orchestrator."""
from pathlib import Path
import pandas as pd
from config import DATA_DIR, DB_PATH, VOLUME_DROP_THRESHOLD, MISSING_THRESHOLD
from datasleuth.agents import RootCauseAgent, BusinessImpactAgent, ResolutionAgent, validate_remediation_preview
from datasleuth.database import IncidentStore
from datasleuth.demo_data import generate_demo_data
from datasleuth.models import Incident, Severity
from datasleuth.rules import detect_anomalies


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
    datasets = load_datasets(data_dir)
    anomalies = detect_anomalies(datasets, VOLUME_DROP_THRESHOLD, MISSING_THRESHOLD)
    hypotheses = RootCauseAgent().investigate(anomalies, datasets.get("pipeline_logs"))
    impacts = BusinessImpactAgent().assess(anomalies, datasets.get("asset_lineage"), datasets)
    remediation = ResolutionAgent().recommend(anomalies)
    severity = _severity(anomalies)
    incident = Incident(
        title="Financial data quality investigation",
        severity=severity,
        summary=(f"Detected {len(anomalies)} data-quality signal(s) across "
                 f"{len({a.dataset for a in anomalies})} dataset(s). "
                 "Root causes are hypotheses and require engineering verification."),
        anomalies=anomalies, hypotheses=hypotheses, impacts=impacts, remediation=remediation,
        metrics={
            "transactions_rows": len(datasets.get("transactions", [])),
            "customers_rows": len(datasets.get("customers", [])),
            "loans_rows": len(datasets.get("loans", [])),
            "anomaly_count": len(anomalies),
            "affected_rows_sum": sum(a.affected_rows for a in anomalies),
        },
    )
    if store is not None:
        store.save(incident)
    return incident


def validate_incident(incident: Incident, data_dir: Path = DATA_DIR) -> dict:
    datasets = load_datasets(data_dir)
    return validate_remediation_preview(datasets, incident.remediation)


def get_store() -> IncidentStore:
    return IncidentStore(DB_PATH)
