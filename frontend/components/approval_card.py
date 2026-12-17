"""Human approval card component."""

from __future__ import annotations

import streamlit as st
from api_client import post


def render_approval_card(approval: dict) -> None:
    """Render a single approval request with approve/reject actions."""
    with st.expander(
        f"#{approval['id']} · {approval['title']} · [{approval['status']}]",
        expanded=approval["status"] == "pending",
    ):
        st.write(f"**Action type:** `{approval['action_type']}`")
        st.write(approval["description"])
        st.text(approval["preview"])
        if approval["status"] == "pending":
            note = st.text_input("Decision note", key=f"card-note-{approval['id']}")
            col1, col2 = st.columns(2)
            if col1.button("Approve", key=f"card-approve-{approval['id']}", type="primary"):
                _, error = post(f"/approvals/{approval['id']}/approve", {"note": note})
                if error:
                    st.error(error)
                else:
                    st.success("Approved and executed.")
                    st.rerun()
            if col2.button("Reject", key=f"card-reject-{approval['id']}"):
                _, error = post(f"/approvals/{approval['id']}/reject", {"note": note})
                if error:
                    st.error(error)
                else:
                    st.warning("Rejected. Action will not execute.")
                    st.rerun()
        if approval.get("execution_result"):
            st.json(approval["execution_result"])
