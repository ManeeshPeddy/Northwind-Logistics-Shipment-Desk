# pipeline.py
from typing import Any

from chains import classify_chain, draft_email_chain, escalate_chain
from tools import (
    calculate_damaged_compensation,
    calculate_delayed_compensation,
    calculate_lost_compensation,
)

# Escalation thresholds: lower for standard, higher for premium
STANDARD_ESCALATION_THRESHOLD = 250.0
PREMIUM_ESCALATION_THRESHOLD = 500.0


def _normalize_category(raw_category: Any) -> str:
    """Normalize chain output into one of: delayed, damaged, lost, unknown."""
    if isinstance(raw_category, dict):
        raw_category = raw_category.get("category", "")
    cleaned = str(raw_category).strip().lower()
    if cleaned in {"delayed", "damaged", "lost", "unknown"}:
        return cleaned
    return "unknown"


def _get_escalation_threshold(customer_tier: str) -> float:
    tier = (customer_tier or "standard").strip().lower()
    if tier in {"premium", "vip", "enterprise"}:
        return PREMIUM_ESCALATION_THRESHOLD
    return STANDARD_ESCALATION_THRESHOLD


def process_exception(report: dict[str, Any]) -> dict[str, Any]:
    """
    Process an incoming shipment exception report end-to-end.

    Expected keys in `report` (adapt field names to match your sample payloads):
      - report_text / description: str
      - customer_tier: str ("premium" or "standard")
      - shipment_value: float
      - days_delayed: int (optional)
      - damage_severity: str (optional)
    """
    report_text = report.get("report_text") or report.get("description") or ""
    customer_tier = (report.get("customer_tier") or "standard").strip().lower()
    is_premium = customer_tier in {"premium", "vip", "enterprise"}
    shipment_value = float(report.get("shipment_value", 0.0))

    # 1. Classify report via LangChain chain
    raw_classification = classify_chain.invoke({"report": report_text})
    category = _normalize_category(raw_classification)

    # 2. Calculate structured compensation by category
    if category == "delayed":
        compensation = calculate_delayed_compensation(
            shipment_value=shipment_value,
            days_delayed=int(report.get("days_delayed", 0)),
            is_premium=is_premium,
        )
    elif category == "damaged":
        compensation = calculate_damaged_compensation(
            shipment_value=shipment_value,
            damage_severity=report.get("damage_severity", "partial"),
            is_premium=is_premium,
        )
    elif category == "lost":
        compensation = calculate_lost_compensation(
            shipment_value=shipment_value,
            is_premium=is_premium,
        )
    else:
        compensation = {
            "category": "unknown",
            "amount": 0.0,
            "currency": "USD",
            "shipment_value": shipment_value,
            "is_premium": is_premium,
            "policy_rule": "unknown_requires_review",
        }

    # 3. Decide whether to escalate
    threshold = _get_escalation_threshold(customer_tier)
    amount = float(compensation.get("amount", 0.0))

    if category == "unknown":
        escalate = True
        escalation_reason = "Unclassified / unknown exception category requires human review."
    elif amount > threshold:
        escalate = True
        escalation_reason = (
            f"Compensation (${amount:.2f}) exceeds {customer_tier} threshold (${threshold:.2f})."
        )
    else:
        escalate = False
        escalation_reason = "Within auto-resolution compensation threshold."

    # 4. Draft internal escalation note or customer email
    chain_payload = {
        "report": report_text,
        "category": category,
        "customer_tier": customer_tier,
        "compensation": compensation,
        "compensation_amount": amount,
        "escalate": escalate,
        "escalation_reason": escalation_reason,
    }

    if escalate:
        draft_message = escalate_chain.invoke(chain_payload)
        action = "escalate"
    else:
        draft_message = draft_email_chain.invoke(chain_payload)
        action = "auto_resolve"

    return {
        "category": category,
        "compensation": compensation,
        "escalate": escalate,
        "escalation_reason": escalation_reason,
        "action": action,
        "draft_message": draft_message,
    }