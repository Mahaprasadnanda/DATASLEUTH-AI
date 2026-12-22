# DATASLEUTH AI
### Autonomous Financial Data Investigation & Resolution Agent
**Detect. Investigate. Explain. Resolve.**

DATASLEUTH AI is a portfolio-ready prototype for investigating data-quality incidents in financial data pipelines. It combines deterministic data-quality checks, a LangGraph-orchestrated specialist-agent workflow, evidence-backed root-cause hypotheses, downstream impact analysis, and guarded remediation recommendations.

> **Important:** This is a synthetic-data demonstration, not a production banking platform. It does not connect to real banking systems, make credit decisions, or execute repairs against production data. Remediation is a review-only recommendation and requires a human approval record.

## 1. The problem

Financial institutions consume data from transaction processors, digital channels, customer platforms, lending systems, and external partners. An upstream issue can propagate into curated tables, reports, dashboards, and machine-learning features.

Traditional quality alerts may indicate that a metric breached a threshold, but an engineer still needs to investigate:

- What exactly changed?
- Which upstream pipeline or dataset is a plausible cause?
- What evidence supports each explanation?
- Which downstream reports or models may be affected?
- What should the engineering team check before repairing the issue?

DATASLEUTH turns those questions into a repeatable, evidence-led investigation workflow.

## 2. What the system does

Given transaction, customer, loan, pipeline-log, and lineage datasets, DATASLEUTH:

1. Checks schema, completeness, uniqueness, validity, and batch volume.
2. Detects anomalies using explicit, configurable rules.
3. Investigates the findings against pipeline logs and produces ranked root-cause hypotheses.
4. Optionally asks an LLM for additional hypotheses, but accepts only evidence references that were present in the supplied evidence catalogue.
5. Traverses data lineage to identify downstream assets that may be affected.
6. Recommends conservative remediation actions and produces SQL review snippets.
7. Runs a read-only validation preview on copies of the input data.
8. Persists incident details and human approval records in SQLite.

**Important distinction:** measured anomalies are observations; root causes are hypotheses. Confidence scores are heuristic prioritisation values, not calibrated probabilities.

## 3. Architecture

```text
Synthetic / User-provided CSVs
            |
            v
     LangGraph Workflow
            |
            v
   [1] Detection Agent
       - schema checks
       - null / duplicate checks
       - validity and volume checks
            |
            v
   [2] Root-Cause Investigation Agent
       - correlate anomaly signals and pipeline logs
       - rank deterministic hypotheses
       - optional evidence-grounded LLM suggestions
            |
            v
   [3] Business-Impact Agent
       - traverse upstream/downstream lineage
       - list affected data assets, reports and model features
            |
            v
   [4] Resolution Agent
       - recommend safe next steps
       - generate SQL review snippets
            |
            v
   [5] Validation Agent
       - run a read-only preview on copies
            |
            v
      Incident + SQLite
            |
       Streamlit UI / FastAPI
            |
     Human approval record
```

### Why LangGraph?

LangGraph provides the shared workflow state and explicit node-to-node orchestration. Each specialist node receives the investigation state and returns its findings for the next node. This makes the sequence inspectable and extendable (for example, later adding conditional re-investigation, durable checkpoints, or a human review interrupt).

The current MVP intentionally uses a deterministic investigation baseline. The optional LLM adds hypotheses; it does not control production systems or replace the deterministic checks.

## 4. Agent responsibilities

| Agent | Responsibility | Output |
|---|---|---|
| Detection Agent | Evaluate schema, completeness, uniqueness, validity, and batch volume | Anomaly records |
| Root-Cause Agent | Correlate anomalies with pipeline-log clues | Ranked, evidence-backed hypotheses |
| Business-Impact Agent | Traverse the lineage graph from affected source assets | Downstream impact list |
| Resolution Agent | Recommend safe engineering actions | Remediation plan and SQL preview |
| Validation Agent | Inspect a copy of the data without changing source frames | Read-only validation result |
| Orchestrator | Coordinate agents and maintain shared state | Complete investigation |

## 5. Technology stack

