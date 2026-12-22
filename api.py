"""FastAPI interface for DATASLEUTH AI.

The original routes remain available for local API use. /api-prefixed aliases
are exposed for the React frontend. Heavy investigation modules are imported
inside endpoints so a health probe does not initialize the agent stack.
"""
import os

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

app = FastAPI(
    title="DATASLEUTH AI API",
    version="0.2.0",
    description="Evidence-based financial data incident investigation prototype.",
)

# Vercel frontend origins are listed explicitly. Add custom/preview domains in
# Render with DATASLEUTH_CORS_ORIGINS as a comma-separated list of origins.
_default_origins = [
    "https://datasleuth-ai-ten.vercel.app",
    "https://datasleuth-ai-gamma.vercel.app",
    "https://datasleuth-ai-pi.vercel.app",
    "http://localhost:5173",
    "http://localhost:3000",
]
_extra_origins = [
    origin.strip().rstrip("/")
    for origin in os.getenv("DATASLEUTH_CORS_ORIGINS", "").split(",")
    if origin.strip()
]
_allowed_origins = list(dict.fromkeys(_default_origins + _extra_origins))

# Vercel preview deployments get a unique hash-based hostname. Permit only
# this project's preview URLs under the known Vercel team domain.
_vercel_preview_origin_regex = (
    r"^https://datasleuth-[a-z0-9]+-mahaprasad-nandas-projects\.vercel\.app$"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_origin_regex=_vercel_preview_origin_regex,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)


class ApprovalRequest(BaseModel):
    approver: str = Field(min_length=2, max_length=100)


@app.get("/")
def root():
    return {"service": "DATASLEUTH AI API", "version": "0.2.0", "docs": "/docs"}


@app.get("/health")
def health():
    # Intentionally independent of database, vector store, and agent imports.
    return {"status": "healthy"}


@app.get("/health/dependencies")
def dependency_health():
    """Report real database/Qdrant reachability and non-secret Groq configuration."""
    from datasleuth.pipeline import get_store
    from datasleuth.memory import get_incident_memory, is_qdrant_enabled
    from datasleuth.llm import reasoning_configuration
    from config import QDRANT_URL

    checks = {}

    try:
        store = get_store()
        store.check_connection()
        checks["database"] = {
            "status": "connected",
            "provider": store.provider,
            "durable": store.durable_by_design,
            "detail": (
                "Managed PostgreSQL connection verified."
                if store.use_postgres else
                "SQLite connection verified; hosted container storage may be ephemeral."
            ),
        }
    except Exception as exc:
        checks["database"] = {
            "status": "error",
            "provider": "postgresql" if os.getenv("DATABASE_URL", "").strip() else "sqlite",
            "durable": False,
            "detail": f"Database check failed ({type(exc).__name__}).",
        }

    if not is_qdrant_enabled():
        checks["qdrant"] = {
            "status": "disabled",
            "provider": "qdrant_cloud" if QDRANT_URL else "not_configured",
            "durable": bool(QDRANT_URL),
            "detail": "Set DATASLEUTH_QDRANT_ENABLED=true and configure QDRANT_URL/API key.",
        }
    else:
        try:
            get_incident_memory().check_connection()
            checks["qdrant"] = {
                "status": "connected",
                "provider": "qdrant_cloud" if QDRANT_URL else "embedded_local",
                "durable": bool(QDRANT_URL),
                "detail": (
                    "Qdrant API is reachable. First write will initialize the collection and FastEmbed model."
                    if QDRANT_URL else
                    "Local Qdrant is reachable, but its data is stored on the container filesystem."
                ),
            }
        except Exception as exc:
            checks["qdrant"] = {
                "status": "error",
                "provider": "qdrant_cloud" if QDRANT_URL else "embedded_local",
                "durable": bool(QDRANT_URL),
                "detail": f"Qdrant check failed ({type(exc).__name__}).",
            }

    groq = reasoning_configuration()
    checks["groq"] = {
        "status": groq["status"],
        "provider": "groq",
        "model": groq["model"],
        "key_present": groq["api_key_present"],
        "detail": groq["detail"],
    }

    database_ok = checks["database"]["status"] == "connected"
    qdrant_ok = checks["qdrant"]["status"] == "connected" and checks["qdrant"]["durable"]
    groq_configured = checks["groq"]["status"] == "configured"
    all_ready = database_ok and qdrant_ok and groq_configured

    return {
        "status": "ready" if all_ready else "incomplete",
        "checks": checks,
        "notes": [
            "Groq is marked configured when credentials exist; a successful live investigation is needed to verify the model call.",
            "Qdrant connection checks do not download embeddings; the first memory write/query initializes FastEmbed.",
        ],
    }


@app.post("/investigations/run")
def run():
    from datasleuth.pipeline import get_store, run_investigation

    incident = run_investigation(store=get_store())
    return incident.model_dump(mode="json")


@app.get("/incidents")
def list_incidents(limit: int = 50):
    from datasleuth.pipeline import get_store

    return [item.model_dump(mode="json") for item in get_store().list(limit)]


@app.get("/incidents/{incident_id}")
def get_incident(incident_id: str):
    from datasleuth.pipeline import get_store

    incident = get_store().get(incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    return incident.model_dump(mode="json")


@app.post("/incidents/{incident_id}/validate")
def validate(incident_id: str):
    from datasleuth.pipeline import get_store, validate_incident

    incident = get_store().get(incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    return validate_incident(incident)


@app.post("/incidents/{incident_id}/approve")
def approve(incident_id: str, request: ApprovalRequest):
    from datasleuth.pipeline import get_store

    incident = get_store().approve(incident_id, request.approver)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    return incident.model_dump(mode="json")


# Same API contract under /api for local reverse proxies and split hosting.
app.add_api_route("/api", root, methods=["GET"], include_in_schema=False)
app.add_api_route("/api/health", health, methods=["GET"], include_in_schema=False)
app.add_api_route("/api/health/dependencies", dependency_health, methods=["GET"], include_in_schema=False)
app.add_api_route("/api/investigations/run", run, methods=["POST"], include_in_schema=False)
app.add_api_route("/api/incidents", list_incidents, methods=["GET"], include_in_schema=False)
app.add_api_route("/api/incidents/{incident_id}", get_incident, methods=["GET"], include_in_schema=False)
app.add_api_route("/api/incidents/{incident_id}/validate", validate, methods=["POST"], include_in_schema=False)
app.add_api_route("/api/incidents/{incident_id}/approve", approve, methods=["POST"], include_in_schema=False)
