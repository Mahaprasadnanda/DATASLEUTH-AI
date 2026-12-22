---
name: safe-agent-feature
description: Plan, implement, test, and document a new DATASLEUTH multi-agent capability with typed tools, state transitions, safety gates, and UI traceability.
---

# Safe agent feature delivery

Use this skill when changing agent orchestration, adding a tool, changing shared workflow state, or introducing a new model provider.

## Plan
1. Identify which responsibility owns the change: LangGraph orchestration, PydanticAI reasoning, Qdrant retrieval, deterministic analysis, API, or frontend.
2. Avoid adding a second library for a responsibility already owned by an existing component.
3. Define input/output Pydantic models and the expected trace event before implementation.
4. Identify offline and degraded-service behavior.

## Implement
1. Keep LangGraph responsible for state, routing, retries, and node sequencing.
2. Keep PydanticAI tools narrowly scoped and read-only. Return typed output models.
3. Use Qdrant only for compact, non-sensitive anomaly summaries and retrieval metadata.
4. Validate all model-supplied references and IDs against authoritative records.
5. Ensure failures in optional providers fall back to deterministic results.
6. Update FastAPI response models and React TypeScript types together.
7. Add a human gate before any future external side effect.

## Verify
Run:
- `python -m pytest -q`
- `npm run build --prefix frontend`
- `docker compose config` when deployment files change.

Add regression tests for the success path, unavailable provider path, invalid model output, and any bounded retry/routing behavior.

## Document
Update README architecture, environment variables, API behavior, and limitations. Never claim a service is integrated unless code actually invokes it.
