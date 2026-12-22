"""Deterministic data-quality and anomaly detection rules."""
from collections.abc import Mapping
import pandas as pd
from datasleuth.models import Anomaly, Severity


REQUIRED_COLUMNS = {
    "transactions": {"transaction_id", "customer_id", "amount", "currency", "event_time", "batch_id"},
    "customers": {"customer_id", "segment", "country"},
    "loans": {"loan_id", "customer_id", "principal", "outstanding_balance", "days_past_due"},
}


def detect_anomalies(
    datasets: Mapping[str, pd.DataFrame],
    volume_drop_threshold: float = 0.25,
    missing_threshold: float = 0.05,
) -> list[Anomaly]:
    anomalies: list[Anomaly] = []
    for name, required in REQUIRED_COLUMNS.items():
        frame = datasets.get(name)
        if frame is None:
            continue
        missing_cols = sorted(required - set(frame.columns))
        if missing_cols:
            anomalies.append(Anomaly(
                category="schema", title=f"Missing required columns in {name}",
                description=f"Required columns absent: {', '.join(missing_cols)}.",
                severity=Severity.CRITICAL, dataset=name, metric="missing_columns",
                affected_rows=len(frame), evidence=[f"Missing columns: {missing_cols}"],
            ))
            continue
        for col in sorted(required):
            ratio = float(frame[col].isna().mean()) if len(frame) else 0.0
            if ratio >= missing_threshold and ratio > 0:
                anomalies.append(Anomaly(
                    category="completeness", title=f"High null rate: {name}.{col}",
                    description=f"{ratio:.1%} of values are missing.",
                    severity=Severity.HIGH if ratio >= 0.20 else Severity.MEDIUM,
                    dataset=name, metric=f"{col}_null_ratio", observed=ratio,
                    expected=f"< {missing_threshold:.1%}", affected_rows=int(frame[col].isna().sum()),
                    evidence=[f"{int(frame[col].isna().sum())} null values among {len(frame)} rows"],
                ))
        id_col = "transaction_id" if name == "transactions" else "customer_id" if name == "customers" else "loan_id"
        duplicate_count = int(frame[id_col].duplicated(keep=False).sum())
        if duplicate_count:
            anomalies.append(Anomaly(
                category="uniqueness", title=f"Duplicate identifiers in {name}",
                description=f"{duplicate_count} rows participate in duplicate {id_col} values.",
                severity=Severity.HIGH, dataset=name, metric=f"{id_col}_duplicates",
                observed=duplicate_count, expected=0, affected_rows=duplicate_count,
                evidence=[f"Duplicate key column: {id_col}"],
            ))

    tx = datasets.get("transactions")
    if tx is not None and "amount" in tx.columns:
        numeric = pd.to_numeric(tx["amount"], errors="coerce")
        invalid = int((numeric < 0).sum())
        if invalid:
            anomalies.append(Anomaly(
                category="validity", title="Negative transaction amounts",
                description=f"{invalid} transactions have negative amounts; confirm whether these should be represented as reversals.",
                severity=Severity.HIGH, dataset="transactions", metric="negative_amounts",
                observed=invalid, expected=0, affected_rows=invalid,
                evidence=["Amounts below zero detected; business semantics need confirmation."],
            ))
    if tx is not None and {"batch_id", "transaction_id"}.issubset(tx.columns):
        counts = tx.groupby("batch_id")["transaction_id"].count().sort_index()
        if len(counts) >= 3:
            baseline = float(counts.iloc[:-1].median())
            latest = float(counts.iloc[-1])
            drop = (baseline - latest) / baseline if baseline else 0.0
            if drop >= volume_drop_threshold:
                anomalies.append(Anomaly(
                    category="volume", title="Transaction batch volume dropped",
                    description=f"Latest batch contains {latest:.0f} rows versus a historical median of {baseline:.0f}.",
                    severity=Severity.CRITICAL if drop >= 0.50 else Severity.HIGH,
                    dataset="transactions", metric="latest_batch_volume_drop",
                    observed=drop, expected=f"< {volume_drop_threshold:.0%} drop",
                    affected_rows=int(latest), evidence=[
                        f"Latest batch: {latest:.0f} rows",
                        f"Prior-batch median: {baseline:.0f} rows",
                        f"Relative drop: {drop:.1%}",
                    ],
                ))
    return anomalies
