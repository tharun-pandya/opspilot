"""Small helpers shared by the schedule and explanation routes."""

from opspilot.config import (
    PLAN_START,
    PRIORITY_WEIGHTS,
    ROUTES,
    WORK_MINUTES_PER_DAY,
)
from opspilot.core.types import Job, Machine, Op, Order


def machine_from_dict(item: dict) -> Machine:
    """Build a Machine from configuration."""
    return Machine(item["machine_id"], item["machine_type"], item["speed"])


def job_rows(jobs: list, schedule: list) -> list[dict]:
    """Build the per-job rows of the schedule response."""
    result = []
    for job in jobs:
        end = max((item.end_min for item in schedule
                   if item.order_id == job.order_id), default=0)
        result.append({
            "order_id": job.order_id,
            "priority": job.priority,
            "due_min": job.due_min,
            "end_min": end,
            "late_minutes": max(0, end - job.due_min),
        })
    return result


def jobs_for_explain(orders: list[Order]) -> list[Job]:
    """Rebuild job metadata from orders for the explanation endpoint."""
    plan_start = min((order.issue_date for order in orders), default=PLAN_START)
    jobs = []
    for order in orders:
        if order.family not in ROUTES:
            continue
        ops = [
            Op(order.order_id, index, op_type, 0)
            for index, op_type in enumerate(ROUTES[order.family])
        ]
        jobs.append(Job(
            order_id=order.order_id,
            family=order.family,
            priority=order.priority,
            weight=PRIORITY_WEIGHTS[order.priority],
            due_min=(order.due_date - plan_start).days * WORK_MINUTES_PER_DAY
            + WORK_MINUTES_PER_DAY,
            issue_date=order.issue_date,
            ops=ops,
        ))
    return jobs
