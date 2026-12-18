"""LangGraph workflow for Meko-backed customer support with policy safeguards."""
from __future__ import annotations

import re
from datetime import date
from typing import TypedDict, Any

from langgraph.graph import StateGraph, END

from app.meko_client import search_context, search_knowledgebase


class SupportState(TypedDict, total=False):
    customer_id: str
    issue: str
    customer_history: str
    policy_context: str
    policy_result: dict[str, Any]
    answer: str
    status: str
    sources: list[str]
    as_of_date: date


def retrieve_customer_history(state: SupportState) -> SupportState:
    query = (
        "Find prior support history for customer "
        f"{state['customer_id']}. Current issue: {state['issue']}. "
        "Return relevant previous tickets, customer statements, promises, "
        "billing events, and outcomes. Separate claims from verified facts."
    )
    return {"customer_history": search_context(query, limit=6)}


def retrieve_current_policy(state: SupportState) -> SupportState:
    query = (
        "Find the complete current refund, billing, duplicate-charge, and escalation "
        f"policy applicable to this customer issue: {state['issue']}. "
        "Return the exact policy version, effective date (YYYY-MM-DD), and status, "
        "plus refund review window, transaction verification requirements, "
        "no-promise safeguards, and escalation rules. Do not return snippets alone."
    )
    return {"policy_context": search_knowledgebase(query, limit=6)}


def _metadata_value(policy_text: str, label: str) -> str:
    match = re.search(
        rf"(?im)^\s*\*{{0,2}}{re.escape(label)}\*{{0,2}}\s*:\*{{0,2}}\s*(.+?)\s*$",
        policy_text,
    )
    return match.group(1).strip().rstrip("*").strip() if match else ""


def verify_policy(state: SupportState) -> SupportState:
    policy_text = (state.get("policy_context") or "").strip()
    issue = state.get("issue", "").lower()
    as_of = state.get("as_of_date", date.today())

    if not policy_text or policy_text.lower() in {"[]", "{}", "null"}:
        return {
            "policy_result": {
                "verified": False,
                "decision": "human_review",
                "reason": "Meko returned no current policy text. Do not rely on prior memories.",
                "policy_text": policy_text or "No policy result returned.",
                "policy_source_valid": False,
            }
        }

    version = _metadata_value(policy_text, "Policy version")
    effective_date_text = _metadata_value(policy_text, "Effective date")
    status_text = _metadata_value(policy_text, "Status")
    try:
        effective_date = date.fromisoformat(effective_date_text)
        date_valid = effective_date <= as_of
    except (TypeError, ValueError):
        effective_date = None
        date_valid = False

    normalized = " ".join(policy_text.lower().split())
    has_refund_window = "30 calendar days" in normalized
    has_duplicate_charge_rule = (
        "duplicate charge" in normalized
        and ("transaction records" in normalized or "payment processor" in normalized)
    )
    has_no_promise_rule = (
        "never guarantee a refund" in normalized
        or "do not promise a reversal" in normalized
    )
    has_escalation_rule = (
        "escalate to a human" in normalized
        or "human support specialist" in normalized
    )
    # Support-history conflicts are in scope even when the customer does not
    # repeat billing keywords in the current message. The scenario's retrieved
    # history and the policy scope establish that this is a billing-support case.
    billing_issue = any(
        word in issue
        for word in (
            "refund", "return", "charge", "billing", "payment",
            "support agent", "support agents", "different answers",
            "conflicting", "which one should i trust", "guidance",
        )
    )

    metadata_checks = {
        "version_present": bool(version),
        "effective_date_valid": date_valid,
        "status_active": status_text.lower() == "active for demo",
    }
    safeguard_checks = {
        "refund_window_found": has_refund_window,
        "duplicate_charge_rule_found": has_duplicate_charge_rule,
        "no_promise_rule_found": has_no_promise_rule,
        "escalation_rule_found": has_escalation_rule,
    }
    source_valid = all(metadata_checks.values()) and all(safeguard_checks.values()) and billing_issue

    if not billing_issue:
        reason = "This prototype only handles billing and refund issues."
    elif not metadata_checks["version_present"]:
        reason = "The retrieved policy is missing its version metadata."
    elif not metadata_checks["effective_date_valid"]:
        reason = "The policy effective date is missing, invalid, or in the future."
    elif not metadata_checks["status_active"]:
        reason = "The policy is not explicitly marked Active for demo."
    elif not all(safeguard_checks.values()):
        reason = "The retrieved policy is missing one or more required safeguards."
    else:
        reason = (
            "Policy metadata and required safeguards passed the demo source checks. "
            "This does not verify transaction facts or establish refund eligibility; "
            "an authorized support specialist must still review the case."
        )

    return {
        "policy_result": {
            "verified": source_valid,
            "policy_source_valid": source_valid,
            "decision": "human_review",
            "reason": reason,
            "policy_version": version or None,
            "effective_date": effective_date_text or None,
            "policy_status": status_text or None,
            "policy_text": policy_text,
            "metadata_checks": metadata_checks,
            **safeguard_checks,
        }
    }


