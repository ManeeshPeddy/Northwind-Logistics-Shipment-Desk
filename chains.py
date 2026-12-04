# chains.py
import os
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv

load_dotenv()


def _get_model(temperature: float = 0.0) -> ChatOpenAI:
    """Create a chat model instance using environment configuration."""
    model_name = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    return ChatOpenAI(model=model_name, temperature=temperature)


# 1. Classification chain: returns one of delayed / damaged / lost / unknown
_classify_prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are a shipment exception triage classifier for Northwind Logistics. "
            "Classify the exception report into strictly one lowercase label: "
            "delayed, damaged, lost, or unknown. "
            "Respond with only that single word and no punctuation.",
        ),
        ("human", "{report}"),
    ]
)

classify_chain = _classify_prompt | _get_model(temperature=0.0) | StrOutputParser()


# 2. Internal escalation note chain for managers
_escalate_prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are an operations assistant for Northwind Logistics. "
            "Write a concise, factual internal escalation note for an ops manager. "
            "Include the classified category, customer tier, calculated compensation, "
            "and escalation reason so the manager can take quick action.",
        ),
        (
            "human",
            "Exception Report:\n{report}\n\n"
            "Category: {category}\n"
            "Customer Tier: {customer_tier}\n"
            "Compensation Amount: ${compensation_amount:.2f}\n"
            "Compensation Details: {compensation}\n"
            "Escalation Reason: {escalation_reason}",
        ),
    ]
)

escalate_chain = _escalate_prompt | _get_model(temperature=0.2) | StrOutputParser()


# 3. Customer-facing email draft chain for auto-resolved exceptions
_draft_email_prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are a customer support specialist at Northwind Logistics. "
            "Draft a polite, clear, and helpful customer email addressing their shipment exception. "
            "Acknowledge the issue, state the approved compensation clearly, and explain next steps.",
        ),
        (
            "human",
            "Customer Exception Report:\n{report}\n\n"
            "Category: {category}\n"
            "Customer Tier: {customer_tier}\n"
            "Approved Compensation: ${compensation_amount:.2f}\n"
            "Compensation Details: {compensation}",
        ),
    ]
)

draft_email_chain = _draft_email_prompt | _get_model(temperature=0.3) | StrOutputParser()