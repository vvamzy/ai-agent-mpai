import os
import paramiko
from crewai import Agent, Task, Crew, LLM
from crewai.tools import tool

# 1. Initialize the Local Ollama Model via CrewAI
# (CrewAI requires an OPENAI_API_KEY environment variable to satisfy initialization, even if dummy)
os.environ["OPENAI_API_KEY"] = "NA"

local_llm = LLM(
    model="ollama/qwen2.5-coder:3b",
    base_url="http://localhost:11434"
)

# 2. Define the SSH Custom Tool for the Agent
@tool("Execute CentOS Command")
def execute_centos_command(command: str) -> str:
    """Executes a command on the remote CentOS 7 virtual machine to check process states."""
    # VM Connection Configuration
    VM_IP = "192.168.1.110"  # <-- Replace with your VirtualBox CentOS 7 IP
    VM_USER = "root"          # <-- Replace with your VM username
    VM_PASS = "vamsivamzy"  # <-- Replace with your VM password/key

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

# 3. Create the Sysadmin Agent
sysadmin_agent = Agent(
    role="Senior Linux System Administrator",
    goal="Monitor system health and isolate high-resource consuming processes.",
    backstory="""You are an expert Linux Admin. You understand process metrics,
    CPU/Memory consumption flags, and you know exactly how to diagnose system bottlenecks
    on older enterprise systems like CentOS 7.""",
    tools=[execute_centos_command],
    llm=local_llm,
    verbose=True,
    temperature=0.1 # Low temperature keeps the agent analytical and strict
)

# 4. Define the Monitoring Task
monitoring_task = Task(
    description="""
    1. Run a command on the CentOS 7 VM to find the top 5 CPU and Memory consuming processes (hint: use 'ps -eo pid,ppid,cmd,%mem,%cpu --sort=-%cpu | head -n 6').
    2. Analyze the output to see if any process looks anomalously high or problematic.
    3. Compile a concise diagnostic report highlighting the worst offenders.
    """,
    expected_output="A structured markdown report identifying the high-usage PIDs, process names, and actionable insights.",
    agent=sysadmin_agent,
    output_file="system_report.md"
)

# 5. Assemble and Run the Crew
monitoring_crew = Crew(
    agents=[sysadmin_agent],
    tasks=[monitoring_task],
    verbose=True
)

if __name__ == "__main__":
    print("🚀 Local AI Monitoring Agent is spinning up...")
    result = monitoring_crew.kickoff()
    print("\nTarget Monitoring Complete! Output saved to system_report.md")