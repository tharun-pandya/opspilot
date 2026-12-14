"""Build scheduler jobs from orders and a machine time predictor."""

import math
from collections.abc import Callable
from datetime import date

from opspilot.config import PRIORITY_WEIGHTS, ROUTES
from opspilot.core.timeutil import date_to_due_minute
from opspilot.core.types import Job, Machine, Op, Order


def build_jobs(
    orders: list[Order],
    predict: Callable[[str, str, int], int],
    plan_start: date,
) -> list[Job]:
    """Return one job per order with predicted operation times."""
    jobs = []
    for order in orders:
        ops = [
            Op(order.order_id, index, op_type, max(1, predict(order.family, op_type, order.quantity)))
            for index, op_type in enumerate(ROUTES[order.family])
        ]
        jobs.append(
            Job(
                order_id=order.order_id,
                family=order.family,
                priority=order.priority,
                weight=PRIORITY_WEIGHTS[order.priority],
                due_min=date_to_due_minute(order.due_date, plan_start),
                issue_date=order.issue_date,
                ops=ops,
            )
        )
    return jobs


def duration_on_machine(op: Op, machine: Machine) -> int:
    """Return the whole minutes an operation needs on one machine."""
    return max(1, math.ceil(op.standard_minutes / machine.speed))
