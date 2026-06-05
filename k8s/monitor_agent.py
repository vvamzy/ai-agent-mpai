import os
import paramiko
from infisical_sdk import InfisicalSDKClient
from crewai import Agent, Task, Crew, LLM

# -------------------------------------------------------------------------
# 1. Authenticate and Pull Secrets from your local Infisical Instance
# -------------------------------------------------------------------------
def fetch_infisical_credentials():
    client = InfisicalSDKClient(host="http://192.168.1.110")
    
    client.auth.universal_auth.login(
        client_id="ffed844b-a9bd-4253-a65a-0fab79022357",
        client_secret="c2359dba30e3ba2e46e167f5886b0accebad3052a5e28e469a20695a8d1784db"
    )
    
    secret_list = client.secrets.list_secrets(
        project_id="5f811620-aca5-45dc-9f9b-36fc3b6f694b", 
        environment_slug="dev", 
        secret_path="/"
    )
    
    ssh_user = None
    ssh_pass = None
    
    # Match against the exact SDK camelCase definitions
    for secret in secret_list.secrets:
        if secret.secretKey == "SSH_USER":
            ssh_user = secret.secretValue
        elif secret.secretKey == "SSH_PASS":
            ssh_pass = secret.secretValue
            
    if not ssh_user or not ssh_pass:
        raise ValueError("Could not find keys named 'SSH_USER' or 'SSH_PASS' in your Infisical project workspace.")
        
    return ssh_user, ssh_pass

print("🔐 Fetching target credentials securely from Infisical...")
SSH_USER, SSH_PASS = fetch_infisical_credentials()

# -------------------------------------------------------------------------
# 2. Collect Live System Metrics via SSH
# -------------------------------------------------------------------------
def get_live_centos_metrics(username, password):
    VM_IP = "192.168.1.110"
    command = "ps -eo pid,ppid,cmd,%mem,%cpu --sort=-%cpu | head -n 6"

    try:
        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        ssh.connect(VM_IP, username=username, password=password, timeout=10)
        
        stdin, stdout, stderr = ssh.exec_command(command)
        output = stdout.read().decode('utf-8')
        ssh.close()
        return output if output.strip() else "No data returned from command."
    except Exception as e:
        return f"Failed to gather system data via SSH: {str(e)}"

print("🛰️ Connecting to CentOS 7 to extract live process data...")
live_metrics = get_live_centos_metrics(SSH_USER, SSH_PASS)

# -------------------------------------------------------------------------
# 3. Hand the Metrics over to CrewAI + Ollama
# -------------------------------------------------------------------------
os.environ["OPENAI_API_KEY"] = "NA"
local_llm = LLM(model="ollama/qwen2.5-coder:3b", base_url="http://localhost:11434")

sysadmin_agent = Agent(
    role="Senior Linux System Administrator",
    goal="Analyze provided system health metrics and isolate resource spikes.",
    backstory="Expert Linux Admin specializing in CentOS 7 optimizations.",
    llm=local_llm,
    verbose=True,
    temperature=0.1
)

monitoring_task = Task(
    description=f"Analyze this real-time process table data:\n\n{live_metrics}\n\nCompile a diagnostics report.",
    expected_output="A beautifully formatted markdown report with sections for 'Resource Offenders', 'Analysis', and 'Actionable Insights'. Do not use placeholders.",
    agent=sysadmin_agent,
    output_file="system_report.md"
)

monitoring_crew = Crew(agents=[sysadmin_agent], tasks=[monitoring_task], verbose=True)

if __name__ == "__main__":
    print("🚀 Local AI Monitoring Agent is generating the report...")
    monitoring_crew.kickoff()
    print("\nTarget Monitoring Complete! Output saved to system_report.md")