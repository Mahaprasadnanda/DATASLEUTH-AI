from datasleuth.demo_data import generate_demo_data
from datasleuth.workflow import run_agent_workflow


def test_langgraph_workflow_runs_all_agents(tmp_path, monkeypatch):
    monkeypatch.setenv("DATASLEUTH_QDRANT_ENABLED", "false")
    datasets = generate_demo_data(tmp_path)
    state = run_agent_workflow(datasets, incident_id="test-incident")

    assert "anomalies" in state
    assert "hypotheses" in state
    assert "impacts" in state
    assert "remediation" in state
    assert state["validation"]["mode"] == "read_only_preview"
    assert state["agent_trace"]
    assert state["plan_review"]["passed"] is True
    assert any(step.agent == "Plan Critic Agent" for step in state["agent_trace"])
    assert any(step.agent == "Memory Retrieval Agent" for step in state["agent_trace"])
