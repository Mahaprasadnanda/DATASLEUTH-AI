# DATASLEUTH AI
### Autonomous Financial Data Investigation & Resolution Agent
**Detect. Investigate. Explain. Resolve.**

DATASLEUTH AI is an educational, portfolio-ready prototype for investigating data-quality incidents in financial data pipelines. It combines deterministic data-quality checks, anomaly detection, evidence-based root-cause hypotheses, downstream impact analysis, and guarded remediation recommendations.

> **Important:** This is a synthetic-data demonstration, not a production banking platform. It does not connect to real banking systems, make credit decisions, or execute repairs against production data. Any remediation is a preview that requires a human approval step.

## What it does

Given transaction, customer, loan, and pipeline-run datasets, DATASLEUTH:

1. Profiles the data and detects missing values, duplicates, invalid values, schema drift, and unusual volume changes.
2. Investigates incidents against source metadata and pipeline logs.
3. Produces ranked root-cause hypotheses with supporting and contradicting evidence.
4. Maps affected downstream assets and estimates record-level exposure.
5. Generates a proposed remediation plan and SQL preview.
6. Validates the proposed change on a copy of the data and requires explicit human approval before marking it approved.
7. Stores incidents and investigation history in SQLite.

The core investigation is deterministic and reproducible. An optional LLM explanation provider can turn structured findings into a concise narrative, but it is not allowed to create evidence or override computed results.

## Architecture

```text
CSV / Demo Data
      |
      v
Data Profiler + Quality Rules
      |
      v
Anomaly Detection Agent
      |
      v
Root-Cause Investigation Agent <--- Pipeline Logs / Schema Metadata
      |
      v
Business Impact Agent <--- Lineage Registry
      |
      v
Resolution Agent (recommendation + SQL preview)
      |
      v
Validation on isolated copy
      |
      v
Human approval gate (no production writes)
      |
      v
SQLite incident history + Streamlit / FastAPI
```

### Agent responsibilities

| Agent | Responsibility | Output |
|---|---|---|
| Quality / Detection | Evaluate schema, completeness, uniqueness, validity, volume and statistical patterns | Anomalies and severity |
| Root Cause Investigator | Match evidence from data, metadata and logs to known failure patterns | Ranked hypotheses with evidence |
| Business Impact | Traverse the asset lineage graph | Impacted reports/models and affected rows |
| Resolution | Select safe, rule-based actions | Action plan and SQL preview |
| Validator | Test a proposed correction on a copy | Before/after validation result |
| Orchestrator | Coordinate the workflow and persist the incident | Incident record |

## Repository layout

```text
DATASLEUTH-AI/
├── app.py                    # Streamlit dashboard
├── api.py                    # FastAPI endpoints
├── config.py                 # Environment configuration
├── requirements.txt
├── .env.example
├── .gitignore
├── data/
│   ├── demo/                 # Generated demo CSVs (created on first run)
│   └── README.md
├── datasleuth/
│   ├── __init__.py
│   ├── agents.py             # Detection, investigation, impact and resolution
│   ├── database.py           # SQLite persistence
│   ├── demo_data.py          # Reproducible synthetic financial data
│   ├── models.py             # Typed domain models
│   ├── pipeline.py           # End-to-end orchestration
│   └── rules.py              # Deterministic quality and anomaly rules
└── tests/
    ├── conftest.py
    ├── test_agents.py
    ├── test_pipeline.py
    └── test_rules.py
```

## Quick start (Windows / PowerShell)

### 1. Clone and enter the repository

```powershell
git clone https://github.com/Mahaprasadnanda/DATASLEUTH-AI.git
cd DATASLEUTH-AI
```

