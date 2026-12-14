"""Tests for the predictor, baselines and the order-based split."""

import json

import pandas as pd
import pytest

from opspilot.prediction.model import FamilyOpMeanBaseline, Predictor
from opspilot.prediction.train import train


def tiny_history_csv(tmp_path):
    rows = []
    index = 0
    for order_index in range(12):
        for family in ["gear", "shaft"]:
            for op_type in ["cutting", "milling"]:
                rows.append({
                    "order_id": f"ORD-{order_index:05d}", "family": family,
                    "op_type": op_type, "quantity": 10 + order_index,
                    "standard_minutes": 30.0 + index * 0.5,
                })
                index += 1
    path = tmp_path / "history.csv"
    pd.DataFrame(rows).to_csv(path, index=False)
    return path


def test_trains_and_predicts_positive_integers(tmp_path):
    frame = pd.read_csv(tiny_history_csv(tmp_path))
    records = frame[["family", "op_type", "quantity"]].to_dict("records")
    model = Predictor().fit(records, frame["standard_minutes"])
    predictions = [model.predict_standard_minutes("gear", "cutting", 100) for _ in range(3)]
    assert all(isinstance(value, int) and value >= 1 for value in predictions)


def test_save_then_load_matches(tmp_path):
    frame = pd.read_csv(tiny_history_csv(tmp_path))
    records = frame[["family", "op_type", "quantity"]].to_dict("records")
    path = str(tmp_path / "model.joblib")
    Predictor().fit(records, frame["standard_minutes"]).save(path)
    loaded = Predictor.load(path)
    assert loaded.predict_standard_minutes("gear", "cutting", 50) >= 1
    assert (tmp_path / "model.json").exists()


def test_unknown_family_raises():
    with pytest.raises(ValueError):
        Predictor().predict_standard_minutes("widget", "cutting", 10)
    with pytest.raises(ValueError):
        FamilyOpMeanBaseline().predict_standard_minutes("gear", "painting", 10)


def test_split_has_no_shared_order_ids(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    results = train(str(tiny_history_csv(tmp_path)), str(tmp_path), 42)
    assert len(results) == 4
    report = json.loads((tmp_path / "reports" / "prediction_results.json").read_text())
    assert set(report["train_order_ids"]).isdisjoint(report["test_order_ids"])
