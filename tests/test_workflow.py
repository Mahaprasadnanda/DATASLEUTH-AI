from datasleuth.demo_data import generate_demo_data
from datasleuth.workflow import run_agent_workflow


def test_langgraph_workflow_runs_all_agents(tmp_path):
    datasets = generate_demo_data(tmp_path)
    state = run_agent_workflow(datasets)
    assert "anomalies" in state
    assert "hypotheses" in state
    assert "impacts" in state
    assert "remediation" in state
    assert state["validation"]["mode"] == "read_only_preview"
