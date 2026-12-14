"""Hidden truth for machine times.

Only the data generator and the evaluation oracle may import this file.
The predictor must never import it.
"""

BASE_MINUTES = {
    ("gear", "cutting"): 14,
    ("gear", "milling"): 18,
    ("gear", "finishing"): 10,
    ("shaft", "cutting"): 12,
    ("shaft", "milling"): 16,
    ("shaft", "drilling"): 9,
    ("shaft", "finishing"): 11,
    ("bracket", "cutting"): 10,
    ("bracket", "drilling"): 12,
    ("bracket", "finishing"): 8,
    ("housing", "cutting"): 20,
    ("housing", "milling"): 22,
    ("housing", "drilling"): 14,
    ("flange", "cutting"): 12,
    ("flange", "drilling"): 15,
    ("flange", "finishing"): 9,
}

SETUP_MINUTES = {"cutting": 20, "milling": 25, "drilling": 15, "finishing": 30}


def standard_minutes(family: str, op_type: str, quantity: int) -> float:
    """True time on a speed 1.0 machine."""
    return SETUP_MINUTES[op_type] + BASE_MINUTES[(family, op_type)] * quantity ** 0.92


def actual_minutes(
    family: str, op_type: str, quantity: int, speed: float, rng: object
) -> float:
    """True time on a real machine with random noise."""
    standard = standard_minutes(family, op_type, quantity)
    return standard / speed * rng.lognormvariate(0.0, 0.08)
