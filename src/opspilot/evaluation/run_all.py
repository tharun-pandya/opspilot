"""Run every evaluation and write the markdown report."""

import argparse
import json
import logging
from pathlib import Path

from opspilot.evaluation import ocr_eval, prediction_eval, schedule_eval, stress_test

logger = logging.getLogger(__name__)
START_MARKER = "<!-- RESULTS:START -->"
END_MARKER = "<!-- RESULTS:END -->"
SCREENS_START = "<!-- SCREENS:START -->"
SCREENS_END = "<!-- SCREENS:END -->"
SCREEN_FILES = ["ui-upload.png", "ui-schedule.png", "ui-disruptions.png"]


def markdown_table(headers: list[str], rows: list[list[object]]) -> str:
    """Build a small markdown table."""
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    lines.extend("| " + " | ".join(str(value) for value in row) + " |" for row in rows)
    return "\n".join(lines)


def percent(value: float) -> str:
    """Show a share as a percentage."""
    return f"{value * 100:.1f}%"


def number(value: float) -> str:
    """Show a large number with thousands separators."""
    return f"{value:,.0f}"


def ocr_section(ocr: dict) -> str:
    """Write the extraction section."""
    rows = []
    for level, item in ocr.items():
        accuracy = sum(item["field_accuracy"].values()) / len(item["field_accuracy"])
        rows.append([
            level, item["documents"], percent(item["needs_review_share"]),
            percent(accuracy), percent(item["field_error_recall"]),
            percent(item["silent_error_share"]),
        ])
    return "\n\n".join([
        "## OCR and extraction",
        markdown_table(
            ["Noise", "Documents", "Needs review", "Mean field accuracy",
             "Field error recall", "Silent error share"], rows,
        ),
        "Field error recall is the share of documents with a wrong field that were sent to review. "
        "Silent error share is the share of accepted documents that still hide a wrong field. "
        "Heavy noise goes to a human on purpose.",
    ])


def prediction_section(prediction: dict, experiment: dict) -> str:
    """Write the prediction section."""
    rows = [
        [item["model"], item["mae"], item["rmse"], item["r2"]]
        for item in prediction["results"]
    ]
    exp_rows = [
        [name, number(value["mean"]), number(value["std"])]
        for name, value in experiment["results"].items()
    ]
    return "\n\n".join([
        "## Prediction",
        markdown_table(["Model", "MAE", "RMSE", "R2"], rows),
        "The table above is the held-out order-based test split.",
        markdown_table(["Time source", "Mean tardiness", "Std tardiness"], exp_rows),
        "Planning with better time estimates changes realised tardiness in the replay.",
    ])


def schedule_section(schedule: dict) -> str:
    """Write the schedule comparison section."""
    rows = []
    for size, methods in schedule["results"].items():
        for name, item in methods.items():
            rows.append([
                size, name, number(item["weighted_tardiness"]["mean"]),
                item["late_jobs"]["mean"], number(item["makespan"]["mean"]),
                percent(item["utilisation"]["mean"]), item["runtime"]["mean"],
            ])
    return "\n\n".join([
        "## Schedule comparison",
        markdown_table(
            ["Jobs", "Method", "Weighted tardiness", "Late jobs", "Makespan",
             "Utilisation", "Runtime (s)"], rows,
        ),
        f"CP-SAT reached optimality in {schedule['cpsat_optimal']} runs and "
        f"only feasibility in {schedule['cpsat_feasible']} runs.",
    ])


def stress_section(stress: dict) -> str:
    """Write the disruption section."""
    rows = [
        [name, number(value["mean_tardiness_change"]), number(value["std_tardiness_change"]),
         value["mean_replan_seconds"]]
        for name, value in stress["results"].items()
    ]
    replan_bad = [item for item in stress["violation_cases"]
                  if item["reaction"] != "keep_plan"]
    text = (
        "Both re-plans had no validator violations; keeping the old plan can overlap "
        f"new downtime in {len(stress['violation_cases'])} cases."
        if not replan_bad
        else f"Re-plan violation cases: {replan_bad}."
    )
    return "\n\n".join([
        "## Disruptions",
        markdown_table(
            ["Reaction", "Mean tardiness change", "Std change", "Replan seconds"], rows,
        ),
        text,
    ])


LIMITS = """## Limits

- Data is synthetic; no real factory was measured.
- Every day counts as a working day; weekends and shifts are ignored.
- Setup time is inside the predicted minutes, not a separate operation.
- Only one operation can run on a machine at a time.
- In the stress test, keeping the old plan is scored on the old job list, so it is not penalised for ignoring a rush order. That makes it look better than it really is.
- Keeping the old plan after a breakdown can violate the checker; re-plans are checked and must pass.
- The Disruptions page re-plans every job. Frozen operations are used only in the stress test.
- Template B and C layouts and wording are fixed; a new form layout needs new labels in `config.py`.
- Results come from time-limited solver runs, so they change a little between machines."""


def write_report(ocr: dict, prediction: dict, experiment: dict,
                 schedule: dict, stress: dict, out_path: str) -> str:
    """Write the full evaluation report."""
    body = "\n\n".join([
        "# Evaluation report",
        ocr_section(ocr), prediction_section(prediction, experiment),
        schedule_section(schedule), stress_section(stress), LIMITS,
    ])
    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body + "\n", encoding="utf-8")
    update_readme(body)
    return body


def update_readme(body: str) -> None:
    """Insert the report into the README result markers."""
    path = Path("README.md")
    if not path.exists():
        return
    text = path.read_text(encoding="utf-8")
    if START_MARKER not in text or END_MARKER not in text:
        return
    before, rest = text.split(START_MARKER, 1)
    _, after = rest.split(END_MARKER, 1)
    text = before + START_MARKER + "\n" + body + "\n" + END_MARKER + after
    if SCREENS_START in text and SCREENS_END in text:
        before, rest = text.split(SCREENS_START, 1)
        _, after = rest.split(SCREENS_END, 1)
        links = ""
        if all(Path("docs/images", name).exists() for name in SCREEN_FILES):
            links = "\n" + "\n".join(
                f"![{name[:-4]}](docs/images/{name})" for name in SCREEN_FILES
            ) + "\n"
        text = before + SCREENS_START + links + SCREENS_END + after
    path.write_text(text, encoding="utf-8")


def main() -> None:
    """Run all experiments, with a smaller set for CI."""
    parser = argparse.ArgumentParser(description="Run the full evaluation")
    parser.add_argument("--quick", action="store_true")
    args = parser.parse_args()
    out_dir = "reports"
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    if args.quick:
        ocr = ocr_eval.evaluate(
            "data/generated", out_dir, doc_limit=50
        )
        seeds = [1, 2, 3]
        sizes = [20]
        scenarios = 8
    else:
        ocr = ocr_eval.evaluate("data/generated", out_dir)
        seeds = list(range(1, 11))
        sizes = [20, 40, 60]
        scenarios = 200
    prediction = json.loads(Path(out_dir, "prediction_results.json").read_text())
    experiment = prediction_eval.run_experiment(
        "data/generated/history.csv", out_dir, seeds, 40, 5
    )
    schedule = schedule_eval.run_experiment(out_dir, seeds, sizes, 10)
    stress = stress_test.run_experiment(out_dir, scenarios, 5, 42)
    write_report(ocr, prediction, experiment, schedule, stress,
                 "docs/evaluation_report.md")
    logger.info("Wrote docs/evaluation_report.md")


if __name__ == "__main__":
    main()
