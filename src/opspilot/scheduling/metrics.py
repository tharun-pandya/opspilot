"""Schedule quality numbers computed from a checked schedule."""

from collections import defaultdict

from opspilot.core.types import Job, Machine, ScheduledOp


def compute_metrics(
    jobs: list[Job], machines: list[Machine], schedule: list[ScheduledOp]
) -> dict:
    """Return tardiness, flow time and utilisation figures."""
    by_job = defaultdict(list)
    for item in schedule:
        by_job[item.order_id].append(item)
    weighted = 0.0
    total = 0.0
    late_jobs = 0
    flows = []
    for job in jobs:
        items = by_job[job.order_id]
        end = max((item.end_min for item in items), default=0)
        tardy = max(0, end - job.due_min)
        weighted += job.weight * tardy
        total += tardy
        if tardy > 0:
            late_jobs += 1
        flows.append(end)
    makespan = max((item.end_min for item in schedule), default=0)
    busy = sum(item.end_min - item.start_min for item in schedule)
    denominator = makespan * len(machines)
    return {
        "weighted_tardiness": round(weighted, 3),
        "total_tardiness": round(total, 3),
        "late_jobs": late_jobs,
        "makespan": makespan,
        "utilisation": round(busy / denominator, 4) if denominator else 0.0,
        "average_flow_time": round(sum(flows) / len(flows), 3) if flows else 0.0,
    }
