"""Stateful LangGraph orchestration for DATASLEUTH specialist agents.

The graph separates deterministic control flow from model-driven tool use. A
bounded planning-review loop checks that each detected anomaly category is
covered by a human-reviewable remediation action.
"""
from __future__ import annotations

from time import perf_counter
from typing import TypedDict, Any
import pandas as pd
from langgraph.graph import StateGraph, START, END

from config import VOLUME_DROP_THRESHOLD, MISSING_THRESHOLD
from datasleuth.agents import (
    RootCauseAgent, BusinessImpactAgent, ResolutionAgent,
    validate_remediation_preview,
)
from datasleuth.llm import suggest_hypotheses_with_status
from datasleuth.memory import get_incident_memory
from datasleuth.models import (
    AgentTraceStep, Anomaly, Hypothesis, ImpactAsset, RemediationAction,
)
from datasleuth.rules import detect_anomalies


class InvestigationState(TypedDict, total=False):
    incident_id: str
    datasets: dict[str, pd.DataFrame]
    anomalies: list[Anomaly]
    similar_incidents: list[dict[str, Any]]
    memory_status: str
    memory_write_status: str
    reasoning_status: str
    reasoning_detail: str
    hypotheses: list[Hypothesis]
    impacts: list[ImpactAsset]
    remediation: list[RemediationAction]
    plan_attempts: int
    plan_review: dict[str, Any]
    validation: dict[str, Any]
    agent_trace: list[AgentTraceStep]


def _record(
    state: InvestigationState,
    agent: str,
    action: str,
    details: str,
    started: float,
    status: str = "completed",
) -> list[AgentTraceStep]:
    trace = list(state.get("agent_trace", []))
    trace.append(AgentTraceStep(
        agent=agent,
        action=action,
        status=status,
        details=details,
        duration_ms=max(0, int((perf_counter() - started) * 1000)),
    ))
    return trace


def detection_node(state: InvestigationState) -> dict:
    started = perf_counter()
    anomalies = detect_anomalies(
        state["datasets"],
        volume_drop_threshold=VOLUME_DROP_THRESHOLD,
        missing_threshold=MISSING_THRESHOLD,
    )
    return {
        "anomalies": anomalies,
        "agent_trace": _record(
            state, "Detection Agent", "Profile and detect",
            f"Produced {len(anomalies)} anomaly signal(s) across "
            f"{len({item.dataset for item in anomalies})} dataset(s).",
            started,
        ),
    }


def memory_retrieval_node(state: InvestigationState) -> dict:
    started = perf_counter()
    anomalies = state.get("anomalies", [])
    if not anomalies:
        return {
            "similar_incidents": [],
            "memory_status": "no_anomalies_to_retrieve",
            "agent_trace": _record(
                state, "Memory Retrieval Agent", "Search Qdrant memory",
                "Skipped because the detector returned no anomalies.", started,
            ),
        }
    query = " ".join(
        f"{item.category} {item.dataset} {item.title} {item.description}"
        for item in anomalies[:8]
    )
    try:
        matches = get_incident_memory().search_similar(query, limit=5)
        status = "connected" if matches else "connected_no_matches"
        detail = f"Retrieved {len(matches)} semantically similar prior finding(s) from Qdrant."
        trace_status = "completed"
    except RuntimeError as exc:
        matches = []
        if "disabled by configuration" in str(exc):
            status = "disabled"
            detail = "Qdrant memory is disabled by configuration; continuing with the deterministic path."
            trace_status = "skipped"
        else:
            status = "degraded"
            detail = f"Qdrant retrieval unavailable; continuing without long-term memory ({type(exc).__name__})."
            trace_status = "degraded"
    except Exception as exc:
        matches = []
        status = "degraded"
        detail = f"Qdrant retrieval unavailable; continuing without long-term memory ({type(exc).__name__})."
        trace_status = "degraded"
    return {
        "similar_incidents": matches,
        "memory_status": status,
        "agent_trace": _record(
            state, "Memory Retrieval Agent", "Search Qdrant memory",
            detail, started, trace_status,
        ),
    }


def investigation_node(state: InvestigationState) -> dict:
    started = perf_counter()
    datasets = state["datasets"]
    anomalies = state.get("anomalies", [])
    baseline = RootCauseAgent().investigate(anomalies, datasets.get("pipeline_logs"))
    reasoning = suggest_hypotheses_with_status(
        anomalies,
        datasets.get("pipeline_logs"),
        similar_incidents=state.get("similar_incidents", []),
    )
    existing_titles = {item.title.casefold() for item in baseline}
    baseline.extend(
        item for item in reasoning.hypotheses
        if item.title.casefold() not in existing_titles
    )
    return {
        "hypotheses": baseline,
        "reasoning_status": reasoning.status,
        "reasoning_detail": reasoning.detail,
        "agent_trace": _record(
            state, "Root-Cause Agent", "Reason with tools and evidence",
            f"Returned {len(baseline)} total hypothesis/hypotheses. {reasoning.detail}",
            started,
            "degraded" if reasoning.status == "degraded" else "completed",
        ),
    }


def impact_node(state: InvestigationState) -> dict:
    started = perf_counter()
    datasets = state["datasets"]
    impacts = BusinessImpactAgent().assess(
        state.get("anomalies", []), datasets.get("asset_lineage"), datasets
    )
    return {
        "impacts": impacts,
        "agent_trace": _record(
            state, "Business-Impact Agent", "Traverse data lineage",
            f"Mapped {len(impacts)} downstream asset(s) from affected source datasets.",
            started,
        ),
    }


