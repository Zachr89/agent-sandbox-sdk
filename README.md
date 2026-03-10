# agent-sandbox-sdk

*Safely execute AI agent code with fine-grained permission controls and comprehensive audit logging*

## What is this?

**agent-sandbox-sdk** is a lightweight Python SDK that lets you give AI agents controlled system access without the complexity of containers. Wrap any agent function with a simple decorator to enforce permission boundaries, resource limits, and automatic audit logging—making it trivial to safely integrate LLMs with filesystems, networks, and processes.

Think of it as "Docker lite" specifically designed for AI agents that need to interact with your system.

## Features

- **Simple decorator-based API** – Wrap agent functions in seconds with `@sandboxed()`
- **Fine-grained permission controls** – Whitelist specific filesystem paths, network domains, and process spawning
- **Resource limits** – Cap CPU time, memory usage, and disk writes per execution
- **Comprehensive audit logging** – Automatic tracking of all agent actions with webhook support
- **Pre-built integrations** – Drop-in support for LangChain, CrewAI, and AutoGPT
- **Real-time monitoring dashboard** – Web UI for tracking multiple agent sessions
- **Cross-platform** – Works on Linux, macOS, and Windows
- **Zero container overhead** – Runs directly on the host with syscall-level isolation

## Quick Start

### Installation

```bash
pip install agent-sandbox-sdk
```

### Basic Usage

```python
from agent_sandbox import sandboxed, Permissions

# Define what the agent can access
perms = Permissions(
    filesystem=["/tmp/agent-workspace"],
    network=["api.example.com"],
    max_memory_mb=512,
    max_execution_time=30
)

@sandboxed(permissions=perms)
def agent_task(prompt: str):
    # Agent code runs with enforced boundaries
    with open("/tmp/agent-workspace/output.txt", "w") as f:
        f.write(f"Processing: {prompt}")
    return "Task completed"

# Execute safely
result = agent_task("Analyze data")
```

### LangChain Integration

```python
from agent_sandbox.integrations.langchain import SandboxedTool
from langchain.agents import initialize_agent

# Wrap any LangChain tool with sandbox protection
sandboxed_tool = SandboxedTool(
    original_tool=your_langchain_tool,
    permissions=perms
)

agent = initialize_agent([sandboxed_tool], llm, verbose=True)
agent.run("Your prompt here")
```

### Audit Logging

```python
from agent_sandbox import AuditLogger

# All agent actions are automatically logged
logger = AuditLogger(output_path="./audit-logs")

@sandboxed(permissions=perms, audit_logger=logger)
def sensitive_task():
    # Filesystem access, network calls, process spawns all logged
    pass
```

## Usage Examples

Check the `examples/` directory for complete working examples:

- **[basic_usage.py](examples/basic_usage.py)** – Simple sandboxed function execution
- **[langchain_integration.py](examples/langchain_integration.py)** – Protecting LangChain agents
- **[resource_monitoring.py](examples/resource_monitoring.py)** – Real-time resource limit enforcement

## Monitoring Dashboard

Launch the web UI to monitor agent sessions:

```bash
agent-sandbox dashboard --port 8080
```

Navigate to `http://localhost:8080` to view:
- Active agent sessions
- Permission violations
- Resource usage metrics
- Audit log timeline

## Tech Stack

- **Core**: Python 3.9+ with asyncio for concurrent execution
- **Isolation**: Platform-specific syscall wrappers (no Docker required)
- **Dashboard**: FastAPI backend + React frontend
- **Logging**: Structured audit logs in SQLite
- **Integrations**: Native support for LangChain, CrewAI, AutoGPT

## Configuration

Customize sandbox behavior via environment variables or config file:

```python
from agent_sandbox import SandboxConfig

config = SandboxConfig(
    default_timeout=60,
    enable_network=False,
    audit_webhook_url="https://your-server.com/webhook",
    log_level="DEBUG"
)
```

## Contributing

Contributions welcome! Please see our [contributing guidelines](CONTRIBUTING.md).

## License

MIT License - see [LICENSE](LICENSE) for details.

---

**Built for developers who need to safely integrate AI agents with real-world systems.**