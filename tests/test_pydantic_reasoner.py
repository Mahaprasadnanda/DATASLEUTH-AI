from datasleuth.llm import build_evidence_catalogue, suggest_hypotheses
from datasleuth.models import Anomaly, Severity


def sample_anomaly():
    return Anomaly(
        category="volume",
        title="Transaction batch volume dropped",
        description="Latest batch had substantially fewer rows than recent batches.",
        severity=Severity.HIGH,
        dataset="transactions",
        metric="latest_batch_volume_drop",
        observed=0.35,
        expected="< 25% drop",
        affected_rows=60,
        evidence=["Latest batch: 60 rows", "Historical median: 120 rows"],
    )


def test_evidence_catalogue_assigns_references():
    catalogue = build_evidence_catalogue([sample_anomaly()])
    assert "E1" in catalogue
    assert "Transaction batch volume dropped" in catalogue["E1"]


def test_pydantic_ai_is_optional_without_groq_key(monkeypatch):
    monkeypatch.setenv("DATASLEUTH_LLM_ENABLED", "true")
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    assert suggest_hypotheses([sample_anomaly()]) == []


def test_pydantic_ai_disabled_by_default(monkeypatch):
    monkeypatch.setenv("DATASLEUTH_LLM_ENABLED", "false")
    monkeypatch.setenv("GROQ_API_KEY", "not-a-real-key")
    assert suggest_hypotheses([sample_anomaly()]) == []
