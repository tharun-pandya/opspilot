"""Small data containers used across the planner."""

from dataclasses import dataclass, field
from datetime import date
from typing import Any


@dataclass
class Machine:
    machine_id: str
    machine_type: str
    speed: float


@dataclass
class Downtime:
    machine_id: str
    start_min: int
    end_min: int
    reason: str = ""
    id: int | None = None


@dataclass
class Op:
    order_id: str
    op_index: int
    op_type: str
    standard_minutes: int


@dataclass
class Job:
    order_id: str
    family: str
    priority: str
    weight: int
    due_min: int
    issue_date: date
    ops: list[Op] = field(default_factory=list)


@dataclass
class Order:
    order_id: str
    customer: str
    family: str
    quantity: int
    issue_date: date
    due_date: date
    priority: str
    status: str = "accepted"
    field_confidences: dict[str, Any] = field(default_factory=dict)
    issues: list[str] = field(default_factory=list)
    source_file: str | None = None


@dataclass
class ScheduledOp:
    order_id: str
    op_index: int
    op_type: str
    machine_id: str
    start_min: int
    end_min: int


@dataclass
class Violation:
    code: str
    message: str
