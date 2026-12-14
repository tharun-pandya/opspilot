"""Independent schedule checker.

This module never imports the solver or the dispatch baselines. It recomputes
durations itself so a mistake in the solver cannot hide a bad schedule.
"""

import math
from collections import Counter, defaultdict

from opspilot.core.types import Downtime, Job, Machine, ScheduledOp, Violation


def check_schedule(
    jobs: list[Job],
    machines: list[Machine],
    downtimes: list[Downtime],
    schedule: list[ScheduledOp],
) -> list[Violation]:
    """Return every violation found in a schedule."""
    violations = []
    expected = {(job.order_id, op.op_index): op for job in jobs for op in job.ops}
    actual = Counter((item.order_id, item.op_index) for item in schedule)
    violations.extend(count_violations(expected, actual))
    machine_by_id = {item.machine_id: item for item in machines}
    op_by_key = {(item.order_id, item.op_index): item for item in schedule}
    violations.extend(item_violations(schedule, expected, machine_by_id))
    violations.extend(order_violations(jobs, op_by_key))
    violations.extend(overlap_violations(schedule, downtimes))
    return violations


def count_violations(expected: dict, actual: Counter) -> list[Violation]:
    """Check that every operation is scheduled exactly once."""
    violations = []
    for key, count in actual.items():
        if key not in expected:
            violations.append(Violation("unknown_op", f"Unexpected operation {key}"))
        elif count != 1:
            violations.append(Violation("duplicate_op", f"Operation {key} appears {count} times"))
    for key in expected:
        if key not in actual:
            violations.append(Violation("missing_op", f"Operation {key} is not scheduled"))
    return violations


def item_violations(
    schedule: list[ScheduledOp], expected: dict, machines: dict[str, Machine]
) -> list[Violation]:
    """Check machine type, duration and start time of each operation."""
    violations = []
    for item in schedule:
        op = expected.get((item.order_id, item.op_index))
        if op is None:
            continue
        machine = machines.get(item.machine_id)
        if machine is None:
            violations.append(Violation("unknown_machine", f"No machine {item.machine_id}"))
            continue
        if machine.machine_type != op.op_type:
            violations.append(Violation(
                "wrong_machine_type",
                f"{item.order_id} op {item.op_index} uses {machine.machine_type} "
                f"instead of {op.op_type}",
            ))
        wanted = max(1, math.ceil(op.standard_minutes / machine.speed))
        if item.end_min - item.start_min != wanted:
            violations.append(Violation(
                "wrong_duration",
                f"{item.order_id} op {item.op_index} has duration "
                f"{item.end_min - item.start_min}, expected {wanted}",
            ))
        if item.start_min < 0:
            violations.append(Violation(
                "negative_start", f"{item.order_id} op {item.op_index} starts before zero"
            ))
    return violations


def order_violations(jobs: list[Job], scheduled: dict) -> list[Violation]:
    """Check that each job runs its operations in route order."""
    violations = []
    for job in jobs:
        for index in range(len(job.ops) - 1):
            first = scheduled.get((job.order_id, index))
            second = scheduled.get((job.order_id, index + 1))
            if first and second and first.end_min > second.start_min:
                violations.append(Violation(
                    "wrong_op_order",
                    f"{job.order_id} op {index + 1} starts before op {index} ends",
                ))
    return violations


def overlap_violations(
    schedule: list[ScheduledOp], downtimes: list[Downtime]
) -> list[Violation]:
    """Check overlaps between operations and with downtime windows."""
    violations = []
    by_machine = defaultdict(list)
    for item in schedule:
        by_machine[item.machine_id].append(item)
    for machine_id, items in by_machine.items():
        ordered = sorted(items, key=lambda item: item.start_min)
        for index in range(len(ordered) - 1):
            if ordered[index].end_min > ordered[index + 1].start_min:
                violations.append(Violation(
                    "machine_overlap",
                    f"{ordered[index].order_id} overlaps {ordered[index + 1].order_id} "
                    f"on {machine_id}",
                ))
        for item in ordered:
            for window in downtimes:
                if (window.machine_id == machine_id
                        and item.start_min < window.end_min
                        and item.end_min > window.start_min):
                    violations.append(Violation(
                        "downtime_overlap",
                        f"{item.order_id} overlaps downtime on {machine_id}",
                    ))
    return violations
