# DATASLEUTH AI

### Autonomous Financial Data Investigation & Resolution Agent

**Detect. Investigate. Explain. Resolve.**

DATASLEUTH AI is a full-stack, agentic financial data reliability platform. It detects data-quality incidents, retrieves similar historical findings, investigates probable causes, maps downstream impact, creates a remediation plan, validates coverage, and records a human approval decision.

It is designed as a portfolio-grade prototype for financial data engineering teams in banking, lending, insurance, and analytics environments.

> **Safety:** The default datasets are synthetic. DATASLEUTH does not connect to production banking systems, execute generated SQL, make credit decisions, or process real customer records. All proposed remediation remains subject to human review.

---

## Why DATASLEUTH?

A bank's daily data pipelines may combine transaction processors, digital channels, customer platforms, loan systems, and partner feeds. A partial ingestion, schema drift, duplicate delivery, or missing field can affect curated tables, reports, dashboards, and ML features.

A basic monitoring rule can tell an engineer that a metric is unusual. DATASLEUTH is designed to help answer the next questions:

- What exactly changed, and which measurements prove it?
- Have similar anomalies appeared before?
- Which source or pipeline is a plausible cause?
- Which downstream data products, dashboards, and models may be affected?
- Does the proposed response cover every detected quality issue?
- What should a human reviewer approve before any real remediation?

The project deliberately separates measured facts from model-generated hypotheses.

## Architecture

```text
                   React + TypeScript UI
                            |
                      FastAPI REST API
                            |
                   LangGraph Orchestrator
                            |
    +-----------------------+-----------------------+
    |                       |                       |
    v                       v                       v
Detection Agent     Qdrant Memory Agent     PydanticAI Reasoner
    |                 FastEmbed vectors      + read-only tools
    |                       |                       |
    +-----------------------+-----------------------+
                            |
                            v
                  Business Impact Agent
                            |
                            v
                    Resolution Agent
                            |
                            v
                     Plan Critic Agent
                      |          |
               re-plan (max 1)   |
                      +----------+
                            |
                            v
                    Validation Agent
                      (read-only)
                            |
                            v
                    Qdrant Memory Write
                            |
                            v
             Incident Store + Human Approval
                  PostgreSQL / SQLite
```

### Why two agent frameworks?

DATASLEUTH uses **LangGraph and PydanticAI for different responsibilities**, rather than adding multiple frameworks that do the same job.

- **LangGraph is the workflow runtime.** It owns shared state, agent sequencing, deterministic nodes, conditional routing, a bounded remediation re-plan loop, and an execution trace.
- **PydanticAI is the focused reasoning agent.** It owns typed LLM output, tool calling, dependency injection, and output validation for root-cause hypotheses.
- **Qdrant is the long-term semantic memory.** It stores compact anomaly summaries and retrieves similar historical findings using FastEmbed.
- **FastAPI exposes the workflow** to the React application and external clients.

