import pytest

from app.evidence import evidence_checklist


EXPECTED_SCENARIO_MARKERS = {
    "CUST-1001": "Both transaction IDs, amounts, timestamps, and settlement status",
    "CUST-1002": "Authoritative order record confirming the original purchase date",
    "CUST-1003": "Original support ticket or transcript containing the earlier refund statement",
    "CUST-1004": "Whether the authorization settled, expired, or was voided",
    "CUST-1005": "Transaction IDs, amounts, timestamps, and order references for each charge",
    "CUST-1006": "Original transcripts or ticket records from both support contacts",
}


@pytest.mark.parametrize("customer_id, expected_marker", EXPECTED_SCENARIO_MARKERS.items())
def test_each_customer_gets_a_scenario_specific_evidence_checklist(
    customer_id, expected_marker
):
    checklist = evidence_checklist(customer_id)

    assert len(checklist) == 4
    assert all(isinstance(item, str) and item.strip() for item in checklist)
    assert len(checklist) == len(set(checklist))
    assert expected_marker in checklist


def test_unknown_customer_gets_safe_generic_evidence_checklist():
    checklist = evidence_checklist("CUST-UNKNOWN")

    assert len(checklist) == 2
    assert "Authoritative order and transaction records relevant to the request" in checklist
    assert "Current applicable policy and any required specialist approval" in checklist
