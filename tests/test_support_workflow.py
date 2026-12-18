from datetime import date

from app.agents import verify_policy, resolve_or_escalate


COMPLETE_POLICY = """
Policy version: 2026-12-demo-v1
Effective date: 2026-12-14
Status: Active for demo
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
        "as_of_date": date(2026, 12, 17),
    })
    assert result["policy_result"]["verified"] is False
    assert result["policy_result"]["decision"] == "human_review"


def test_complete_policy_still_requires_transaction_review():
    result = verify_policy({
        "issue": "I was charged twice and need a refund",
        "policy_context": COMPLETE_POLICY,
        "as_of_date": date(2026, 12, 17),
    })
    assert result["policy_result"]["verified"] is True
    assert result["policy_result"]["policy_source_valid"] is True
    assert result["policy_result"]["decision"] == "human_review"


def test_policy_without_metadata_is_not_verified():
    policy = "Refund review within 30 calendar days. Duplicate charge checked against transaction records. Never guarantee a refund. Escalate to a human support specialist."
    result = verify_policy({
        "issue": "I need a refund",
        "policy_context": policy,
        "as_of_date": date(2026, 12, 17),
    })
    assert result["policy_result"]["verified"] is False


def test_future_policy_effective_date_is_not_verified():
    policy = COMPLETE_POLICY.replace("2026-12-14", "2026-12-18")
    result = verify_policy({
        "issue": "I need a refund",
        "policy_context": policy,
        "as_of_date": date(2026, 12, 17),
    })
    assert result["policy_result"]["metadata_checks"]["effective_date_valid"] is False
    assert result["policy_result"]["verified"] is False


def test_inactive_policy_is_not_verified():
    policy = COMPLETE_POLICY.replace("Active for demo", "Draft")
    result = verify_policy({
        "issue": "I need a refund",
        "policy_context": policy,
        "as_of_date": date(2026, 12, 17),
    })
    assert result["policy_result"]["metadata_checks"]["status_active"] is False
    assert result["policy_result"]["verified"] is False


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

def test_over_30_day_refund_request_is_not_automatically_denied():
    result = resolve_or_escalate({
        "issue": "I want a refund, but I believe my purchase was more than 30 days ago.",
        "customer_history": "Customer says purchase was over 30 days ago; date unverified.",
        "policy_result": {"verified": True},
    })
    assert "not been independently verified" in result["answer"]
    assert "not an automatic denial or approval" in result["answer"]
    assert "specialist" in result["answer"]
