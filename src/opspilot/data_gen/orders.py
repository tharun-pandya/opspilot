"""Generate synthetic orders and the training history table."""

import csv
import random
from datetime import timedelta

from opspilot.config import PLAN_START, PRIORITIES, PRODUCT_FAMILIES, ROUTES
from opspilot.core.types import Machine, Order
from opspilot.data_gen import process_model

CUSTOMERS = [
    "Aoba Manufacturing",
    "Blue River Works",
    "Cedar Parts",
    "Delta Metal",
    "Eastfield Tools",
    "Fuji Components",
    "Greenline Systems",
    "Harbour Castings",
    "Iwai Precision",
    "Juniper Engineering",
    "Kite Fabrication",
    "Lakeview Industries",
]

MACHINE_IDS = {
    "cutting": ["CUT-1", "CUT-2"],
    "milling": ["MIL-1", "MIL-2"],
    "drilling": ["DRI-1"],
    "finishing": ["FIN-1", "FIN-2"],
}


def make_machines() -> list[Machine]:
    """Return the fixed machine park."""
    from opspilot.config import MACHINES

    return [Machine(**item) for item in MACHINES]


def generate_orders(n_orders: int, seed: int) -> list[Order]:
    """Return repeatable random orders."""
    rng = random.Random(seed)
    orders = []
    for index in range(n_orders):
        issue_date = PLAN_START + timedelta(days=rng.randrange(0, 30))
        due_date = issue_date + timedelta(days=rng.randint(3, 14))
        quantity = max(10, min(500, int(rng.lognormvariate(5.0, 0.6))))
        orders.append(
            Order(
                order_id=f"ORD-{index + 1:05d}",
                customer=rng.choice(CUSTOMERS),
                family=rng.choice(PRODUCT_FAMILIES),
                quantity=quantity,
                issue_date=issue_date,
                due_date=due_date,
                priority=rng.choice(PRIORITIES),
            )
        )
    return orders


def generate_history(n_rows: int, seed: int) -> list[dict]:
    """Return rows of observed machine times for training."""
    rng = random.Random(seed)
    machines = make_machines()
    orders = generate_orders(n_rows, seed + 1)
    rows = []
    for index in range(n_rows):
        order = orders[index]
        op_type = rng.choice(ROUTES[order.family])
        machine = rng.choice([item for item in machines if item.machine_type == op_type])
        standard = process_model.standard_minutes(order.family, op_type, order.quantity)
        observed = process_model.actual_minutes(
            order.family, op_type, order.quantity, machine.speed, rng
        )
        rows.append(
            {
                "order_id": order.order_id,
                "family": order.family,
                "op_type": op_type,
                "machine_id": machine.machine_id,
                "machine_speed": machine.speed,
                "quantity": order.quantity,
                "actual_minutes": round(observed, 3),
                "standard_minutes": round(standard, 3),
            }
        )
    return rows


def write_history_csv(rows: list[dict], path: str) -> None:
    """Write the history rows to a CSV file."""
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
