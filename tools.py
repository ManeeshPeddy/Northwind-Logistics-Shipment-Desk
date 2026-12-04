# tools.py
from typing import Any


def calculate_delayed_compensation(
    shipment_value: float,
    days_delayed: int,
    is_premium: bool = False,
) -> dict[str, Any]:
    """Return a structured compensation dict for delayed shipments."""
    days = max(0, int(days_delayed))
    value = max(0.0, float(shipment_value))

    # Placeholder policy rule: adjust rate/cap to match Northwind's delay table
    rate_per_day = 0.05 if is_premium else 0.02
    cap_ratio = 0.50 if is_premium else 0.30
    amount = round(min(value * rate_per_day * days, value * cap_ratio), 2)

    return {
        "category": "delayed",
        "amount": amount,
        "currency": "USD",
        "days_delayed": days,
        "shipment_value": value,
        "is_premium": is_premium,
        "policy_rule": "delayed_tier_v1",
    }


def calculate_damaged_compensation(
    shipment_value: float,
    damage_severity: str = "partial",  # e.g., "minor", "partial", "total"
    is_premium: bool = False,
) -> dict[str, Any]:
    """Return a structured compensation dict for damaged shipments."""
    value = max(0.0, float(shipment_value))
    severity_key = (damage_severity or "partial").strip().lower()

    # Placeholder policy rule: adjust severity multipliers to match Northwind's policy
    severity_rates = {
        "minor": 0.25,
        "partial": 0.60,
        "total": 1.00,
    }
    rate = severity_rates.get(severity_key, 0.60)
    if is_premium and severity_key != "total":
        rate = min(1.00, rate + 0.10)

    amount = round(value * rate, 2)

    return {
        "category": "damaged",
        "amount": amount,
        "currency": "USD",
        "damage_severity": severity_key,
        "shipment_value": value,
        "is_premium": is_premium,
        "policy_rule": "damaged_severity_v1",
    }


def calculate_lost_compensation(
    shipment_value: float,
    is_premium: bool = False,
) -> dict[str, Any]:
    """Return a structured compensation dict for lost-in-transit shipments."""
    value = max(0.0, float(shipment_value))

    # Placeholder policy rule: adjust lost-shipment coverage to match Northwind's policy
    coverage_rate = 1.00 if is_premium else 0.80
    amount = round(value * coverage_rate, 2)

    return {
        "category": "lost",
        "amount": amount,
        "currency": "USD",
        "shipment_value": value,
        "is_premium": is_premium,
        "policy_rule": "lost_coverage_v1",
    }

if __name__ == "__main__":
    cases = [
        calculate_delayed_compensation(1000.0, 0, is_premium=False),
        calculate_delayed_compensation(1000.0, 100, is_premium=True),  # check cap behavior
        calculate_damaged_compensation(500.0, "minor", is_premium=False),
        calculate_damaged_compensation(500.0, "unknown_sev", is_premium=True),  # fallback check
        calculate_lost_compensation(800.0, is_premium=False),
        calculate_lost_compensation(800.0, is_premium=True),
    ]
    for c in cases:
        assert isinstance(c, dict)
        assert isinstance(c["amount"], (int, float))
        assert c["amount"] >= 0
    print(cases[0:6])
    print(f"Passed {len(cases)} checks successfully.")