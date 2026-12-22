"""Optional PydanticAI adapter for evidence-grounded root-cause suggestions."""
from __future__ import annotations

import logging
import os
import json

from datasleuth.memory import QdrantIncidentMemory, get_incident_memory
from datasleuth.models import Anomaly, Hypothesis
from datasleuth.pydantic_reasoner import (
    InvestigationDependencies,
    get_root_cause_agent,
)
from pydantic_ai import ModelSettings

logger = logging.getLogger(__name__)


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


def suggest_hypotheses(
    anomalies: list[Anomaly],
    logs=None,
    similar_incidents: list[dict] | None = None,
    memory: QdrantIncidentMemory | None = None,
) -> list[Hypothesis]:
    """Run the tool-using PydanticAI investigator when Groq is configured.

    Deterministic investigation remains the fallback and source of measured facts.
    """
    enabled = os.getenv("DATASLEUTH_LLM_ENABLED", "false").strip().lower() in {
        "1", "true", "yes"
    }
    if not enabled or not os.getenv("GROQ_API_KEY", "").strip() or not anomalies:
        return []

    catalogue = build_evidence_catalogue(anomalies, logs)
    if not catalogue:
        return []

    selected_memory = memory
    if selected_memory is None:
        try:
            selected_memory = get_incident_memory()
        except Exception as exc:
            logger.warning("Qdrant memory unavailable; reasoning without retrieval: %s", exc)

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
        model_name = os.getenv(
            "DATASLEUTH_REASONER_MODEL",
            f"groq:{os.getenv('GROQ_MODEL', 'llama-3.3-70b-versatile')}",
        )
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
        return output[:3]
    except Exception:
        logger.exception("PydanticAI root-cause reasoning failed; using deterministic findings.")
        return []