### 2. Create a virtual environment

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If PowerShell blocks activation, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` in that terminal and activate again.

### 3. Configure environment

```powershell
Copy-Item .env.example .env
```

The application works without an API key. The optional LLM integration is intentionally kept out of the critical detection path.

### 4. Generate the synthetic demo data

```powershell
python -m datasleuth.demo_data
```

### 5. Launch the dashboard

```powershell
streamlit run app.py
```

Open the local URL printed by Streamlit (usually http://localhost:8501).

### 6. Run the API (optional)

In another terminal with the virtual environment activated:

```powershell
uvicorn api:app --reload
```

Open http://127.0.0.1:8000/docs for interactive API documentation.

### 7. Run tests

```powershell
pytest -q
```

## Demo walkthrough

1. Open the Streamlit dashboard.
2. Select **Run investigation**. DATASLEUTH loads reproducible synthetic transaction data with intentionally injected quality problems.
3. Review the incident severity, anomaly cards, and data-quality metrics.
4. Open **Root cause analysis** to inspect ranked hypotheses and the evidence behind each one.
5. Open **Business impact** to see affected downstream assets.
6. Open **Remediation** to inspect proposed actions and SQL preview.
7. Run the validation preview. This works on a copy; it does not mutate source files.
8. Use **Approve recommendation** to record human approval in the local incident store. Approval is an audit state, not an instruction to run SQL against a real system.

### Example seeded incident

The demo data deliberately contains several independent issues, such as duplicate transaction identifiers, missing amounts, invalid transaction amounts, and an ingestion batch with unusually low volume. The investigator should distinguish the observed symptoms from the possible causes. It must not claim that a particular upstream cause is proven unless supporting evidence exists in the pipeline metadata.

## Data contracts

The demo uses these CSV datasets:

- `transactions.csv`: transaction_id, customer_id, account_id, amount, currency, transaction_type, status, event_time, source_system, batch_id
- `customers.csv`: customer_id, segment, country, created_at
- `loans.csv`: loan_id, customer_id, principal, outstanding_balance, days_past_due, status
- `pipeline_logs.csv`: run_id, pipeline_name, batch_id, status, records_read, records_written, error_message, run_time
- `asset_lineage.csv`: upstream_asset, downstream_asset, asset_type

All generated data is synthetic. It is not representative of any specific institution or customer.

## API reference

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Service status |
| GET | `/health` | Health check |
| POST | `/investigations/run` | Run a new investigation |
| GET | `/incidents` | List persisted incidents |
| GET | `/incidents/{incident_id}` | Retrieve an incident |
| POST | `/incidents/{incident_id}/validate` | Validate recommendation on an isolated copy |
| POST | `/incidents/{incident_id}/approve` | Record human approval |

## Configuration

Copy `.env.example` to `.env`. Available settings:

| Variable | Default | Purpose |
|---|---|---|
| `DATASLEUTH_DB_PATH` | `datasleuth.db` | SQLite database location |
| `DATASLEUTH_DATA_DIR` | `data/demo` | CSV data directory |
| `DATASLEUTH_VOLUME_DROP_THRESHOLD` | `0.25` | Relative volume drop that raises an alert |
| `DATASLEUTH_MISSING_THRESHOLD` | `0.05` | Missing-value ratio threshold |
| `DATASLEUTH_LOG_LEVEL` | `INFO` | Application log level |

## Design choices

- **Evidence before language:** deterministic rules produce findings; an LLM may explain them but cannot make up measurements.
- **Human-in-the-loop:** no production data mutation or external side effect is performed.
- **Explainability:** each root-cause hypothesis includes evidence and a confidence score that represents rule-match strength, not a calibrated probability.
- **Reproducibility:** synthetic data uses a fixed random seed.
- **Separation of concerns:** agents are Python services with clear inputs and outputs; the orchestrator coordinates them.
- **Local-first:** SQLite and CSV make the project easy to run without cloud infrastructure.

## Limitations and next steps

This MVP uses rule-based hypotheses and a small in-memory lineage graph. It is not a full enterprise observability platform. Production extensions could include:

- Spark / Databricks ingestion and warehouse connectors.
- OpenLineage integration for real lineage metadata.
- Great Expectations or Soda checks with versioned quality contracts.
- LangGraph orchestration for resumable, stateful multi-agent workflows.
- An optional LLM provider with structured output and evidence citations.
- Role-based approvals, immutable audit events, and a staging warehouse.
- Statistical baselines by weekday, product, region and source system.
- Authentication, rate limiting, secrets management and deployment hardening.

## Safety and responsible use

Do not upload real personal, account, payment-card, or confidential financial data to this demo. Do not point it at a production database. SQL shown by the application is a review artifact only. A human must independently review any remediation before adapting it for a real environment.

## License

MIT — see [LICENSE](LICENSE).
