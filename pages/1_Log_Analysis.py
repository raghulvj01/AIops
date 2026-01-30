import streamlit as st
from utils.llm_client import LLMClient

st.set_page_config(page_title="Log Analysis", page_icon="📄")

st.markdown("# 📄 Log Analysis")
st.sidebar.header("Log Analysis")

# Retrieve settings from session state
api_base = st.session_state.get("api_base", "http://192.168.20.38:11434")
model_name = st.session_state.get("model_name", "deepseek-r1:8b")

st.write(f"Using model: `{model_name}` at `{api_base}`")

log_input = st.text_area("Paste Log Content", height=300, placeholder="Paste error stack traces or system logs here...")

uploaded_file = st.file_uploader("Or upload a log file", type=["log", "txt", "csv"])

if uploaded_file is not None:
    # Read stringio from file buffer
    stringio = uploaded_file.getvalue().decode("utf-8")
    log_input = stringio
    st.info("File uploaded successfully!")

if st.button("Analyze Logs"):
    if not log_input:
        st.warning("Please provide log content.")
    else:
        client = LLMClient(base_url=api_base, model=model_name)
        
        with st.spinner("Analyzing... (This uses your local CPU/GPU, so it might take a moment)"):
            try:
                analysis = client.analyze_log(log_input)
                st.subheader("Analysis Result")
                st.markdown(analysis)
            except Exception as e:
                st.error(f"An error occurred: {e}")
