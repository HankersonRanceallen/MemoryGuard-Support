"""LangGraph workflow for Meko-backed customer support with policy safeguards."""
from __future__ import annotations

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
        "Find the current refund, billing, duplicate-charge, and escalation "
        f"policy applicable to this customer issue: {state['issue']}. "
        "Return policy version, effective date, refund review window, "
        "transaction verification requirements, and escalation rules."
    )
    return {"policy_context": search_knowledgebase(query, limit=6)}


def verify_policy(state: SupportState) -> SupportState:
    policy_text = (state.get("policy_context") or "").strip()
    issue = state["issue"].lower()

    if not policy_text or policy_text.lower() in {"[]", "{}", "null"}:
        return {
            "policy_result": {
                "verified": False,
                "decision": "human_review",
                "reason": "Meko returned no current policy text. Do not rely on prior memories.",
                "policy_text": policy_text or "No policy result returned.",
            }
        }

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
    complete = (
        has_refund_window
        and has_duplicate_charge_rule
        and has_no_promise_rule
        and has_escalation_rule
    )

    billing_issue = any(
        word in issue
        for word in ("refund", "return", "charge", "billing", "payment")
    )
    if not billing_issue:
        reason = "This prototype only handles billing and refund issues."
    elif not complete:
        reason = "The retrieved policy is missing one or more required safeguards."
    else:
        reason = (
            "The policy was retrieved, but transaction records and payment status "
            "still require verification by an authorized support specialist."
        )

    return {
        "policy_result": {
            "verified": complete and billing_issue,
            "decision": "human_review",
            "reason": reason,
            "policy_text": policy_text,
            "refund_window_found": has_refund_window,
            "duplicate_charge_rule_found": has_duplicate_charge_rule,
            "no_promise_rule_found": has_no_promise_rule,
            "escalation_rule_found": has_escalation_rule,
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

    if not policy.get("verified"):
        answer = (
            "I can't safely recommend a refund or account action because the current "
            "policy could not be fully verified. This needs human support review. "
            f"{policy.get('reason', '')} {history_note}"
        )
        status = "Escalate — policy not verified"
    else:
        answer = (
            "Thanks for reporting this. The current policy allows a refund review "
            "within 30 calendar days, but a duplicate charge must be checked against "
            "transaction records. A support specialist must verify the transaction "
            "date, payment status, and order details before confirming eligibility. "
            "No refund or reversal is promised. "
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
