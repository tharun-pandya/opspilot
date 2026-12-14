"""Measure extraction accuracy and how often review catches wrong fields."""

import json
from pathlib import Path

from opspilot.extraction.run_folder import run_folder

FIELDS = ["order_id", "customer", "family", "quantity", "issue_date", "due_date", "priority"]
NOISE_LEVELS = ["clean", "light", "heavy"]


def is_match(name: str, extracted: object, truth: object) -> bool:
    """Compare one extracted value with its ground truth."""
    if name == "priority":
        return str(extracted).lower() == str(truth).lower()
    return str(extracted) == str(truth)


def tally(orders: list[dict]) -> dict:
    """Count matches and the kinds of review outcomes."""
    matches = {name: 0 for name in FIELDS}
    wrong_records = 0
    reviewed_wrong = 0
    silent = 0
    accepted = 0
    for record in orders:
        wrong_here = 0
        for name in FIELDS:
            value = record["fields"][name]["value"]
            if is_match(name, value, record["truth"][name]):
                matches[name] += 1
            else:
                wrong_here += 1
        needs_review = record["status"] == "needs_review"
        if wrong_here:
            wrong_records += 1
            reviewed_wrong += int(needs_review)
        if not needs_review:
            accepted += 1
            silent += int(wrong_here > 0)
    return {
        "matches": matches, "wrong_records": wrong_records,
        "reviewed_wrong": reviewed_wrong, "silent": silent, "accepted": accepted,
    }


def evaluate_level(level: str, folder: str, doc_limit: int | None, out_dir: str) -> dict:
    """Run one noise level and return its accuracy and review numbers."""
    report_path = str(Path(out_dir) / f"ocr_results_{level}.json")
    report = run_folder(folder, report_path, doc_limit)
    orders = report["orders"]
    counts = tally(orders)
    total = len(orders)
    accepted = counts["accepted"]
    return {
        "documents": total,
        "accepted": accepted,
        "needs_review": total - accepted,
        "needs_review_share": round((total - accepted) / total, 4) if total else 0.0,
        "field_accuracy": {
            name: round(counts["matches"][name] / total, 4) if total else 0.0
            for name in FIELDS
        },
        "field_error_recall": round(counts["reviewed_wrong"] / counts["wrong_records"], 4)
        if counts["wrong_records"] else 0.0,
        "silent_error_share": round(counts["silent"] / accepted, 4) if accepted else 0.0,
        "wrong_records": counts["wrong_records"],
    }


def evaluate(data_dir: str, out_dir: str, doc_limit: int | None = None) -> dict:
    """Evaluate all noise levels and write one JSON report."""
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    result = {
        level: evaluate_level(
            level, str(Path(data_dir) / level), doc_limit, out_dir
        )
        for level in NOISE_LEVELS
    }
    (Path(out_dir) / "ocr_evaluation.json").write_text(
        json.dumps(result, indent=2), encoding="utf-8"
    )
    return result
