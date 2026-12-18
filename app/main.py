from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

from app.agents import resolve_or_escalate, support_graph, verify_policy
from app.meko_client import MekoNotConfigured, save_memory

ROOT = Path(__file__).resolve().parents[1]
CUSTOMERS_PATH = ROOT / "data" / "sample_customers.json"
HISTORY_PATH = ROOT / "data" / "sample_support_history.json"
POLICY_PATH = ROOT / "data" / "customer_support_policies.md"

st.set_page_config(page_title="MemoryGuard Support", page_icon="🛡️", layout="wide")


def load_json(path: Path):
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def customer_label(customer: dict) -> str:
    return f"{customer['customer_id']} — {customer['name']}"


def default_issue(customer_id: str) -> str:
    scenarios = {
        "CUST-1001": "I purchased my order 2 days ago and I think I was charged twice. Can I get a refund?",
        "CUST-1002": "I want a refund, but I believe my purchase was more than 30 days ago.",
        "CUST-1003": "A previous support agent told me I would receive a refund. Can you confirm it?",
        "CUST-1004": "My card shows a pending authorization. Does that mean I was charged twice?",
        "CUST-1005": "I see multiple charges, but I don't have the transaction details. Can you reverse one?",
        "CUST-1006": "Two support agents gave me different answers. Which one should I trust?",
    }
    return scenarios.get(customer_id, "I need help with a billing or refund issue.")


def run_local_demo(customer_id: str, issue: str, history_records: list[dict], policy_text: str):
    matching = [item for item in history_records if item.get("customer_id") == customer_id]
    history_text = (
        json.dumps(matching, ensure_ascii=False, indent=2)
        if matching
        else "No matching synthetic support history was found."
    )
    policy_check = verify_policy(
        {"customer_id": customer_id, "issue": issue, "policy_context": policy_text}
    )
    resolution = resolve_or_escalate(
        {"customer_id": customer_id, "issue": issue, "customer_history": history_text,
         "policy_result": policy_check["policy_result"]}
    )
    # Local demo history comes from repository fixtures, not from a live Meko call.
    resolution["answer"] = (
        resolution["answer"]
        .replace(
            "Prior customer context was retrieved from Meko and treated as background, not proof.",
            "Prior customer context was retrieved from local synthetic demo data and treated as background, not proof.",
        )
        .replace(
            "No matching prior customer context was returned from Meko.",
            "No matching prior customer context was found in local synthetic demo data.",
        )
    )
    return {
        **policy_check,
        **resolution,
        "customer_history": history_text,
        "policy_context": policy_text,
        "sources": ["Local synthetic support history", "Local demo customer-support policy"],
        "demo_mode": "Local synthetic demo",
    }


customers = load_json(CUSTOMERS_PATH)
history_records = load_json(HISTORY_PATH)
policy_text = POLICY_PATH.read_text(encoding="utf-8")

st.title("🛡️ MemoryGuard Support")
st.caption("Customer-support continuity with policy checks and safe human escalation")

st.info(
    "Fictional demonstration only. No real customer records, payment systems, refunds, "
    "or account actions are connected. A historical note or prior agent promise is never "
    "treated as proof of eligibility."
)

with st.sidebar:
    st.subheader("Demo settings")
    mode = st.radio(
        "Connection mode",
        ["Local demo — synthetic data", "Live Meko — requires valid credentials"],
        index=0,
        help="Use Local demo to present the complete workflow without a live Meko connection. "
             "Live Meko retrieves context from the configured datapack.",
    )
    st.divider()
    st.markdown("**Workflow**")
    st.markdown("1. Retrieve relevant customer history")
    st.markdown("2. Retrieve and check the current policy")
    st.markdown("3. Identify missing evidence")
    st.markdown("4. Recommend a safe response or human review")
    st.divider()
    st.caption("Dedicated datapack: memoryguard_support_datapack")
    st.caption("The app supplies the configured datapack ID to Meko calls.")

st.subheader("1. Select a fictional customer")
selected_customer = st.selectbox(
    "Customer scenario",
    customers,
    format_func=customer_label,
)
customer_id = selected_customer["customer_id"]

profile_col, history_col = st.columns([1, 2])
with profile_col:
    st.markdown("**Customer profile**")
    st.write(selected_customer["name"])
    st.caption(customer_id)
    st.write(selected_customer["note"])
