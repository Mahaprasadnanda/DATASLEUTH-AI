from datasleuth.pipeline import run_investigation
from datasleuth.database import IncidentStore


def test_pipeline_creates_incident_and_persists(demo_dir, tmp_path, monkeypatch):
    monkeypatch.setenv("DATASLEUTH_QDRANT_ENABLED", "false")
    store = IncidentStore(tmp_path / "test.db")
    incident = run_investigation(demo_dir, store)
    assert incident.incident_id
    assert len(incident.anomalies) > 0
    assert incident.agent_trace
    assert incident.plan_review["passed"] is True
    loaded = store.get(incident.incident_id)
    assert loaded is not None
    assert loaded.incident_id == incident.incident_id


def test_approval_is_audited(demo_dir, tmp_path, monkeypatch):
    monkeypatch.setenv("DATASLEUTH_QDRANT_ENABLED", "false")
    store = IncidentStore(tmp_path / "test.db")
    incident = run_investigation(demo_dir, store)
    approved = store.approve(incident.incident_id, "Test Engineer")
    assert approved.status == "approved"
    assert approved.approved_by == "Test Engineer"
    assert approved.approved_at is not None
