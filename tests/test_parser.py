"""Rule based parser and validator tests."""

from opspilot.extraction.parser import (
    FieldValue,
    clean_family,
    clean_order_id,
    clean_priority,
    clean_quantity,
    parse,
    parse_date,
)
from opspilot.extraction.validate import validate, validate_batch
from opspilot.ocr.reader import Line, Word


def make_line(text: str, confidence: float = 95) -> Line:
    words = [Word(word, confidence) for word in text.split()]
    return Line(text, confidence, words)


def template_a() -> list[Line]:
    return [
        make_line("Order No: ORD-00012"),
        make_line("Customer: Aoba Manufacturing"),
        make_line("Product: gear"),
        make_line("Qty: 120"),
        make_line("Issue Date: 2026-03-14"),
        make_line("Due Date: 2026-03-20"),
        make_line("Priority: High"),
        make_line("Notes: check finish"),
    ]


def template_b() -> list[Line]:
    return [
        make_line("Work Order    ORD-00013"),
        make_line("Client    Cedar Parts"),
        make_line("Part Type    shaft"),
        make_line("Quantity    80"),
        make_line("Date Issued    14/03/2026"),
        make_line("Deliver By    20/03/2026"),
        make_line("Urgency    Rush"),
    ]


def template_c() -> list[Line]:
    return [
        make_line("WO #"),
        make_line("ORD-00014"),
        make_line("Customer Name"),
        make_line("Delta Metal"),
        make_line("Item"),
        make_line("bracket"),
        make_line("Units"),
        make_line("60"),
        make_line("Issued"),
        make_line("14 Mar 2026"),
        make_line("Required Date"),
        make_line("20 Mar 2026"),
        make_line("Priority Level"),
        make_line("U"),
    ]


def test_all_three_layouts():
    for lines, order_id in [
        (template_a(), "ORD-00012"),
        (template_b(), "ORD-00013"),
        (template_c(), "ORD-00014"),
    ]:
        result = parse(lines)
        assert result.order_id.value == order_id
        assert result.customer.value
        assert result.family.value
        assert result.quantity.value > 0
        assert result.issue_date.value
        assert result.due_date.value
        assert result.priority.value


def test_label_typo_and_next_line_value():
    lines = template_a()
    lines[0] = make_line("Orden No: ORD-00012")
    result = parse(lines)
    assert result.order_id.value == "ORD-00012"
    assert parse(template_c()).order_id.value == "ORD-00014"


def test_cleaning_rules():
    assert clean_order_id("ORD-OOO12") == "ORD-00012"
    assert clean_order_id("ORD-I2345") == "ORD-12345"
    assert clean_quantity("l20") == 120
    assert clean_quantity("5OO") == 500
    assert parse_date("2026-03-14") == "2026-03-14"
    assert parse_date("14/03/2026") == "2026-03-14"
    assert parse_date("14 Mar 2026") == "2026-03-14"
    assert clean_priority("rush") == "high"
    assert clean_priority("N") == "normal"
    assert clean_family("geer")[0] == "gear"
    assert clean_family("geer")[1] == ["corrected_from:geer"]


def full_order() -> dict:
    values = {
        "order_id": "ORD-00012", "customer": "Aoba Manufacturing",
        "family": "gear", "quantity": 120, "issue_date": "2026-03-14",
        "due_date": "2026-03-20", "priority": "high",
    }
    return {name: FieldValue(value, str(value), 95.0) for name, value in values.items()}


def test_validator_rules():
    from opspilot.extraction.parser import ExtractedOrder

    order = ExtractedOrder(**full_order())
    assert validate(order).status == "accepted"
    changes = {
        "order_id": "ORD-12", "quantity": 0, "due_date": "2026-03-01",
        "priority": "later", "family": "widget",
    }
    for name, value in changes.items():
        fields = full_order()
        fields[name] = FieldValue(value, str(value), 95.0)
        result = validate(ExtractedOrder(**fields))
        assert result.status == "needs_review"
        assert result.reasons
    fields = full_order()
    fields["due_date"] = FieldValue("2027-03-20", "2027-03-20", 95.0)
    assert validate(ExtractedOrder(**fields)).status == "needs_review"
    fields = full_order()
    fields["order_id"] = FieldValue(None, "", 0.0, ["missing"])
    assert validate(ExtractedOrder(**fields)).status == "needs_review"
    fields = full_order()
    fields["quantity"] = FieldValue(120, "120", 50.0)
    assert validate(ExtractedOrder(**fields)).status == "needs_review"


def test_duplicate_in_batch():
    from opspilot.extraction.parser import ExtractedOrder

    first = ExtractedOrder(**full_order())
    second = ExtractedOrder(**full_order())
    results = validate_batch([first, second])
    assert all("duplicate" in " ".join(item.reasons) for item in results)
