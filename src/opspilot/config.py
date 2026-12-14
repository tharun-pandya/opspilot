"""Plain constants shared across the planner."""

from datetime import date

PRODUCT_FAMILIES = ["gear", "shaft", "bracket", "housing", "flange"]

ROUTES = {
    "gear": ["cutting", "milling", "finishing"],
    "shaft": ["cutting", "milling", "drilling", "finishing"],
    "bracket": ["cutting", "drilling", "finishing"],
    "housing": ["cutting", "milling", "drilling"],
    "flange": ["cutting", "drilling", "finishing"],
}

MACHINES = [
    {"machine_id": "CUT-1", "machine_type": "cutting", "speed": 1.00},
    {"machine_id": "CUT-2", "machine_type": "cutting", "speed": 0.95},
    {"machine_id": "MIL-1", "machine_type": "milling", "speed": 1.10},
    {"machine_id": "MIL-2", "machine_type": "milling", "speed": 0.90},
    {"machine_id": "DRI-1", "machine_type": "drilling", "speed": 1.05},
    {"machine_id": "FIN-1", "machine_type": "finishing", "speed": 1.15},
    {"machine_id": "FIN-2", "machine_type": "finishing", "speed": 0.92},
]

MACHINE_TYPES = ["cutting", "milling", "drilling", "finishing"]

PRIORITY_WEIGHTS = {"low": 1, "normal": 2, "high": 3, "urgent": 5}
PRIORITIES = list(PRIORITY_WEIGHTS)

PRIORITY_ALIASES = {
    "low": ["low", "l"],
    "normal": ["standard", "normal", "n"],
    "high": ["high", "rush", "h"],
    "urgent": ["urgent", "critical", "u"],
}

FIELD_LABELS = {
    "order_id": ["Order No", "Work Order", "WO #"],
    "customer": ["Customer", "Client", "Customer Name"],
    "family": ["Product", "Part Type", "Item"],
    "quantity": ["Qty", "Quantity", "Units"],
    "issue_date": ["Issue Date", "Date Issued", "Issued"],
    "due_date": ["Due Date", "Deliver By", "Required Date"],
    "priority": ["Priority", "Urgency", "Priority Level"],
}

REVIEW_THRESHOLD = 70
WORK_MINUTES_PER_DAY = 480
PLAN_START = date(2026, 3, 2)
