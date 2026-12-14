"""Tests for synthetic orders, dates and ground truth."""

from datetime import date

from opspilot.config import PLAN_START, ROUTES
from opspilot.core.timeutil import date_to_due_minute, minute_to_date
from opspilot.data_gen.documents import clean_fields, field_lines
from opspilot.data_gen.orders import generate_orders


def test_same_seed_gives_same_orders():
    first = generate_orders(10, 42)
    second = generate_orders(10, 42)
    assert [item.order_id for item in first] == [item.order_id for item in second]
    assert [item.quantity for item in first] == [item.quantity for item in second]


def test_ground_truth_matches_order():
    order = generate_orders(1, 7)[0]
    truth = clean_fields(order, "A")
    assert truth["order_id"] == order.order_id
    assert truth["customer"] == order.customer
    assert truth["issue_date"] == order.issue_date.isoformat()
    assert truth["due_date"] == order.due_date.isoformat()
    assert str(order.quantity) == field_lines(order, "A")[3].split(": ")[1]


def test_family_routes_use_known_machine_types():
    known = {"cutting", "milling", "drilling", "finishing"}
    for family, route in ROUTES.items():
        assert family
        assert set(route) <= known


def test_date_round_trip():
    due = date(2026, 4, 15)
    minute = date_to_due_minute(due, PLAN_START)
    day = minute_to_date(minute - 480, PLAN_START)
    assert due == day
