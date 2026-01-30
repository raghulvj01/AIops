import streamlit as st
from utils.llm_client import LLMClient
from utils.agent import Agent

st.set_page_config(page_title="AI Ops Agent", page_icon="🤖")

st.title("🤖 AI Ops Agent")
st.caption("Autonomous DevOps assistant - just tell me what you need!")

# Retrieve settings
api_base = st.session_state.get("api_base", "http://192.168.20.38:11434")
model_name = st.session_state.get("model_name", "deepseek-r1:8b")

# Initialize chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display chat messages from history on app rerun
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Sidebar info
with st.sidebar:
    st.subheader("🛠️ Available Tools")
    st.markdown("""
    - **run_command**: Execute shell commands
    - **port_scan**: Quick TCP port scan
    - **ssh_command**: Remote SSH execution
    - **read_file**: Read local files
    - **write_file**: Write to files
    """)
    
    st.divider()
    st.subheader("💡 Example Commands")
    st.code("Run nmap scan on 192.168.1.1", language=None)
    st.code("Check if port 22 is open on localhost", language=None)
    st.code("Ping google.com 3 times", language=None)
    st.code("Show network interfaces", language=None)
    st.code("Read the /etc/hosts file", language=None)

# React to user input
if prompt := st.chat_input("What would you like me to do?"):
    # Display user message in chat message container
    st.chat_message("user").markdown(prompt)
    # Add user message to chat history
    st.session_state.messages.append({"role": "user", "content": prompt})
    
    # Initialize LLM client and agent
    client = LLMClient(base_url=api_base, model=model_name)
    agent = Agent(llm_client=client, max_iterations=5)
    
    # Container for agent steps
    with st.chat_message("assistant"):
        response_container = st.container()
        steps_expander = st.expander("🔍 Agent Steps", expanded=False)
        
        step_logs = []
        
        def log_step(step_type: str, description: str, data):
            """Callback to log agent steps."""
            step_logs.append({
                "type": step_type,
                "description": description,
                "data": data
            })
        
        # Build conversation history for context (exclude system messages)
        history = []
        for m in st.session_state.messages[:-1]:  # Exclude current message
            if m["role"] in ["user", "assistant"]:
                history.append({"role": m["role"], "content": m["content"]})
        
        with st.spinner("🤔 Agent is working..."):
            try:
                response = agent.run(
                    user_message=prompt,
                    history=history[-10:],  # Keep last 10 messages for context
                    step_callback=log_step
                )
            except Exception as e:
                response = f"❌ Agent error: {str(e)}"
        
        # Display the final response
        response_container.markdown(response)
        
        # Show agent steps in expander
        if step_logs:
            with steps_expander:
                for i, step in enumerate(step_logs):
                    if step["type"] == "thinking":
                        st.markdown(f"**Step {i+1}: Thinking**")
                        with st.container():
                            st.text(step["data"][:500] + "..." if len(str(step["data"])) > 500 else step["data"])
                    elif step["type"] == "tool_call":
                        st.markdown(f"**Step {i+1}: 🔧 {step['description']}**")
                        st.json(step["data"])
                    elif step["type"] == "tool_result":
                        st.markdown(f"**Step {i+1}: 📋 {step['description']}**")
                        if isinstance(step["data"], dict):
                            st.json(step["data"])
                        else:
                            st.text(step["data"])
                    st.divider()
    
    # Add assistant response to chat history
    st.session_state.messages.append({"role": "assistant", "content": response})
