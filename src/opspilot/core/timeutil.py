"""Minute-based planner clock: minute 0 is 08:00 on the plan start date."""

from datetime import date, timedelta

from opspilot.config import WORK_MINUTES_PER_DAY


def date_to_due_minute(due_date: date, plan_start: date) -> int:
    """Return the last minute of the due date."""
    days = (due_date - plan_start).days
    return days * WORK_MINUTES_PER_DAY + WORK_MINUTES_PER_DAY


def minute_to_date(minute: int, plan_start: date) -> date:
    """Return the working day that contains a plan minute."""
    return plan_start + timedelta(days=minute // WORK_MINUTES_PER_DAY)


def minute_to_clock(minute: int) -> str:
    """Return the clock time inside a working day."""
    inside = minute % WORK_MINUTES_PER_DAY
    return f"{8 + inside // 60:02d}:{inside % 60:02d}"