| Layer | Technology |
|---|---|
| Language | Python 3.11+ |
| Agent orchestration | LangGraph |
| Optional LLM reasoning | Groq API (OpenAI-compatible chat completions) |
| Data processing | Pandas, NumPy |
| Data-quality logic | Custom, testable Python rules |
| Persistence | SQLite |
| API | FastAPI |
| Dashboard | Streamlit |
| Testing | Pytest |

The LLM integration is optional. The application runs without an API key.

## 6. Repository structure

```text
DATASLEUTH-AI/
├── app.py
├── api.py
├── config.py
├── requirements.txt
├── .env.example
├── data/
│   └── README.md
├── datasleuth/
│   ├── __init__.py
│   ├── agents.py
│   ├── database.py
│   ├── demo_data.py
│   ├── llm.py
│   ├── models.py
│   ├── pipeline.py
│   ├── rules.py
│   └── workflow.py
└── tests/
    ├── conftest.py
    ├── test_agents.py
    ├── test_pipeline.py
    ├── test_rules.py
    └── test_workflow.py
```

## 7. Quick start — Windows PowerShell

### Step 1: Clone the repository

```powershell
git clone https://github.com/Mahaprasadnanda/DATASLEUTH-AI.git
cd DATASLEUTH-AI
```

### Step 2: Create and activate a virtual environment

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
```

If PowerShell blocks activation, run this in the same terminal:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### Step 3: Install dependencies

```powershell
pip install -r requirements.txt
```

### Step 4: Create your environment file

```powershell
Copy-Item .env.example .env
```

The project runs with the default configuration. LLM reasoning is disabled until you explicitly configure it.

### Step 5: Generate the synthetic financial datasets

```powershell
python -m datasleuth.demo_data
```

This creates CSV files under `data/demo/` with deterministic, intentionally injected data-quality issues.

### Step 6: Start the dashboard

```powershell
streamlit run app.py
```

Open the local URL printed in the terminal (usually http://localhost:8501).

### Step 7: Start the API (optional)

Open another terminal, activate the same virtual environment, and run:

```powershell
uvicorn api:app --reload
```

- API base: http://127.0.0.1:8000
- Interactive Swagger docs: http://127.0.0.1:8000/docs
- Health check: http://127.0.0.1:8000/health

### Step 8: Run tests

```powershell
pytest -q
```

## 8. Optional LLM setup (Groq)

The deterministic workflow is the default and does not need an API key. To enable additional LLM-generated hypotheses:

1. Obtain a Groq API key from the Groq developer console.
2. Open `.env`.
3. Set the following values:

```dotenv
DATASLEUTH_LLM_ENABLED=true
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=llama-3.3-70b-versatile
```

4. Restart Streamlit or the API process.

The LLM receives aggregate anomaly descriptions and pipeline error messages, not raw transaction rows. Its output is treated as untrusted: hypotheses without references to supplied evidence are discarded. If the API is unavailable or returns invalid output, the deterministic investigation still completes.

Never send confidential or personally identifiable financial information to an external model.

## 9. Demo walkthrough

1. Launch Streamlit and select **Run investigation** in the sidebar.
2. DATASLEUTH loads the reproducible synthetic datasets and invokes the LangGraph workflow.
3. In **Anomalies**, inspect the severity, data-quality category, affected rows, and observed metric.
4. In **Root cause analysis**, compare ranked hypotheses and supporting/unknown evidence.
5. In **Business impact**, follow the lineage paths to downstream tables, dashboards, and model features.
6. In **Remediation & approval**, inspect recommended next steps and SQL review snippets.
7. Run the read-only validation preview.
8. Enter an approver name and record approval. The action updates the local incident audit state only; it does not execute SQL or modify a source system.

### Expected seeded findings

The generated transactions include duplicate transaction identifiers, a material number of missing amounts, negative amounts requiring business interpretation, and a deliberately reduced latest batch. Pipeline metadata also includes a schema-mapping warning. Exact row counts can vary slightly with the generated date distribution.

## 10. Input data contracts

The demo generator creates five CSV files:

| File | Important fields | Purpose |
|---|---|---|
| `transactions.csv` | transaction_id, customer_id, amount, currency, transaction_type, status, event_time, source_system, batch_id | Transaction-level quality and volume checks |
| `customers.csv` | customer_id, segment, country, created_at | Customer dimension |
| `loans.csv` | loan_id, customer_id, principal, outstanding_balance, days_past_due, status | Loan portfolio sample |
| `pipeline_logs.csv` | run_id, pipeline_name, batch_id, status, records_read, records_written, error_message, run_time | Pipeline investigation evidence |
| `asset_lineage.csv` | upstream_asset, downstream_asset, asset_type | Downstream impact graph |

All default records are synthetic and are not associated with a real financial institution or customer.

### Using your own CSVs

For a local experiment, place files with the same names and compatible column contracts in the configured data directory (`DATASLEUTH_DATA_DIR`). The demo generator runs only when required files are missing. Review the schema and privacy implications before using non-synthetic datasets.

## 11. API reference

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Service metadata |
| GET | `/health` | Health check |
| POST | `/investigations/run` | Run and persist an investigation |
| GET | `/incidents` | List recent incidents |
| GET | `/incidents/{incident_id}` | Retrieve one incident |
| POST | `/incidents/{incident_id}/validate` | Run read-only validation preview |
| POST | `/incidents/{incident_id}/approve` | Record approval with an approver name |

Example API run:

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/investigations/run
```

