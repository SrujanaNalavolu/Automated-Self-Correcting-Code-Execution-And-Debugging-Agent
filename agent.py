import os
import subprocess
from typing import TypedDict
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, END

# 0. Load environment variables from the local .env file
load_dotenv()

# 1. Define the Global State
class AgentState(TypedDict):
    file_path: str
    code_content: str
    error_log: str
    iterations: int
    max_iterations: int
    is_fixed: bool

# Structured output definition for the Coder LLM
class CodeFixOutput(BaseModel):
    reasoning: str = Field(description="Step-by-step logic detailing why the script failed and how to fix it.")
    corrected_code: str = Field(description="The complete, fixed Python code script ready to overwrite the old file.")

# Initialize the GPT-4o-mini Model
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.1)

# 2. Critic Node: Executes the code and logs results
def critic_node(state: AgentState) -> AgentState:
    print(f"\n--- [Critic Node] Iteration {state['iterations'] + 1} ---")
    
    # Run the target file using a localized system subprocess
    result = subprocess.run(
        ["python", state["file_path"]], 
        capture_output=True, 
        text=True
    )
    
    updated_state = state.copy()
    updated_state["iterations"] += 1
    
    if result.returncode == 0:
        print("Code executed perfectly with exit code 0!")
        updated_state["is_fixed"] = True
        updated_state["error_log"] = ""
    else:
        print("Code crashed. Capturing traceback data...")
        updated_state["is_fixed"] = False
        updated_state["error_log"] = result.stderr
        print(f"Captured Error:\n{result.stderr}")
        
    return updated_state

# 3. Coder Node: Analyzes tracebacks and rewrites the script using ReAct
def coder_node(state: AgentState) -> AgentState:
    print("\n--- [Coder Node] Reflecting on error & rewriting code ---")
    
    # Read the current broken file content to pass as context
    with open(state["file_path"], "r") as f:
        current_code = f.read()
        
    prompt = f"""
    You are an expert software engineering agent tasked with repairing runtime exceptions.
    
    Target File Contents:
    ```python
    {current_code}
    ```
    
    Terminal Exception Traceback:
    ```text
    {state['error_log']}
    ```
    
    Apply ReAct reasoning: Analyze the traceback, pinpoint the bug, and output the complete corrected python code. Do not include any markdown fences or explanations outside the structured format.
    """
    
    # Invoke model forcing a structured output matching our Pydantic schema
    structured_llm = llm.with_structured_output(CodeFixOutput)
    response = structured_llm.invoke(prompt)
    
    print(f"Coder Reasoning: {response.reasoning}")
    
    # Overwrite the broken script with the fresh corrected code block
    with open(state["file_path"], "w") as f:
        f.write(response.corrected_code)
        
    updated_state = state.copy()
    updated_state["code_content"] = response.corrected_code
    return updated_state

# 4. Routing Decision Gate
def routing_gate(state: AgentState) -> str:
    if state["is_fixed"]:
        return "success"
    if state["iterations"] >= state["max_iterations"]:
        return "max_loops_reached"
    return "try_again"

# 5. Build the LangGraph Workflow
workflow = StateGraph(AgentState)

# Add Nodes
workflow.add_node("critic", critic_node)
workflow.add_node("coder", coder_node)

# Set Entry Point
workflow.set_entry_point("critic")

# Add Conditional Edges from Critic
workflow.add_conditional_edges(
    "critic",
    routing_gate,
    {
        "success": END,
        "max_loops_reached": END,
        "try_again": "coder"
    }
)

# Add static edge connecting Coder modifications back to testing phase
workflow.add_edge("coder", "critic")

# Compile the application graph
app = workflow.compile()

# 6. Execute the Multi-Agent Loop
if __name__ == "__main__":
    initial_state: AgentState = {
        "file_path": "test_code.py",
        "code_content": "",
        "error_log": "",
        "iterations": 0,
        "max_iterations": 4,
        "is_fixed": False
    }
    
    print("Starting the Autonomous Self-Correcting Agent...")
    app.invoke(initial_state)
    print("\nWorkflow Finished.")