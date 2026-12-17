import streamlit as st
from api_client import get

st.set_page_config(page_title="Ticket Explorer · OpsPilot AI", layout="wide")
st.title("Ticket Explorer")

col1, col2, col3, col4 = st.columns(4)
status = col1.selectbox("Status", ["Any", "open", "in_progress", "pending_customer", "resolved", "closed"])
priority = col2.selectbox("Priority", ["Any", "low", "medium", "high", "urgent"])
category = col3.selectbox(
    "Category",
    [
        "Any",
        "billing",
        "authentication",
        "performance",
        "data_export",
        "integrations",
        "onboarding",
        "bug",
        "feature_request",
        "security",
    ],
)
search = col4.text_input("Search subject / description")

params: dict = {"limit": 200}
if status != "Any":
    params["status"] = status
if priority != "Any":
    params["priority"] = priority
if category != "Any":
    params["category"] = category
if search.strip():
    params["search"] = search.strip()

tickets, error = get("/tickets", params=params)
if error:
    st.error(error)
    st.stop()

st.write(f"{len(tickets)} ticket(s) found")
if tickets:
    st.dataframe(
        [
            {
                "id": t["id"],
                "code": t["ticket_code"],
                "subject": t["subject"],
                "priority": t["priority"],
                "status": t["status"],
                "category": t["category"],
                "assignee": t["assignee"],
                "created_at": t["created_at"][:10],
            }
            for t in tickets
        ],
        use_container_width=True,
    )
    selected = st.selectbox(
        "Inspect ticket",
        tickets,
        format_func=lambda t: f"{t['ticket_code']} — {t['subject']}",
    )
    detail, detail_error = get(f"/tickets/{selected['id']}")
    if detail_error:
        st.error(detail_error)
    elif detail:
        st.subheader(f"{detail['ticket_code']}: {detail['subject']}")
        st.write(
            f"**Priority:** {detail['priority']} · **Status:** {detail['status']} "
            f"· **Category:** {detail['category']}"
        )
        st.write(f"**Assignee:** {detail['assignee'] or 'unassigned'}")
        st.write(detail["description"])
        if detail.get("resolution_summary"):
            st.success(f"Resolution: {detail['resolution_summary']}")
        customer = detail["customer"]
        st.subheader("Customer")
        st.write(f"**{customer['name']}** ({customer['customer_code']}) — {customer['company']}")
        st.write(
            f"Email: {customer['email']} · Plan: {customer['plan']} "
            f"· Status: {customer['status']} · Country: {customer['country']}"
        )
