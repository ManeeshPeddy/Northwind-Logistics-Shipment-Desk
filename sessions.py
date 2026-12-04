# session.py
from dataclasses import dataclass, field
from typing import Any

from pipeline import process_exception

CATEGORIES = ("delayed", "damaged", "lost", "unknown")


@dataclass
class DailyTriageSession:
    """Tracks processed shipment exceptions and computes daily triage aggregations."""

    records: list[dict[str, Any]] = field(default_factory=list)

    def record_result(self, result: dict[str, Any]) -> dict[str, Any]:
        """Record an already-computed result dict from `process_exception`."""
        category = str(result.get("category", "unknown")).strip().lower()
        if category not in CATEGORIES:
            category = "unknown"

        compensation = result.get("compensation") or {}
        amount = round(float(compensation.get("amount", 0.0)), 2)
        escalate = bool(result.get("escalate", False))

        entry = {
            "category": category,
            "amount": amount,
            "escalate": escalate,
            "action": result.get("action", "escalate" if escalate else "auto_resolve"),
            "escalation_reason": result.get("escalation_reason", ""),
            "raw_result": result,
        }
        self.records.append(entry)
        return entry

    def process_and_record(self, report: dict[str, Any]) -> dict[str, Any]:
        """Run `process_exception(report)` and append the outcome to the session."""
        result = process_exception(report)
        self.record_result(result)
        return result

    def get_summary(self) -> dict[str, Any]:
        """Compute real session-level aggregations for the Daily Triage Summary."""
        total_exceptions = len(self.records)
        if total_exceptions == 0:
            return {
                "total_exceptions": 0,
                "escalated_count": 0,
                "auto_resolved_count": 0,
                "total_compensation_paid": 0.0,
                "escalation_rate": 0.0,
                "escalation_rate_pct": 0.0,
                "costliest_category": None,
                "costliest_category_total": 0.0,
                "category_totals": {cat: 0.0 for cat in CATEGORIES},
                "category_counts": {cat: 0 for cat in CATEGORIES},
            }

        escalated_count = sum(1 for r in self.records if r["escalate"])
        auto_resolved_count = total_exceptions - escalated_count
        total_compensation_paid = round(sum(r["amount"] for r in self.records), 2)
        escalation_rate = round(escalated_count / total_exceptions, 4)
        escalation_rate_pct = round(escalation_rate * 100, 2)

        category_totals: dict[str, float] = {cat: 0.0 for cat in CATEGORIES}
        category_counts: dict[str, int] = {cat: 0 for cat in CATEGORIES}

        for r in self.records:
            cat = r["category"]
            category_totals[cat] = round(category_totals[cat] + r["amount"], 2)
            category_counts[cat] += 1

        # Rank strictly by cumulative compensation paid across the session
        costliest_category = max(CATEGORIES, key=lambda cat: category_totals[cat])
        costliest_category_total = category_totals[costliest_category]

        return {
            "total_exceptions": total_exceptions,
            "escalated_count": escalated_count,
            "auto_resolved_count": auto_resolved_count,
            "total_compensation_paid": total_compensation_paid,
            "escalation_rate": escalation_rate,
            "escalation_rate_pct": escalation_rate_pct,
            "costliest_category": costliest_category,
            "costliest_category_total": costliest_category_total,
            "category_totals": category_totals,
            "category_counts": category_counts,
        }

    def format_summary(self) -> str:
        """Return a readable text summary for CLI or UI display."""
        summary = self.get_summary()
        if summary["total_exceptions"] == 0:
            return "Daily Triage Summary: No exceptions processed yet."

        lines = [
            "=== Daily Triage Summary ===",
            f"Total Exceptions Processed: {summary['total_exceptions']}",
            f"Escalated: {summary['escalated_count']} | Auto-Resolved: {summary['auto_resolved_count']}",
            f"Escalation Rate: {summary['escalation_rate_pct']:.2f}% ({summary['escalation_rate']:.2f})",
            f"Total Compensation Paid: ${summary['total_compensation_paid']:.2f}",
        ]

        if summary["costliest_category"] is not None:
            lines.append(
                f"Costliest Category: {summary['costliest_category']} "
                f"(${summary['costliest_category_total']:.2f})"
            )

        lines.append("By Category:")
        for cat in CATEGORIES:
            lines.append(
                f"  - {cat}: {summary['category_counts'][cat]} item(s), "
                f"${summary['category_totals'][cat]:.2f}"
            )

        return "\n".join(lines)