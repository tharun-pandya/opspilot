"""Train the predictor and compare it with three baselines."""

import argparse
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupShuffleSplit

from opspilot.prediction.model import (
    FamilyOpMeanBaseline,
    GlobalMeanBaseline,
    LinearPerGroupBaseline,
    Predictor,
)


def score(targets: np.ndarray, predictions: np.ndarray) -> dict:
    """Return MAE, RMSE and R2 for one set of predictions."""
    return {
        "mae": round(float(mean_absolute_error(targets, predictions)), 3),
        "rmse": round(float(math.sqrt(mean_squared_error(targets, predictions))), 3),
        "r2": round(float(r2_score(targets, predictions)), 3),
    }


def build_models() -> list[tuple[str, object]]:
    """Return the model and baselines in reporting order."""
    return [
        ("Predictor", Predictor()),
        ("GlobalMeanBaseline", GlobalMeanBaseline()),
        ("FamilyOpMeanBaseline", FamilyOpMeanBaseline()),
        ("LinearPerGroupBaseline", LinearPerGroupBaseline()),
    ]


def print_table(rows: list[dict]) -> None:
    """Print the metrics table in plain text."""
    print(f"{'Model':<24}{'MAE':>10}{'RMSE':>10}{'R2':>10}")
    for row in rows:
        print(
            f"{row['model']:<24}{row['mae']:>10}{row['rmse']:>10}{row['r2']:>10}"
        )


def train(history_path: str, out_dir: str, seed: int) -> list[dict]:
    """Train, evaluate and save everything."""
    frame = pd.read_csv(history_path)
    records = frame[["family", "op_type", "quantity"]].to_dict("records")
    targets = frame["standard_minutes"].to_numpy(dtype=float)
    splitter = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=seed)
    train_index, test_index = next(
        splitter.split(records, targets, groups=frame["order_id"])
    )
    train_records = [records[index] for index in train_index]
    test_records = [records[index] for index in test_index]
    train_targets = targets[train_index]
    test_targets = targets[test_index]
    rows = []
    for name, model in build_models():
        model.fit(train_records, train_targets)
        rows.append({"model": name, **score(test_targets, model.predict_many(test_records))})
    print_table(rows)
    final_model = Predictor().fit(records, targets)
    final_model.save(
        str(Path(out_dir) / "predictor.joblib"),
        metrics=next(row for row in rows if row["model"] == "Predictor"),
    )
    report = {
        "seed": seed,
        "train_rows": len(train_index),
        "test_rows": len(test_index),
        "train_order_ids": sorted(set(frame["order_id"].iloc[train_index])),
        "test_order_ids": sorted(set(frame["order_id"].iloc[test_index])),
        "results": rows,
    }
    reports = Path("reports")
    reports.mkdir(parents=True, exist_ok=True)
    (reports / "prediction_results.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    return rows


def main() -> None:
    """Parse arguments and start training."""
    parser = argparse.ArgumentParser(description="Train the OpsPilot predictor")
    parser.add_argument("--history", default="data/generated/history.csv")
    parser.add_argument("--out", default="models")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    Path(args.out).mkdir(parents=True, exist_ok=True)
    train(args.history, args.out, args.seed)


if __name__ == "__main__":
    main()
