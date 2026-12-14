"""Rules that decide whether an extracted order can be accepted."""

import re
from collections import Counter
from dataclasses import dataclass, field
from datetime import date

from opspilot.config import PRIORITIES, PRODUCT_FAMILIES, REVIEW_THRESHOLD
from opspilot.extraction.parser import ExtractedOrder

ORDER_ID_PATTERN = re.compile(r"^ORD-\d{5}$")


@dataclass
class ValidationResult:
    status: str
    reasons: list[str] = field(default_factory=list)


def validate(extracted: ExtractedOrder) -> ValidationResult:
    """Check one extracted order and return its status and reasons."""
    reasons = field_reasons(extracted)
    if not reasons:
        reasons = value_reasons(extracted)
    return status_from_reasons(reasons)


def field_reasons(extracted: ExtractedOrder) -> list[str]:
    """List missing fields and fields with low confidence."""
    reasons = []
    for name, value in extracted.fields().items():
        if value.value is None:
            reasons.append(f"{name}: missing")
        elif value.confidence < REVIEW_THRESHOLD:
            reasons.append(f"{name}: low confidence")
    return reasons


def value_reasons(extracted: ExtractedOrder) -> list[str]:
    """List broken order values when every field is present."""
    fields = extracted.fields()
    reasons = []
    order_id = fields["order_id"].value
    if not ORDER_ID_PATTERN.match(str(order_id)):
        reasons.append("order_id: bad format")
    quantity = fields["quantity"].value
    if not isinstance(quantity, int) or not 1 <= quantity <= 10000:
        reasons.append("quantity: out of range")
    reasons.extend(date_reasons(fields["issue_date"].value, fields["due_date"].value))
    if fields["priority"].value not in PRIORITIES:
        reasons.append("priority: unknown")
    if fields["family"].value not in PRODUCT_FAMILIES:
        reasons.append("family: unknown")
    return reasons


def date_reasons(issue_value: object, due_value: object) -> list[str]:
    """Check that the due date follows the issue date closely."""
    try:
        issue = date.fromisoformat(str(issue_value))
        due = date.fromisoformat(str(due_value))
    except ValueError:
        return ["dates: bad format"]
    reasons = []
    if due < issue:
        reasons.append("due_date: before issue date")
    if (due - issue).days > 90:
        reasons.append("due_date: more than 90 days after issue")
    return reasons


def status_from_reasons(reasons: list[str]) -> ValidationResult:
    """Turn a list of reasons into an accepted or review status."""
    status = "accepted" if not reasons else "needs_review"
    return ValidationResult(status, reasons)


def validate_batch(extracteds: list[ExtractedOrder]) -> list[ValidationResult]:
    """Validate a folder and flag repeated order ids."""
    ids = [item.order_id.value for item in extracteds]
    counts = Counter(ids)
    results = []
    for extracted in extracteds:
        result = validate(extracted)
        if counts[extracted.order_id.value] > 1:
            result.reasons.append("order_id: duplicate in batch")
            result.status = "needs_review"
        results.append(result)
    return results
