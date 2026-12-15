
from __future__ import annotations

import streamlit as st
from dotenv import load_dotenv

from app.agents import support_graph
from app.meko_client import MekoNotConfigured, save_memory

load_dotenv()

st.set_page_config(page_title="MemoryGuard Support", page_icon="🛡️", layout="wide")

st.title("🛡️ MemoryGuard Support")
st.caption("Meko-powered customer support with verified shared memory")

st.info(
    "Demo mode uses fictional customer information and a small, versioned policy set. "
    "The app will not issue refunds or make account changes."
)

with st.sidebar:
    st.subheader("Workflow")
    st.markdown("1. Retrieve relevant customer history from Meko")
    st.markdown("2. Check the current policy")
    st.markdown("3. Resolve safely or escalate")
    st.divider()
    st.caption("Datapack: memoryguard_support_datapack")
    st.caption("Only the configured datapack ID is passed to Meko calls.")

col1, col2 = st.columns([1, 1])
with col1:
    customer_id = st.text_input("Customer ID", value="CUST-1001")
with col2:
    st.text_input("Demo data", value="Synthetic only", disabled=True)

issue = st.text_area(
    "Customer issue",
    value="I purchased my order 2 days ago and was charged twice. Can I get a refund?",
    height=130,
)

if st.button("Review support request", type="primary", use_container_width=True):
    if not customer_id.strip() or not issue.strip():
        st.warning("Enter a customer ID and describe the issue.")
    else:
        with st.spinner("Retrieving Meko context and checking current policy..."):
            try:
                result = support_graph.invoke(
                    {"customer_id": customer_id.strip(), "issue": issue.strip()}
                )
                st.session_state["last_result"] = result
                st.session_state["last_customer_id"] = customer_id.strip()
                st.session_state["last_issue"] = issue.strip()
            except MekoNotConfigured as exc:
                st.error(str(exc))
                st.info("The app is ready, but Meko credentials have not been configured.")
            except Exception as exc:
                st.error(f"The workflow could not complete: {exc}")
                st.caption("Check the setup instructions and Meko connection before retrying.")

result = st.session_state.get("last_result")
if result:
    st.divider()
    left, right = st.columns([2, 1])
    with left:
        st.subheader("Recommended response")
        st.write(result.get("answer", "No response generated."))
    with right:
        st.subheader("Decision")
        st.metric("Status", result.get("status", "Unknown"))
    with st.expander("Memory retrieved from Meko"):
        st.text(result.get("customer_history", "No history returned."))
    with st.expander("Policy verification"):
        st.json(result.get("policy_result", {}))
    st.caption("Sources considered: " + " · ".join(result.get("sources", [])))

    if st.button("Save this synthetic outcome to Meko"):
        summary = (
            f"Synthetic MemoryGuard Support demo outcome. "
            f"Customer: {st.session_state.get('last_customer_id')}. "
            f"Issue: {st.session_state.get('last_issue')}. "
            f"Decision: {result.get('status')}. "
            f"Resolution guidance: {result.get('answer')}"
        )
        try:
            with st.spinner("Saving the demo outcome to the configured Meko datapack..."):
                save_memory(summary)
            st.success("Saved to the configured MemoryGuard Support datapack.")
        except Exception as exc:
            st.error(f"Could not save to Meko: {exc}")

st.divider()
st.caption("Prototype disclaimer: policy checks are illustrative, not legal or financial determinations.")
