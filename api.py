"""FastAPI interface for DATASLEUTH AI.

The original routes remain available for local API use. /api-prefixed aliases
are exposed for the React frontend when both services share a Vercel deployment.

Keep module import lightweight: Vercel must be able to invoke /health without
loading the Pandas/LangGraph/PydanticAI investigation stack. Heavy application
modules are imported inside the endpoints that actually need them.
"""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(
    title="DATASLEUTH AI API",
    version="0.2.0",
    description="Evidence-based financial data incident investigation prototype.",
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


# Same API contract under /api for the React/Vercel service routing.
# Original non-prefixed endpoints remain intact for local development and Swagger.
app.add_api_route("/api", root, methods=["GET"], include_in_schema=False)
app.add_api_route("/api/health", health, methods=["GET"], include_in_schema=False)
app.add_api_route("/api/investigations/run", run, methods=["POST"], include_in_schema=False)
app.add_api_route("/api/incidents", list_incidents, methods=["GET"], include_in_schema=False)
app.add_api_route("/api/incidents/{incident_id}", get_incident, methods=["GET"], include_in_schema=False)
app.add_api_route("/api/incidents/{incident_id}/validate", validate, methods=["POST"], include_in_schema=False)
app.add_api_route("/api/incidents/{incident_id}/approve", approve, methods=["POST"], include_in_schema=False)
