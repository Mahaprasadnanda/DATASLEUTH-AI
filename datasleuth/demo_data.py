"""Generate reproducible synthetic financial data with deliberate quality defects."""
from pathlib import Path
import numpy as np
import pandas as pd
from config import DATA_DIR


def generate_demo_data(output_dir: Path = DATA_DIR, seed: int = 41) -> dict[str, pd.DataFrame]:
    rng = np.random.default_rng(seed)
    output_dir.mkdir(parents=True, exist_ok=True)
    n = 1200
    dates = pd.date_range(end=pd.Timestamp.utcnow().normalize(), periods=14, freq="D")
    day = rng.choice(dates, size=n, p=np.array([1 + (i == 13) * -0.45 for i in range(14)]) / sum([1 + (i == 13) * -0.45 for i in range(14)]))
    tx = pd.DataFrame({
        "transaction_id": [f"TX{i:06d}" for i in range(n)],
        "customer_id": [f"C{v:05d}" for v in rng.integers(1, 350, n)],
        "account_id": [f"A{v:05d}" for v in rng.integers(1, 500, n)],
        "amount": np.round(rng.lognormal(5.2, 0.8, n), 2),
        "currency": "INR",
        "transaction_type": rng.choice(["transfer", "payment", "withdrawal", "deposit"], n),
        "status": rng.choice(["posted", "pending", "reversed"], n, p=[0.88, 0.08, 0.04]),
        "event_time": pd.to_datetime(day).astype(str),
        "source_system": rng.choice(["core_banking", "mobile_app", "upi_gateway"], n),
        "batch_id": [f"B{d.strftime('%Y%m%d')}" for d in pd.to_datetime(day)],
    })
    # Deliberate quality defects: duplicate IDs, null values, and impossible values.
    tx.loc[20:24, "transaction_id"] = tx.loc[10, "transaction_id"]
    tx.loc[[31, 72, 91, 411, 612], "amount"] = np.nan
    tx.loc[[44, 45], "amount"] = -125.0
    # Inject a low-volume latest batch while preserving enough records for analysis.
    last_batch = tx["batch_id"].max()
    last_mask = tx["batch_id"] == last_batch
    tx = pd.concat([tx.loc[~last_mask], tx.loc[last_mask].sample(frac=0.45, random_state=seed)], ignore_index=True)

    customers = pd.DataFrame({
        "customer_id": [f"C{i:05d}" for i in range(1, 350)],
        "segment": rng.choice(["retail", "priority", "business"], 349),
        "country": rng.choice(["IN", "SG", "AE"], 349),
        "created_at": pd.Timestamp.utcnow().normalize().strftime("%Y-%m-%d"),
    })
    loans = pd.DataFrame({
        "loan_id": [f"L{i:05d}" for i in range(1, 301)],
        "customer_id": [f"C{v:05d}" for v in rng.integers(1, 350, 300)],
        "principal": np.round(rng.uniform(50000, 1500000, 300), 2),
        "outstanding_balance": np.round(rng.uniform(1000, 900000, 300), 2),
        "days_past_due": rng.choice([0, 0, 0, 5, 15, 30, 60, 90], 300),
        "status": rng.choice(["active", "closed", "restructured"], 300),
    })
    logs = pd.DataFrame([
        {"run_id": f"RUN-{i}", "pipeline_name": "transaction_ingestion", "batch_id": batch,
         "status": "success", "records_read": int((tx["batch_id"] == batch).sum()),
         "records_written": int((tx["batch_id"] == batch).sum()), "error_message": "", "run_time": str(pd.Timestamp.utcnow())}
        for i, batch in enumerate(sorted(tx["batch_id"].unique()), 1)
    ])
    # A metadata clue for one batch; this remains a clue, not proof of root cause.
    if not logs.empty:
        logs.loc[logs.index[-1], "status"] = "warning"
        logs.loc[logs.index[-1], "records_written"] = max(0, int(logs.loc[logs.index[-1], "records_read"] * 0.65))
        logs.loc[logs.index[-1], "error_message"] = "Schema mapping warning: nullable amount field rejected for a subset of rows"
    lineage = pd.DataFrame([
        ("raw.transactions", "curated.daily_transactions", "table"),
        ("curated.daily_transactions", "mart.daily_revenue", "dashboard_dataset"),
        ("mart.daily_revenue", "dashboard.executive_revenue", "dashboard"),
        ("curated.daily_transactions", "ml.transaction_risk_features", "model_features"),
        ("raw.customers", "curated.customer_360", "table"),
        ("curated.customer_360", "mart.customer_profitability", "dashboard_dataset"),
    ], columns=["upstream_asset", "downstream_asset", "asset_type"])
    frames = {"transactions": tx, "customers": customers, "loans": loans, "pipeline_logs": logs, "asset_lineage": lineage}
    for name, frame in frames.items():
        frame.to_csv(output_dir / f"{name}.csv", index=False)
    return frames


if __name__ == "__main__":
    generated = generate_demo_data()
    print("Generated demo datasets:")
    for name, frame in generated.items():
        print(f"  {name}: {len(frame):,} rows")
