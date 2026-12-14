"""Shared API logic kept out of the route definitions."""

from datetime import date

from sqlalchemy.orm import Session

from opspilot.api import db
from opspilot.api.plan_helpers import job_rows, machine_from_dict
from opspilot.api.schemas import (
    DowntimeOut,
    JobOut,
    MetricsOut,
    OpOut,
    OrderOut,
    ScheduleResponse,
    ViolationOut,
)
from opspilot.config import MACHINES, PLAN_START
from opspilot.core.types import Downtime, Machine, Order
from opspilot.extraction.parser import ExtractedOrder, FieldValue, missing_field
from opspilot.scheduling import baselines, cp_model
from opspilot.scheduling.checker import check_schedule
from opspilot.scheduling.jobs import build_jobs
from opspilot.scheduling.metrics import compute_metrics

FIELD_NAMES = [
    "order_id", "customer", "family", "quantity", "issue_date", "due_date", "priority"
]


def machine_config() -> list[dict]:
    """Return the machine park from configuration."""
    return [
        {
            "machine_id": item["machine_id"],
            "machine_type": item["machine_type"],
            "speed": item["speed"],
        }
        for item in MACHINES
    ]


def order_from_row(row: db.OrderRow) -> Order:
    """Convert a database row into a core Order."""
    issue_date = date.fromisoformat(row.issue_date) if row.issue_date else PLAN_START
    due_date = date.fromisoformat(row.due_date) if row.due_date else issue_date
    return Order(
        order_id=row.order_id or "",
        customer=row.customer or "",
        family=row.family or "",
        quantity=row.quantity or 0,
        issue_date=issue_date,
        due_date=due_date,
        priority=row.priority or "normal",
        status=row.status,
        field_confidences=row.field_confidences or {},
        issues=row.issues or [],
        source_file=row.source_file,
    )


def order_out(row: db.OrderRow) -> OrderOut:
    """Convert a database row into an API response."""
    return OrderOut(
        order_id=row.order_id,
        customer=row.customer,
        family=row.family,
        quantity=row.quantity,
        issue_date=row.issue_date,
        due_date=row.due_date,
        priority=row.priority,
        status=row.status,
        field_confidences=row.field_confidences or {},
        issues=row.issues or [],
        source_file=row.source_file,
    )


def downtime_out(row: db.DowntimeRow) -> DowntimeOut:
    """Convert a downtime row into an API response."""
    return DowntimeOut(
        id=row.id, machine_id=row.machine_id, start_min=row.start_min,
        end_min=row.end_min, reason=row.reason,
    )


def downtime_from_row(row: db.DowntimeRow) -> Downtime:
    """Convert a downtime row into a core Downtime."""
    return Downtime(row.machine_id, row.start_min, row.end_min, row.reason, row.id)


def extracted_from_row(row: db.OrderRow) -> ExtractedOrder:
    """Rebuild extracted fields so a human edit can be revalidated."""
    confidences = row.field_confidences or {}
    values = {
        "order_id": row.order_id,
        "customer": row.customer,
        "family": row.family,
        "quantity": row.quantity,
        "issue_date": row.issue_date,
        "due_date": row.due_date,
        "priority": row.priority,
    }
    fields = {}
    for name in FIELD_NAMES:
        value = values[name]
        fields[name] = (
            FieldValue(value, str(value or ""), float(confidences.get(name, 100)), [])
            if value is not None
            else missing_field()
        )
    return ExtractedOrder(**fields)


def write_fields(row: db.OrderRow, fields: dict) -> None:
    """Copy extracted field values and confidences onto a database row."""
    row.field_confidences = row.field_confidences or {}
    for name in FIELD_NAMES:
        value = fields[name].value
        if name in ("quantity",):
            setattr(row, name, int(value) if isinstance(value, (int, float)) else None)
        elif name in ("issue_date", "due_date"):
            setattr(row, name, str(value) if value else None)
        else:
            setattr(row, name, str(value) if value is not None else None)
        row.field_confidences[name] = float(fields[name].confidence)


