"""Compare FIFO, EDD and CP-SAT on several instance sizes."""

import json
import time
from pathlib import Path

import numpy as np

from opspilot.config import PLAN_START
from opspilot.data_gen.orders import generate_orders, make_machines
from opspilot.prediction.model import Predictor
from opspilot.scheduling import baselines, cp_model
from opspilot.scheduling.checker import check_schedule
from opspilot.scheduling.jobs import build_jobs
from opspilot.scheduling.metrics import compute_metrics

METHODS = ["fifo", "edd", "cpsat"]
FIELDS = ["weighted_tardiness", "late_jobs", "makespan", "utilisation"]


def build_plan(name: str, jobs: list, machines: list, time_limit: float) -> tuple:
    """Run one method and return its schedule, optimality flag and runtime."""
    started = time.perf_counter()
    if name == "fifo":
        schedule = baselines.schedule_fifo(jobs, machines, [])
        optimal = False
    elif name == "edd":
        schedule = baselines.schedule_edd(jobs, machines, [])
        optimal = False
    else:
        solution = cp_model.solve(jobs, machines, [], time_limit_seconds=time_limit)
        schedule = solution["schedule"]
        optimal = solution["optimal"]
    return schedule, optimal, time.perf_counter() - started


def evaluate_size(size: int, seeds: list[int], predictor: object, machines: list,
                  time_limit: float) -> tuple[dict, int, int, list]:
    """Run all methods for one instance size."""
    rows = {name: [] for name in METHODS}
    optimal = 0
    total = 0
    problems = []
    for seed in seeds:
        jobs = build_jobs(
            generate_orders(size, seed), predictor.predict_standard_minutes, PLAN_START
        )
        for name in METHODS:
            schedule, solved_optimal, runtime = build_plan(name, jobs, machines, time_limit)
            if name == "cpsat":
                total += 1
                optimal += int(solved_optimal)
            found = check_schedule(jobs, machines, [], schedule)
            if found:
                problems.append({"size": size, "seed": seed, "method": name,
                                 "count": len(found)})
            rows[name].append({**compute_metrics(jobs, machines, schedule),
                               "runtime": runtime})
    summary = {
        name: {
            field: {
                "mean": round(float(np.mean([item[field] for item in rows[name]])), 3),
                "std": round(float(np.std([item[field] for item in rows[name]])), 3),
            }
            for field in FIELDS + ["runtime"]
        }
        for name in METHODS
    }
    return summary, optimal, total, problems


def run_experiment(out_dir: str, seeds: list[int], sizes: list[int],
                   time_limit: float) -> dict:
    """Run all method and size combinations and summarise the metrics."""
    predictor = Predictor.load("models/predictor.joblib")
    machines = make_machines()
    results = {}
    optimal = 0
    total = 0
    violations = []
    for size in sizes:
        summary, solved, count, problems = evaluate_size(
            size, seeds, predictor, machines, time_limit
        )
        results[str(size)] = summary
        optimal += solved
        total += count
        violations.extend(problems)
    report = {
        "seeds": seeds, "sizes": sizes, "time_limit_seconds": time_limit,
        "results": results, "cpsat_optimal": optimal,
        "cpsat_feasible": total - optimal, "violations": violations,
    }
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    (Path(out_dir) / "schedule_evaluation.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    return report
