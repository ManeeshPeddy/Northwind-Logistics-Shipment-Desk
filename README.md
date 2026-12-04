# Shipment Exception Desk

Northwind Logistics’ Shipment Exception Desk is a small LangChain and Gradio application for triaging shipment problems. It classifies an exception report as delayed, damaged, lost, or unknown; calculates compensation using the project’s policy functions; routes cases for automatic resolution or manager review; and tracks a session summary.

## Features

- LLM classification and customer email or internal escalation note drafting.
- Rule-based compensation calculations for delays, damage, and lost shipments.
- Automatic escalation for unknown reports and compensation above the customer-tier threshold.
- A Gradio interface with a processing trace, draft message, triage log, and daily summary.

## Requirements

- Python 3.10 or newer
- An OpenAI API key with access to the configured chat model

## Setup

Create and activate a virtual environment, then install the dependencies:

```bash
python -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Create a `.env` file in the project root and add your API key:

```dotenv
OPENAI_API_KEY=your_openai_api_key_here
```

The model defaults to `gpt-4o-mini`. To choose another model supported by your account, add `OPENAI_MODEL=...` to `.env`. Keep `.env` private; it is excluded from Git.

## Run the application

From the project root, with the virtual environment active:

```bash
python app.py
```

Open the local URL printed by Gradio in your browser. Enter the report, shipment value, and customer tier. Delay days and damage severity are optional inputs used by their respective compensation calculators. The Reset Session button clears the in-memory log and summary. The log is not persisted after the app exits.

## Project files

| File | Purpose |
|---|---|
| `app.py` | Gradio UI, submission handlers, and session log display. |
| `chains.py` | LangChain prompts and model chains for classification and message drafting. |
| `pipeline.py` | Connects classification, compensation, escalation decisions, and drafting. |
| `tools.py` | Compensation rules for delayed, damaged, and lost shipments. |
| `sessions.py` | Records outcomes and calculates session totals and costliest category. |
| `triage_check.py` | Sends four example reports through the pipeline and checks expected categories and routing. |
| `Problem_Statement_and_Milestones.md` | Original project brief and milestone guide. |
| `Getting_Started_With_VSCode.md` | Beginner guide to opening and working with the project in VS Code. |

## Triage check

Run the scripted scenarios with:

```bash
python triage_check.py
```

This makes live model calls, so it requires a valid API key and may incur API usage. It checks the category and escalation decision for a mild delay, high-value loss, minor damage, and an unclassifiable report.

## Policy and routing configuration

Compensation rates and caps are defined in `tools.py`. Escalation thresholds are defined near the top of `pipeline.py` (`STANDARD_ESCALATION_THRESHOLD` and `PREMIUM_ESCALATION_THRESHOLD`). Review these values against the intended business policy before using the application for real customer decisions.
