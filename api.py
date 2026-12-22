"""FastAPI interface for DATASLEUTH AI."""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from datasleuth.pipeline import run_investigation, get_store, validate_incident

app = FastAPI(title="DATASLEUTH AI API", version="0.1.0",
              description="Evidence-based financial data incident investigation prototype.")


class ApprovalRequest(BaseModel):
    approver: str = Field(min_length=2, max_length=100)


@app.get("/")
def root():
    return {"service": "DATASLEUTH AI", "version": "0.1.0", "docs": "/docs"}


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.post("/investigations/run")
def run():
    incident = run_investigation(store=get_store())
    return incident.model_dump(mode="json")


@app.get("/incidents")
def list_incidents(limit: int = 50):
    return [item.model_dump(mode="json") for item in get_store().list(limit)]


@app.get("/incidents/{incident_id}")
def get_incident(incident_id: str):
    incident = get_store().get(incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    return incident.model_dump(mode="json")


@app.post("/incidents/{incident_id}/validate")
def validate(incident_id: str):
    incident = get_store().get(incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    return validate_incident(incident)


@app.post("/incidents/{incident_id}/approve")
def approve(incident_id: str, request: ApprovalRequest):
    incident = get_store().approve(incident_id, request.approver)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    return incident.model_dump(mode="json")
