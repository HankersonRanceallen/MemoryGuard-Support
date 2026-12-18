"""Scenario-specific evidence checklists for the synthetic support demo."""


def evidence_checklist(customer_id: str) -> list[str]:
    """Return evidence requests tailored to the selected synthetic scenario."""
    scenarios = {
        "CUST-1001": [
            "Order record and purchase date from the authoritative order system",
            "Both transaction IDs, amounts, timestamps, and settlement status",
            "Payment processor confirmation of whether two completed charges exist",
            "Applicable policy and specialist approval before a refund or reversal",
        ],
        "CUST-1002": [
            "Authoritative order record confirming the original purchase date",
            "Applicable 30-calendar-day policy window for that transaction",
            "Order details and payment status",
            "Specialist review before confirming whether a refund review is available",
        ],
        "CUST-1003": [
            "Original support ticket or transcript containing the earlier refund statement",
            "Whether the earlier statement was an estimate, promise, or documented approval",
            "Authoritative purchase date, order details, and payment status",
            "Current policy and any approval recorded by an authorized specialist",
        ],
        "CUST-1004": [
            "Issuer or payment-processor status of the pending authorization",
            "Whether the authorization settled, expired, or was voided",
            "Transaction IDs and timestamps for any other charge being compared",
            "Specialist confirmation before describing a duplicate charge or promising reversal",
        ],
        "CUST-1005": [
            "Transaction IDs, amounts, timestamps, and order references for each charge",
            "Processor records showing whether each item settled, remains pending, or was reversed",
            "Order records establishing whether the transactions are separate legitimate purchases",
            "Specialist review before any refund or payment reversal",
        ],
        "CUST-1006": [
            "Original transcripts or ticket records from both support contacts",
            "Exact guidance each agent provided and whether either answer included authorized approval",
            "Current policy version applicable to the customer's transaction",
            "Authoritative order and transaction records needed to resolve the conflict",
        ],
    }
    return scenarios.get(customer_id, [
        "Authoritative order and transaction records relevant to the request",
        "Current applicable policy and any required specialist approval",
    ])
