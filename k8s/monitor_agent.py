import os
import paramiko
from crewai import Agent, Task, Crew, LLM
from crewai.tools import tool

# -------------------------------------------------------------------------
# 1. Initialize the Local Ollama Model via CrewAI
# -------------------------------------------------------------------------
# CrewAI requires an OPENAI_API_KEY environment variable to satisfy 
# initialization, even when routing to a completely local Ollama instance.
os.environ["OPENAI_API_KEY"] = "NA"

local_llm = LLM(
    model="ollama/qwen2.5-coder:3b",
    base_url="http://localhost:11434"
)

# -------------------------------------------------------------------------
# 2. Define the SSH Command Execution Tool
# -------------------------------------------------------------------------
@tool("Execute CentOS Command")
def execute_centos_command(command: str) -> str:
    """Executes a command on the remote CentOS 7 virtual machine to check process states."""
    # VM Connection Configuration
    VM_IP = "192.168.56.101"  # <-- Replace with your VirtualBox CentOS 7 IP
    VM_USER = "root"          # <-- Replace with your VM username
    VM_PASS = "yourpassword"  # <-- Replace with your VM password/key

    try:
        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        ssh.connect(VM_IP, username=VM_USER, password=VM_PASS, timeout=10)
        
        stdin, stdout, stderr = ssh.exec_command(command)
        output = stdout.read().decode('utf-8')
        error = stderr.read().decode('utf-8')
        ssh.close()
        
        return output if output else f"Error: {error}"
    except Exception as e:
        return f"Failed to connect or execute command: {str(e)}"

# -------------------------------------------------------------------------
# 3. Create the Senior Linux System Administrator Agent
# -------------------------------------------------------------------------
sysadmin_agent = Agent(
    role="Senior Linux System Administrator",
    goal="Monitor system health and isolate high-resource consuming processes.",
    backstory="""You are an expert Linux Admin. You understand process metrics,
    CPU/Memory consumption flags, and you know exactly how to diagnose system bottlenecks
    on older enterprise systems like CentOS 7.""",
    tools=[execute_centos_command],
    llm=local_llm,
    verbose=True,
    temperature=0.1  # Low temperature keeps the agent analytical and strict
)

# -------------------------------------------------------------------------
# 4. Define the Monitoring Task (With Added Constraints for 3B Models)
# -------------------------------------------------------------------------
monitoring_task = Task(
    description="""
    1. Run your 'Execute CentOS Command' tool using the exact command: 'ps -eo pid,ppid,cmd,%mem,%cpu --sort=-%cpu | head -n 6'
    2. Read the raw text data returned by that tool execution.
    3. Take those raw results and transform them into an explanatory system report. 
    
    CRITICAL: Do NOT just output the raw tool call or JSON structural arguments. You must 
    write a human-readable analysis based on what the tool output actually showed.
    """,
    expected_output="""A beautifully formatted, human-readable markdown report analyzing the process table. 
    It must contain sections for 'Resource Offenders', 'Analysis', and 'Actionable Insights'. 
    Do not output raw tool execution objects or code blocks representing the tool arguments.""",
    agent=sysadmin_agent,
    output_file="system_report.md"
)

# -------------------------------------------------------------------------
# 5. Assemble and Run the Crew
# -------------------------------------------------------------------------
monitoring_crew = Crew(
    agents=[sysadmin_agent],
    tasks=[monitoring_task],
    verbose=True
)

if __name__ == "__main__":
    print("\n🚀 Local AI Monitoring Agent is spinning up...")
    print("Connecting to your CentOS 7 VM via SSH and consulting Ollama...")
    
    result = monitoring_crew.kickoff()
    
    print("\nTarget Monitoring Complete!")
    print("==================================================")
    print("The final parsed report has been written to: system_report.md")
    print("==================================================")