Example approval:

```powershell
$body = @{ approver = "Data Engineering Reviewer" } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/incidents/INCIDENT_ID/approve" -ContentType "application/json" -Body $body
```

Replace `INCIDENT_ID` with an ID returned from the investigation endpoint.

## 12. Configuration

| Variable | Default | Purpose |
|---|---|---|
| `DATASLEUTH_DB_PATH` | `datasleuth.db` | SQLite database path |
| `DATASLEUTH_DATA_DIR` | `data/demo` | CSV input directory |
| `DATASLEUTH_VOLUME_DROP_THRESHOLD` | `0.25` | Alert when latest batch volume drops by at least this fraction |
| `DATASLEUTH_MISSING_THRESHOLD` | `0.05` | Alert when a required field's missing-value fraction reaches this level |
| `DATASLEUTH_LLM_ENABLED` | `false` | Enable optional Groq hypothesis suggestions |
| `GROQ_API_KEY` | empty | API key for optional LLM reasoning |
| `GROQ_MODEL` | `llama-3.3-70b-versatile` | Groq model name |
| `DATASLEUTH_LOG_LEVEL` | `INFO` | Reserved application log-level setting |

## 13. Design decisions and limitations

- **Evidence before explanation:** rule-based checks establish what was observed; hypotheses must be verified by an engineer.
- **LLM as an assistant:** model suggestions are optional, constrained to supplied evidence references, and never allowed to execute actions.
- **Human approval:** approval is recorded for audit demonstration. It is not an execution permission for a production database.
- **No automatic data correction:** the SQL statements are review snippets, not executable remediation jobs.
- **Simple lineage:** the MVP uses a small CSV-backed graph; real deployments need lineage collected from orchestrators and warehouses.
- **Heuristic confidence:** confidence values prioritise investigation and are not statistical probabilities.
- **Impact counts can overlap:** summed anomaly row counts are not unique affected transactions or customers.

## 14. Future enhancements

Potential next iterations:

- Add LangGraph conditional routing, checkpointing, and a human-review interrupt.
- Integrate warehouse adapters (PostgreSQL, Snowflake, BigQuery, or Databricks) with read-only credentials.
- Ingest lineage from OpenLineage.
- Add Great Expectations or Soda data contracts.
- Build time-aware baselines by source, product, weekday, or region.
- Add role-based access, authentication, immutable audit events, and deployment hardening.
- Add a staging-only repair adapter with transaction rollback and explicit approval.

## 15. Safety

This project is a learning and demonstration prototype. Do not connect it to production banking systems, paste credentials into source files, or upload real account, payment-card, customer, loan, or other confidential financial data. Use synthetic or properly anonymised data. Review every generated recommendation manually.

## License

MIT. See [LICENSE](LICENSE).
