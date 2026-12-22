import pandas as pd
from datasleuth.rules import detect_anomalies


def test_detects_duplicate_keys_and_negative_amounts():
    datasets = {
        "transactions": pd.DataFrame({
            "transaction_id": ["x", "x", "y"],
            "customer_id": ["c1", "c2", "c3"],
            "amount": [10.0, -1.0, 5.0],
            "currency": ["INR"] * 3,
            "event_time": ["2026-01-01"] * 3,
            "batch_id": ["b1"] * 3,
        })
    }
    anomalies = detect_anomalies(datasets, volume_drop_threshold=0.25, missing_threshold=0.05)
    categories = {a.category for a in anomalies}
    assert "uniqueness" in categories
    assert "validity" in categories


def test_detects_missing_required_column():
    datasets = {"transactions": pd.DataFrame({"transaction_id": ["x"]})}
    anomalies = detect_anomalies(datasets)
    assert any(a.category == "schema" for a in anomalies)


def test_empty_data_has_no_false_duplicate_alert():
    datasets = {"transactions": pd.DataFrame(columns=[
        "transaction_id", "customer_id", "amount", "currency", "event_time", "batch_id"
    ])}
    anomalies = detect_anomalies(datasets)
    assert not any(a.category == "uniqueness" for a in anomalies)