def build_response(row: db.ScheduleRunRow) -> ScheduleResponse:
    """Build the exact schedule response shape from a stored run."""
    payload = row.schedule or {}
    return ScheduleResponse(
        run_id=row.id,
        created_at=row.created_at.isoformat(),
        strategy=row.strategy,
        solver_status=payload.get("solver_status", ""),
        used_fallback=bool(row.used_fallback),
        plan_start=payload.get("plan_start", ""),
        metrics=MetricsOut(**(row.metrics or {})),
        violations=[ViolationOut(**item) for item in row.violations or []],
        ops=[OpOut(**item) for item in payload.get("ops", [])],
        jobs=[JobOut(**item) for item in payload.get("jobs", [])],
        downtimes=[DowntimeOut(**item) for item in payload.get("downtimes", [])],
    )


def summarise_run(row: db.ScheduleRunRow) -> dict:
    """Return a short run summary for the history endpoint."""
    return {
        "id": row.id,
        "created_at": row.created_at.isoformat(),
        "strategy": row.strategy,
        "used_fallback": bool(row.used_fallback),
        "metrics": row.metrics or {},
    }


def prepare_problem(
    session: Session, predictor: object
) -> tuple[list, list[Machine], list[Downtime], object]:
    """Load accepted orders and build the scheduling problem."""
    rows = session.query(db.OrderRow).filter(db.OrderRow.status == "accepted").all()
    if not rows:
        raise ValueError("No accepted orders are available to schedule.")
    orders = [order_from_row(item) for item in rows]
    plan_start = min(order.issue_date for order in orders)
    jobs = build_jobs(orders, predictor.predict_standard_minutes, plan_start)
    downtimes = [downtime_from_row(item)
                 for item in session.query(db.DowntimeRow).all()]
    machine_types = [machine_from_dict(item) for item in machine_config()]
    return jobs, machine_types, downtimes, plan_start


def make_plan(
    strategy: str, jobs: list, machines: list[Machine],
    downtimes: list[Downtime], time_limit: float,
) -> tuple[list, str, bool]:
    """Make one plan and fall back to EDD if a checked CP-SAT plan fails."""
    if strategy == "cpsat":
        result = cp_model.solve(jobs, machines, downtimes, time_limit_seconds=time_limit)
        schedule = result["schedule"]
        solver_status = result["solver_status"]
        used_fallback = False
    else:
        schedule = (baselines.schedule_edd(jobs, machines, downtimes)
                    if strategy == "edd"
                    else baselines.schedule_fifo(jobs, machines, downtimes))
        solver_status = strategy
        used_fallback = False
    violations = check_schedule(jobs, machines, downtimes, schedule)
    if violations and strategy == "cpsat":
        schedule = baselines.schedule_edd(jobs, machines, downtimes)
        solver_status = "EDD_FALLBACK"
        used_fallback = True
    return schedule, solver_status, used_fallback


def create_run(
    session: Session, strategy: str, time_limit: float, predictor: object
) -> db.ScheduleRunRow:
    """Solve, check, store and return a schedule run."""
    if predictor is None:
        raise ValueError("The predictor model is missing: run the training step first.")
    if strategy not in ("cpsat", "edd", "fifo"):
        raise ValueError(f"Unknown scheduling strategy: {strategy}")
    jobs, machine_types, downtimes, plan_start = prepare_problem(session, predictor)
    schedule, solver_status, used_fallback = make_plan(
        strategy, jobs, machine_types, downtimes, time_limit
    )
    violations = check_schedule(jobs, machine_types, downtimes, schedule)
    if violations:
        raise ValueError(
            "Schedule failed validation: "
            + ", ".join(f"{item.code}: {item.message}" for item in violations)
        )
    metrics = compute_metrics(jobs, machine_types, schedule)
    payload = {
        "plan_start": plan_start.isoformat(),
        "solver_status": solver_status,
        "ops": [item.__dict__ for item in schedule],
        "jobs": job_rows(jobs, schedule),
        "downtimes": [downtime_out(item).model_dump() for item in downtimes],
    }
    run = db.ScheduleRunRow(
        strategy=strategy,
        used_fallback=int(used_fallback),
        metrics=metrics,
        schedule=payload,
        violations=[],
    )
    session.add(run)
    session.commit()
    session.refresh(run)
    return run



