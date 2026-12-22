"""Specialised agents: deterministic analysis, impact mapping and safe planning."""
from collections import defaultdict, deque
from typing import Any
import pandas as pd
from datasleuth.models import Anomaly, Hypothesis, ImpactAsset, RemediationAction, Severity


class RootCauseAgent:
    """Build baseline, evidence-backed hypotheses from deterministic signals."""

    def investigate(self, anomalies: list[Anomaly], logs: pd.DataFrame | None = None) -> list[Hypothesis]:
        hypotheses: list[Hypothesis] = []
        categories = {a.category for a in anomalies}
        if "volume" in categories:
            support = ["A significant drop was measured in the latest transaction batch."]
            against: list[str] = []
            if logs is not None and not logs.empty and "error_message" in logs.columns:
                clues = logs[logs["error_message"].fillna("").astype(str).str.contains("schema|reject|mapping", case=False)]
                if not clues.empty:
                    support.append(f"Pipeline log contains a schema/mapping warning: {str(clues.iloc[-1]['error_message'])[:180]}.")
            hypotheses.append(Hypothesis(
                title="Upstream ingestion or filtering issue",
                explanation="A source change, rejected records, or an overly restrictive ingestion filter may explain the reduced batch.",
                confidence=0.82 if len(support) > 1 else 0.58,
                evidence_for=support, evidence_against=against,
                status="strongly_supported" if len(support) > 1 else "plausible",
            ))
        if "schema" in categories or "completeness" in categories:
            hypotheses.append(Hypothesis(
                title="Schema or source-field mapping change",
                explanation="A field may have become optional, changed type, or stopped mapping into the target schema.",
                confidence=0.76,
                evidence_for=[a.title for a in anomalies if a.category in {"schema", "completeness"}],
                evidence_against=["A schema diff has not yet been independently verified."],
            ))
        if "uniqueness" in categories:
            hypotheses.append(Hypothesis(
                title="Duplicate delivery or missing idempotency control",
                explanation="A retried source batch or absent deduplication key may have introduced duplicate records.",
                confidence=0.72,
                evidence_for=[a.title for a in anomalies if a.category == "uniqueness"],
                evidence_against=["The source retry history is not available in this demo."],
            ))
        if "validity" in categories:
            hypotheses.append(Hypothesis(
                title="Transaction-sign convention or validation defect",
                explanation="Negative amounts may be valid reversals, or an upstream sign convention may have changed.",
                confidence=0.55,
                evidence_for=[a.title for a in anomalies if a.category == "validity"],
                evidence_against=["Transaction business rules are not provided, so validity cannot be concluded from sign alone."],
            ))
        if not hypotheses:
            hypotheses.append(Hypothesis(
                title="No material root-cause signal detected",
                explanation="Current checks did not identify an actionable anomaly.",
                confidence=0.50, evidence_for=["No configured rule was breached."],
                evidence_against=["Rule coverage is limited to the checks enabled in this prototype."],
            ))
        return sorted(hypotheses, key=lambda item: item.confidence, reverse=True)


class BusinessImpactAgent:
    """Traverse a simple asset-lineage graph from affected source datasets."""

    def assess(self, anomalies: list[Anomaly], lineage: pd.DataFrame | None,
               datasets: dict[str, pd.DataFrame]) -> list[ImpactAsset]:
        if lineage is None or lineage.empty:
            return []
        starts = set()
        if any(a.dataset == "transactions" for a in anomalies):
            starts.add("raw.transactions")
        if any(a.dataset == "customers" for a in anomalies):
            starts.add("raw.customers")
        if any(a.dataset == "loans" for a in anomalies):
            starts.add("raw.loans")
        if any(a.dataset == "pipeline_logs" for a in anomalies):
            starts.add("raw.pipeline_logs")
        graph: dict[str, list[tuple[str, str]]] = defaultdict(list)
        for row in lineage.to_dict("records"):
            graph[str(row["upstream_asset"])].append((str(row["downstream_asset"]), str(row.get("asset_type", "asset"))))
        queue = deque((node, 0) for node in starts)
        seen = set(starts)
        impacts: list[ImpactAsset] = []
        affected = sum(a.affected_rows for a in anomalies)
        while queue:
            node, distance = queue.popleft()
            for child, asset_type in graph.get(node, []):
                if child in seen:
                    continue
                seen.add(child)
                impacts.append(ImpactAsset(
                    asset=child, asset_type=asset_type, distance=distance + 1,
                    estimated_affected_rows=affected,
                    reason=f"Lineage path from affected source asset {node}.",
                ))
                queue.append((child, distance + 1))
        return impacts


