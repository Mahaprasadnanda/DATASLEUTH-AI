"""Optional PydanticAI adapter for evidence-grounded root-cause suggestions."""
from __future__ import annotations

from dataclasses import dataclass
import json
import logging
import os

from pydantic_ai import ModelSettings

from datasleuth.memory import QdrantIncidentMemory, get_incident_memory
from datasleuth.models import Anomaly, Hypothesis
from datasleuth.pydantic_reasoner import InvestigationDependencies, get_root_cause_agent

logger = logging.getLogger(__name__)


@dataclass
class ReasoningOutcome:
    hypotheses: list[Hypothesis]
    status: str
    detail: str


def reasoning_configuration() -> dict[str, str | bool]:
    """Return non-secret provider configuration for health diagnostics."""
    enabled = os.getenv("DATASLEUTH_LLM_ENABLED", "false").strip().lower() in {
        "1", "true", "yes"
    }
    key_present = bool(os.getenv("GROQ_API_KEY", "").strip())
    model_name = os.getenv(
        "DATASLEUTH_REASONER_MODEL",
        f"groq:{os.getenv('GROQ_MODEL', 'llama-3.3-70b-versatile')}",
    )
    if not enabled:
        status = "disabled"
        detail = "PydanticAI reasoning is disabled by configuration."
    elif not key_present:
        status = "missing_api_key"
        detail = "DATASLEUTH_LLM_ENABLED is true, but GROQ_API_KEY is not set."
    else:
        status = "configured"
        detail = "Groq credentials are present; a live model call verifies the key."
    return {
        "enabled": enabled,
        "api_key_present": key_present,
        "model": model_name,
        "status": status,
        "detail": detail,
    }


def build_evidence_catalogue(anomalies: list[Anomaly], logs=None) -> dict[str, str]:
    """Give each measured signal a stable reference within this model run."""
    evidence: dict[str, str] = {}
    for index, anomaly in enumerate(anomalies, start=1):
        evidence[f"E{index}"] = (
            f"{anomaly.title}: {anomaly.description} "
            f"Observed={anomaly.observed}; expected={anomaly.expected}. "
            + " ".join(anomaly.evidence)
        )
    if logs is not None and not logs.empty and "error_message" in logs.columns:
        for index, message in enumerate(logs["error_message"].fillna("").astype(str), start=1):
            if message.strip():
                evidence[f"L{index}"] = f"Pipeline log: {message[:250]}"
    return evidence


def suggest_hypotheses_with_status(
    anomalies: list[Anomaly],
    logs=None,
    similar_incidents: list[dict] | None = None,
    memory: QdrantIncidentMemory | None = None,
) -> ReasoningOutcome:
    """Call PydanticAI when enabled; preserve deterministic fallbacks and report status."""
    configuration = reasoning_configuration()
    if not configuration["enabled"]:
        return ReasoningOutcome([], "disabled", str(configuration["detail"]))
    if not configuration["api_key_present"]:
        return ReasoningOutcome([], "missing_api_key", str(configuration["detail"]))
    if not anomalies:
        return ReasoningOutcome([], "not_needed", "No anomalies were available for LLM reasoning.")

    catalogue = build_evidence_catalogue(anomalies, logs)
    if not catalogue:
        return ReasoningOutcome([], "no_evidence", "No evidence catalogue was available.")

    selected_memory = memory
    if selected_memory is None:
        try:
            selected_memory = get_incident_memory()
        except Exception as exc:
            logger.warning("Qdrant memory unavailable to PydanticAI: %s", type(exc).__name__)

    payload = {
        "task": "Investigate this financial data quality incident and rank plausible causes.",
        "observed_signals": [
            {"reference": ref, "summary": text} for ref, text in catalogue.items()
        ],
        "retrieved_prior_incidents": similar_incidents or [],
        "constraints": [
            "Every suggested hypothesis must cite valid evidence references.",
            "State uncertainty and missing checks explicitly.",
            "Never infer a customer's identity or financial status.",
            "Do not recommend production writes or destructive corrections.",
        ],
    }

    try:
        model_name = str(configuration["model"])
        agent = get_root_cause_agent(model_name)
        result = agent.run_sync(
            json.dumps(payload, ensure_ascii=False),
            deps=InvestigationDependencies(
                evidence_catalogue=catalogue,
                memory=selected_memory,
            ),
            model_settings=ModelSettings(temperature=0.1),
        )
        output: list[Hypothesis] = []
        for item in result.output.hypotheses:
            valid_refs = [ref for ref in item.evidence_refs if ref in catalogue]
            if not valid_refs:
                continue
            output.append(Hypothesis(
                title=item.title,
                explanation=item.explanation,
                confidence=item.confidence,
                evidence_for=[catalogue[ref] for ref in valid_refs],
                evidence_against=item.unknowns or ["Requires engineering verification."],
                status="pydantic_ai_suggested_requires_verification",
            ))

        tool_names: set[str] = set()
        try:
            for message in result.all_messages():
                for part in getattr(message, "parts", []):
                    tool_name = getattr(part, "tool_name", None)
                    if tool_name:
                        tool_names.add(str(tool_name))
        except Exception:
            # Tool-call telemetry is best-effort; structured output remains validated.
            pass
        tool_summary = ", ".join(sorted(tool_names)) if tool_names else "no tools reported"
        status = "active" if output else "completed_no_hypotheses"
        detail = (
            f"Groq returned {len(output)} evidence-validated hypothesis/hypotheses; "
            f"tool calls: {tool_summary}."
        )
        return ReasoningOutcome(output[:3], status, detail)
    except Exception as exc:
        logger.exception("PydanticAI root-cause reasoning failed; using deterministic findings.")
        return ReasoningOutcome(
            [],
            "degraded",
            f"Groq/PydanticAI call failed ({type(exc).__name__}); deterministic hypotheses retained.",
        )


def suggest_hypotheses(
    anomalies: list[Anomaly],
    logs=None,
    similar_incidents: list[dict] | None = None,
    memory: QdrantIncidentMemory | None = None,
) -> list[Hypothesis]:
    """Compatibility wrapper returning only suggestions."""
    return suggest_hypotheses_with_status(
        anomalies, logs, similar_incidents=similar_incidents, memory=memory
    ).hypotheses
