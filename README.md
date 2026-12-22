# DATASLEUTH AI
### Autonomous Financial Data Investigation & Resolution Agent
**Detect. Investigate. Explain. Resolve.**

DATASLEUTH AI is an evidence-led financial data incident investigation prototype. It detects data-quality anomalies, investigates possible causes, maps downstream exposure, recommends safe remediation, and records human approval.

The project now uses a **React + TypeScript dashboard**, a **FastAPI backend**, and **LangGraph** to orchestrate the specialist agents. It is configured for a single Vercel project using separate frontend and backend services.

> **Demo safety:** All default data is synthetic. DATASLEUTH does not connect to production banking systems, execute its SQL snippets, or make credit decisions. Never upload confidential customer or account information.

## Product overview

A financial data pipeline can fail silently or partially. A batch may be incomplete, a source schema may change, duplicate transaction identifiers may appear, or required fields may become null. A basic alert identifies a symptom; a data engineer still needs to investigate the cause and downstream consequences.

DATASLEUTH is designed to shorten that investigation:

1. **Detect** schema, completeness, uniqueness, validity, and batch-volume anomalies.
2. **Investigate** evidence in the dataset and pipeline logs to rank possible root causes.
3. **Assess impact** by traversing upstream/downstream asset lineage.
4. **Recommend** safe next steps and generate SQL review snippets.
5. **Validate** in read-only mode and record a human approval decision.

Measured anomalies are observations. Root causes are hypotheses that require engineering verification. Confidence values are heuristic ranking scores, not calibrated probabilities.

## Architecture

```text
                 React + TypeScript UI
                         |
                    /api/* routes
                         |
                      FastAPI
                         |
                  LangGraph workflow
                         |
       +-----------------+-----------------+
       |                 |                 |
       v                 v                 v
  Detection Agent  Root-Cause Agent  Business-Impact Agent
       |                 |                 |
       +-----------------+-----------------+
                         |
                         v
                 Resolution Agent
                         |
                         v
                 Validation Agent
                  (read-only preview)
                         |
                         v
             Incident Store + Approval Log
                 SQLite / PostgreSQL

Optional: Groq LLM adds evidence-referenced hypotheses.
It does not execute SQL or modify source data.
```

### Specialist agents

| Agent | Purpose | Result |
|---|---|---|
| Detection Agent | Runs deterministic data-quality checks | Anomaly records and severity |
| Root-Cause Agent | Correlates anomalies with pipeline log clues | Ranked hypotheses and evidence |
| Business-Impact Agent | Traverses the asset-lineage graph | Downstream tables, dashboards and model features |
| Resolution Agent | Proposes conservative engineering actions | Remediation plan and SQL preview |
| Validation Agent | Runs checks on a copy of the input data | Read-only validation report |
| LangGraph Orchestrator | Coordinates agents through shared workflow state | Complete investigation |

## Technology stack

| Layer | Technology |
|---|---|
| Frontend | React, TypeScript, Vite |
| UI components / charts | Lucide React, Recharts |
| Backend | FastAPI, Pydantic |
| Agent orchestration | LangGraph |
| Optional LLM reasoning | Groq API |
| Data analysis | Pandas, NumPy |
| Local persistence | SQLite |
| Hosted persistence | PostgreSQL (Neon / Supabase compatible) |
| Testing | Pytest + TypeScript/Vite build |
| Deployment | Vercel Services |

## Repository structure

```text
DATASLEUTH-AI/
├── api.py                         # FastAPI application and /api aliases
├── config.py                      # Environment-based configuration
├── requirements.txt                # Python dependencies
├── pyproject.toml                  # Python package metadata
├── vercel.json                     # React + FastAPI Vercel services and routing
├── .env.example
├── frontend/
│   ├── package.json
│   ├── index.html
│   ├── vite.config.ts
│   └── src/
│       ├── App.tsx                 # React dashboard and investigation views
│       ├── api.ts                  # Typed API client
│       ├── types.ts
│       ├── main.tsx
│       └── styles.css
├── datasleuth/
│   ├── agents.py
│   ├── database.py                 # SQLite / PostgreSQL store
│   ├── demo_data.py
│   ├── llm.py
│   ├── models.py
│   ├── pipeline.py
│   ├── rules.py
│   └── workflow.py                 # LangGraph graph
└── tests/
    ├── test_agents.py
    ├── test_pipeline.py
    ├── test_rules.py
    └── test_workflow.py
```

## Run locally on Windows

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

If PowerShell blocks activation, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` and activate again.

### 3. Generate synthetic financial datasets

```powershell
python -m datasleuth.demo_data
```

This writes deterministic demo CSVs under `data/demo/`. The generated sample deliberately includes duplicate transaction IDs, null amounts, negative amounts that require business interpretation, and a low-volume latest batch.

### 4. Start FastAPI

Open Terminal 1:

```powershell
.\.venv\Scripts\Activate.ps1
uvicorn api:app --reload --port 8000
```

FastAPI is available at `http://127.0.0.1:8000`; Swagger documentation is at `http://127.0.0.1:8000/docs`.

### 5. Start the React frontend

Open Terminal 2:

```powershell
cd frontend
npm install
Copy-Item .env.example .env.local
npm run dev
```

Open `http://localhost:5173`. Vite proxies `/api/*` to the local FastAPI server at `http://127.0.0.1:8000`.

### 6. Run the tests and build

