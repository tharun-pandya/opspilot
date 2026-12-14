"""Slow end-to-end evaluation smoke test."""

import json
from pathlib import Path

import pytest


@pytest.mark.slow
def test_quick_evaluation_runs(tmp_path):
    from opspilot.evaluation import ocr_eval, prediction_eval, schedule_eval, stress_test

    root = Path(__file__).resolve().parents[1]
    if not (root / "models" / "predictor.joblib").exists():
        pytest.skip("Run training first")
    reports = tmp_path
    ocr = ocr_eval.evaluate(str(root / "data" / "generated"), str(reports), doc_limit=5)
    prediction = json.loads(
        (root / "reports" / "prediction_results.json").read_text(encoding="utf-8")
    )
    experiment = prediction_eval.run_experiment(
        str(root / "data" / "generated" / "history.csv"), str(reports), [1], 10, 2
    )
    schedule = schedule_eval.run_experiment(str(reports), [1], [10], 2)
    stress = stress_test.run_experiment(str(reports), 2, 2, 1)
    assert "clean" in ocr
    assert set(prediction) >= {"results"}
    assert set(experiment) >= {"results"}
    assert set(schedule) >= {"results"}
    assert set(stress) >= {"results"}
