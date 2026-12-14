"""Predictors for standard machine minutes, plus simple baselines."""

import json
import math
from pathlib import Path

import joblib
import numpy as np
import sklearn
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.pipeline import Pipeline

from opspilot.prediction.features import (
    FEATURE_NAMES,
    as_records,
    frame_from_records,
    make_row,
)


def validate_names(family: str, op_type: str, quantity: int) -> None:
    """Reject field values that cannot be turned into features."""
    make_row(family, op_type, quantity)


def to_minutes(value: float) -> int:
    """Round a prediction up to a whole minute, never below one."""
    return max(1, int(math.ceil(float(value))))


class Predictor:
    """Gradient boosting model over the shared feature columns."""

    def __init__(self) -> None:
        self.pipeline = Pipeline(
            [("model", HistGradientBoostingRegressor(random_state=42, max_iter=150))]
        )
        self.row_count = 0

    def fit(self, values: object, targets: object) -> "Predictor":
        """Fit the model on feature rows and standard minute targets."""
        frame = frame_from_records(as_records(values))
        self.row_count = len(frame)
        self.pipeline.fit(frame[FEATURE_NAMES], np.asarray(targets, dtype=float))
        return self

    def predict_many(self, values: object) -> np.ndarray:
        """Return predicted standard minutes for many records."""
        frame = frame_from_records(as_records(values))
        return self.pipeline.predict(frame[FEATURE_NAMES])

    def predict_standard_minutes(self, family: str, op_type: str, quantity: int) -> int:
        """Return one rounded prediction."""
        validate_names(family, op_type, quantity)
        return to_minutes(self.predict_many([{
            "family": family, "op_type": op_type, "quantity": quantity
        }])[0])

    def save(self, path: str, metrics: dict | None = None) -> None:
        """Save the model and a small metadata file."""
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self.pipeline, target)
        metadata = {
            "feature_names": FEATURE_NAMES,
            "training_row_count": self.row_count,
            "sklearn_version": sklearn.__version__,
            "test_mae": None,
            "test_rmse": None,
        }
        if metrics:
            metadata["test_mae"] = metrics.get("mae")
            metadata["test_rmse"] = metrics.get("rmse")
        target.with_suffix(".json").write_text(
            json.dumps(metadata, indent=2), encoding="utf-8"
        )

    @classmethod
    def load(cls, path: str) -> "Predictor":
        """Load a saved model."""
        predictor = cls()
        predictor.pipeline = joblib.load(path)
        metadata_path = Path(path).with_suffix(".json")
        if metadata_path.exists():
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            predictor.row_count = metadata.get("training_row_count", 0)
        return predictor


class GlobalMeanBaseline:
    """Predict the mean of all training times."""

    def __init__(self) -> None:
        self.mean = 0.0

    def fit(self, values: object, targets: object) -> "GlobalMeanBaseline":
        """Store the global mean."""
        self.mean = float(np.mean(np.asarray(targets, dtype=float)))
        return self

    def predict_many(self, values: object) -> np.ndarray:
        """Return the global mean for every record."""
        return np.full(len(as_records(values)), self.mean)

    def predict_standard_minutes(self, family: str, op_type: str, quantity: int) -> int:
        """Return one rounded prediction."""
        validate_names(family, op_type, quantity)
        return to_minutes(self.mean)


class FamilyOpMeanBaseline:
    """Predict the mean for a family and operation pair."""

    def __init__(self) -> None:
        self.means: dict[tuple[str, str], float] = {}
        self.fallback = 0.0

    def fit(self, values: object, targets: object) -> "FamilyOpMeanBaseline":
        """Store a mean per family and operation."""
        records = as_records(values)
        numbers = np.asarray(targets, dtype=float)
        self.fallback = float(np.mean(numbers))
        for index, record in enumerate(records):
            key = (record["family"], record["op_type"])
            self.means.setdefault(key, []).append(numbers[index])
        self.means = {key: float(np.mean(items)) for key, items in self.means.items()}
        return self

    def predict_many(self, values: object) -> np.ndarray:
        """Return the group mean for every record."""
        return np.array([
            self.means.get((item["family"], item["op_type"]), self.fallback)
            for item in as_records(values)
        ])

    def predict_standard_minutes(self, family: str, op_type: str, quantity: int) -> int:
        """Return one rounded prediction."""
        validate_names(family, op_type, quantity)
        value = self.means.get((family, op_type), self.fallback)
        return to_minutes(value)


class LinearPerGroupBaseline:
    """Fit a straight line of quantity against time per group."""

    def __init__(self) -> None:
        self.lines: dict[tuple[str, str], tuple[float, float]] = {}
        self.fallback = 0.0

    def fit(self, values: object, targets: object) -> "LinearPerGroupBaseline":
        """Fit one line per family and operation."""
        records = as_records(values)
        numbers = np.asarray(targets, dtype=float)
        self.fallback = float(np.mean(numbers))
        groups: dict[tuple[str, str], list[tuple[float, float]]] = {}
        for index, record in enumerate(records):
            key = (record["family"], record["op_type"])
            groups.setdefault(key, []).append((float(record["quantity"]), numbers[index]))
        for key, items in groups.items():
            quantities = np.array([item[0] for item in items])
            minutes = np.array([item[1] for item in items])
            if len(items) < 2 or np.ptp(quantities) == 0:
                self.lines[key] = (0.0, float(np.mean(minutes)))
            else:
                slope, intercept = np.polyfit(quantities, minutes, 1)
                self.lines[key] = (float(slope), float(intercept))
        return self

    def predict_many(self, values: object) -> np.ndarray:
        """Return predicted minutes for every record."""
        results = []
        for item in as_records(values):
            key = (item["family"], item["op_type"])
            slope, intercept = self.lines.get(key, (0.0, self.fallback))
            results.append(slope * float(item["quantity"]) + intercept)
        return np.array(results)

    def predict_standard_minutes(self, family: str, op_type: str, quantity: int) -> int:
        """Return one rounded prediction."""
        validate_names(family, op_type, quantity)
        slope, intercept = self.lines.get((family, op_type), (0.0, self.fallback))
        return to_minutes(slope * quantity + intercept)