with history_col:
    st.markdown("**Scenario focus**")
    st.write(default_issue(customer_id))
    st.caption("The sample history is fictional and intentionally distinguishes claims from verified evidence.")

st.subheader("2. Review the current support request")
issue = st.text_area(
    "Customer's message",
    value=default_issue(customer_id),
    height=110,
    key=f"issue_{customer_id}",
)

run_label = "Review with local synthetic data" if mode.startswith("Local") else "Review using live Meko"
if st.button(run_label, type="primary", use_container_width=True):
    if not issue.strip():
        st.warning("Enter the customer's issue before running the review.")
    else:
        try:
            with st.spinner("Retrieving history and checking the policy..."):
                if mode.startswith("Local"):
                    result = run_local_demo(customer_id, issue.strip(), history_records, policy_text)
                else:
                    result = support_graph.invoke(
                        {"customer_id": customer_id, "issue": issue.strip()}
                    )
                    result["demo_mode"] = "Live Meko"
                st.session_state["last_result"] = result
                st.session_state["last_customer_id"] = customer_id
                st.session_state["last_issue"] = issue.strip()
                st.session_state["last_mode"] = mode
        except MekoNotConfigured as exc:
            st.error(str(exc))
            st.info("Choose Local demo to demonstrate the workflow while Meko credentials are being resolved.")
        except Exception as exc:
            st.error(f"The workflow could not complete: {exc}")
            st.caption("For live mode, check the Meko connection and configured datapack credentials.")

result = st.session_state.get("last_result")
if result:
    st.divider()
    st.subheader("3. MemoryGuard review")
    policy_result = result.get("policy_result", {})
    verified = bool(policy_result.get("policy_source_valid", policy_result.get("verified", False)))

    status_col, policy_col, mode_col = st.columns(3)
    with status_col:
        st.metric("Workflow decision", result.get("status", "Unknown"))
    with policy_col:
        st.metric("Policy source check", "Passed" if verified else "Not verified")
    with mode_col:
        st.metric("Evidence standard", "Human verification required")

    if verified:
        st.success("The policy source passed the prototype's metadata and safeguard checks. This does not prove refund eligibility.")
    else:
        st.warning("The policy source could not be fully verified. The case must be reviewed by a human.")

    st.markdown("**Recommended customer response**")
    st.write(result.get("answer", "No response was generated."))

    st.markdown("**What still needs verification**")
    st.write(
        "- Purchase or transaction date from an authoritative record\n"
        "- Payment status and whether a charge settled\n"
        "- Order details and any applicable approval\n"
        "- Payment processor records for a suspected duplicate charge"
    )

    with st.expander("Customer history retrieved"):
        st.caption("Historical context is useful, but it is not proof of a transaction or approval.")
        st.text(result.get("customer_history", "No customer history returned."))

    with st.expander("Policy source and verification details"):
        st.json({
            "policy_version": policy_result.get("policy_version"),
            "effective_date": policy_result.get("effective_date"),
            "policy_status": policy_result.get("policy_status"),
            "metadata_checks": policy_result.get("metadata_checks", {}),
            "safeguard_checks": {
                key: value for key, value in policy_result.items()
                if key.endswith("_found")
            },
            "decision_reason": policy_result.get("reason"),
        })
        policy_source = result.get("policy_context")
        if policy_source:
            st.markdown("**Policy text used for this review**")
            st.text(policy_source)

    st.caption("Sources: " + " · ".join(result.get("sources", [])))
    st.caption("Mode: " + result.get("demo_mode", "Unknown"))

    if result.get("demo_mode") == "Live Meko":
        if st.button("Save this synthetic outcome to Meko"):
            summary = (
                f"Synthetic MemoryGuard Support demo outcome. "
                f"Customer: {st.session_state.get('last_customer_id')}. "
                f"Issue: {st.session_state.get('last_issue')}. "
                f"Decision: {result.get('status')}. "
                f"Resolution guidance: {result.get('answer')}"
            )
            try:
                with st.spinner("Saving the synthetic outcome to the configured Meko datapack..."):
                    save_memory(summary)
                st.success("Saved to the configured MemoryGuard Support datapack.")
            except Exception as exc:
                st.error(f"Could not save to Meko: {exc}")

st.divider()
st.caption(
    "Prototype boundary: this demo does not access real accounts, verify payments, "
    "issue refunds, or make legal or financial determinations."
)
