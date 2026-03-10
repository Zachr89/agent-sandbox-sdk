# agent-sandbox-sdk

> Safe, controlled execution environments for AI agents with fine-grained permissions and comprehensive audit trails.

## What is this?

agent-sandbox-sdk is a lightweight Python library that lets you give AI agents controlled access to your system without the complexity of containers. Using simple decorators, you can wrap agent functions in isolated environments with granular permission controls, resource limits, and automatic audit logging. Perfect for LangChain tools, CrewAI agents, or any AI system that needs to interact with the real world safely.

## Features

- **🔒 Fine-grained Permissions** — Control exactly which filesystem paths, network domains, and system resources agents can access
- **📊 Resource Limits** — Set CPU time, memory, and disk write quotas to prevent runaway execution
- **📝 Comprehensive Audit Logging** — Track every action with timestamps, parameters, and outcomes for compliance and debugging
- **🎯 Simple Decorator API** — Wrap any function with `@sandbox()` to instantly add security controls
- **🔌 Framework Integration** — Pre-built adapters for LangChain, CrewAI, and AutoGPT
- **📈 Real-time Dashboard** — Monitor active agent sessions, view audit logs, and manage permissions
- **🚀 Zero Dependencies on Docker** — Pure Python implementation works anywhere

## Quick Start

### Installation

```bash
pip install agent-sandbox-sdk
```

### Basic Usage

```python
from agent_sandbox import sandbox, Permissions

# Define what the agent can access
permissions = Permissions(
    filesystem_read=["/tmp/data"],
    filesystem_write=["/tmp/output"],
    network_domains=["api.example.com"],
    max_execution_time=30,  # seconds
    max_memory_mb=512
)

@sandbox(permissions=permissions)
def agent_task(query: str) -> str:
    # Agent code runs in isolated environment
    # Attempts to access unauthorized resources raise PermissionError
    with open("/tmp/data/input.txt") as f:
        data = f.read()
    return process(data)

# Execute safely
result = agent_task("analyze data")
```

### LangChain Integration

```python
from langchain.agents import Tool
from agent_sandbox.integrations import LangChainSandboxTool

# Wrap any LangChain tool with sandbox protection
safe_tool = LangChainSandboxTool(
    tool=Tool(name="file_reader", func=read_file),
    permissions=permissions
)

agent = initialize_agent([safe_tool], llm, agent="zero-shot-react")
agent.run("Read the configuration file")
```

### Audit Logging

```python
from agent_sandbox import get_audit_log

# Review what your agents did
for entry in get_audit_log():
    print(f"{entry.timestamp}: {entry.action} - {entry.status}")
    if entry.status == "denied":
        print(f"  Reason: {entry.denial_reason}")
```

### Resource Monitoring

```python
from agent_sandbox import sandbox, ResourceMonitor

@sandbox(permissions=permissions, monitor=True)
def expensive_task():
    # Heavy computation
    pass

result = expensive_task()
print(f"CPU time: {result.metrics.cpu_seconds}s")
print(f"Memory peak: {result.metrics.memory_peak_mb}MB")
```

## Dashboard

Launch the monitoring dashboard to track agent activity in real-time:

```bash
agent-sandbox dashboard --port 8080
```

Navigate to `http://localhost:8080` to view:
- Active agent sessions
- Resource usage graphs
- Audit log browser
- Permission management UI

## Tech Stack

- **Core**: Python 3.9+, asyncio for concurrent execution
- **Isolation**: OS-level syscall filtering and resource limits (no containers required)
- **Dashboard**: FastAPI backend, React frontend with real-time WebSocket updates
- **Storage**: SQLite for audit logs with optional PostgreSQL for production
- **Integrations**: LangChain, CrewAI, AutoGPT adapters included

## Configuration

Create `sandbox_config.yaml`:

```yaml
default_permissions:
  max_execution_time: 60
  max_memory_mb: 1024
  network_enabled: false

audit:
  log_level: INFO
  retention_days: 30
  webhook_url: https://your-logging-service.com/webhook

dashboard:
  enabled: true
  port: 8080
  auth_required: true
```

## Examples

Check the `examples/` directory for complete working examples:

- `basic_usage.py` — Simple sandboxed function execution
- `langchain_integration.py` — Securing LangChain agents
- `resource_monitoring.py` — Tracking CPU/memory usage

## License

MIT License - see [LICENSE](LICENSE) for details.

---

**Built for developers who want to give AI agents real-world capabilities without the real-world risk.**