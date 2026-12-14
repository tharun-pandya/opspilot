"""Disruption scenarios compared with three reactions."""

import json
import random
import time
from datetime import timedelta
from pathlib import Path

import numpy as np

from opspilot.config import PLAN_START, PRODUCT_FAMILIES, ROUTES
from opspilot.core.types import Downtime, Order
from opspilot.data_gen import process_model
from opspilot.data_gen.orders import CUSTOMERS, generate_orders, make_machines
from opspilot.prediction.model import Predictor
from opspilot.scheduling import baselines, cp_model
from opspilot.scheduling.checker import check_schedule
from opspilot.scheduling.jobs import build_jobs
from opspilot.scheduling.metrics import compute_metrics
from opspilot.scheduling.replay import replay_with_actual

REACTIONS = ["keep_plan", "edd_replan", "cpsat_replan"]


def make_rush_order(rng: random.Random) -> Order:
    """Return one urgent order that arrives late."""
    return Order(
        order_id="ORD-99999",
        customer=rng.choice(CUSTOMERS),
        family=rng.choice(PRODUCT_FAMILIES),
        quantity=rng.randint(20, 120),
        issue_date=PLAN_START,
        due_date=PLAN_START + timedelta(days=2),
        priority="urgent",
    )


def actual_for(orders: list[Order]) -> dict:
    """Return true standard minutes per operation for replay."""
    return {
        (order.order_id, index): process_model.standard_minutes(
            order.family, op_type, order.quantity
        )
        for order in orders
        for index, op_type in enumerate(ROUTES[order.family])
    }


def make_disruption(rng: random.Random, case: int, orders: list,
                    machines: list, arrival: int) -> tuple[list, list]:
    """Return the changed order list and downtime windows for one case."""
    if case % 2 == 0:
        machine = rng.choice(machines)
        duration = rng.randint(60, 240)
        window = Downtime(machine.machine_id, arrival, arrival + duration, "breakdown")
        return orders, [window]
    return orders + [make_rush_order(rng)], []


def react(name: str, jobs: list, machines: list, windows: list,
          base_schedule: list, frozen: dict, arrival: int, time_limit: float) -> tuple:
    """Build one reaction plan and return it with its runtime."""
    started = time.perf_counter()
    if name == "edd_replan":
        schedule = baselines.schedule_edd(jobs, machines, windows)
    elif name == "cpsat_replan":
        solution = cp_model.solve(
            jobs, machines, windows, time_limit_seconds=time_limit,
            frozen=frozen, not_before=arrival,
        )
        schedule = solution["schedule"]
    else:
        schedule = base_schedule
    return schedule, time.perf_counter() - started


def run_case(case: int, predictor: object, machines: list,
             time_limit: float, seed: int) -> tuple[dict, dict, list]:
    """Run one disruption scenario through all three reactions."""
    rng = random.Random(seed + case)
    orders = generate_orders(40, seed + case)
    jobs = build_jobs(orders, predictor.predict_standard_minutes, PLAN_START)
    base = cp_model.solve(jobs, machines, [], time_limit_seconds=time_limit)
    base_schedule = base["schedule"]
    original = compute_metrics(jobs, machines, base_schedule)["weighted_tardiness"]
    makespan = max(1, max((item.end_min for item in base_schedule), default=1))
    arrival = rng.randrange(0, int(0.6 * makespan) + 1)
    new_orders, windows = make_disruption(rng, case, orders, machines, arrival)
    frozen = {
        (item.order_id, item.op_index): (item.machine_id, item.start_min)
        for item in base_schedule if item.end_min <= arrival
    }
    new_jobs = build_jobs(new_orders, predictor.predict_standard_minutes, PLAN_START)
    actual = actual_for(new_orders)
    changes = {}
    runtimes = {}
    bad_cases = []
    for name in REACTIONS:
        schedule, runtime = react(
            name, new_jobs if name != "keep_plan" else jobs,
            machines, windows, base_schedule, frozen, arrival, time_limit,
        )
        scored_jobs = new_jobs if name != "keep_plan" else jobs
        found = check_schedule(scored_jobs, machines, windows, schedule)
        if found:
            bad_cases.append({"case": case, "reaction": name, "count": len(found)})
        realised = replay_with_actual(schedule, actual, machines, windows)
        value = compute_metrics(scored_jobs, machines, realised)["weighted_tardiness"]
        changes[name] = value - original
        runtimes[name] = runtime
    return changes, runtimes, bad_cases


def run_experiment(
    out_dir: str, n_scenarios: int, time_limit: float, seed: int
) -> dict:
    """Run disruption scenarios and compare the three reactions."""
    predictor = Predictor.load("models/predictor.joblib")
    machines = make_machines()
    changes = {name: [] for name in REACTIONS}
    runtimes = {name: [] for name in REACTIONS}
    bad_cases = []
    for case in range(n_scenarios):
        case_changes, case_runtimes, problems = run_case(
            case, predictor, machines, time_limit, seed
        )
        bad_cases.extend(problems)
        for name in REACTIONS:
            changes[name].append(case_changes[name])
            runtimes[name].append(case_runtimes[name])
    summary = {
        name: {
            "mean_tardiness_change": round(float(np.mean(changes[name])), 3),
            "std_tardiness_change": round(float(np.std(changes[name])), 3),
            "mean_replan_seconds": round(float(np.mean(runtimes[name])), 4),
        }
        for name in REACTIONS
    }
    report = {
        "scenarios": n_scenarios, "seed": seed, "results": summary,
        "violation_cases": bad_cases,
    }
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    (Path(out_dir) / "stress_test.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    return report
