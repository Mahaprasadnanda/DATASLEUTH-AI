"""LangGraph orchestration for DATASLEUTH specialist agents."""
from typing import TypedDict, Any
import pandas as pd
from langgraph.graph import StateGraph, START, END

from config import VOLUME_DROP_THRESHOLD, MISSING_THRESHOLD
from datasleuth.agents import (
    RootCauseAgent, BusinessImpactAgent, ResolutionAgent,
    validate_remediation_preview,
)
from datasleuth.llm import suggest_hypotheses
from datasleuth.models import Anomaly, Hypothesis, ImpactAsset, RemediationAction
from datasleuth.rules import detect_anomalies


class InvestigationState(TypedDict, total=False):
    datasets: dict[str, pd.DataFrame]
    anomalies: list[Anomaly]
    hypotheses: list[Hypothesis]
    impacts: list[ImpactAsset]
    remediation: list[RemediationAction]
    validation: dict[str, Any]


def detection_node(state: InvestigationState) -> dict:
    return {"anomalies": detect_anomalies(
        state["datasets"],
        volume_drop_threshold=VOLUME_DROP_THRESHOLD,
        missing_threshold=MISSING_THRESHOLD,
    )}


def investigation_node(state: InvestigationState) -> dict:
    datasets = state["datasets"]
    anomalies = state.get("anomalies", [])
    baseline = RootCauseAgent().investigate(anomalies, datasets.get("pipeline_logs"))
    # Optional LLM suggestions are additive, evidence-referenced, and non-authoritative.
    ai_suggestions = suggest_hypotheses(anomalies, datasets.get("pipeline_logs"))
    existing_titles = {item.title.casefold() for item in baseline}
    baseline.extend(item for item in ai_suggestions if item.title.casefold() not in existing_titles)
    return {"hypotheses": baseline}


def impact_node(state: InvestigationState) -> dict:
    datasets = state["datasets"]
    impacts = BusinessImpactAgent().assess(
        state.get("anomalies", []), datasets.get("asset_lineage"), datasets
    )
    return {"impacts": impacts}


def resolution_node(state: InvestigationState) -> dict:
    return {"remediation": ResolutionAgent().recommend(state.get("anomalies", []))}


def validation_node(state: InvestigationState) -> dict:
    return {"validation": validate_remediation_preview(
        state["datasets"], state.get("remediation", [])
    )}


def build_workflow():
    graph = StateGraph(InvestigationState)
    graph.add_node("detection_agent", detection_node)
    graph.add_node("root_cause_agent", investigation_node)
    graph.add_node("business_impact_agent", impact_node)
    graph.add_node("resolution_agent", resolution_node)
    graph.add_node("validation_agent", validation_node)

    graph.add_edge(START, "detection_agent")
    graph.add_edge("detection_agent", "root_cause_agent")
    graph.add_edge("root_cause_agent", "business_impact_agent")
    graph.add_edge("business_impact_agent", "resolution_agent")
    graph.add_edge("resolution_agent", "validation_agent")
    graph.add_edge("validation_agent", END)
    return graph.compile()


_WORKFLOW = None


def run_agent_workflow(datasets: dict[str, pd.DataFrame]) -> InvestigationState:
    """Execute the specialist-agent graph and return its final shared state."""
    global _WORKFLOW
    if _WORKFLOW is None:
        _WORKFLOW = build_workflow()
    return _WORKFLOW.invoke({"datasets": datasets})
