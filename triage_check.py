# triage_check.py
from typing import Any

from pipeline import process_exception
from sessions import DailyTriageSession

CANNED_REPORTS: list[dict[str, Any]] = [
    {
        "name": "mild_delay",
        "expected_category": "delayed",
        "expected_escalate": False,
        "report": {
            "report_text": "Shipment arrived 1 day past estimated delivery window; no visible box issues.",
            "customer_tier": "premium",
            "shipment_value": 400.0,
            "days_delayed": 1,
        },
    },
    {
        "name": "high_value_loss",
        "expected_category": "lost",
        "expected_escalate": True,
        "report": {
            "report_text": "Entire pallet vanished between sorting hub and destination dock; tracking stopped 5 days ago.",
            "customer_tier": "standard",
            "shipment_value": 2500.0,
        },
    },
    {
        "name": "minor_damage",
        "expected_category": "damaged",
        "expected_escalate": False,
        "report": {
            "report_text": "Outer carton corner is slightly dented, but the item inside works normally.",
            "customer_tier": "premium",
            "shipment_value": 300.0,
            "damage_severity": "minor",
        },
    },
    {
        "name": "garbled_unknown",
        "expected_category": "unknown",
        "expected_escalate": True,  # Must escalate regardless of value
        "report": {
            "report_text": "x9#2 // zkq! ??? 000--plm random fragment no clear shipment issue",
            "customer_tier": "premium",
            "shipment_value": 10.0,  # Low value, but must still escalate because category is unknown
        },
    },
]


def run_triage_check(track_session: bool = True) -> bool:
    session = DailyTriageSession() if track_session else None
    all_passed = True

    for case in CANNED_REPORTS:
        name = case["name"]
        expected_cat = case["expected_category"]
        expected_esc = case["expected_escalate"]

        result = process_exception(case["report"])
        if session is not None:
            session.record_result(result)

        actual_cat = result.get("category")
        actual_esc = bool(result.get("escalate"))
        amount = float((result.get("compensation") or {}).get("amount", 0.0))

        cat_ok = actual_cat == expected_cat
        esc_ok = actual_esc == expected_esc
        passed = cat_ok and esc_ok

        status = "PASS" if passed else "FAIL"
        print(
            f"[{status}] {name}: "
            f"category={actual_cat} (expected {expected_cat}), "
            f"escalate={actual_esc} (expected {expected_esc}), "
            f"amount=${amount:.2f}"
        )
        if not passed:
            all_passed = False
            print(f"       reason: {result.get('escalation_reason')}")

    if session is not None:
        print("\n" + session.format_summary())

    return all_passed


if __name__ == "__main__":
    ok = run_triage_check(track_session=True)
    raise SystemExit(0 if ok else 1)