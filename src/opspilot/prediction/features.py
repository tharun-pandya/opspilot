"""Feature columns shared by training and prediction."""

import math

import pandas as pd

from opspilot.config import MACHINE_TYPES, PRODUCT_FAMILIES

FEATURE_NAMES = (
    [f"family_{name}" for name in PRODUCT_FAMILIES]
    + [f"op_{name}" for name in MACHINE_TYPES]
    + ["quantity", "log_quantity"]
)


def make_row(family: str, op_type: str, quantity: int) -> dict:
    """Return one feature row for a family, operation and quantity."""
    if family not in PRODUCT_FAMILIES:
        raise ValueError(f"Unknown product family: {family}")
    if op_type not in MACHINE_TYPES:
        raise ValueError(f"Unknown operation type: {op_type}")
    row = {name: 0.0 for name in FEATURE_NAMES}
    row[f"family_{family}"] = 1.0
    row[f"op_{op_type}"] = 1.0
    row["quantity"] = float(quantity)
    row["log_quantity"] = math.log(max(1, quantity))
    return row


def frame_from_records(records: list[dict]) -> pd.DataFrame:
    """Build the training or prediction frame in a fixed column order."""
    rows = [make_row(item["family"], item["op_type"], int(item["quantity"]))
            for item in records]
    return pd.DataFrame(rows, columns=FEATURE_NAMES)


def as_records(values: object) -> list[dict]:
    """Accept either a frame or a list of records."""
    if isinstance(values, pd.DataFrame):
        return values.to_dict("records")
    return list(values)
