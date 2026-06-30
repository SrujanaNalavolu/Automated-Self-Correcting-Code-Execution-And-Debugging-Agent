import streamlit as st
import os
from agent import app  # Import your compiled LangGraph workflow

st.set_page_config(page_title="Self-Healing AI Agent", layout="wide")
st.title("Automated Self-Correcting Code Execution & Debugging Agent")
st.write("Paste your broken Python code below. The multi-agent system will execute, test, and repair it.")

# User Inputs
file_to_fix = "test_code.py"
code_input = st.text_area("Enter Broken Python Code:", height=250, value='''def calculate_metrics(values):
    total = sum(valus) # Intentionally broken
    return total / len(values)

numbers = [10, 20, 30]
print("Result:", calculate_metrics(numbers))''')

if st.button("Trigger Self-Healing Loop", type="primary"):
    # 1. Write the user's input code to disk for the Critic to run
    with open(file_to_fix, "w") as f:
        f.write(code_input)
        
    # 2. Set up initial LangGraph State
    initial_state = {
        "file_path": file_to_fix,
        "code_content": code_input,
        "error_log": "",
        "iterations": 0,
        "max_iterations": 4,
        "is_fixed": False
    }
    
    # 3. Stream the Graph node-by-node so the user sees the logic live
    status_placeholder = st.empty()
    with st.spinner("Agent running terminal simulations..."):
        for event in app.stream(initial_state):
            for node_name, state_snapshot in event.items():
                st.markdown(f"### Node Executed: `{node_name.upper()}`")
                
                if node_name == "critic":
                    if state_snapshot["is_fixed"]:
                        st.success("Critic Node: Code passed with Exit Code 0!")
                    else:
                        st.error(f"Critic Node: Code crashed. Logged Error:\n\n{state_snapshot['error_log']}")
                        
                elif node_name == "coder":
                    st.info("Coder Node rewritten code successfully. Re-routing back to Critic...")

    # 4. Display Final Fixed Code Output
    st.success("Workflow Completed Successfully!")
    with open(file_to_fix, "r") as f:
        fixed_code = f.read()
    st.subheader("Final Repaired Source Code:")
    st.code(fixed_code, language="python")