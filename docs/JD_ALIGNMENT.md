# DATASLEUTH AI — AI Engineering Intern JD Alignment

This document maps the project to the capabilities in the LUMIQ AI Engineering Intern role. It distinguishes implemented runtime components from developer-tool configuration.

| JD capability | DATASLEUTH implementation | Evidence in repository |
|---|---|---|
| Autonomous multi-tool workflows | LangGraph shared-state graph with retrieval, reasoning, impact, planning, plan critic, bounded replan, validation and memory-write nodes | `datasleuth/workflow.py` |
| Agent orchestration / lifecycle | Typed state, conditional routing, execution trace and bounded planner retry | `datasleuth/workflow.py`, `datasleuth/models.py` |
| Agent framework: PydanticAI | Typed root-cause agent with a Pydantic output schema and callable evidence/Qdrant tools | `datasleuth/pydantic_reasoner.py` |
| Tool-calling | `lookup_evidence` and `search_prior_incidents` tools; outputs are constrained and evidence references are checked | `datasleuth/pydantic_reasoner.py`, `datasleuth/llm.py` |
| State management | LangGraph state carries datasets, anomalies, retrieved memory, hypotheses, plan attempts, validation, and trace | `datasleuth/workflow.py` |
| Vector database | Qdrant stores compact anomaly summaries and retrieves similar historical incidents using FastEmbed vectors | `datasleuth/memory.py` |
| Infrastructure / database | PostgreSQL-compatible incident store supports Supabase; SQLite remains for local quick start | `datasleuth/database.py` |
| Full-stack AI | React + TypeScript dashboard calls FastAPI; API returns traceable agent and business findings | `frontend/src`, `api.py` |
| Python + JavaScript/TypeScript | Python agent/backend stack and TypeScript React frontend | `datasleuth/`, `frontend/` |
| Docker | Multi-service Docker Compose stack for API, React/Nginx, PostgreSQL and Qdrant | `Dockerfile`, `frontend/Dockerfile`, `compose.yaml` |
| Claude Code | Project-specific architecture and safety instructions plus a reusable investigation skill | `CLAUDE.md`, `.claude/skills/` |
| Antigravity | Workspace agent skills in the standard `.agents/skills/` directory | `.agents/skills/` |
| Kiro | Workspace steering files describe product, technology and code structure | `.kiro/steering/` |

## Why LangGraph + PydanticAI instead of adding CrewAI too?

They serve separate responsibilities here:
- LangGraph is the top-level workflow runtime. It owns state transitions, deterministic steps, conditional routes, the bounded replan loop, and traceability.
- PydanticAI is the focused reasoning agent. It owns typed model output, tool-call validation, dependency injection, and the small evidence-retrieval loop.

Adding CrewAI as a third orchestration layer would duplicate responsibilities rather than strengthen the system.

## External services and local fallback

- Groq is optional. Without `GROQ_API_KEY`, the deterministic root-cause baseline still works.
- Qdrant may run locally through Docker or as embedded local storage; hosted deployments should use Qdrant Cloud.
- PostgreSQL can be supplied by Supabase. Use a suitable pooler connection for serverless deployments.
- The project uses synthetic data. It does not perform real production remediation.

## Interview demo narrative

1. Run an investigation from the React dashboard.
2. Show the LangGraph execution trace and plan-critic state.
3. Explain that PydanticAI can call evidence lookup and Qdrant retrieval tools before returning a typed hypothesis schema.
4. Show a similar historical anomaly retrieved from Qdrant.
5. Trace an affected financial data asset to downstream reports/models.
6. Inspect the safe SQL preview, run the read-only validation, and record human approval.
7. Disable Groq or Qdrant and demonstrate that the deterministic path still completes.
