import pandas as pd
from datasleuth.agents import RootCauseAgent, BusinessImpactAgent, ResolutionAgent, validate_remediation_preview
from datasleuth.models import Anomaly, Severity


def test_root_cause_hypothesis_includes_log_evidence():
    anomaly = Anomaly(category="volume", title="Volume dropped", description="drop", severity=Severity.HIGH, dataset="transactions", metric="volume")
    logs = pd.DataFrame([{"error_message": "schema mapping warning"}])
    hypotheses = RootCauseAgent().investigate([anomaly], logs)
    assert hypotheses[0].evidence_for
    assert "schema" in hypotheses[0].evidence_for[-1].lower()


def test_impact_traverses_lineage():
    anomaly = Anomaly(category="volume", title="drop", description="drop", severity=Severity.HIGH, dataset="transactions", metric="volume")
    lineage = pd.DataFrame([
        {"upstream_asset": "raw.transactions", "downstream_asset": "curated.transactions", "asset_type": "table"},
        {"upstream_asset": "curated.transactions", "downstream_asset": "mart.revenue", "asset_type": "dashboard"},
    ])
    impacts = BusinessImpactAgent().assess([anomaly], lineage, {})
    assert [x.asset for x in impacts] == ["curated.transactions", "mart.revenue"]


def test_validation_is_read_only():
    frame = pd.DataFrame({"amount": [1, 2]})
    before = frame.copy(deep=True)
    result = validate_remediation_preview({"transactions": frame}, [])
    assert result["passed"]
    pd.testing.assert_frame_equal(frame, before)


def test_resolution_agent_uses_plan_critic_feedback():
    anomaly = Anomaly(
        category="distribution_drift",
        title="Transaction segment distribution drift",
        description="Observed category proportions differ from baseline.",
        severity=Severity.MEDIUM,
        dataset="transactions",
        metric="segment_distribution",
    )
    actions = ResolutionAgent().recommend([anomaly], feedback=["distribution_drift"])
    covered = {category for action in actions for category in action.covers_categories}

    assert "distribution_drift" in covered
    assert any("owner-reviewed follow-up" in action.action for action in actions)
