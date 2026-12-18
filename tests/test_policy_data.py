import json
from pathlib import Path


DATA_DIR = Path(__file__).parents[1] / "data"


def test_demo_policy_has_version_and_refund_rule():
    data = json.loads((DATA_DIR / "sample_policies.json").read_text())
    assert data["policy_version"]
    assert data["effective_date"]
    assert "30 calendar days" in data["refund_policy"]["rule"]
    assert data["refund_policy"]["requires_human_approval"] is True


def test_each_synthetic_customer_has_a_history_scenario():
    customers = json.loads((DATA_DIR / "sample_customers.json").read_text())
    history = json.loads((DATA_DIR / "sample_support_history.json").read_text())

    customer_ids = {customer["customer_id"] for customer in customers}
    history_ids = {ticket["customer_id"] for ticket in history}

    assert history_ids == customer_ids
    assert all(ticket["synthetic"] is True for ticket in history)
    assert all(ticket.get("evidence_status") for ticket in history)


def test_historical_claims_are_not_marked_as_verified_evidence():
    history = json.loads((DATA_DIR / "sample_support_history.json").read_text())

    unverified_claims = {
        "customer_claim_unverified",
        "payment_status_unknown",
        "transaction_evidence_missing",
        "conflicting_historical_guidance",
    }
    for ticket in history:
        if ticket["evidence_status"] in unverified_claims:
            assert "verified" not in ticket["evidence_status"]
