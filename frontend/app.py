import streamlit as st
from api_client import get

st.set_page_config(page_title="OpsPilot AI", page_icon="⚙️", layout="wide")
st.title("OpsPilot AI")
st.caption("Agentic Business Operations Platform")

stats, error = get("/tickets/stats")
if error:
    st.error(error)
    st.info("Start the API with: uvicorn app.main:app --reload")
    st.stop()

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total tickets", stats["total"])
col2.metric("Open tickets", stats["open"])
col3.metric("High-priority open", stats["high_priority_open"])
col4.metric("Resolved / closed", stats["resolved"])

st.subheader("Tickets by priority")
st.bar_chart(stats["by_priority"])

st.subheader("Tickets by category")
st.bar_chart(stats["by_category"])

st.subheader("Recent workflows")
workflows, error = get("/workflows", params={"limit": 10})
if error:
    st.warning(error)
elif not workflows:
    st.write("No workflows yet. Open the AI Workspace to start one.")
else:
    st.dataframe(
        [
            {
                "run_id": w["run_id"],
                "request": w["user_request"],
                "intent": w["intent"],
                "status": w["status"],
                "approval_id": w["approval_id"],
                "created_at": w["created_at"],
            }
            for w in workflows
        ],
        use_container_width=True,
    )
