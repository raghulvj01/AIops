import streamlit as st
import socket
import time
from utils.llm_client import LLMClient
from utils.network_tools import basic_port_scan

st.set_page_config(page_title="SOC Scanner", page_icon="🛡️")

st.title("🛡️ AI SOC Scanner (Penligent-Lite)")
st.markdown("Automated vulnerability discovery and AI analysis.")

# Sidebar Configuration
st.sidebar.header("Scanner Settings")
target_ip = st.sidebar.text_input("Target IP/Domain", value="127.0.0.1", help="Enter the IP address or domain to scan.")
scan_mode = st.sidebar.selectbox("Scan Mode", ["Basic (Python)", "Nmap (Not Installed)"])

# Retrieve LLM settings
api_base = st.session_state.get("api_base", "http://192.168.20.38:11434")
model_name = st.session_state.get("model_name", "deepseek-r1:8b")

if st.button("Start Scan", type="primary"):
    if not target_ip:
        st.error("Please provide a target IP.")
    else:
        st.subheader("1. Discovery Phase")
        
        # Callback for UI updates
        status_text = st.empty()
        progress_bar = st.progress(0)
        
        def update_ui(current, total, text):
            progress_bar.progress(current / total)
            status_text.text(text)
        
        scan_results = []
        with st.spinner(f"Scanning {target_ip}..."):
            if scan_mode == "Basic (Python)":
                scan_results = basic_port_scan(target_ip, progress_callback=update_ui)
            else:
                st.warning("Nmap is not installed. Falling back to Basic Scan.")
                scan_results = basic_port_scan(target_ip, progress_callback=update_ui)
                
        status_text.text("Scan Complete.")
        progress_bar.empty()
        
        if not scan_results:
            st.warning("No open ports found or host is down.")
        else:
            st.success(f"Found {len(scan_results)} open ports.")
            
            # Display Raw Results
            with st.expander("View Raw Scan Data"):
                st.json(scan_results)
            
            # AI Analysis Phase
            st.subheader("2. AI Analysis Phase")
            st.info(f"Sending results to {model_name} for vulnerability assessment...")
            
            client = LLMClient(base_url=api_base, model=model_name)
            
            with st.spinner("AI Analyst is thinking..."):
                try:
                    payload = {"target": target_ip, "open_ports": scan_results}
                    analysis = client.analyze_scan_results(payload)
                    st.markdown(analysis)
                except Exception as e:
                    st.error(f"AI Analysis Failed: {e}")
