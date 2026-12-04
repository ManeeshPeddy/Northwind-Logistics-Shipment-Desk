# app.py
from datetime import datetime
from typing import Any

import gradio as gr

from pipeline import process_exception
from sessions import DailyTriageSession

# Holds session state across submissions in the running Gradio app
triage_session = DailyTriageSession()
triage_log_rows: list[list[Any]] = []

LOG_HEADERS = [
    "Time",
    "Category",
    "Tier",
    "Shipment ($)",
    "Compensation ($)",
    "Action",
    "Summary / Reason",
]


def _format_steps_trace(report: dict[str, Any], result: dict[str, Any]) -> str:
    """Build a readable step-by-step trace of how the exception moved through the pipeline."""
    category = result.get("category", "unknown")
    comp = result.get("compensation") or {}
    amount = float(comp.get("amount", 0.0))
    policy_rule = comp.get("policy_rule", "n/a")
    escalate = bool(result.get("escalate", False))
    reason = result.get("escalation_reason", "")
    action = result.get("action", "escalate" if escalate else "auto_resolve")

    step_1 = f"**Step 1 — Classification:** Classified report as `{category}`."
    step_2 = (
        f"**Step 2 — Compensation Calculator:** Calculated **${amount:.2f}** "
        f"(rule: `{policy_rule}`, shipment value: ${float(report.get('shipment_value', 0.0)):.2f})."
    )
    step_3 = (
        f"**Step 3 — Escalation Gate:** Routing set to **`{action.upper()}`** "
        f"(escalate={escalate}) — {reason}"
    )
    draft_label = "Internal Escalation Note" if escalate else "Customer Email Draft"
    step_4 = f"**Step 4 — Message Drafting:** Generated **{draft_label}** via LangChain."

    return "\n\n".join([step_1, step_2, step_3, step_4])


def _format_outcome_banner(result: dict[str, Any]) -> str:
    """Format a clear outcome header for the analyst."""
    category = str(result.get("category", "unknown")).upper()
    escalate = bool(result.get("escalate", False))
    amount = float((result.get("compensation") or {}).get("amount", 0.0))
    badge = "ESCALATED TO MANAGER" if escalate else "AUTO-RESOLVED"
    return (
        f"### Outcome: {badge}\n"
        f"- **Category:** `{category}`\n"
        f"- **Compensation:** **${amount:.2f}**\n"
        f"- **Reason:** {result.get('escalation_reason', '')}"
    )


def submit_exception(
    report_text: str,
    shipment_value: float,
    customer_tier: str,
    days_delayed: int,
    damage_severity: str,
):
    """Process a submitted exception report, update the running log, and return UI outputs."""
    cleaned_text = (report_text or "").strip()
    if not cleaned_text:
        empty_msg = "Please enter an exception report description before submitting."
        return (
            "### Outcome: Input Required\n- Please provide report text.",
            empty_msg,
            "",
            triage_log_rows,
            triage_session.format_summary(),
        )

    payload: dict[str, Any] = {
        "report_text": cleaned_text,
        "shipment_value": float(shipment_value or 0.0),
        "customer_tier": (customer_tier or "standard").strip().lower(),
        "days_delayed": int(days_delayed or 0),
        "damage_severity": (damage_severity or "partial").strip().lower(),
    }

    result = process_exception(payload)
    triage_session.record_result(result)

    comp = result.get("compensation") or {}
    amount = float(comp.get("amount", 0.0))
    action = str(result.get("action", "escalate")).upper()
    timestamp = datetime.now().strftime("%H:%M:%S")
    snippet = cleaned_text[:45] + ("..." if len(cleaned_text) > 45 else "")

    triage_log_rows.append(
        [
            timestamp,
            result.get("category", "unknown"),
            payload["customer_tier"],
            round(payload["shipment_value"], 2),
            round(amount, 2),
            action,
            f"{result.get('escalation_reason', '')} — \"{snippet}\"",
        ]
    )

    outcome_md = _format_outcome_banner(result)
    steps_md = _format_steps_trace(payload, result)
    draft_text = str(result.get("draft_message", ""))

    return (
        outcome_md,
        steps_md,
        draft_text,
        list(triage_log_rows),
        triage_session.format_summary(),
    )


def pull_daily_summary() -> str:
    """Return the latest Daily Triage Summary from the session."""
    return triage_session.format_summary()


def clear_session_state():
    """Reset session records and log rows for a fresh demo run."""
    triage_session.records.clear()
    triage_log_rows.clear()
    return [], triage_session.format_summary()


def build_app() -> gr.Blocks:
    with gr.Blocks(title="Northwind Logistics — Shipment Exception Desk") as demo:
        gr.Markdown(
            "# Northwind Logistics — Shipment Exception Desk\n"
            "Automated exception classification, policy compensation calculation, escalation routing, "
            "and daily triage aggregation."
        )

        with gr.Row():
            with gr.Column(scale=1):
                gr.Markdown("### 1. Submit Exception Report")
                report_input = gr.Textbox(
                    label="Exception Report Text",
                    placeholder="e.g., Pallet arrived 3 days late due to highway closure...",
                    lines=4,
                )
                shipment_value_input = gr.Number(
                    label="Shipment Value (USD)",
                    value=500.0,
                    minimum=0.0,
                )
                customer_tier_input = gr.Dropdown(
                    label="Customer Tier",
                    choices=["standard", "premium"],
                    value="standard",
                )
                with gr.Accordion("Optional Category Details", open=False):
                    days_delayed_input = gr.Number(
                        label="Days Delayed (for delayed shipments)",
                        value=0,
                        minimum=0,
                        step=1,
                    )
                    damage_severity_input = gr.Dropdown(
                        label="Damage Severity (for damaged shipments)",
                        choices=["minor", "partial", "total"],
                        value="partial",
                    )

                with gr.Row():
                    submit_btn = gr.Button("Process Exception", variant="primary")
                    clear_btn = gr.Button("Reset Session")

            with gr.Column(scale=1):
                gr.Markdown("### 2. Triage Outcome & Pipeline Steps")
                outcome_panel = gr.Markdown(
                    "### Outcome: Waiting for Submission\nSubmit a report on the left to run the pipeline."
                )
                steps_panel = gr.Markdown("")
                draft_output = gr.Textbox(
                    label="Drafted Message (Customer Email or Manager Escalation Note)",
                    lines=8,
                    interactive=False,
                )

        gr.Markdown("### 3. Running Daily Triage Log & Summary")
        with gr.Row():
            pull_summary_btn = gr.Button("Pull Daily Summary", variant="secondary")

        summary_output = gr.Textbox(
            label="Daily Triage Summary",
            value=triage_session.format_summary(),
            lines=10,
            interactive=False,
        )

        log_table = gr.Dataframe(
            headers=LOG_HEADERS,
            value=triage_log_rows,
            interactive=False,
            wrap=True,
        )

        submit_btn.click(
            fn=submit_exception,
            inputs=[
                report_input,
                shipment_value_input,
                customer_tier_input,
                days_delayed_input,
                damage_severity_input,
            ],
            outputs=[
                outcome_panel,
                steps_panel,
                draft_output,
                log_table,
                summary_output,
            ],
        )

        pull_summary_btn.click(
            fn=pull_daily_summary,
            inputs=[],
            outputs=[summary_output],
        )

        clear_btn.click(
            fn=clear_session_state,
            inputs=[],
            outputs=[log_table, summary_output],
        )

    return demo


if __name__ == "__main__":
    app = build_app()
    app.launch()