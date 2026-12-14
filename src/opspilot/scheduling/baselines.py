"""Two simple dispatch rules used as comparison schedulers."""

from collections.abc import Callable

from opspilot.core.types import Downtime, Job, Machine, ScheduledOp
from opspilot.scheduling.jobs import duration_on_machine


def fifo_order(jobs: list[Job]) -> list[Job]:
    """Sort by issue date, then by order id."""
    return sorted(jobs, key=lambda job: (job.issue_date, job.order_id))


def edd_order(jobs: list[Job]) -> list[Job]:
    """Sort by earliest due date, then by order id."""
    return sorted(jobs, key=lambda job: (job.due_min, job.order_id))


def push_past_downtime(
    start: int, duration: int, machine_id: str, downtimes: list[Downtime]
) -> int:
    """Move a start time after any downtime window it overlaps."""
    changed = True
    while changed:
        changed = False
        for item in downtimes:
            if item.machine_id != machine_id:
                continue
            if start < item.end_min and start + duration > item.start_min:
                start = item.end_min
                changed = True
    return start


def dispatch(
    jobs: list[Job],
    machines: list[Machine],
    downtimes: list[Downtime],
    order_rule: Callable[[list[Job]], list[Job]],
) -> list[ScheduledOp]:
    """Schedule each job's operations in sequence on the earliest machine."""
    machine_free_at = {item.machine_id: 0 for item in machines}
    job_free_at = {job.order_id: 0 for job in jobs}
    scheduled = []
    for job in order_rule(jobs):
        for op in job.ops:
            candidates = [item for item in machines if item.machine_type == op.op_type]
            if not candidates:
                raise ValueError(f"No machine for operation type: {op.op_type}")
            choice = choose_machine(op, candidates, machine_free_at, job_free_at[job.order_id],
                                    downtimes)
            scheduled.append(choice)
            machine_free_at[choice.machine_id] = choice.end_min
            job_free_at[job.order_id] = choice.end_min
    return sorted(scheduled, key=lambda item: (item.start_min, item.order_id, item.op_index))


def choose_machine(
    op: object,
    candidates: list[Machine],
    machine_free_at: dict[str, int],
    previous_end: int,
    downtimes: list[Downtime],
) -> ScheduledOp:
    """Pick the machine that completes an operation soonest."""
    best = None
    for machine in candidates:
        duration = duration_on_machine(op, machine)
        start = max(machine_free_at[machine.machine_id], previous_end)
        start = push_past_downtime(start, duration, machine.machine_id, downtimes)
        option = ScheduledOp(
            op.order_id, op.op_index, op.op_type, machine.machine_id,
            start, start + duration,
        )
        if best is None or (option.end_min, option.machine_id) < (best.end_min, best.machine_id):
            best = option
    return best


def schedule_fifo(
    jobs: list[Job], machines: list[Machine], downtimes: list[Downtime]
) -> list[ScheduledOp]:
    """Schedule jobs first in first out."""
    return dispatch(jobs, machines, downtimes, fifo_order)


def schedule_edd(
    jobs: list[Job], machines: list[Machine], downtimes: list[Downtime]
) -> list[ScheduledOp]:
    """Schedule jobs by earliest due date."""
    return dispatch(jobs, machines, downtimes, edd_order)
