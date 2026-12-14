"""Replay a plan with actual durations without changing its operation order."""

import math
from collections import defaultdict

from opspilot.core.types import Downtime, Machine, ScheduledOp
from opspilot.scheduling.baselines import push_past_downtime

ActualMinutes = dict[tuple[str, int], float]


def replay_with_actual(
    schedule: list[ScheduledOp],
    actual_minutes_by_op: ActualMinutes,
    machines: list[Machine],
    downtimes: list[Downtime],
) -> list[ScheduledOp]:
    """Keep the planned sequence but use observed machine minutes."""
    machine_by_id = {item.machine_id: item for item in machines}
    machine_free_at = defaultdict(int)
    job_free_at = defaultdict(int)
    realised = []
    for item in sorted(schedule, key=lambda op: (op.start_min, op.order_id, op.op_index)):
        duration = actual_duration(item, actual_minutes_by_op, machine_by_id)
        start = max(item.start_min, machine_free_at[item.machine_id],
                    job_free_at[item.order_id])
        start = push_past_downtime(start, duration, item.machine_id, downtimes)
        end = start + duration
        realised.append(ScheduledOp(
            item.order_id, item.op_index, item.op_type, item.machine_id, start, end
        ))
        machine_free_at[item.machine_id] = end
        job_free_at[item.order_id] = end
    return realised


def actual_duration(
    item: ScheduledOp, actual: ActualMinutes, machine_by_id: dict[str, Machine]
) -> int:
    """Return the whole minutes an operation really took."""
    key = (item.order_id, item.op_index)
    if key not in actual:
        return item.end_min - item.start_min
    speed = machine_by_id[item.machine_id].speed
    return max(1, math.ceil(actual[key] / speed))
