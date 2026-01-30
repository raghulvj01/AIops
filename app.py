import streamlit as st
import os

# Set page config
st.set_page_config(
    page_title="AI Ops Dashboard",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.title("🤖 AI Ops Dashboard")

st.markdown("""
Welcome to your **AI Operations Assistant**. 
This dashboard connects to your local Llama model to help you with daily operations tasks.
""")

# Sidebar Configuration
st.sidebar.header("Configuration")
st.sidebar.subheader("Model Settings")

# Default to Ollama's default, but allow user to change
api_base = st.sidebar.text_input("Base URL", value="http://192.168.20.38:11434", help="URL of your local model API (e.g. Ollama)")
model_name = st.sidebar.text_input("Model Name", value="deepseek-r1:8b", help="Name of the model to use")

# Save to session state so other pages can access
st.session_state["api_base"] = api_base
st.session_state["model_name"] = model_name

st.divider()

col1, col2 = st.columns(2)

with col1:
    st.subheader("Features")
    st.info("**Log Analysis**: Upload log files or paste stack traces for root cause analysis.")
    
with col2:
    st.subheader("Status")
    if st.button("Test Connection"):
        try:
            import requests
            # Simple check to see if the server is up (Ollama specific usually, but generic enough)
            response = requests.get(api_base)
            if response.status_code == 200:
                st.success(f"Connected to {api_base}")
            else:
                st.warning(f"Server reachable but returned {response.status_code}")
        except Exception as e:
            st.error(f"Connection failed: {e}")

st.markdown("---")
st.caption("Powered by Local AI")
