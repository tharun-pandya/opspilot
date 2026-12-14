"""Metric helpers checked with hand-made numbers."""

from opspilot.core.types import Job, Machine, ScheduledOp
from opspilot.scheduling.metrics import compute_metrics


def test_compute_metrics():
    jobs = [
        Job("ORD-00001", "gear", "urgent", 5, 100, None, []),
        Job("ORD-00002", "gear", "low", 1, 150, None, []),
    ]
    machines = [Machine("CUT-1", "cutting", 1.0)]
    schedule = [
        ScheduledOp("ORD-00001", 0, "cutting", "CUT-1", 0, 120),
        ScheduledOp("ORD-00002", 0, "cutting", "CUT-1", 120, 150),
    ]
    metrics = compute_metrics(jobs, machines, schedule)
    assert metrics["total_tardiness"] == 20
    assert metrics["weighted_tardiness"] == 100
    assert metrics["late_jobs"] == 1
    assert metrics["makespan"] == 150
    assert metrics["utilisation"] == round(150 / 150, 4)
    assert metrics["average_flow_time"] == 135
