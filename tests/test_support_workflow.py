
from app.agents import verify_policy, resolve_or_escalate


COMPLETE_POLICY = """
Refund review within 30 calendar days.
A duplicate charge must be verified against transaction records
and the payment processor.
Never guarantee a refund.
Escalate to a human support specialist.
"""


def test_missing_policy_requires_human_review():
    result = verify_policy({
        "issue": "I was charged twice and need a refund",
        "policy_context": "",
    })

    assert result["policy_result"]["verified"] is False
    assert result["policy_result"]["decision"] == "human_review"


def test_complete_policy_still_requires_transaction_review():
    result = verify_policy({
        "issue": "I was charged twice and need a refund",
        "policy_context": COMPLETE_POLICY,
    })

    assert result["policy_result"]["verified"] is True
    assert result["policy_result"]["decision"] == "human_review"


def test_unverified_policy_escalates():
    result = resolve_or_escalate({
        "customer_history": "Previous agent said refund approved.",
        "policy_result": {
            "verified": False,
            "reason": "Policy source missing.",
        },
    })

    assert result["status"] == "Escalate — policy not verified"
    assert "human support review" in result["answer"]


def test_verified_policy_does_not_promise_refund():
    result = resolve_or_escalate({
        "customer_history": "Previous duplicate billing complaint.",
        "policy_result": {"verified": True},
    })

    assert "No refund or reversal is promised." in result["answer"]
    assert "Human review required" in result["status"]
