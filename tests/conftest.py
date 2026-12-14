"""Shared test setup with a temporary database and trained model."""

import os
import tempfile
from pathlib import Path

import pytest

TEST_DIR = Path(tempfile.mkdtemp(prefix="opspilot_test_"))
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DIR / 'test.db'}"


@pytest.fixture(scope="session")
def clean_image() -> Path:
    """Return the first clean generated document."""
    image = Path("data/generated/clean/ORD-00001_A_clean.png")
    if not image.exists():
        pytest.skip("Run the data generation step first")
    return image


@pytest.fixture(scope="session")
def small_predictor():
    """Train a tiny predictor for API and scheduling tests."""
    import numpy as np
    import pandas as pd

    from opspilot.prediction.model import Predictor

    records = [
        {"family": family, "op_type": op_type, "quantity": quantity}
        for family in ["gear", "shaft", "bracket", "housing", "flange"]
        for op_type in ["cutting", "milling", "drilling", "finishing"]
        for quantity in [10, 50, 100, 200, 400]
    ]
    targets = np.array([30.0 + index * 0.5 for index in range(len(records))])
    frame = pd.DataFrame(records)
    return Predictor().fit(frame, targets)