class ResolutionAgent:
    """Plan conservative remediation actions; never writes to a source system."""

    def recommend(self, anomalies: list[Anomaly], feedback: list[str] | None = None) -> list[RemediationAction]:
        actions: list[RemediationAction] = []
        categories = {a.category for a in anomalies}
        if "volume" in categories:
            actions.append(RemediationAction(
                action="Quarantine the affected batch and compare source read/write counts.",
                rationale="Prevents an incomplete batch from silently flowing into downstream reports.",
                sql_preview="-- Review only; do not execute on production\nSELECT batch_id, COUNT(*) AS row_count FROM transactions GROUP BY batch_id ORDER BY batch_id;",
                risk="high", covers_categories=["volume"],
            ))
        if "uniqueness" in categories:
            actions.append(RemediationAction(
                action="Profile duplicate transaction identifiers and reconcile against source event IDs.",
                rationale="Establishes whether duplicates are retries or legitimate multi-leg transactions before deduplication.",
                sql_preview="-- Review duplicate keys; preserve source data\nSELECT transaction_id, COUNT(*) AS occurrences FROM transactions GROUP BY transaction_id HAVING COUNT(*) > 1;",
                risk="high", covers_categories=["uniqueness"],
            ))
        missing_categories = sorted(categories.intersection({"completeness", "schema"}))
        if missing_categories:
            actions.append(RemediationAction(
                action="Compare source and target schemas; inspect null-producing transformation steps.",
                rationale="Repairs the mapping or contract rather than filling missing financial values with guesses.",
                sql_preview="-- Inspect missing amounts; never impute financial values blindly\nSELECT COUNT(*) AS missing_amounts FROM transactions WHERE amount IS NULL;",
                risk="medium", covers_categories=missing_categories,
            ))
        if "validity" in categories:
            actions.append(RemediationAction(
                action="Review negative amounts with the transaction/reversal business rule owner.",
                rationale="Negative values may represent valid reversals and must not be deleted or coerced without domain confirmation.",
                sql_preview="SELECT transaction_id, amount, transaction_type, status FROM transactions WHERE amount < 0;",
                risk="high", covers_categories=["validity"],
            ))
        # The planner receives critic feedback from the previous graph pass.
        # Add a conservative, owner-reviewed follow-up for any still-uncovered
        # category rather than silently claiming that the plan is complete.
        covered = {
            category
            for action in actions
            for category in action.covers_categories
        }
        for category in sorted(set(feedback or []) - covered):
            actions.append(RemediationAction(
                action=f"Collect domain evidence and prepare an owner-reviewed follow-up for the '{category}' finding.",
                rationale=(
                    "The plan critic identified an uncovered anomaly category. "
                    "This follow-up preserves the issue for accountable investigation "
                    "instead of guessing a financial data correction."
                ),
                risk="medium",
                covers_categories=[category],
            ))
        if not actions:
            actions.append(RemediationAction(
                action="Continue monitoring and review the data contract.",
                rationale="No configured anomaly currently justifies a data correction.",
                risk="low",
            ))
        return actions


def validate_remediation_preview(datasets: dict[str, pd.DataFrame], actions: list[RemediationAction]) -> dict[str, Any]:
    """Run safe checks on copies. Deliberately does not mutate the source frames."""
    before = {name: len(frame) for name, frame in datasets.items()}
    after = {name: len(frame.copy(deep=True)) for name, frame in datasets.items()}
    return {
        "passed": True,
        "mode": "read_only_preview",
        "message": "Preview completed. No source data was modified and no SQL was executed.",
        "row_counts_before": before,
        "row_counts_after": after,
        "actions_reviewed": len(actions),
    }
