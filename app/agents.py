
"""LangGraph workflow: retrieve history -> verify current policy -> resolve/escalate."""
from __future__ import annotations

import json
from pathlib import Path
from typing import TypedDict, Any

from langgraph.graph import StateGraph, END

from app.meko_client import search_context

ROOT = Path(__file__).resolve().parents[1]


class SupportState(TypedDict, total=False):
    customer_id: str
    issue: str
    customer_history: str
    policy_result: dict[str, Any]
    answer: str
    status: str
    sources: list[str]


def _load_policies() -> dict:
    return json.loads((ROOT / "data" / "sample_policies.json").read_text())


def retrieve_customer_history(state: SupportState) -> SupportState:
    query = (
        f"MemoryGuard Support customer history. Customer ID: {state['customer_id']}. "
        f"Current issue: {state['issue']}. Retrieve prior tickets, promises, "
        "billing events, and resolutions. Return only relevant information."
    )
    history = search_context(query)
    return {"customer_history": history}


def verify_policy(state: SupportState) -> SupportState:
    policies = _load_policies()
    issue = state["issue"].lower()
    policy = policies["refund_policy"]
    relevant = any(word in issue for word in ("refund", "return", "charge", "billing", "payment"))
    if not relevant:
        return {
            "policy_result": {
                "verified": False,
                "policy_name": "General support",
                "policy_version": policies["policy_version"],
                "decision": "human_review",
                "reason": "This demo currently verifies billing and refund issues only.",
            }
        }

    # The demo intentionally uses a transparent, deterministic rule.
    has_purchase = any(term in issue for term in ("purchase", "order", "charged", "charge"))
    within_window = any(term in issue for term in ("yesterday", "2 days", "3 days", "within 30 days"))
    if has_purchase and within_window:
        decision = "eligible_for_review"
        reason = "The issue appears to fall within the published 30-day review window; verify transaction details before issuing a refund."
    else:
        decision = "human_review"
        reason = "The issue text does not establish all eligibility facts. Do not promise a refund."
    return {
        "policy_result": {
            "verified": True,
            "policy_name": policy["name"],
            "policy_version": policies["policy_version"],
            "decision": decision,
            "reason": reason,
            "policy_text": policy["rule"],
        }
    }


def resolve_or_escalate(state: SupportState) -> SupportState:
    policy = state.get("policy_result", {})
    history = state.get("customer_history", "")
    has_history = bool(history and "no matching" not in history.lower())
    if not policy.get("verified") or policy.get("decision") == "human_review":
        return {
            "status": "Escalate",
            "answer": (
                "I don't have enough verified information to safely promise a resolution. "
                "I've flagged this for a human support specialist. "
                f"Reason: {policy.get('reason', 'Policy verification was incomplete')}"
            ),
            "sources": ["Current demo policy file", "Meko context search"],
        }

    context_note = (
        "I found relevant prior support context in Meko and considered it."
        if has_history
        else "I did not find matching prior support context in Meko."
    )
    return {
        "status": "Needs transaction verification",
        "answer": (
            "Thanks for contacting support. Based on the current demo policy, "
            "this may qualify for a refund review, but a support specialist must "
            "verify the transaction date, payment status, and order details before "
            "confirming eligibility. " + context_note
        ),
        "sources": [
            f"{policy.get('policy_name')} ({policy.get('policy_version')})",
            "Meko customer-history search",
        ],
    }


def build_graph():
    graph = StateGraph(SupportState)
    graph.add_node("retrieve_history", retrieve_customer_history)
    graph.add_node("verify_policy", verify_policy)
    graph.add_node("resolve", resolve_or_escalate)
    graph.set_entry_point("retrieve_history")
    graph.add_edge("retrieve_history", "verify_policy")
    graph.add_edge("verify_policy", "resolve")
    graph.add_edge("resolve", END)
    return graph.compile()


support_graph = build_graph()
