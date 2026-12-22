# Repository structure and conventions

- `api.py`: FastAPI app; preserve local routes and `/api/*` aliases.
- `config.py`: all environment-backed settings.
- `datasleuth/models.py`: Pydantic domain models and agent trace types.
- `datasleuth/rules.py`: deterministic data checks.
- `datasleuth/agents.py`: deterministic investigator, impact mapper and resolution planner.
- `datasleuth/pydantic_reasoner.py`: typed PydanticAI agent and narrow tools.
- `datasleuth/llm.py`: adapter and evidence-reference validation.
- `datasleuth/memory.py`: Qdrant incident-memory interface.
- `datasleuth/workflow.py`: LangGraph state, nodes, routing and bounded review loop.
- `datasleuth/pipeline.py`: dataset loading and incident assembly.
- `datasleuth/database.py`: SQLite/PostgreSQL incident persistence.
- `frontend/src/api.ts`: typed HTTP client.
- `frontend/src/types.ts`: frontend API contracts.
- `frontend/src/App.tsx`: dashboard and incident views.
- `tests/`: offline deterministic unit and workflow tests.
- `.agents/skills/`: Antigravity workspace skills.
- `.kiro/steering/`: Kiro project steering documents.
- `.claude/skills/`: Claude Code reusable skills.

Use type annotations, small modules, explicit error handling, stable API contracts, and tests for degraded integration paths.
