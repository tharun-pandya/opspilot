"""Request and response models for the API."""

from typing import Any

from pydantic import BaseModel


class FieldOut(BaseModel):
    value: Any | None
    raw_text: str
    confidence: float
    issues: list[str]


class DocumentResponse(BaseModel):
    order_id: str | None
    status: str
    reasons: list[str]
    fields: dict[str, FieldOut]


class OrderOut(BaseModel):
    order_id: str | None
    customer: str | None
    family: str | None
    quantity: int | None
    issue_date: str | None
    due_date: str | None
    priority: str | None
    status: str
    field_confidences: dict[str, float]
    issues: list[str]
    source_file: str | None


class OrderUpdate(BaseModel):
    customer: str | None = None
    family: str | None = None
    quantity: int | None = None
    issue_date: str | None = None
    due_date: str | None = None
    priority: str | None = None


class DowntimeCreate(BaseModel):
    machine_id: str
    start_min: int
    end_min: int
    reason: str = ""


class DowntimeOut(BaseModel):
    id: int
    machine_id: str
    start_min: int
    end_min: int
    reason: str


class ScheduleRequest(BaseModel):
    strategy: str = "cpsat"
    time_limit_seconds: float = 10


class MetricsOut(BaseModel):
    weighted_tardiness: float
    total_tardiness: float
    late_jobs: int
    makespan: int
    utilisation: float
    average_flow_time: float


class ViolationOut(BaseModel):
    code: str
    message: str


class OpOut(BaseModel):
    order_id: str
    op_index: int
    op_type: str
    machine_id: str
    start_min: int
    end_min: int


class JobOut(BaseModel):
    order_id: str
    priority: str
    due_min: int
    end_min: int
    late_minutes: int


class ScheduleResponse(BaseModel):
    run_id: int
    created_at: str
    strategy: str
    solver_status: str
    used_fallback: bool
    plan_start: str
    metrics: MetricsOut
    violations: list[ViolationOut]
    ops: list[OpOut]
    jobs: list[JobOut]
    downtimes: list[DowntimeOut]


class RunSummary(BaseModel):
    id: int
    created_at: str
    strategy: str
    used_fallback: bool
    metrics: dict[str, Any]


class PassageOut(BaseModel):
    file: str
    text: str
    score: float


class AskRequest(BaseModel):
    question: str


class AskResponse(BaseModel):
    answer: str
    passages: list[PassageOut]
    used_llm: bool
