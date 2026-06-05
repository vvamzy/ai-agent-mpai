import os
import paramiko
from crewai import Agent, Task, Crew, LLM

# 1. Initialize the Local Ollama Model
os.environ["OPENAI_API_KEY"] = "NA"

local_llm = LLM(
    model="ollama/qwen2.5-coder:3b",
    base_url="http://localhost:11434"
)

# 2. Plain Python Function to Fetch the Live Data First
def get_live_centos_metrics():
    """Directly connects to CentOS and grabs the real live process table."""
    VM_IP = "192.168.1.110"  # <-- Your VirtualBox CentOS 7 IP
    VM_USER = "root"          # <-- Your VM username
    VM_PASS = "vamsivamzy"  # <-- Your VM password/key
    
    command = "ps -eo pid,ppid,cmd,%mem,%cpu --sort=-%cpu | head -n 6"

    try:
        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        ssh.connect(VM_IP, username=VM_USER, password=VM_PASS, timeout=10)
        
        stdin, stdout, stderr = ssh.exec_command(command)
        output = stdout.read().decode('utf-8')
        ssh.close()
        return output if output.strip() else "No data returned from command."
    except Exception as e:
        return f"Failed to gather system data via SSH: {str(e)}"

# Get the real data BEFORE the agent starts
print("🛰️ Connecting directly to CentOS 7 VM via SSH to pull live process data...")
live_metrics = get_live_centos_metrics()
print("\n--- [ LIVE OS DATA CAPTURED ] ---")
print(live_metrics)
print("---------------------------------\n")

# 3. Create the Senior Linux System Administrator Agent (No tools needed now)
sysadmin_agent = Agent(
    role="Senior Linux System Administrator",
    goal="Analyze provided system health metrics and isolate resource spikes.",
    backstory="""You are an expert Linux Admin. You understand process metrics,
    CPU/Memory consumption flags, and you know exactly how to diagnose system bottlenecks
    on CentOS 7.""",
    llm=local_llm,
    verbose=True,
    temperature=0.1
)

# 4. Define the Monitoring Task (Injecting the raw live metrics directly)
monitoring_task = Task(
    description=f"""
    Analyze the following real-time process data captured directly from the CentOS 7 server:
    
    {live_metrics}
    
    Identify the processes with high resource usage, analyze their impact, and write a report.
    """,
    expected_output="""A cleanly formatted markdown report with sections for 'Resource Offenders' (listing the actual PIDs and processes provided), 'Analysis', and 'Actionable Insights'. 
    Do not use placeholders like <process_name>; use the real data provided above.""",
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
    print("🚀 Local AI Monitoring Agent is analyzing the captured data...")
    result = monitoring_crew.kickoff()
    print("\nTarget Monitoring Complete! Output saved to system_report.md")