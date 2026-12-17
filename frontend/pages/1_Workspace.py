import streamlit as st
from api_client import get, post

st.set_page_config(page_title="AI Workspace · OpsPilot AI", layout="wide")
st.title("AI Workspace")
st.caption(
    "Give a natural-language business request. The agent plans, calls tools, "
    "verifies results and asks for approval when required."
)

EXAMPLES = [
    "Analyze all unresolved high-priority support tickets, identify recurring issues, "
    "prepare a management summary and draft follow-up emails for affected customers.",
    "Analyze ticket trends for billing issues.",
    "Generate a management report for open tickets.",
    "Find urgent tickets for customer C-001.",
    "Mark ticket T-1001 as resolved.",
]

with st.sidebar:
    st.subheader("Example prompts")
    for example in EXAMPLES:
        if st.button(example, key=f"ex-{example[:20]}"):
            st.session_state["prompt"] = example
    status, error = get("/llm/status")
    st.subheader("LLM status")
    if error:
        st.warning(error)
    elif status:
        st.write(f"Provider: `{status['provider']}`")
        st.write(f"Model: `{status['model']}`")
        if status["available"]:
            st.success(status["message"])
        else:
            st.warning(status["message"])

prompt = st.text_area("Request", value=st.session_state.get("prompt", ""), height=120)
if st.button("Run agent", type="primary") and prompt.strip():
    with st.spinner("Agent running..."):
        result, error = post("/workflows", {"request": prompt.strip()})
    if error:
        st.error(error)
    else:
        st.session_state["last_result"] = result

result = st.session_state.get("last_result")
if result:
    st.subheader("Result")
    st.write(f"Run: `{result['run_id']}` · Intent: `{result['intent']}` · Status: `{result['status']}`")
    if result.get("error"):
        st.error(result["error"])
    if result.get("approval_id"):
        st.info(f"Approval request #{result['approval_id']} created. Review it in the Approval Center.")

    st.subheader("Agent execution steps")
    for step in result.get("steps", []):
        label = f"{step['step']} — {step['status']}"
        if step["status"] == "completed":
            st.success(f"{label}: {step.get('detail', '')}")
        elif step["status"] == "failed":
            st.error(f"{label}: {step.get('detail', '')}")
        else:
            st.warning(f"{label}: {step.get('detail', '')}")

    st.subheader("Tools called")
    for call in result.get("tool_calls", []):
        st.code(f"{call['tool']}({call['arguments']})", language="python")

    st.subheader("Summary / report")
    st.markdown(result.get("report") or "_No report generated._")

    drafts = result.get("email_drafts") or []
    if drafts:
        st.subheader(f"Email drafts ({len(drafts)})")
        for draft in drafts:
            with st.expander(f"{draft['ticket_code']} → {draft['to']} — {draft['subject']}"):
                st.write(f"**To:** {draft['recipient_name']} <{draft['to']}>")
                st.write(f"**Subject:** {draft['subject']}")
                st.text(draft["body"])
