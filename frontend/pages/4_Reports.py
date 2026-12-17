import streamlit as st
from api_client import get, post

st.set_page_config(page_title="Reports · OpsPilot AI", layout="wide")
st.title("Reports")
st.caption("Generate ticket analysis, review issue trends and download Markdown or CSV reports.")

analysis, error = get("/reports/analysis")
if error:
    st.error(error)
    st.stop()

col1, col2, col3 = st.columns(3)
col1.metric("Tickets analysed", analysis["ticket_count"])
col2.metric("High-priority open", analysis["high_priority_open"])
col3.metric("Recurring issue groups", len(analysis["recurring_issues"]))

st.subheader("Issue trends by category")
st.bar_chart(analysis["by_category"])
st.subheader("Priority distribution")
st.bar_chart(analysis["by_priority"])

st.subheader("Recurring issues")
if analysis["recurring_issues"]:
    st.dataframe(
        [
            {
                "category": i["category"],
                "ticket_count": i["ticket_count"],
                "keywords": ", ".join(i["keywords"]),
                "sample_subject": i["sample_subjects"][0] if i["sample_subjects"] else "",
            }
            for i in analysis["recurring_issues"]
        ],
        use_container_width=True,
    )
else:
    st.write("No recurring issues detected.")

st.divider()
st.subheader("Generate report")
col1, col2, col3, col4 = st.columns(4)
status = col1.selectbox("Status", ["Any", "open", "in_progress", "pending_customer", "resolved", "closed"])
priority = col2.selectbox("Priority", ["Any", "low", "medium", "high", "urgent"])
fmt = col3.selectbox("Format", ["markdown", "csv"])
open_only = col4.checkbox("Open only")

if st.button("Generate", type="primary"):
    payload = {
        "format": fmt,
        "open_only": open_only,
        "status": None if status == "Any" else status,
        "priority": None if priority == "Any" else priority,
    }
    report, error = post("/reports/generate", payload)
    if error:
        st.error(error)
    else:
        st.session_state["report"] = report

report = st.session_state.get("report")
if report:
    mime = "text/csv" if report["format"] == "csv" else "text/markdown"
    st.download_button(
        f"Download {report['filename']}",
        data=report["content"],
        file_name=report["filename"],
        mime=mime,
    )
    if report["format"] == "markdown":
        st.markdown(report["content"])
    else:
        st.code(report["content"], language="csv")
