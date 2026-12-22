# DATASLEUTH AI — Claude Code Project Instructions

## Product mission
Build an evidence-grounded financial data incident investigator. It detects data-quality anomalies, retrieves similar historical findings, proposes root-cause hypotheses, traces downstream impact, recommends reviewed remediation, and pauses for accountable human approval.

## Architecture
- Frontend: React + TypeScript + Vite in `frontend/`.
- API: FastAPI in `api.py`; preserve existing unprefixed routes and the `/api/*` aliases used by the browser.
- Orchestration: LangGraph in `datasleuth/workflow.py`. Keep workflow state typed and agent transitions observable.
- Focused reasoning: PydanticAI in `datasleuth/pydantic_reasoner.py`; tool outputs must be validated Pydantic models.
- Long-term semantic retrieval: Qdrant + FastEmbed in `datasleuth/memory.py`.
- Deterministic analysis: `datasleuth/rules.py` and `datasleuth/agents.py`.
- Relational incident store: SQLite for local use; PostgreSQL through `DATABASE_URL` for shared deployments.
- Do not introduce CrewAI alongside LangGraph without a documented architectural reason. Avoid framework duplication.

## Non-negotiable safety rules
- Use synthetic or anonymised data only. Never log or index raw customer, account, card, loan, or transaction rows.
- LLM outputs are hypotheses, never facts. Validate every cited evidence reference against the supplied catalogue.
- Never let an LLM execute SQL, issue production writes, delete data, approve itself, or bypass the human review gate.
- Generated SQL is a review snippet only. Keep remediation validation read-only.
- Keep secrets server-side. Never create a `VITE_*` variable for a provider API key.
- Keep database writes parameterized and validate input models with Pydantic.

## Engineering rules
- Make changes in small, typed, testable modules.
- Add regression tests for every bug fix or workflow behavior.
- Preserve API response contracts unless the README and frontend types are updated together.
- Use `AgentTraceStep` to make workflow actions and degraded integrations observable.
- Make external services optional and fail safely: if Groq or Qdrant is unavailable, deterministic investigation must still work.
- Qdrant stores compact anomaly summaries and identifiers, not source records.
- LangGraph controls sequence, shared state, routing, and bounded retries; PydanticAI owns the model/tool reasoning loop.
- Keep Docker and Vercel configuration synchronized with environment variables.

## Validation commands
Backend:
```bash
python -m pytest -q
```

Frontend:
```bash
npm install --prefix frontend
npm run build --prefix frontend
```

Local Docker:
```bash
docker compose config
docker compose up --build
```

## Definition of done
A change is complete only when tests pass, the React production build succeeds, API routes remain compatible, secrets are not committed, and the README explains any new operational requirements.
