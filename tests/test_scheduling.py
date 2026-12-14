"""Checker, solver, dispatch rules, frozen work and replay tests."""

import math
from copy import deepcopy

from opspilot.config import PLAN_START
from opspilot.core.types import Downtime, Job, Op, ScheduledOp
from opspilot.data_gen.orders import generate_orders, make_machines
from opspilot.prediction.model import GlobalMeanBaseline
from opspilot.scheduling import baselines, cp_model
from opspilot.scheduling.checker import check_schedule
from opspilot.scheduling.jobs import build_jobs, duration_on_machine
from opspilot.scheduling.metrics import compute_metrics
from opspilot.scheduling.replay import replay_with_actual


def make_jobs(count: int = 2) -> list[Job]:
    jobs = []
    for index in range(count):
        order_id = f"ORD-{index + 1:05d}"
        jobs.append(Job(
            order_id=order_id, family="gear", priority="high", weight=3,
            due_min=1000, issue_date=PLAN_START,
            ops=[
                Op(order_id, 0, "cutting", 100),
                Op(order_id, 1, "milling", 100),
            ],
        ))
    return jobs


def good_schedule(jobs: list[Job], machines: list) -> list[ScheduledOp]:
    schedule = []
    start = 0
    for job in jobs:
        for op in job.ops:
            machine = next(item for item in machines if item.machine_type == op.op_type)
            duration = duration_on_machine(op, machine)
            schedule.append(ScheduledOp(
                job.order_id, op.op_index, op.op_type, machine.machine_id,
                start, start + duration,
            ))
            start += duration
    return schedule


def codes(schedule: list[ScheduledOp], jobs: list[Job], machines: list,
          downtimes: list[Downtime] | None = None) -> set[str]:
    return {item.code for item in check_schedule(jobs, machines, downtimes or [], schedule)}


def test_checker_accepts_good_schedule():
    machines = make_machines()
    jobs = make_jobs()
    assert check_schedule(jobs, machines, [], good_schedule(jobs, machines)) == []


def test_checker_catches_each_violation():
    machines = make_machines()
    jobs = make_jobs()
    original = good_schedule(jobs, machines)
    cases = {}

    missing = deepcopy(original)
    missing.pop()
    cases["missing_op"] = (missing, [])

    duplicate = deepcopy(original)
    duplicate.append(deepcopy(duplicate[0]))
    cases["duplicate_op"] = (duplicate, [])

    unknown = deepcopy(original)
    unknown[0].order_id = "ORD-99999"
    cases["unknown_op"] = (unknown, [])

    wrong_machine = deepcopy(original)
    wrong_machine[0].machine_id = "XXX-1"
    cases["unknown_machine"] = (wrong_machine, [])

    wrong_type = deepcopy(original)
    wrong_type[0].machine_id = "MIL-1"
    cases["wrong_machine_type"] = (wrong_type, [])

    wrong_duration = deepcopy(original)
    wrong_duration[0].end_min += 1
    cases["wrong_duration"] = (wrong_duration, [])

    negative = deepcopy(original)
    negative[0].start_min -= 10
    negative[0].end_min -= 10
    cases["negative_start"] = (negative, [])

    overlap = deepcopy(original)
    duration = overlap[2].end_min - overlap[2].start_min
    overlap[2].start_min = 0
    overlap[2].end_min = duration
    cases["machine_overlap"] = (overlap, [])

    downtime = Downtime("CUT-1", 0, 100, "breakdown")
    cases["downtime_overlap"] = (original, [downtime])

    for expected, (schedule, windows) in cases.items():
        assert expected in codes(schedule, jobs, machines, windows), expected


def test_all_methods_pass_checker_on_small_instances():
    machines = make_machines()
    predictor = GlobalMeanBaseline().fit(
        [{"family": "gear", "op_type": "cutting", "quantity": 100}], [100]
    )
    for seed in range(10):
        jobs = build_jobs(generate_orders(6, seed), predictor.predict_standard_minutes,
                          PLAN_START)
        plans = {
            "fifo": baselines.schedule_fifo(jobs, machines, []),
            "edd": baselines.schedule_edd(jobs, machines, []),
            "cpsat": cp_model.solve(jobs, machines, [], time_limit_seconds=2)["schedule"],
        }
        for name, schedule in plans.items():
            assert codes(schedule, jobs, machines) == set(), (seed, name)


def test_cpsat_no_worse_than_edd():
    machines = make_machines()
    predictor = GlobalMeanBaseline().fit(
        [{"family": "gear", "op_type": "cutting", "quantity": 100}], [100]
    )
    for seed in range(10):
        jobs = build_jobs(generate_orders(6, seed), predictor.predict_standard_minutes,
                          PLAN_START)
        edd = baselines.schedule_edd(jobs, machines, [])
        cpsat = cp_model.solve(jobs, machines, [], time_limit_seconds=2)["schedule"]
        cpsat_value = compute_metrics(jobs, machines, cpsat)["weighted_tardiness"]
        edd_value = compute_metrics(jobs, machines, edd)["weighted_tardiness"]
        assert cpsat_value <= edd_value


def test_frozen_ops_stay_fixed():
    machines = make_machines()
    jobs = build_jobs(generate_orders(6, 1), GlobalMeanBaseline().fit(
        [{"family": "gear", "op_type": "cutting", "quantity": 1}], [10]
    ).predict_standard_minutes, PLAN_START)
    first = cp_model.solve(jobs, machines, [], time_limit_seconds=2)["schedule"]
    frozen = {
        (item.order_id, item.op_index): (item.machine_id, item.start_min)
        for item in first[:3]
    }
    second = cp_model.solve(
        jobs, machines, [], time_limit_seconds=2, frozen=frozen, not_before=0
    )["schedule"]
    for item in second:
        key = (item.order_id, item.op_index)
        if key in frozen:
            assert (item.machine_id, item.start_min) == frozen[key]


def test_replay_with_planned_durations_is_identical():
    machines = make_machines()
    jobs = build_jobs(generate_orders(6, 2), GlobalMeanBaseline().fit(
        [{"family": "gear", "op_type": "cutting", "quantity": 1}], [10]
    ).predict_standard_minutes, PLAN_START)
    plan = baselines.schedule_edd(jobs, machines, [])
    actual = {(job.order_id, op.op_index): op.standard_minutes
              for job in jobs for op in job.ops}
    replayed = replay_with_actual(plan, actual, machines, [])
    assert [(item.order_id, item.op_index, item.machine_id, item.start_min, item.end_min)
            for item in replayed] == [
                (item.order_id, item.op_index, item.machine_id, item.start_min, item.end_min)
                for item in plan
            ]


def test_duration_uses_ceiling():
    op = Op("ORD-00001", 0, "cutting", 100)
    assert duration_on_machine(op, next(item for item in make_machines()
                                        if item.machine_id == "MIL-1")) == math.ceil(100 / 1.1)
