# agent-sandbox-sdk

Safely execute AI agent code with fine-grained permission controls, resource limits, and comprehensive audit logging—no containers required.

## What is this?

**agent-sandbox-sdk** is a lightweight Python library that lets you give AI agents controlled access to your system without the security risks. Wrap any agent function with a simple decorator to enforce filesystem boundaries, network restrictions, memory limits, and automatic audit logging. Perfect for LangChain tools, CrewAI agents, or custom AI workflows that need to interact with the real world.

## Features

- **🔒 Fine-grained permissions** – Control exactly which files, directories, and network domains agents can access
- **📊 Resource limits** – Cap CPU time, memory usage, and disk writes to prevent runaway processes
- **📝 Comprehensive audit logging** – Every system call is logged with timestamps, parameters, and results
- **🎯 Simple decorator API** – Add `@sandboxed()` to any function—no refactoring required
- **🔌 Pre-built integrations** – Drop-in support for LangChain, CrewAI, and AutoGPT
- **📈 Real-time dashboard** – Monitor active agent sessions and review audit trails
- **🚫 No containers needed** – Pure Python implementation using OS-level syscall interception
- **⚡ Webhook support** – Get notified when agents hit permission boundaries or resource limits

## Quick Start

### Installation

```bash
pip install agent-sandbox-sdk
```

### Basic Usage

```python
from agent_sandbox import sandboxed, Permissions

# Define what your agent can access
permissions = Permissions(
    filesystem={
        "read": ["/data/reports"],
        "write": ["/tmp/agent-output"]
    },
    network=["api.example.com"],
    max_memory_mb=512,
    max_cpu_seconds=30
)

@sandboxed(permissions=permissions)
def ai_agent_function(prompt: str):
    # Agent code runs in isolated environment
    # Attempts to access /etc/passwd → PermissionError
    # Attempts to contact evil.com → NetworkAccessDenied
    return generate_report(prompt)

result = ai_agent_function("Analyze Q4 sales data")
```

### LangChain Integration

```python
from agent_sandbox.integrations.langchain import SandboxedTool
from langchain.agents import initialize_agent

tool = SandboxedTool(
    name="file_reader",
    func=read_file_content,
    permissions=Permissions(
        filesystem={"read": ["/data"]}
    )
)

agent = initialize_agent([tool], llm, agent="zero-shot-react-description")
agent.run("What's in the latest report?")
```

### Resource Monitoring

```python
from agent_sandbox import sandboxed, get_audit_log

@sandboxed(
    permissions=Permissions(max_memory_mb=256),
    audit_webhook="https://your-server.com/audit"
)
def analyze_data(dataset):
    # Process data with memory guardrails
    pass

# Review what happened
log = get_audit_log()
print(f"Peak memory: {log.peak_memory_mb}MB")
print(f"Syscalls made: {len(log.events)}")
```

## Usage Examples

Check the `examples/` directory for complete demonstrations:

- **`basic_usage.py`** – Filesystem and network restrictions
- **`langchain_integration.py`** – Building sandboxed LangChain tools
- **`resource_monitoring.py`** – Memory/CPU limits and audit webhooks

## Dashboard

Launch the monitoring dashboard to visualize agent activity:

```bash
agent-sandbox dashboard --port 8080
```

Navigate to `http://localhost:8080` to see:
- Active agent sessions
- Permission denial events
- Resource usage graphs
- Searchable audit logs

## Tech Stack

- **Python 3.8+** – Core runtime
- **asyncio** – Non-blocking syscall interception
- **FastAPI** – Dashboard backend API
- **React** – Dashboard frontend UI
- **SQLite** – Audit log persistence

## License

MIT License - see [LICENSE](LICENSE) for details.

---

**Built for developers who need to give AI agents real-world access without losing sleep over security.**