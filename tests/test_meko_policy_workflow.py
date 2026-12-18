from datetime import date

from app.agents import verify_policy, resolve_or_escalate


def test_missing_policy_forces_escalation():
    result = verify_policy({
        "customer_id": "CUST-1001",
        "issue": "I was charged twice and want a refund.",
        "policy_context": "",
        "as_of_date": date(2026, 12, 17),
    })
    assert result["policy_result"]["verified"] is False
    assert result["policy_result"]["decision"] == "human_review"


def test_complete_retrieved_policy_never_promises_refund():
    policy = """
    Policy version: 2026-12-demo-v1
    Effective date: 2026-12-14
    Status: Active for demo
    Customers may request a refund review within 30 calendar days of purchase.
    A duplicate charge must be verified against transaction records.
    Never guarantee a refund until payment status, order details, and applicable
    policy are checked by an authorized support specialist.
    Escalate to a human support specialist when transaction records are unavailable
    or policy is ambiguous.
    """
    verified = verify_policy({
        "customer_id": "CUST-1001",
        "issue": "I purchased my order 2 days ago and was charged twice. Can I get a refund?",
        "policy_context": policy,
        "as_of_date": date(2026, 12, 17),
    })
    assert verified["policy_result"]["verified"] is True

    resolved = resolve_or_escalate({
        "customer_id": "CUST-1001",
        "issue": "I purchased my order 2 days ago and was charged twice. Can I get a refund?",
        "customer_history": "Prior ticket: duplicate charge reported.",
        "policy_context": policy,
        **verified,
    })
    assert resolved["status"].startswith("Human review required")
    assert "No refund or reversal is promised" in resolved["answer"]


def test_policy_missing_required_safeguard_forces_escalation():
    result = verify_policy({
        "customer_id": "CUST-1001",
        "issue": "I was charged twice.",
        "policy_context": """
        Policy version: 2026-12-demo-v1
        Effective date: 2026-12-14
        Status: Active for demo
        Refunds are available within 30 calendar days.
        """,
        "as_of_date": date(2026, 12, 17),
    })
    assert result["policy_result"]["verified"] is False
