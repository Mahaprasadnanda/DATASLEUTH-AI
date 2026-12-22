"""Optional evidence-grounded Groq reasoning layer.

The deterministic checks remain authoritative. This optional component only adds
hypotheses and accepts evidence references from the exact evidence catalogue sent
to the model. It never executes SQL or changes source data.
"""
import json
import os
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError
from datasleuth.models import Anomaly, Hypothesis


def suggest_hypotheses(anomalies: list[Anomaly], logs=None) -> list[Hypothesis]:
    enabled = os.getenv("DATASLEUTH_LLM_ENABLED", "false").strip().lower() in {"1", "true", "yes"}
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not enabled or not api_key or not anomalies:
        return []

    evidence: dict[str, str] = {}
    for i, anomaly in enumerate(anomalies, start=1):
        evidence[f"E{i}"] = (
            f"{anomaly.title}: {anomaly.description} "
            f"Observed={anomaly.observed}; expected={anomaly.expected}. "
            + " ".join(anomaly.evidence)
        )
    if logs is not None and not logs.empty and "error_message" in logs.columns:
        for i, message in enumerate(logs["error_message"].fillna("").astype(str), start=1):
            if message.strip():
                evidence[f"L{i}"] = f"Pipeline log: {message[:250]}"

    prompt = {
        "task": "Suggest root-cause hypotheses for a financial data quality incident.",
        "rules": [
            "Treat every cause as a hypothesis, never as proven fact.",
            "Use only the supplied evidence references.",
            "Do not invent evidence, metrics, logs, affected systems, or business rules.",
            "Return at most three distinct hypotheses.",
            "Each hypothesis must cite one or more exact evidence_refs from the catalogue.",
            "If evidence is insufficient, return an empty hypotheses array.",
        ],
        "evidence_catalogue": evidence,
        "required_json": {
            "hypotheses": [{
                "title": "short title",
                "explanation": "careful explanation",
                "confidence": 0.0,
                "evidence_refs": ["E1"],
                "evidence_against": "what remains unknown"
            }]
        }
    }
    payload = {
        "model": os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
        "temperature": 0.1,
        "max_tokens": 900,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": "You are a cautious financial data reliability investigator. Output valid JSON only."},
            {"role": "user", "content": json.dumps(prompt, ensure_ascii=False)},
        ],
    }
    request = Request(
        "https://api.groq.com/openai/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=25) as response:
            body = json.loads(response.read().decode("utf-8"))
        content = body["choices"][0]["message"]["content"]
        result = json.loads(content)
        output: list[Hypothesis] = []
        for item in result.get("hypotheses", [])[:3]:
            refs = item.get("evidence_refs", [])
            grounded_refs = [ref for ref in refs if ref in evidence]
            if not grounded_refs:
                continue
            confidence = max(0.0, min(1.0, float(item.get("confidence", 0.5))))
            output.append(Hypothesis(
                title=str(item.get("title", "AI-suggested hypothesis"))[:120],
                explanation=str(item.get("explanation", ""))[:1000],
                confidence=confidence,
                evidence_for=[evidence[ref] for ref in grounded_refs],
                evidence_against=[str(item.get("evidence_against", "Requires engineering verification"))[:500]],
                status="ai_suggested_requires_verification",
            ))
        return output
    except (HTTPError, URLError, TimeoutError, KeyError, ValueError, TypeError, json.JSONDecodeError):
        # LLM availability must never block deterministic detection and investigation.
        return []