LangGraph is designed for stateful orchestration, persistence, and human-in-the-loop workflows. PydanticAI provides typed agents, function tools, and validated structured output. See the official [LangGraph overview](https://docs.langchain.com/oss/python/langgraph/overview), [PydanticAI agents](https://pydantic.dev/docs/ai/core-concepts/agent/), and [PydanticAI function tools](https://pydantic.dev/docs/ai/tools-toolsets/tools/).

## Agent responsibilities

| Agent | Framework / logic | Responsibility |
|---|---|---|
| Detection Agent | Deterministic Python + Pandas | Schema, completeness, uniqueness, validity, and volume checks |
| Memory Retrieval Agent | Qdrant + FastEmbed | Retrieve semantically similar historical anomaly summaries |
| Root-Cause Agent | PydanticAI + Groq | Call read-only evidence and memory tools; return validated hypotheses |
| Business-Impact Agent | Deterministic graph traversal | Trace affected downstream tables, dashboards, and model features |
| Resolution Agent | Deterministic planner | Recommend safe actions and SQL review snippets |
| Plan Critic Agent | Deterministic quality gate | Check that every anomaly category is covered; request one bounded re-plan if needed |
| Validation Agent | Read-only Python checks | Compare input snapshots without modifying source data |
| Memory Write Agent | Qdrant | Store compact anomaly summaries for future retrieval |

### Tool-calling loop

The PydanticAI investigator exposes two narrow tools:

1. `lookup_evidence(evidence_refs)` — retrieves exact evidence items from the current incident's evidence catalogue.
2. `search_prior_incidents(query)` — searches Qdrant for analogous historical findings.

Every model-proposed hypothesis must cite one or more references in the current evidence catalogue. References not present in that catalogue are discarded. The LLM cannot execute SQL, update data, approve a remediation, or bypass the workflow's plan review.

### State management

The LangGraph shared state carries:

- Incident ID and loaded datasets
- Detected anomaly objects
- Similar historical findings from Qdrant
- Root-cause hypotheses
- Downstream impact assets
- Proposed remediation actions
- Plan-review results and re-plan count
- Read-only validation output
- A typed `AgentTraceStep` for each significant workflow transition

The trace is returned with the incident and displayed in the React dashboard.

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | React, TypeScript, Vite |
| Dashboard charts | Recharts |
| API | Python, FastAPI, Pydantic |
| Workflow orchestration | LangGraph |
| Typed reasoning / tools | PydanticAI |
| LLM provider | Groq (optional) |
| Vector database | Qdrant |
| Embeddings | FastEmbed |
| Data analysis | Pandas, NumPy |
| Local persistence | SQLite |
| Hosted relational persistence | PostgreSQL (Supabase-compatible) |
| Containers | Docker, Docker Compose |
| Testing | Pytest + TypeScript/Vite production build |
| CI | GitHub Actions |
| Deployment | Vercel Services (React + FastAPI) |

---

## Repository structure

```text
DATASLEUTH-AI/
├── api.py
├── config.py
├── requirements.txt
├── pyproject.toml
├── Dockerfile
├── compose.yaml
├── vercel.json
├── CLAUDE.md
├── AGENTS.md
├── .env.example
├── .github/workflows/tests.yml
├── .agents/
│   └── skills/
│       ├── financial-incident-investigation/SKILL.md
│       └── safe-agent-feature/SKILL.md
├── .claude/
│   └── skills/investigate-financial-incident/SKILL.md
├── .kiro/
│   └── steering/
│       ├── product.md
│       ├── tech.md
│       └── structure.md
├── frontend/
│   ├── Dockerfile
│   ├── nginx.conf
│   ├── package.json
│   └── src/
│       ├── App.tsx
│       ├── api.ts
│       ├── types.ts
│       ├── main.tsx
│       └── styles.css
├── datasleuth/
│   ├── agents.py
│   ├── database.py
│   ├── demo_data.py
│   ├── llm.py
│   ├── memory.py
│   ├── models.py
│   ├── pipeline.py
│   ├── pydantic_reasoner.py
│   ├── rules.py
│   └── workflow.py
├── data/
│   └── README.md
├── docs/
│   └── JD_ALIGNMENT.md
└── tests/
    ├── test_agents.py
    ├── test_api.py
    ├── test_memory.py
    ├── test_pipeline.py
    ├── test_pydantic_reasoner.py
    ├── test_rules.py
    └── test_workflow.py
```

---

## Quick start — Windows PowerShell

### 1. Clone the repository

```powershell
git clone https://github.com/Mahaprasadnanda/DATASLEUTH-AI.git
cd DATASLEUTH-AI
```

### 2. Create a Python environment

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

If PowerShell blocks activation, run this in the same terminal:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### 3. Start the FastAPI backend

Terminal 1:

```powershell
.\.venv\Scripts\Activate.ps1
uvicorn api:app --reload --port 8000
```

- API: http://127.0.0.1:8000
- Swagger docs: http://127.0.0.1:8000/docs
- Health: http://127.0.0.1:8000/health

### 4. Start the React frontend

Terminal 2:

```powershell
cd frontend
npm install
Copy-Item .env.example .env.local
npm run dev
```

Open http://localhost:5173. Vite proxies `/api/*` to the local FastAPI server.

### 5. Generate synthetic data

The backend creates the five demo CSVs under `data/demo/` the first time an investigation is run. You can also generate them explicitly:

```powershell
python -m datasleuth.demo_data
```

### 6. Run tests and build

From the repository root:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pytest -q
npm install --prefix frontend
npm run build --prefix frontend
```

The automated test suite disables Qdrant integration for offline reproducibility. Qdrant behavior is tested with a mock client; the hosted/local vector service is configured separately.

---

## Run the full stack with Docker Compose

Docker Compose starts the frontend, API, PostgreSQL, and Qdrant together. This is the easiest way to demonstrate all services locally.

### 1. Configure environment

```powershell
Copy-Item .env.example .env
```

Keep `DATASLEUTH_QDRANT_ENABLED=true`. To enable LLM-based suggestions, add a Groq key to `.env`:

```dotenv
DATASLEUTH_LLM_ENABLED=true
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=llama-3.3-70b-versatile
DATASLEUTH_REASONER_MODEL=groq:llama-3.3-70b-versatile
```

The application works without Groq; the deterministic investigator remains available.

### 2. Build and run

```powershell
docker compose up --build
```

Open:

| Service | URL |
|---|---|
| React dashboard | http://localhost:3000 |
| FastAPI Swagger | http://localhost:8000/docs |
| FastAPI health | http://localhost:8000/health |
| Qdrant dashboard | http://localhost:6333/dashboard |
| PostgreSQL | localhost:5432 |

Docker Compose uses named volumes for PostgreSQL, Qdrant, demo data, and the FastEmbed model cache. The local Qdrant port is bound to localhost only; do not expose an unauthenticated Qdrant instance to an untrusted network.

Stop the stack:

```powershell
docker compose down
```

Remove local container data only when you deliberately want to reset the demo:

```powershell
docker compose down -v
```

---

## Optional LLM setup — Groq through PydanticAI

PydanticAI is the typed reasoning layer. The current Groq configuration is:

```dotenv
DATASLEUTH_LLM_ENABLED=true
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=llama-3.3-70b-versatile
DATASLEUTH_REASONER_MODEL=groq:llama-3.3-70b-versatile
```

Get a key from [Groq Console](https://console.groq.com/keys).

When enabled, the PydanticAI investigator can call the evidence lookup and Qdrant memory tools before producing a structured `RootCauseAnalysis`. Its hypotheses are additive to the deterministic investigator. If Groq is unavailable, the deterministic path completes.

Never add provider credentials to source code, Git history, frontend environment variables, or screenshots.

---

## Qdrant semantic memory

DATASLEUTH uses Qdrant and FastEmbed to store and retrieve compact anomaly summaries.

### Local development

- With Docker Compose, the API connects to `http://qdrant:6333`.
- Without Docker, the Qdrant client uses embedded local storage at `.qdrant/`.
- FastEmbed downloads its embedding model on first use and caches it under the configured cache directory.

Configuration:

```dotenv
DATASLEUTH_QDRANT_ENABLED=true
QDRANT_URL=
QDRANT_API_KEY=
QDRANT_PATH=.qdrant
QDRANT_COLLECTION=datasleuth_incident_memory
```

### Hosted deployment

Create a Qdrant Cloud cluster and configure:

- `DATASLEUTH_QDRANT_ENABLED=true`
- `QDRANT_URL=https://your-cluster-endpoint`
- `QDRANT_API_KEY=your_qdrant_api_key`
- `QDRANT_COLLECTION=datasleuth_incident_memory`

Qdrant stores only compact anomaly evidence summaries and incident identifiers—not transaction rows, customer records, account identifiers, or raw CSV content.

See [Qdrant's official quick start](https://qdrant.tech/documentation/quick_start/) and [FastEmbed integration](https://qdrant.github.io/fastembed/).

---

## PostgreSQL and Supabase

Local quick-start mode uses SQLite. For a multi-instance hosted deployment, configure a managed PostgreSQL database, such as Supabase:

```dotenv
DATABASE_URL=postgresql://...
```

The backend uses Psycopg and automatically selects PostgreSQL when `DATABASE_URL` is a `postgres://` or `postgresql://` URL.

For serverless functions, use a suitable Supabase pooler connection string (transaction mode is intended for serverless/edge clients). Keep the database password private and enable SSL. See [Supabase's PostgreSQL connection guide](https://supabase.com/docs/guides/database/connecting-to-postgres).

SQLite files on Vercel's function filesystem are ephemeral. Do not rely on them for cross-instance or durable incident history.

---

## Deploy React + FastAPI on Vercel

The repository includes a `vercel.json` that defines two Vercel Services:

- `frontend`: Vite/React, rooted at `frontend/`
- `backend`: FastAPI, rooted at the repository root with entry point `api:app`

Requests under `/api/*` route to FastAPI; all other paths route to React. The backend exposes the same unprefixed routes for local development and matching `/api/*` aliases for the browser.

Vercel Services are currently in Beta and support separate frontend/backend services under one project and deployment URL. See [Vercel Services](https://vercel.com/docs/services) and [service routing](https://vercel.com/docs/services/routing).

### Deployment steps

1. Open [Vercel New Project](https://vercel.com/new).
2. Import `Mahaprasadnanda/DATASLEUTH-AI`.
3. Keep the repository root as the project root.
4. Select the **Services** framework preset if it is not detected automatically.
5. Keep the committed `vercel.json` service and rewrite configuration.
6. Add the environment variables below to the appropriate Production/Preview environments.
7. Deploy, then verify `/api/health` and `/docs`.

### Vercel environment variables

| Variable | Example | Purpose |
|---|---|---|
| `VITE_API_BASE_URL` | `/api` | Same-origin API path used by React |
| `DATABASE_URL` | Supabase PostgreSQL connection string | Durable incident and approval history |
| `DATASLEUTH_LLM_ENABLED` | `true` | Enable PydanticAI + Groq reasoning |
| `GROQ_API_KEY` | Private secret | Groq authentication |
| `GROQ_MODEL` | `llama-3.3-70b-versatile` | Groq model name |
| `DATASLEUTH_REASONER_MODEL` | `groq:llama-3.3-70b-versatile` | PydanticAI model registry string |
| `DATASLEUTH_QDRANT_ENABLED` | `true` | Enable Qdrant memory |
| `QDRANT_URL` | Qdrant Cloud endpoint | Remote vector database |
| `QDRANT_API_KEY` | Private secret | Qdrant authentication |
| `QDRANT_COLLECTION` | `datasleuth_incident_memory` | Vector collection |
| `DATASLEUTH_DATA_DIR` | `/tmp/datasleuth-demo` | Temporary synthetic input directory |

**Never prefix secrets with `VITE_`.** Vite-prefixed variables are embedded in browser-delivered frontend code. Keep Groq, Qdrant, and database credentials server-side.

If Qdrant is not configured in Vercel, vector memory defaults to disabled rather than silently relying on ephemeral local storage. If Groq is not configured, deterministic investigation remains available.

### Post-deployment checks

| URL | Expected result |
|---|---|
| `https://your-domain.vercel.app/` | React dashboard |
| `https://your-domain.vercel.app/api/health` | `{"status":"healthy"}` |
| `https://your-domain.vercel.app/docs` | FastAPI Swagger docs |

Run an investigation from the dashboard. Confirm the agent trace, anomaly findings, similar incident retrieval, root-cause evidence, downstream lineage, plan review, validation, and human approval.

---

## API reference

The existing unprefixed FastAPI routes remain available locally. Matching `/api` aliases are used by the React/Vercel frontend.

| Method | Local route | React/Vercel route | Description |
|---|---|---|---|
| GET | `/health` | `/api/health` | Health check |
| POST | `/investigations/run` | `/api/investigations/run` | Run and persist an investigation |
| GET | `/incidents` | `/api/incidents` | List saved incidents |
| GET | `/incidents/{id}` | `/api/incidents/{id}` | Retrieve one incident |
| POST | `/incidents/{id}/validate` | `/api/incidents/{id}/validate` | Run read-only validation |
| POST | `/incidents/{id}/approve` | `/api/incidents/{id}/approve` | Record human approval |

Example:

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/investigations/run
```

---

## Example incident walkthrough

The generated synthetic data includes duplicate transaction identifiers, missing transaction amounts, negative amounts that require business interpretation, and a reduced latest batch. Pipeline metadata includes a schema-mapping warning.

A typical dashboard run demonstrates:

1. Data-quality detection and anomaly severity.
2. Qdrant retrieval of similar past anomaly summaries.
3. PydanticAI root-cause suggestions with evidence references and unknowns.
4. Business impact through downstream asset lineage.
5. A remediation plan whose category coverage is checked by the Plan Critic Agent.
6. A read-only validation preview.
7. A human approval record. No SQL is executed.

Screenshots added to the repository should be genuine screenshots of the deployed application using synthetic data.

---

## Developer agent tooling

The project includes repository-native guidance for the agentic developer tools listed in the LUMIQ role.

### Claude Code
- `CLAUDE.md`: codebase map, architecture, conventions, safety invariants, and validation commands.
- `.claude/skills/investigate-financial-incident/SKILL.md`: reusable workflow for incident investigation.

### Google Antigravity
- `AGENTS.md`: shared project constraints.
- `.agents/skills/`: workspace skills using the Agent Skills `SKILL.md` format.

### Kiro
- `.kiro/steering/product.md`: product mission and principles.
- `.kiro/steering/tech.md`: stack and engineering constraints.
- `.kiro/steering/structure.md`: repository conventions and file responsibilities.

These files make the repository ready to use with these coding agents; the developer can open the repo in the relevant tool and invoke its skills/steering. They are developer-side workflows, not runtime dependencies of the deployed application. See [Developer Agent Workflows](docs/DEVELOPER_AGENT_WORKFLOWS.md) for concrete tasks to complete with each tool and the evidence to save for a portfolio.

---

## JD alignment

See [docs/JD_ALIGNMENT.md](docs/JD_ALIGNMENT.md) for a requirement-by-requirement mapping to the AI Engineering Intern role.

The project demonstrates Python, JavaScript/TypeScript, LangGraph, PydanticAI, tool calling, shared workflow state, Qdrant, Supabase-compatible PostgreSQL, Docker, and full-stack integration. It also includes Claude Code, Antigravity, and Kiro project configuration.

## Tests and CI

GitHub Actions runs:
- Python unit and integration tests with `python -m pytest -q`
- React TypeScript compilation and Vite production build with `npm run build --prefix frontend`
- Backend and frontend Docker image builds

Qdrant and Groq are external/optional dependencies. CI tests their interfaces with deterministic fixtures and does not require API credentials or download embedding models.

---

## Safety and limitations

- All bundled records are synthetic.
- Confidence scores are heuristic match-strength values, not calibrated probabilities.
- Similarity retrieval is contextual assistance, not proof of causation.
- Anomaly signal counts may overlap and are not unique customer/transaction counts.
- SQL snippets are review artifacts and are not executed.
- The demo does not provide authentication, authorization, regulatory certification, or production-grade change management.
- Production use would require security review, role-based access, immutable audit logs, real data contracts, source-system adapters, privacy controls, observability, and tested rollback procedures.

## License

MIT. See [LICENSE](LICENSE).