From the repository root:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pytest -q
cd frontend
npm run build
```

## Deploy React + FastAPI together on Vercel

This repository includes a `vercel.json` using **Vercel Services**. Vercel Services lets one project deploy independently built frontend and backend services behind one public domain. It is currently documented as a beta feature; the Vercel project must use the Services framework preset. See the [Vercel Services guide](https://vercel.com/kb/guide/vercel-services) and [configuration reference](https://vercel.com/docs/services/config-reference).

### 1. Import the GitHub repository

1. Open [Vercel New Project](https://vercel.com/new).
2. Import `Mahaprasadnanda/DATASLEUTH-AI`.
3. Use the repository root as the project root.
4. Select the **Services** framework preset if Vercel does not detect it automatically.
5. Keep the committed `vercel.json`; it defines the Vite frontend service, FastAPI backend service, and public rewrites.

The Vercel service configuration is:

- Frontend root: `frontend/` (Vite).
- Backend root: repository root (FastAPI entry point `api:app`).
- `/api/*` requests are routed to FastAPI.
- Other paths are routed to the React frontend.
- `/docs`, `/openapi.json`, and `/redoc` are routed to FastAPI.

Both services share the same deployment domain, so the browser can call `/api` without cross-origin configuration.

### 2. Add Vercel environment variables

Open **Project → Settings → Environment Variables**. Add the variables for Production, Preview, and Development as appropriate.

| Variable | Example / value | Purpose |
|---|---|---|
| `VITE_API_BASE_URL` | `/api` | Public API path used by React |
| `GROQ_API_KEY` | Your Groq key | Private LLM credential |
| `DATASLEUTH_LLM_ENABLED` | `true` | Enables optional Groq hypotheses |
| `GROQ_MODEL` | `llama-3.3-70b-versatile` | Groq model identifier |
| `DATABASE_URL` | PostgreSQL connection URL | Persistent hosted incident history |
| `DATASLEUTH_DATA_DIR` | `/tmp/datasleuth-demo` | Writable temporary demo-data directory |
| `DATASLEUTH_DB_PATH` | `/tmp/datasleuth.db` | Temporary SQLite fallback only |

**Secret handling:** Do not prefix `GROQ_API_KEY` with `VITE_`. Vite-prefixed variables are embedded into browser-delivered frontend code and are not secret. The Groq key must remain a backend environment variable.

The app works without a Groq key; leave `DATASLEUTH_LLM_ENABLED=false` until the secret is configured.

### 3. Configure durable database storage

For local development, DATASLEUTH uses SQLite. Vercel Functions have an ephemeral filesystem; a SQLite file written by one function instance is not a reliable shared database and may disappear when that instance stops. For durable hosted incident history, create a PostgreSQL database (for example, Neon or Supabase) and set its connection string as `DATABASE_URL` in Vercel.

The application automatically uses PostgreSQL when `DATABASE_URL` is a `postgres://` or `postgresql://` URL. If it is absent, the hosted demo falls back to SQLite under `/tmp`, which is temporary and must not be treated as persistent storage.

See [Vercel Function filesystem guidance](https://vercel.com/docs/functions/runtimes#file-system-support).

### 4. Deploy and verify

After deployment:

- Open the Vercel deployment URL for the React dashboard.
- Open `/api/health` to verify FastAPI returns `{"status":"healthy"}`.
- Open `/docs` to inspect the API.
- Run an investigation from the dashboard.
- Verify anomaly findings, root-cause evidence, downstream lineage, validation, and approval.
- Check Vercel Function logs if an API call fails.

When changing environment variables, redeploy so the frontend build and backend functions receive the updated values.

## API reference

The existing unprefixed FastAPI paths remain available locally. Matching `/api` aliases are added for the React/Vercel deployment.

| Method | Local path | React / Vercel path | Description |
|---|---|---|---|
| GET | `/health` | `/api/health` | API health |
| POST | `/investigations/run` | `/api/investigations/run` | Start an investigation |
| GET | `/incidents` | `/api/incidents` | List saved incidents |
| GET | `/incidents/{id}` | `/api/incidents/{id}` | Retrieve one incident |
| POST | `/incidents/{id}/validate` | `/api/incidents/{id}/validate` | Read-only validation preview |
| POST | `/incidents/{id}/approve` | `/api/incidents/{id}/approve` | Record a human approval |

## Optional Groq integration

The deterministic workflow is fully functional without an LLM API key. To enable additional evidence-grounded root-cause hypotheses locally, add the following to `.env`:

```dotenv
DATASLEUTH_LLM_ENABLED=true
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=llama-3.3-70b-versatile
```

For Vercel, configure the same values in Project Environment Variables. The LLM receives anomaly summaries and pipeline-log messages, not raw transaction rows. Suggestions without valid references to the supplied evidence catalogue are discarded. If the provider is unavailable, the deterministic investigation continues.

Never send real customer, card, account, loan, or other confidential financial data to an external model.

## Important implementation notes

- **Agentic workflow:** LangGraph coordinates explicit specialist nodes over shared state.
- **Evidence grounding:** deterministic checks are the source of measured findings. LLM suggestions are additive and non-authoritative.
- **Human-in-the-loop:** approval records an accountable review decision; it does not execute SQL.
- **Read-only validation:** previews operate on copies of loaded DataFrames.
- **Serverless data files:** demo datasets are generated under `/tmp` on Vercel because deployed function filesystems are not general-purpose writable storage.
- **Durable history:** use PostgreSQL through `DATABASE_URL`; SQLite is intended for local development and temporary demos.

## Future enhancements

- OpenLineage or warehouse-native lineage ingestion.
- Versioned data contracts with Great Expectations or Soda.
- Time-aware anomaly baselines by source, product, region, and weekday.
- Role-based access control and immutable audit events.
- Conditional LangGraph re-investigation and checkpointing.
- Staging-only remediation adapters with transaction rollback and mandatory approval.

## License

MIT. See [LICENSE](LICENSE).
