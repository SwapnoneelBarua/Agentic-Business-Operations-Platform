import streamlit as st
from api_client import API_BASE_URL, get

st.set_page_config(page_title="Settings · OpsPilot AI", layout="wide")
st.title("Settings")
st.caption("Read-only view of the local OpsPilot AI configuration.")

st.write(f"API base URL: `{API_BASE_URL}`")
status, error = get("/health/details")
if error:
    st.error(error)
else:
    st.subheader("Database")
    st.json(status["database"])
    st.subheader("LLM provider")
    llm = status["llm"]
    st.write(f"Provider: `{llm['provider']}`")
    st.write(f"Model: `{llm['model']}`")
    if llm["available"]:
        st.success(llm["message"])
    else:
        st.warning(llm["message"])
    st.caption("Change settings in your .env file and restart the API.")
