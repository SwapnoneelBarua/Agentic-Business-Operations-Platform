import streamlit as st
from api_client import get, post

st.set_page_config(page_title="Approval Center · OpsPilot AI", layout="wide")
st.title("Approval Center")
st.caption("Consequential actions never run until you approve them. Rejected actions cannot execute.")

status_filter = st.selectbox("Filter", ["pending", "approved", "rejected", "executed", "execution_failed", "all"])
params = None if status_filter == "all" else {"status": status_filter}
approvals, error = get("/approvals", params=params)
if error:
    st.error(error)
    st.stop()

if not approvals:
    st.info("No approval requests match this filter.")
    st.stop()

for approval in approvals:
    with st.expander(
        f"#{approval['id']} · {approval['title']} · [{approval['status']}]", expanded=approval["status"] == "pending"
    ):
        st.write(f"**Action type:** `{approval['action_type']}`")
        st.write(f"**Run:** `{approval['run_id']}`")
        st.write(approval["description"])
        st.text(approval["preview"])
        if approval["status"] == "pending":
            note = st.text_input("Decision note", key=f"note-{approval['id']}")
            col1, col2 = st.columns(2)
            if col1.button("Approve", key=f"approve-{approval['id']}", type="primary"):
                _, err = post(f"/approvals/{approval['id']}/approve", {"note": note})
                if err:
                    st.error(err)
                else:
                    st.success("Approved and executed.")
                    st.rerun()
            if col2.button("Reject", key=f"reject-{approval['id']}"):
                _, err = post(f"/approvals/{approval['id']}/reject", {"note": note})
                if err:
                    st.error(err)
                else:
                    st.warning("Rejected. Action will not execute.")
                    st.rerun()
        if approval.get("decision_note"):
            st.write(f"**Decision note:** {approval['decision_note']}")
        if approval.get("execution_result"):
            st.write("**Execution result:**")
            st.json(approval["execution_result"])