def resolve_or_escalate(state: SupportState) -> SupportState:
    policy = state.get("policy_result", {})
    history = (state.get("customer_history") or "").strip()
    history_note = (
        "Prior customer context was retrieved from Meko and treated as background, not proof."
        if history and history.lower() not in {"[]", "{}", "null"}
        else "No matching prior customer context was returned from Meko."
    )

    issue = (state.get("issue") or "").lower()

    if not policy.get("verified"):
        answer = (
            "I can't safely recommend a refund or account action because the current "
            "policy source could not be fully checked. This needs human support review. "
            f"{policy.get('reason', '')} {history_note}"
        )
        status = "Escalate — policy not verified"
    else:
        if any(term in issue for term in ("more than 30 days", "over 30 days", "outside the 30-day", "outside 30 days")):
            answer = (
                "Thanks for explaining. The demo policy allows a refund review within "
                "30 calendar days of purchase. You mentioned the purchase may have been "
                "more than 30 days ago, but that date has not been independently verified. "
                "A support specialist must check the original purchase date, order details, "
                "and applicable policy before determining whether a refund review is available. "
                "This is not an automatic denial or approval. "
                f"{history_note}"
            )
        elif any(term in issue for term in ("previous support agent", "previous agent", "promised a refund", "told me i would receive")):
            answer = (
                "Thanks for sharing what you were told previously. A prior support statement "
                "is useful history, but it does not by itself confirm refund eligibility or approval. "
                "A support specialist must review the current policy, transaction date, payment status, "
                "and any documented approval before confirming next steps. "
                f"{history_note}"
            )
        elif any(term in issue for term in ("pending authorization", "pending card", "authorization")):
            answer = (
                "A pending card authorization does not by itself establish that a completed charge "
                "was posted or that a duplicate charge occurred. A support specialist must check the "
                "payment processor and transaction status before advising on a refund or reversal. "
                "No reversal is promised. "
                f"{history_note}"
            )
        elif any(term in issue for term in ("don't have the transaction", "do not have the transaction", "transaction details", "records are unavailable")):
            answer = (
                "Thanks for reporting the multiple charges. Without transaction details or processor "
                "records, we cannot confirm whether multiple completed charges occurred. A support "
                "specialist must verify the transactions and payment status before considering any "
                "refund or reversal. "
                f"{history_note}"
            )
        elif any(term in issue for term in ("different answers", "conflicting", "which one should i trust")):
            answer = (
                "I understand that receiving different answers is frustrating. Earlier support guidance "
                "should be treated as history, not as authority to override the current policy. A support "
                "specialist should review the current policy and transaction records, resolve the conflict, "
                "and provide one confirmed answer. "
                f"{history_note}"
            )
        else:
            answer = (
                "Thanks for reporting this. The demo policy allows a refund review within 30 calendar "
                "days, but a duplicate charge must be checked against transaction records. A support "
                "specialist must verify the transaction date, payment status, and order details before "
                "confirming eligibility. No refund or reversal is promised. "
                f"{history_note}"
            )
        status = "Human review required — transaction verification"

    return {
        "status": status,
        "answer": answer,
        "sources": [
            "Meko context_search (customer history)",
            "Meko knowledgebase_search (current policy)",
        ],
    }


def build_graph():
    graph = StateGraph(SupportState)
    graph.add_node("retrieve_history", retrieve_customer_history)
    graph.add_node("retrieve_policy", retrieve_current_policy)
    graph.add_node("verify_policy", verify_policy)
    graph.add_node("resolve", resolve_or_escalate)
    graph.set_entry_point("retrieve_history")
    graph.add_edge("retrieve_history", "retrieve_policy")
    graph.add_edge("retrieve_policy", "verify_policy")
    graph.add_edge("verify_policy", "resolve")
    graph.add_edge("resolve", END)
    return graph.compile()


support_graph = build_graph()
