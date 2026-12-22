"""Typed domain models shared by agents, API and user interface."""
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from pydantic import BaseModel, Field
import uuid


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Severity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class AgentTraceStep(BaseModel):
    step_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    agent: str
    action: str
    status: str = "completed"
    details: str = ""
    duration_ms: int = 0
    created_at: datetime = Field(default_factory=utc_now)


class Anomaly(BaseModel):
    anomaly_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    category: str
    title: str
    description: str
    severity: Severity
    dataset: str
    metric: str
    observed: float | str | None = None
    expected: float | str | None = None
    affected_rows: int = 0
    evidence: list[str] = Field(default_factory=list)


class Hypothesis(BaseModel):
    title: str
    explanation: str
    confidence: float = Field(ge=0, le=1)
    evidence_for: list[str] = Field(default_factory=list)
    evidence_against: list[str] = Field(default_factory=list)
    status: str = "plausible"


class ImpactAsset(BaseModel):
    asset: str
    asset_type: str
    distance: int
    estimated_affected_rows: int = 0
    reason: str


class RemediationAction(BaseModel):
    action: str
    rationale: str
    sql_preview: str | None = None
    risk: str = "medium"
    requires_approval: bool = True
    covers_categories: list[str] = Field(default_factory=list)


class Incident(BaseModel):
    incident_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = Field(default_factory=utc_now)
    title: str
    severity: Severity
    status: str = "investigated"
    summary: str
    anomalies: list[Anomaly] = Field(default_factory=list)
    hypotheses: list[Hypothesis] = Field(default_factory=list)
    impacts: list[ImpactAsset] = Field(default_factory=list)
    remediation: list[RemediationAction] = Field(default_factory=list)
    agent_trace: list[AgentTraceStep] = Field(default_factory=list)
    plan_review: dict[str, Any] = Field(default_factory=dict)
    metrics: dict[str, Any] = Field(default_factory=dict)
    validation: dict[str, Any] | None = None
    approved_by: str | None = None
    approved_at: datetime | None = None
