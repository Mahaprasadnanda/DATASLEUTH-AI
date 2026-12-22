export type Severity = "low" | "medium" | "high" | "critical";

export interface AgentTraceStep {
  step_id: string;
  agent: string;
  action: string;
  status: string;
  details: string;
  duration_ms: number;
  created_at: string;
}

export interface Anomaly {
  anomaly_id: string;
  category: string;
  title: string;
  description: string;
  severity: Severity;
  dataset: string;
  metric: string;
  observed: number | string | null;
  expected: number | string | null;
  affected_rows: number;
  evidence: string[];
}

export interface Hypothesis {
  title: string;
  explanation: string;
  confidence: number;
  evidence_for: string[];
  evidence_against: string[];
  status: string;
}

export interface ImpactAsset {
  asset: string;
  asset_type: string;
  distance: number;
  estimated_affected_rows: number;
  reason: string;
}

export interface RemediationAction {
  action: string;
  rationale: string;
  sql_preview?: string | null;
  risk: string;
  requires_approval: boolean;
  covers_categories?: string[];
}

export interface Incident {
  incident_id: string;
  created_at: string;
  title: string;
  severity: Severity;
  status: string;
  summary: string;
  anomalies: Anomaly[];
  hypotheses: Hypothesis[];
  impacts: ImpactAsset[];
  remediation: RemediationAction[];
  agent_trace?: AgentTraceStep[];
  plan_review?: Record<string, unknown>;
  metrics: Record<string, unknown>;
  validation?: Record<string, unknown> | null;
  approved_by?: string | null;
  approved_at?: string | null;
}

export interface ValidationResult {
  passed: boolean;
  mode: string;
  message: string;
  row_counts_before: Record<string, number>;
  row_counts_after: Record<string, number>;
  actions_reviewed: number;
}


export interface DependencyCheck {
  status: string;
  provider?: string;
  durable?: boolean;
  model?: string;
  key_present?: boolean;
  detail: string;
}

export interface DependencyHealth {
  status: "ready" | "incomplete";
  checks: {
    database: DependencyCheck;
    qdrant: DependencyCheck;
    groq: DependencyCheck;
  };
  notes: string[];
}