def resolution_node(state: InvestigationState) -> dict:
    started = perf_counter()
    attempts = int(state.get("plan_attempts", 0)) + 1
    feedback = list((state.get("plan_review") or {}).get("missing_categories", []))
    actions = ResolutionAgent().recommend(state.get("anomalies", []), feedback=feedback)
    return {
        "remediation": actions,
        "plan_attempts": attempts,
        "agent_trace": _record(
            state, "Resolution Agent", "Generate remediation plan",
            f"Generated {len(actions)} action(s) on planning attempt {attempts}; "
            "all SQL remains a non-executable review preview.",
            started,
        ),
    }


def plan_review_node(state: InvestigationState) -> dict:
    started = perf_counter()
    required = sorted({item.category for item in state.get("anomalies", [])})
    covered = sorted({
        category
        for action in state.get("remediation", [])
        for category in action.covers_categories
    })
    missing = sorted(set(required) - set(covered))
    attempts = int(state.get("plan_attempts", 0))
    review = {
        "passed": not missing,
        "required_categories": required,
        "covered_categories": covered,
        "missing_categories": missing,
        "attempts": attempts,
        "reviewer": "deterministic_plan_critic",
        "message": (
            "Every detected anomaly category has a proposed action."
            if not missing else
            f"Plan does not yet cover: {', '.join(missing)}."
        ),
    }
    return {
        "plan_review": review,
        "agent_trace": _record(
            state, "Plan Critic Agent", "Check remediation coverage",
            review["message"],
            started,
            "completed" if not missing else "needs_revision",
        ),
    }


def route_after_plan_review(state: InvestigationState) -> str:
    review = state.get("plan_review", {})
    attempts = int(state.get("plan_attempts", 0))
    if review.get("missing_categories") and attempts < 2:
        return "resolution_agent"
    return "validation_agent"


def validation_node(state: InvestigationState) -> dict:
    started = perf_counter()
    result = validate_remediation_preview(
        state["datasets"], state.get("remediation", [])
    )
    review = state.get("plan_review", {})
    if review.get("missing_categories"):
        result["passed"] = False
        result["message"] = (
            "Read-only preview completed, but the plan critic found uncovered "
            f"categories: {', '.join(review['missing_categories'])}."
        )
    return {
        "validation": result,
        "agent_trace": _record(
            state, "Validation Agent", "Run read-only validation",
            result["message"], started,
            "completed" if result["passed"] else "needs_review",
        ),
    }


def memory_write_node(state: InvestigationState) -> dict:
    started = perf_counter()
    anomalies = state.get("anomalies", [])
    if not anomalies:
        return {
            "memory_write_status": "not_needed",
            "agent_trace": _record(
                state, "Memory Write Agent", "Store investigation memory",
                "No anomaly records to index.", started,
            )
        }
    try:
        count = get_incident_memory().remember_anomalies(
            anomalies, incident_id=state.get("incident_id", "unassigned")
        )
        detail = f"Indexed {count} compact anomaly summary/summaries in Qdrant."
        status = "written"
        trace_status = "completed"
    except RuntimeError as exc:
        if "disabled by configuration" in str(exc):
            detail = "Qdrant memory is disabled by configuration; no vector write was attempted."
            status = "disabled"
            trace_status = "skipped"
        else:
            detail = f"Could not write Qdrant memory ({type(exc).__name__}); incident result is still available."
            status = "degraded"
            trace_status = "degraded"
    except Exception as exc:
        detail = f"Could not write Qdrant memory ({type(exc).__name__}); incident result is still available."
        status = "degraded"
        trace_status = "degraded"
    return {
        "memory_write_status": status,
        "agent_trace": _record(
            state, "Memory Write Agent", "Store investigation memory",
            detail, started, trace_status,
        )
    }


def build_workflow():
    graph = StateGraph(InvestigationState)
    graph.add_node("detection_agent", detection_node)
    graph.add_node("memory_retrieval_agent", memory_retrieval_node)
    graph.add_node("root_cause_agent", investigation_node)
    graph.add_node("business_impact_agent", impact_node)
    graph.add_node("resolution_agent", resolution_node)
    graph.add_node("plan_review_agent", plan_review_node)
    graph.add_node("validation_agent", validation_node)
    graph.add_node("memory_write_agent", memory_write_node)

    graph.add_edge(START, "detection_agent")
    graph.add_edge("detection_agent", "memory_retrieval_agent")
    graph.add_edge("memory_retrieval_agent", "root_cause_agent")
    graph.add_edge("root_cause_agent", "business_impact_agent")
    graph.add_edge("business_impact_agent", "resolution_agent")
    graph.add_edge("resolution_agent", "plan_review_agent")
    graph.add_conditional_edges(
        "plan_review_agent",
        route_after_plan_review,
        {
            "resolution_agent": "resolution_agent",
            "validation_agent": "validation_agent",
        },
    )
    graph.add_edge("validation_agent", "memory_write_agent")
    graph.add_edge("memory_write_agent", END)
    return graph.compile()


_WORKFLOW = None


def run_agent_workflow(
    datasets: dict[str, pd.DataFrame],
    incident_id: str = "unassigned",
) -> InvestigationState:
    """Execute the stateful agent graph and return the full trace and outputs."""
    global _WORKFLOW
    if _WORKFLOW is None:
        _WORKFLOW = build_workflow()
    return _WORKFLOW.invoke({
        "datasets": datasets,
        "incident_id": incident_id,
        "agent_trace": [],
        "plan_attempts": 0,
    })
