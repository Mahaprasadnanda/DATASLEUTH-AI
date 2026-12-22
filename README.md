# DATASLEUTH AI

### Autonomous Financial Data Investigation & Resolution Agent

**Detect. Investigate. Explain. Resolve.**

[![Tests and builds](https://github.com/Mahaprasadnanda/DATASLEUTH-AI/actions/workflows/tests.yml/badge.svg)](https://github.com/Mahaprasadnanda/DATASLEUTH-AI/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![React](https://img.shields.io/badge/React-TypeScript-61DAFB?logo=react&logoColor=black)
![LangGraph](https://img.shields.io/badge/Orchestration-LangGraph-1C3C3C)
![PydanticAI](https://img.shields.io/badge/Reasoning-PydanticAI-E92063)
![Qdrant](https://img.shields.io/badge/Memory-Qdrant-DC244C)

DATASLEUTH AI is a full-stack agentic data-reliability platform for investigating financial data incidents. It detects quality anomalies, searches for similar historical findings, investigates likely causes, maps downstream impact, builds and reviews a remediation plan, and records a human approval decision.

The project is designed as an end-to-end engineering portfolio demonstration for financial data, analytics, and platform-engineering teams.

> **Demo and safety boundary:** The bundled datasets are synthetic. DATASLEUTH does not connect to production banking systems, execute generated SQL, make credit decisions, or process real customer records. Root-cause explanations are hypotheses—not confirmed facts—and remediation remains a human-reviewed recommendation.

---

## At a glance

| Capability | Implementation |
|---|---|
| Full-stack product | React + TypeScript + FastAPI |
| Workflow orchestration | LangGraph with typed shared state and conditional routing |
| Structured AI reasoning | PydanticAI with a validated Pydantic output model |
| Tool calling | Evidence lookup and prior-incident retrieval tools |
| Long-term semantic memory | Qdrant + FastEmbed |
| Deterministic data checks | Pandas + configurable quality thresholds |
| Business-impact analysis | Data-lineage graph traversal |
| Planning feedback | Plan Critic Agent and one bounded re-planning attempt |
| Review and audit | Read-only validation and human approval record |
| Relational persistence | SQLite locally; PostgreSQL for hosted deployments |
| Local infrastructure | Docker Compose |
| Developer-agent guidance | Claude Code, Antigravity, and Kiro workspace files |
| Deployment configuration | Vercel Services for React + FastAPI |

## The problem DATASLEUTH addresses

Financial data pipelines combine transaction systems, digital channels, customer platforms, lending systems, and partner feeds. A partial ingestion, schema drift, duplicate delivery, or missing field can flow into curated tables, dashboards, regulatory reports, and machine-learning features.

A monitoring alert tells an engineer that something looks unusual. The harder work begins afterwards:

- What changed, and which measurements prove it?
- Have similar incidents appeared before?
- Which source or pipeline is a plausible cause?
- Which downstream data assets may be affected?
- Does the proposed response cover every detected issue?
- What should an engineer review before any corrective action?

DATASLEUTH turns these questions into a repeatable, evidence-led investigation workflow.

---

## System architecture

```text
                React + TypeScript Dashboard
                           |
                      FastAPI REST API
                           |
                  LangGraph Orchestrator
                           |
       +-------------------+--------------------+
       |                   |                    |
       v                   v                    v
 Detection Agent   Memory Retrieval Agent   Root-Cause Agent
 Pandas rules       Qdrant + FastEmbed       PydanticAI + Groq
       |                   |                 Read-only tools
       +-------------------+--------------------+
                           |
                           v
                 Business-Impact Agent
                  Lineage graph traversal
                           |
                           v
                   Resolution Agent
                  Remediation suggestions
                           |
                           v
                    Plan Critic Agent
                  Category-coverage review
                     /           \
              Re-plan once       Pass
                     \           /
                           |
                           v
                   Validation Agent
                    Read-only preview
                           |
                           v
                   Memory Write Agent
                       Qdrant
                           |
                           v
                Incident Store + Review
                SQLite / PostgreSQL
```

### Why LangGraph + PydanticAI?

DATASLEUTH intentionally gives the two frameworks separate responsibilities instead of adding multiple orchestration libraries that duplicate one another.

**LangGraph — workflow control**

- Owns the shared investigation state.
- Connects deterministic analysis and specialist-agent nodes.
- Controls conditional routing and the bounded remediation re-plan loop.
- Records a typed execution trace for the dashboard.
- Keeps the workflow sequence inspectable and testable.

**PydanticAI — focused reasoning**

- Runs the optional LLM-powered root-cause investigator.
- Uses a Pydantic output schema for structured results.
- Exposes narrowly scoped, read-only tools.
- Validates model output before it is mapped into DATASLEUTH domain objects.
- Falls back to deterministic hypotheses when the provider is disabled or unavailable.

**Qdrant — semantic incident memory**

- Stores compact anomaly summaries and identifiers.
- Retrieves similar historical findings for a new incident.
- Uses FastEmbed for text embeddings.
- Does not store raw transaction rows, customer profiles, account details, or source CSVs.

This separation keeps workflow orchestration, LLM reasoning, and retrieval independently testable.

---

## Agent workflow

| Agent / node | Responsibility | Output |
|---|---|---|
| Detection Agent | Checks required columns, null rates, duplicate identifiers, negative values, and batch-volume drops | Typed anomaly records and severity |
| Memory Retrieval Agent | Searches Qdrant for similar historical anomaly summaries | Ranked prior findings |
| Root-Cause Agent | Runs deterministic hypotheses and optionally invokes PydanticAI tools | Evidence-referenced hypotheses and unknowns |
| Business-Impact Agent | Traverses the asset-lineage graph from affected source datasets | Downstream tables, dashboards, and model features |
| Resolution Agent | Proposes category-aware engineering responses | Remediation actions and SQL review snippets |
| Plan Critic Agent | Checks whether each detected anomaly category is covered by the plan | Coverage report and re-plan decision |
| Validation Agent | Compares read-only data snapshots | Validation result |
| Memory Write Agent | Stores compact anomaly summaries | Searchable incident memory |

### Stateful orchestration and bounded re-planning

The LangGraph state carries the incident ID, loaded datasets, anomalies, retrieved findings, hypotheses, impacts, remediation actions, plan-review feedback, validation output, and execution trace.

The Plan Critic Agent is a **deterministic quality gate**, not another LLM. It compares the categories detected by the rules with the categories covered by the proposed actions. If a category is uncovered, the Resolution Agent receives that feedback and gets one additional planning attempt. If coverage is still incomplete, validation reports that the plan needs review rather than silently marking it as successful.

### PydanticAI tools

The optional PydanticAI investigator exposes two read-only tools:

1. `lookup_evidence(evidence_refs)` — retrieves exact evidence items from the current incident's evidence catalogue.
2. `search_prior_incidents(query)` — searches Qdrant for analogous historical anomaly summaries.

Every model-suggested hypothesis must cite one or more evidence references that exist in the current evidence catalogue. References that cannot be verified are discarded.

The model cannot execute SQL, modify a source dataset, approve a remediation, or bypass the plan-review logic.

### Agent execution trace

Every significant workflow node appends a typed `AgentTraceStep` containing the agent name, action, status, details, duration, and timestamp. The API returns this trace with the incident, and the React dashboard displays it in the **Autonomous agent execution** panel.

---

## Technology stack

| Layer | Technology |
|---|---|
| Frontend | React, TypeScript, Vite |
| UI charts and icons | Recharts, Lucide React |
| Backend API | Python, FastAPI |
| Domain / output validation | Pydantic |
| Workflow orchestration | LangGraph |
| AI agent and tool calling | PydanticAI |
| LLM provider | Groq (optional) |
| Vector database | Qdrant |
| Embeddings | FastEmbed |
| Data engineering | Pandas, NumPy |
| Local relational database | SQLite |
| Hosted relational database | PostgreSQL (Supabase / Neon compatible) |
| Containers | Docker, Docker Compose |
| Tests | Pytest, TypeScript, Vite build |
| CI | GitHub Actions |
| Full-stack hosting configuration | Vercel Services |

---

## LUMIQ job-description alignment

The repository is deliberately aligned with the AI Engineering Intern role's requirements. The table distinguishes runtime implementation from developer-tool configuration.

| LUMIQ requirement | DATASLEUTH implementation | Status |
|---|---|---|
| Python engineering | Data rules, typed models, FastAPI, workflow nodes, storage adapters | Implemented |
| JavaScript / TypeScript | React dashboard and typed API client | Implemented |
| LangGraph / autonomous workflows | Shared-state graph, conditional route, execution trace, bounded re-plan | Implemented |
| PydanticAI | Typed root-cause agent and structured output | Implemented; Groq is optional |
| Tool calling | Exact evidence lookup and Qdrant prior-incident search | Implemented; invoked when LLM reasoning is enabled |
| State management | Typed LangGraph state and incident execution trace | Implemented |
| Vector databases | Qdrant + FastEmbed semantic memory | Implemented; local or hosted service configuration |
| Supabase / Firebase-style infrastructure | PostgreSQL-compatible persistence; Supabase connection supported | Implemented for PostgreSQL |
| Docker | API, React/Nginx, PostgreSQL, and Qdrant services | Implemented |
| Claude Code | `CLAUDE.md` and reusable Claude Code skill | Repository configured |
| Antigravity | `AGENTS.md` and workspace `SKILL.md` files | Repository configured |
| Kiro | Product, technology, and repository steering files | Repository configured |

**Framework decision:** CrewAI is not added as a third orchestration layer. LangGraph owns workflow state and routing; PydanticAI owns the focused reasoning/tool-calling loop. This keeps responsibilities clear and avoids framework duplication.

**Developer-tool honesty:** The Claude Code, Antigravity, and Kiro files make the repository ready to work with those tools. They do not, by themselves, prove that a developer has used each tool. The developer should complete and review real tasks in the relevant IDEs. See [Developer Agent Workflows](docs/DEVELOPER_AGENT_WORKFLOWS.md).

See [JD_ALIGNMENT.md](docs/JD_ALIGNMENT.md) for the detailed requirement mapping.

---

## Repository structure

```text
DATASLEUTH-AI/
├── api.py                         # FastAPI routes and /api aliases
├── config.py                      # Environment-backed configuration
├── requirements.txt               # Python dependencies
├── pyproject.toml                 # Python package metadata
├── Dockerfile                     # FastAPI container
├── compose.yaml                   # Full local stack
├── vercel.json                    # React + FastAPI Vercel Services
├── .env.example
├── CLAUDE.md                      # Claude Code project instructions
├── AGENTS.md                      # Shared coding-agent instructions
├── .github/workflows/tests.yml    # CI: tests, frontend and Docker builds
├── .claude/skills/                # Claude Code reusable skill
├── .agents/skills/                # Antigravity workspace skills
├── .kiro/steering/                # Kiro project steering
├── frontend/
│   ├── Dockerfile
│   ├── nginx.conf
│   ├── package.json
│   └── src/
│       ├── App.tsx                # Dashboard and investigation views
│       ├── api.ts                 # Typed API client
│       ├── types.ts               # API/domain TypeScript contracts
│       ├── main.tsx
│       └── styles.css
├── datasleuth/
│   ├── agents.py                  # Deterministic specialist logic
│   ├── database.py                # SQLite / PostgreSQL incident store
│   ├── demo_data.py               # Synthetic financial data
│   ├── llm.py                     # Optional PydanticAI adapter
│   ├── memory.py                  # Qdrant semantic memory
│   ├── models.py                  # Pydantic domain models and agent trace
│   ├── pipeline.py                # Incident creation and lifecycle
│   ├── pydantic_reasoner.py       # Typed LLM agent and read-only tools
│   ├── rules.py                   # Deterministic data-quality checks
│   └── workflow.py                # LangGraph state and routing
├── docs/
│   ├── DEVELOPER_AGENT_WORKFLOWS.md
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

### Prerequisites

- Python 3.11+
- Node.js 20+
- Git
- Docker Desktop (only for the full Docker Compose setup)

### 1. Clone the repository

```powershell
git clone https://github.com/Mahaprasadnanda/DATASLEUTH-AI.git
cd DATASLEUTH-AI
```

### 2. Create the Python environment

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

### 3. Start FastAPI

In Terminal 1:

```powershell
.\.venv\Scripts\Activate.ps1
uvicorn api:app --reload --port 8000
```

- API: http://127.0.0.1:8000
- Swagger UI: http://127.0.0.1:8000/docs
- Health check: http://127.0.0.1:8000/health

### 4. Start React

In Terminal 2:

```powershell
cd frontend
npm install
Copy-Item .env.example .env.local
npm run dev
```

Open http://localhost:5173. The Vite development server proxies `/api/*` to FastAPI at `http://127.0.0.1:8000`.

### 5. Generate demo data

The backend automatically generates the five synthetic CSV datasets under `data/demo/` when they are missing. To generate them manually:

```powershell
python -m datasleuth.demo_data
```

The demo deliberately contains duplicate transaction identifiers, missing values, negative amounts requiring business interpretation, and a reduced latest batch. Pipeline metadata includes a schema-mapping warning.

### 6. Run tests and build React

From the repository root:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pytest -q
npm install --prefix frontend
npm run build --prefix frontend
```

The offline test suite uses mock Qdrant clients and disables external vector retrieval in workflow tests. It does not require Groq, Qdrant Cloud, or a PostgreSQL server.

---

## Optional Groq reasoning

The deterministic investigation workflow works without an LLM API key. To enable the PydanticAI root-cause investigator, add these values to your local `.env`:

```dotenv
DATASLEUTH_LLM_ENABLED=true
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=llama-3.3-70b-versatile
DATASLEUTH_REASONER_MODEL=groq:llama-3.3-70b-versatile
```

Get a key from [Groq Console](https://console.groq.com/keys).

When enabled, the reasoning agent can inspect the evidence catalogue and search Qdrant memory through its tools. Its typed output may add hypotheses to the deterministic baseline. If Groq is disabled, the key is absent, or the provider fails, the deterministic workflow remains available.

The model receives anomaly summaries and relevant pipeline-log messages—not raw transaction or customer rows. Keep provider credentials out of source code, Git history, frontend variables, and screenshots.

---

## Qdrant semantic memory

DATASLEUTH uses Qdrant for similarity search over compact anomaly descriptions.

### Local development without Docker

The default configuration uses Qdrant's embedded local storage:

```dotenv
DATASLEUTH_QDRANT_ENABLED=true
QDRANT_URL=
QDRANT_API_KEY=
QDRANT_PATH=.qdrant
QDRANT_COLLECTION=datasleuth_incident_memory
```

FastEmbed creates embeddings locally. The first embedding operation may download the configured embedding model; subsequent operations can use the local cache.

### Local development with Docker Compose

The API connects to the Qdrant container at `http://qdrant:6333`. Qdrant data is persisted in a Docker named volume.

### Hosted Qdrant

For a hosted environment, create a Qdrant Cloud cluster and configure:

```dotenv
DATASLEUTH_QDRANT_ENABLED=true
QDRANT_URL=https://your-qdrant-cluster
QDRANT_API_KEY=your_qdrant_api_key
QDRANT_COLLECTION=datasleuth_incident_memory
```

If Qdrant is not configured on Vercel, the application defaults vector memory to disabled rather than relying on ephemeral local storage. The deterministic workflow can still run.

Only compact anomaly descriptions, evidence summaries, and incident/anomaly identifiers are indexed. Raw CSV rows and customer/account fields are not stored in the vector database.

References: [Qdrant documentation](https://qdrant.tech/documentation/) · [FastEmbed](https://qdrant.github.io/fastembed/).

---

## PostgreSQL and Supabase

Local quick-start mode uses SQLite. For persistent incident history in a hosted or multi-instance environment, configure PostgreSQL through `DATABASE_URL`.

Example format:

```dotenv
DATABASE_URL=postgresql://USER:PASSWORD@HOST:5432/DATABASE?sslmode=require
```

The incident store selects PostgreSQL when the URL starts with `postgres://` or `postgresql://`. Supabase and Neon PostgreSQL are suitable providers. For serverless applications, use the provider's recommended pooled connection option and keep credentials server-side.

SQLite files on a serverless function filesystem are ephemeral. Do not rely on them for durable cross-instance incident history.

References: [Supabase PostgreSQL connections](https://supabase.com/docs/guides/database/connecting-to-postgres) · [Neon](https://neon.tech/).

---

## Run the complete stack with Docker Compose

Docker Compose starts the React frontend, FastAPI backend, PostgreSQL, and Qdrant.

### 1. Configure environment

```powershell
Copy-Item .env.example .env
```

To enable Groq reasoning, configure `GROQ_API_KEY` and set `DATASLEUTH_LLM_ENABLED=true`. Otherwise, leave LLM mode disabled; the rest of the demo remains available.

### 2. Build and start

```powershell
docker compose up --build
```

| Service | Local address |
|---|---|
| React dashboard | http://localhost:3000 |
| FastAPI Swagger | http://localhost:8000/docs |
| FastAPI health | http://localhost:8000/health |
| Qdrant dashboard | http://localhost:6333/dashboard |
| PostgreSQL | localhost:5432 |

The stack uses Docker named volumes for PostgreSQL, Qdrant, demo data, and the embedding cache. The Qdrant port is bound to localhost; do not expose an unauthenticated Qdrant instance to an untrusted network.

Stop services:

```powershell
docker compose down
```

To deliberately remove the local database, vector memory, and demo-data volumes as well:

```powershell
docker compose down -v
```

---

## API reference

FastAPI keeps the original unprefixed paths for local use and exposes matching `/api` aliases for the React/Vercel frontend.

| Method | Local route | Frontend route | Description |
|---|---|---|---|
| GET | `/health` | `/api/health` | Health check |
| POST | `/investigations/run` | `/api/investigations/run` | Run and persist an investigation |
| GET | `/incidents` | `/api/incidents` | List recent incidents |
| GET | `/incidents/{id}` | `/api/incidents/{id}` | Retrieve an incident |
| POST | `/incidents/{id}/validate` | `/api/incidents/{id}/validate` | Run read-only validation |
| POST | `/incidents/{id}/approve` | `/api/incidents/{id}/approve` | Record the reviewer and approval timestamp |

Example local investigation:

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/investigations/run
```

The approval endpoint records a review decision in the incident store. It does not execute the SQL preview or trigger a production write; no production remediation adapter is included in this prototype.

---

## Split deployment: Render backend + Vercel frontend (recommended)

This is the recommended deployment for the current DATASLEUTH repository. The frontend and backend are hosted separately:

- **Vercel** builds and serves the Vite/React frontend.
- **Render** builds the root-level `Dockerfile` and runs FastAPI as a Docker Web Service.
- The browser sends API requests directly from the Vercel origin to the Render HTTPS URL.
- FastAPI CORS allows the known Vercel production domains and this project's hash-based Vercel preview URLs. Add the exact active Vercel origin (without a trailing slash) and any custom frontend domain through `DATASLEUTH_CORS_ORIGINS`. Separate multiple origins with commas.

This approach does not require Vercel Services. It also avoids trying to run the Python agent stack inside the Vite frontend deployment.

### A. Deploy the backend to Render

Create a new **Web Service** from `Mahaprasadnanda/DATASLEUTH-AI`:

| Render setting | Value |
|---|---|
| Name | `datasleuth-api` (or another available name) |
| Language | Docker |
| Branch | `main` |
| Region | Singapore, preferably the same region as related services/databases |
| Root Directory | Leave blank (repository root) |
| Dockerfile Path | `./Dockerfile` |
| Health Check Path | `/health` |
| Instance | Free for an initial smoke test; upgrade if the workload needs more memory/CPU |

**Port handling:** the Dockerfile starts Uvicorn on `$PORT`, falling back to `10000`. Render supplies `PORT` (normally `10000`) and routes public traffic to that port. Do not hardcode port `8000` in Render. Docker Compose sets `PORT=8000` explicitly so local development continues to use `http://localhost:8000`.

Add these initial environment variables in Render:

| Key | Initial value | Purpose |
|---|---|---|
| `DATASLEUTH_CORS_ORIGINS` | `https://datasleuth-otiml1spt-mahaprasad-nandas-projects.vercel.app` | Additional frontend origins (comma-separated); current Vercel preview domains for this project are also accepted by a scoped origin pattern |
| `DATASLEUTH_LLM_ENABLED` | `false` | Keep Groq disabled for the first smoke test |
| `DATASLEUTH_QDRANT_ENABLED` | `false` | Keep vector memory disabled until Qdrant Cloud is configured |
| `DATASLEUTH_DATA_DIR` | `/tmp/datasleuth-demo` | Generated synthetic demo CSVs |
| `DATASLEUTH_DB_PATH` | `/tmp/datasleuth.db` | Temporary SQLite database for a smoke test |

Do not manually add `PORT`; Render provides it.

After deployment, copy the service's public URL, for example `https://datasleuth-api.onrender.com`. The exact hostname is generated by Render.

Verify these endpoints directly:

- `https://YOUR-RENDER-SERVICE.onrender.com/health` → `{"status":"healthy"}`
- `https://YOUR-RENDER-SERVICE.onrender.com/api/health` → `{"status":"healthy"}`
- `https://YOUR-RENDER-SERVICE.onrender.com/docs` → FastAPI Swagger UI

Render Free services spin down when idle and do not have persistent disks. Their local files (including SQLite data and generated demo files) can be lost on restart, spin-down, or redeploy. Free instances also have limited CPU and memory. Use managed PostgreSQL and hosted Qdrant for durable data; increase service resources if the agent workflow runs out of memory or is too slow. See [Render Web Services](https://render.com/docs/web-services) and [Render Free instance limitations](https://render.com/docs/free).

### B. Point the Vercel frontend to Render

Keep the Vercel project configured as a Vite frontend project:

| Vercel setting | Value |
|---|---|
| Repository | `Mahaprasadnanda/DATASLEUTH-AI` |
| Root Directory | `frontend` |
| Framework Preset | Vite |
| Production Branch | `main` |

In **Vercel → Project → Settings → Environment Variables**, add:

| Key | Value |
|---|---|
| `VITE_API_BASE_URL` | `https://YOUR-RENDER-SERVICE.onrender.com` |

Replace the example URL with the actual Render service URL. Do not add `/api` to the end—the frontend already appends the API route paths.

Apply the variable to Production (and Preview too, if you want preview builds to use the same backend), save, and **redeploy the Vercel frontend**. Vite embeds `VITE_*` variables at build time, so an existing deployment will not pick up a changed value until rebuilt.

The value is a public API URL, not a secret. Never put `GROQ_API_KEY`, `QDRANT_API_KEY`, or `DATABASE_URL` in a `VITE_*` variable.

### C. Add optional external services after the smoke test

Once `/health` and a deterministic investigation work:

- **PostgreSQL:** add `DATABASE_URL` to Render with a managed Supabase/Neon PostgreSQL connection string. This is required for durable incident history; Render Free's local SQLite filesystem is ephemeral.
- **Qdrant Cloud:** set `DATASLEUTH_QDRANT_ENABLED=true`, `QDRANT_URL`, and `QDRANT_API_KEY`. Do not use embedded local Qdrant storage for a hosted multi-restart service.
- **Groq:** set `DATASLEUTH_LLM_ENABLED=true`, `GROQ_API_KEY`, and optionally `GROQ_MODEL` / `DATASLEUTH_REASONER_MODEL`.

Keep all database, Qdrant, and Groq credentials in Render's backend environment variables. The browser should only know the public Render API URL.

### D. End-to-end verification

1. Open `https://YOUR-RENDER-SERVICE.onrender.com/health`. Confirm HTTP 200 and the healthy JSON.
2. Open `https://YOUR-RENDER-SERVICE.onrender.com/api/incidents?limit=20`. Confirm it returns a JSON list (initially `[]`).
3. Open the Vercel frontend and confirm its API status is connected.
4. Run an investigation. If the free instance wakes from idle, the first request can take longer.
5. Inspect Render logs if the request fails; look for Python exceptions, missing environment variables, port binding errors, or out-of-memory events.

### Alternative: both services on Vercel

The repository also retains a root-level `vercel.json` for Vercel Services (frontend and FastAPI as separate services in one deployment). Use that route only when intentionally configuring the Vercel **Services** preset with the repository root. Do not combine that setup with the split Render/Vercel setup above.

## Developer-agent workflows

The repository includes instructions and reusable skills for the developer-side tools named in the LUMIQ role.

### Claude Code

- `CLAUDE.md`: architecture, repository map, engineering rules, and safety invariants.
- `.claude/skills/investigate-financial-incident/SKILL.md`: reusable incident-investigation skill.

### Google Antigravity

- `AGENTS.md`: shared repository constraints.
- `.agents/skills/`: workspace skills for financial incident investigation and safe agent feature delivery.

### Kiro

- `.kiro/steering/product.md`: product mission and design principles.
- `.kiro/steering/tech.md`: technology choices and engineering constraints.
- `.kiro/steering/structure.md`: file responsibilities and repository conventions.

Start with [Developer Agent Workflows](docs/DEVELOPER_AGENT_WORKFLOWS.md), which contains suggested tasks for each tool and advice on what to capture as genuine portfolio evidence.

These files are project configuration, not runtime dependencies. They do not automatically install the IDEs or prove hands-on experience. Use the tools to perform real tasks, inspect the resulting diffs, run tests, and be ready to explain the changes.

---

## Demo walkthrough

A strong portfolio demonstration uses the bundled synthetic financial data:

1. Open the React dashboard and start an investigation.
2. Inspect the anomaly distribution and severity assessment.
3. Open the agent execution trace and explain the LangGraph state transitions.
4. Enable Groq and Qdrant to demonstrate PydanticAI tool calls and retrieval of prior findings.
5. Review root-cause hypotheses, supporting evidence, and unknowns.
6. Follow the downstream data-lineage impact.
7. Inspect the remediation suggestions and Plan Critic coverage result.
8. Run the read-only validation preview.
9. Record a reviewer approval and show the stored incident history.

For a complete demonstration, run multiple investigations with Qdrant enabled so the later run can retrieve compact findings from an earlier run.

---

## Testing and CI

GitHub Actions runs the repository checks on pushes and pull requests:

- Install Python dependencies and install the repository as a package.
- Run Python unit and workflow tests with `python -m pytest -q`.
- Install frontend dependencies.
- Run the TypeScript/Vite production build.
- Build the FastAPI Docker image.
- Build the React/Nginx Docker image.

The test suite uses deterministic fixtures and mocked Qdrant calls; it does not require Groq credentials, Qdrant Cloud, or a hosted PostgreSQL instance.

Run the checks locally:

```powershell
python -m pytest -q
npm run build --prefix frontend
docker compose config
```

---

## Safety, limitations, and production hardening

DATASLEUTH is a learning and portfolio prototype. Before production use, the following work would be required:

- Authentication, authorization, role-based access, and secure session management.
- Immutable audit events and explicit approval policy for each action.
- Real source-system adapters with scoped read-only credentials.
- Versioned data contracts, business-rule ownership, and lineage ingestion.
- Production-grade observability, alerting, retry policy, and incident runbooks.
- Tested rollback procedures before introducing any write-capable remediation.
- Privacy, compliance, and security review for the target financial institution.

Additional current limitations:

- Bundled data is synthetic.
- Confidence values are heuristic ranking signals, not calibrated probabilities.
- Similarity retrieval is contextual assistance, not proof of a common cause.
- Anomaly affected-row counts can overlap and are not unique customer or transaction counts.
- Negative transaction values may represent valid reversals; their meaning requires domain confirmation.
- SQL snippets are review artifacts only and are never executed.
- The approval route records a reviewer and timestamp; it does not authorize or execute a production change.
- Optional integrations can be disabled or degrade without preventing deterministic investigation.

## License

MIT. See [LICENSE](LICENSE).
