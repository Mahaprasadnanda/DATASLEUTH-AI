# DATASLEUTH AI — Shared Agent Instructions

This file is the repository-wide source of truth for coding agents, including Antigravity and Kiro.

## Mission
Build a dependable financial data investigation system: detect, investigate, explain, assess impact, recommend, validate, and request human approval.

## System boundaries
- React + TypeScript + Vite: `frontend/`.
- FastAPI: `api.py`. Maintain both local routes and `/api/*` aliases.
- LangGraph: orchestrates typed shared state, deterministic nodes, specialist-agent calls, routing, and bounded retries.
- PydanticAI: performs typed LLM reasoning and read-only tool calls.
- Qdrant + FastEmbed: semantic memory of compact anomaly findings.
- PostgreSQL/Supabase: durable incident history. SQLite is local-only or ephemeral demo fallback.
- Docker Compose: local reproducible integration environment.

## Safety invariants
1. Only synthetic/anonymised data is permitted in fixtures, logs, prompts, and vector memory.
2. No raw banking/customer rows may be sent to an LLM or indexed in Qdrant.
3. An LLM hypothesis must cite references from the current evidence catalogue. Invalid references are rejected.
4. Tool calls are read-only. Do not add arbitrary SQL execution or shell execution to the runtime agents.
5. Human approval is mandatory for any future real-world remediation integration.
6. Do not execute the SQL snippets shown by the UI.
7. Keep Groq, Qdrant, and hosted Postgres optional in local development; deterministic tests must work offline.

## Implementation standards
- Keep LangGraph state and outputs typed.
- Every meaningful agent transition should append an `AgentTraceStep`.
- Prefer explicit tool schemas and Pydantic validation over free-form JSON.
- Add tests for both successful and degraded external-service paths.
- Avoid adding multiple orchestration frameworks for the same responsibility.
- Update frontend TypeScript types whenever the Incident API contract changes.
- Never expose server secrets through frontend build variables.

## Required checks
- `python -m pytest -q`
- `npm run build --prefix frontend`
- `docker compose config` when container files change
