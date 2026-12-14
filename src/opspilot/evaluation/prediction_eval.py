"""Measure how prediction quality changes realised weighted tardiness."""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from opspilot.config import PLAN_START, ROUTES
from opspilot.data_gen import process_model
from opspilot.data_gen.orders import generate_orders, make_machines
from opspilot.prediction.model import FamilyOpMeanBaseline, Predictor
from opspilot.scheduling import cp_model
from opspilot.scheduling.checker import check_schedule
from opspilot.scheduling.jobs import build_jobs
from opspilot.scheduling.metrics import compute_metrics
from opspilot.scheduling.replay import replay_with_actual

METHODS = ["family_op_mean", "predictor", "true_standard"]


def true_minutes(family: str, op_type: str, quantity: int) -> int:
    """Return the hidden true standard minutes for one operation."""
    return int(round(process_model.standard_minutes(family, op_type, quantity)))


def actual_for(orders: list) -> dict:
    """Return true standard minutes per operation for replay."""
    return {
        (order.order_id, index): process_model.standard_minutes(
            order.family, op_type, order.quantity
        )
        for order in orders
        for index, op_type in enumerate(ROUTES[order.family])
    }


def plan_and_replay(orders: list, estimates: dict, machines: list,
                    actual: dict, time_limit: float, seed: int,
                    violations: list) -> dict:
    """Plan with each estimate and replay the plan with true times."""
    results = {}
    for name, predict in estimates.items():
        jobs = build_jobs(orders, predict, PLAN_START)
        solution = cp_model.solve(jobs, machines, [], time_limit_seconds=time_limit)
        schedule = solution["schedule"]
        found = check_schedule(jobs, machines, [], schedule)
        if found:
            violations.append({"seed": seed, "method": name, "violations": len(found)})
        realised = replay_with_actual(schedule, actual, machines, [])
        results[name] = compute_metrics(jobs, machines, realised)["weighted_tardiness"]
    return results


def run_experiment(
    history_path: str, out_dir: str, seeds: list[int], n_jobs: int, time_limit: float
) -> dict:
    """Plan with three time estimates and replay each plan with true times."""
    frame = pd.read_csv(history_path)
    history = frame[["family", "op_type", "quantity"]].to_dict("records")
    targets = frame["standard_minutes"].to_numpy(dtype=float)
    baseline = FamilyOpMeanBaseline().fit(history, targets)
    predictor = Predictor.load("models/predictor.joblib")
    machines = make_machines()
    estimates = {
        "family_op_mean": baseline.predict_standard_minutes,
        "predictor": predictor.predict_standard_minutes,
        "true_standard": true_minutes,
    }
    values = {name: [] for name in METHODS}
    violations = []
    for seed in seeds:
        orders = generate_orders(n_jobs, seed)
        results = plan_and_replay(
            orders, estimates, machines, actual_for(orders), time_limit, seed, violations
        )
        for name in METHODS:
            values[name].append(results[name])
    summary = {
        name: {
            "mean": round(float(np.mean(values[name])), 3),
            "std": round(float(np.std(values[name])), 3),
        }
        for name in METHODS
    }
    report = {
        "seeds": seeds, "jobs_per_instance": n_jobs,
        "results": summary, "violations": violations,
    }
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    (Path(out_dir) / "prediction_experiment.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    return report
