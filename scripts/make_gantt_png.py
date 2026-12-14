"""Save a sample Gantt chart image for the portfolio page."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from opspilot.config import PLAN_START
from opspilot.data_gen.orders import generate_orders, make_machines
from opspilot.prediction.model import Predictor
from opspilot.scheduling import cp_model
from opspilot.scheduling.jobs import build_jobs


def main() -> None:
    """Draw and save one small plan."""
    jobs = build_jobs(
        generate_orders(12, 42),
        Predictor.load("models/predictor.joblib").predict_standard_minutes,
        PLAN_START,
    )
    schedule = cp_model.solve(jobs, make_machines(), [], time_limit_seconds=5)["schedule"]
    figure, axis = plt.subplots(figsize=(12, 4))
    for item in schedule:
        axis.barh(
            item.machine_id, item.end_min - item.start_min,
            left=item.start_min, align="center",
        )
        axis.text(
            item.start_min, item.machine_id, item.order_id[-5:], fontsize=7,
        )
    axis.set_xlabel("Minutes from plan start")
    axis.set_title("OpsPilot sample plan")
    output = Path("docs/images/gantt.png")
    output.parent.mkdir(parents=True, exist_ok=True)
    figure.tight_layout()
    figure.savefig(output)
    print(f"Saved {output}")


if __name__ == "__main__":
    main()
