"""Explain why a job waited in a finished schedule."""

from opspilot.core.types import Downtime, Job, ScheduledOp


def explain_job(
    order_id: str,
    schedule: list[ScheduledOp],
    jobs: list[Job],
    downtimes: list[Downtime],
) -> dict:
    """Return structured reasons and a text explanation for one job."""
    job = next((item for item in jobs if item.order_id == order_id), None)
    if job is None:
        raise ValueError(f"Unknown order id: {order_id}")
    by_job = sorted(
        (item for item in schedule if item.order_id == order_id),
        key=lambda item: item.op_index,
    )
    end_min = max((item.end_min for item in by_job), default=0)
    late = end_min - job.due_min
    steps = [step_details(index, by_job, schedule, downtimes)
             for index in range(len(by_job))]
    result = {
        "order_id": order_id,
        "priority": job.priority,
        "due_min": job.due_min,
        "end_min": end_min,
        "late_minutes": max(0, late),
        "steps": steps,
        "text": explain_text(order_id, job.due_min, end_min, late, steps),
    }
    return result


def step_details(
    index: int,
    by_job: list[ScheduledOp],
    schedule: list[ScheduledOp],
    downtimes: list[Downtime],
) -> dict:
    """Describe what happened before one operation."""
    item = by_job[index]
    before = [op for op in schedule
              if op.machine_id == item.machine_id
              and op.end_min <= item.start_min
              and op.order_id != item.order_id]
    blocking = max(before, key=lambda op: op.end_min, default=None)
    available = blocking.end_min if blocking else 0
    downtime_hit = any(
        window.machine_id == item.machine_id
        and window.end_min > available
        and window.start_min < item.start_min
        for window in downtimes
    )
    previous_op = by_job[index - 1] if index > 0 else None
    return {
        "op_index": item.op_index,
        "op_type": item.op_type,
        "machine_id": item.machine_id,
        "start_min": item.start_min,
        "end_min": item.end_min,
        "blocking_job": blocking.order_id if blocking else None,
        "blocked_by_downtime": downtime_hit,
        "blocked_by_previous_op": previous_op is not None
        and previous_op.end_min == item.start_min,
    }


def explain_text(order_id: str, due_min: int, end_min: int, late: int, steps: list[dict]) -> str:
    """Turn structured steps into plain sentences."""
    lines = [f"Order {order_id} was due at minute {due_min} and finished at minute {end_min}."]
    if late > 0:
        lines.append(f"It was {late} minutes late.")
    else:
        lines.append(f"It was {-late} minutes early.")
    for step in steps:
        lines.append(
            f"Operation {step['op_index']} ({step['op_type']}) ran on "
            f"{step['machine_id']} from minute {step['start_min']} to {step['end_min']}."
        )
        if step["blocking_job"]:
            lines.append(f"  It waited for {step['blocking_job']} on that machine.")
        if step["blocked_by_downtime"]:
            lines.append("  A downtime window also delayed it.")
        if step["blocked_by_previous_op"]:
            lines.append("  Its previous operation finished just as it started.")
    if not steps:
        lines.append("It has no operations in the latest schedule.")
    return "\n".join(lines)
