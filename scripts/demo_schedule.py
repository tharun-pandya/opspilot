"""Print a small comparison of the three scheduling methods."""

from opspilot.config import PLAN_START
from opspilot.data_gen.orders import generate_orders, make_machines
from opspilot.prediction.model import Predictor
from opspilot.scheduling import baselines, cp_model
from opspilot.scheduling.jobs import build_jobs
from opspilot.scheduling.metrics import compute_metrics


def main() -> None:
    """Build twenty orders and compare FIFO, EDD and CP-SAT."""
    jobs = build_jobs(
        generate_orders(20, 42),
        Predictor.load("models/predictor.joblib").predict_standard_minutes,
        PLAN_START,
    )
    machines = make_machines()
    plans = {
        "FIFO": baselines.schedule_fifo(jobs, machines, []),
        "EDD": baselines.schedule_edd(jobs, machines, []),
        "CP-SAT": cp_model.solve(jobs, machines, [], time_limit_seconds=5)["schedule"],
    }
    fields = ["weighted_tardiness", "late_jobs", "makespan", "utilisation"]
    print(f"{'Method':<10}" + "".join(f"{name:>22}" for name in fields))
    for name, schedule in plans.items():
        metrics = compute_metrics(jobs, machines, schedule)
        print(f"{name:<10}" + "".join(f"{metrics[field]:>22}" for field in fields))


if __name__ == "__main__":
    main()
