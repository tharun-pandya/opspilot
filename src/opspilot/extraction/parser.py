"""Turn OCR lines into order fields using clear rules, not a language model."""

from dataclasses import dataclass, field
from datetime import datetime
from difflib import SequenceMatcher, get_close_matches

from opspilot.config import FIELD_LABELS, PRIORITY_ALIASES, PRODUCT_FAMILIES
from opspilot.ocr.reader import Line

DATE_FORMATS = ["%Y-%m-%d", "%d/%m/%Y", "%d %b %Y", "%d %B %Y"]


@dataclass
class FieldValue:
    value: object | None
    raw_text: str
    confidence: float
    issues: list[str] = field(default_factory=list)


@dataclass
class ExtractedOrder:
    order_id: FieldValue
    customer: FieldValue
    family: FieldValue
    quantity: FieldValue
    issue_date: FieldValue
    due_date: FieldValue
    priority: FieldValue
    source_file: str = ""

    def fields(self) -> dict[str, FieldValue]:
        """Return fields by name."""
        return {
            "order_id": self.order_id,
            "customer": self.customer,
            "family": self.family,
            "quantity": self.quantity,
            "issue_date": self.issue_date,
            "due_date": self.due_date,
            "priority": self.priority,
        }


def missing_field() -> FieldValue:
    """Return a value for a field that was not found."""
    return FieldValue(None, "", 0.0, ["missing"])


def match_label(text: str, labels: list[str]) -> tuple[str | None, float]:
    """Find a label near the start of a line, tolerating small OCR typos."""
    best_label = None
    best_ratio = 0.0
    for label in sorted(labels, key=len, reverse=True):
        prefix = text[: len(label)].lower()
        ratio = SequenceMatcher(None, prefix, label.lower()).ratio()
        if ratio > best_ratio:
            best_label = label
            best_ratio = ratio
    if best_ratio >= 0.8:
        return best_label, best_ratio
    return None, best_ratio


def value_after_label(text: str, label: str) -> str:
    """Return the value on the same line as a label, if any."""
    rest = text[len(label) :].strip()
    if ":" in rest:
        return rest.split(":", 1)[1].strip()
    return rest


def confidence_for_value(line: Line, value: str) -> float:
    """Average the confidence of the words that make up a value."""
    wanted = value.lower().replace(":", "").split()
    used = set()
    found = []
    for token in wanted:
        for index, word in enumerate(line.words):
            if index not in used and word.text.lower() == token:
                found.append(word.confidence)
                used.add(index)
                break
    if found:
        return sum(found) / len(found)
    return line.mean_confidence


def clean_order_id(text: str) -> str | None:
    """Fix letter for digit mistakes inside the five digit suffix."""
    cleaned = text.strip().upper()
    if not cleaned.lower().startswith("ord"):
        cleaned = "ORD-" + cleaned
    suffix = cleaned[4:]
    suffix = suffix.replace("O", "0").replace("I", "1").replace("L", "1")
    digits = "".join(char for char in suffix if char.isdigit())
    if len(digits) != 5:
        return None
    return f"ORD-{digits}"


def clean_quantity(text: str) -> int | None:
    """Keep digits and fix common letter for digit mistakes."""
    fixed = text.strip().replace("l", "1").replace("O", "0").replace("S", "5")
    digits = "".join(char for char in fixed if char.isdigit())
    return int(digits) if digits else None


def parse_date(text: str) -> str | None:
    """Parse any of the three template date formats to an ISO string."""
    cleaned = text.strip()
    for pattern in DATE_FORMATS:
        try:
            return datetime.strptime(cleaned, pattern).date().isoformat()
        except ValueError:
            continue
    return None


def clean_priority(text: str) -> str | None:
    """Map a priority word or letter to its canonical name."""
    cleaned = text.strip().lower()
    for name, aliases in PRIORITY_ALIASES.items():
        if cleaned in aliases:
            return name
    return None


def clean_family(text: str) -> tuple[str | None, list[str]]:
    """Match a product family, reporting a typo that was corrected."""
    cleaned = text.strip().lower()
    matches = get_close_matches(cleaned, PRODUCT_FAMILIES, n=1, cutoff=0.75)
    if not matches:
        return None, []
    issues = []
    if matches[0] != cleaned:
        issues.append(f"corrected_from:{text.strip()}")
    return matches[0], issues


def clean_value(name: str, raw: str) -> tuple[object | None, list[str]]:
    """Apply the cleaning rule for one field."""
    if name == "order_id":
        return clean_order_id(raw), []
    if name == "quantity":
        return clean_quantity(raw), []
    if name in ("issue_date", "due_date"):
        return parse_date(raw), []
    if name == "priority":
        return clean_priority(raw), []
    if name == "family":
        return clean_family(raw)
    return raw.strip(), []


def parse(lines: list[Line], source_file: str = "") -> ExtractedOrder:
    """Extract all order fields from OCR lines."""
    values: dict[str, FieldValue] = {}
    used_lines = set()
    for name, labels in FIELD_LABELS.items():
        values[name] = extract_field(name, labels, lines, used_lines)
    return ExtractedOrder(source_file=source_file, **values)


def extract_field(
    name: str, labels: list[str], lines: list[Line], used_lines: set[int]
) -> FieldValue:
    """Find one field and turn its raw text into a clean value."""
    for index, line in enumerate(lines):
        if index in used_lines:
            continue
        label, score = match_label(line.text, labels)
        if label is None:
            continue
        used_lines.add(index)
        raw, source = value_on_line(line, label, lines, index, used_lines)
        if not raw:
            return missing_field()
        confidence = confidence_for_value(source, raw)
        value, issues = clean_value(name, raw)
        if value is None:
            issues.append("unparseable")
        return FieldValue(value, raw, confidence, issues)
    return missing_field()


def value_on_line(
    line: Line, label: str, lines: list[Line], index: int, used_lines: set[int]
) -> tuple[str, Line]:
    """Read a value after a label or on the following line."""
    same_line = value_after_label(line.text, label)
    if same_line:
        return same_line, line
    if index + 1 < len(lines):
        used_lines.add(index + 1)
        return lines[index + 1].text.strip(), lines[index + 1]
    return "", line
