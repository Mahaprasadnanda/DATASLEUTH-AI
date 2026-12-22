# Technology and engineering constraints

## Runtime stack
- Python 3.11+
- FastAPI API
- LangGraph for workflow orchestration, shared state, routing and bounded planning retries
- PydanticAI for typed LLM reasoning and tool calling
- Groq as the optional PydanticAI model provider
- Qdrant + FastEmbed for semantic incident memory
- Psycopg + PostgreSQL (Supabase-compatible) for hosted relational persistence
- SQLite for local quick-start mode
- React + TypeScript + Vite + Recharts for the UI
- Docker Compose for local API, web, PostgreSQL and Qdrant services

## Guardrails
- LangGraph owns orchestration; PydanticAI owns the focused reasoning loop. Do not add CrewAI without a written reason.
- Tools available to reasoning agents must be read-only.
- LLM outputs must use Pydantic schemas and valid evidence references.
- Qdrant payloads may contain compact anomaly summaries and identifiers only, never source records or PII.
- SQL previews are never executed.
- Remediation requires human approval.
- Never expose GROQ_API_KEY, QDRANT_API_KEY or DATABASE_URL in Vite variables.
- Keep deterministic fallback behavior when Groq or Qdrant is not configured.
