# agent-sandbox-sdk

Give AI agents controlled system access without the security nightmares.

## What is this?

**agent-sandbox-sdk** is a lightweight Python SDK that lets you safely execute AI agent code with granular permission controls, resource limits, and comprehensive audit logging. Instead of running untrusted LLM-generated code with full system access or wrestling with heavy containerization, use simple decorators to wrap agent functions in isolated environments with precisely defined capabilities.

Perfect for developers building LangChain tools, CrewAI agents, or any AI system that needs filesystem access, network calls, or process spawning—without risking your production environment.

## Features

- **🎯 Decorator-based API** - Wrap any function with `@sandbox()` for instant isolation
- **🔐 Fine-grained permissions** - Control filesystem paths, network domains, and process spawning at the function level
- **📊 Real-time audit logging** - Track every system call with timestamps, outcomes, and resource usage
- **⚡ Resource limits** - Set hard caps on CPU time, memory consumption, and disk writes
- **🔌 Pre-built integrations** - Drop-in support for LangChain, CrewAI, and AutoGPT
- **📈 Monitoring dashboard** - Web UI for tracking agent sessions, permission violations, and resource consumption
- **🚫 No containers required** - Pure Python implementation using syscalls—works anywhere Python runs

## Quick Start

### Installation

```bash
pip install agent-sandbox-sdk
```

### Basic Usage

```python
from agent_sandbox import sandbox, Permissions

# Define what the agent can access
perms = Permissions(
    filesystem_read=["/data/documents"],
    filesystem_write=["/tmp/output"],
    network_domains=["api.example.com"],
    max_memory_mb=512,
    max_cpu_seconds=30
)

@sandbox(permissions=perms)
def ai_agent_task(user_prompt: str):
    # This code runs in an isolated environment
    # Attempts to access files outside /data/documents will raise PermissionError
    with open("/data/documents/info.txt") as f:
        data = f.read()
    
    # Network calls to other domains are blocked
    response = requests.get("https://api.example.com/search")
    
    return process_results(data, response.json())

# Execute safely
result = ai_agent_task("Analyze Q4 reports")
```

### LangChain Integration

```python
from langchain.agents import Tool
from agent_sandbox.integrations.langchain import create_sandboxed_tool

# Wrap any LangChain tool with sandbox controls
safe_tool = create_sandboxed_tool(
    name="file_reader",
    func=read_company_files,
    permissions=Permissions(filesystem_read=["/company/docs"]),
    description="Read company documentation files"
)

agent = initialize_agent([safe_tool], llm, agent="zero-shot-react")
```

### Monitoring Dashboard

```bash
# Start the web dashboard
agent-sandbox dashboard --port 8080
```

Navigate to `http://localhost:8080` to view:
- Active agent sessions
- Permission violation alerts
- Resource usage graphs
- Audit log explorer

## Usage Examples

Check the [`examples/`](examples/) directory for complete demos:

- **[basic_usage.py](examples/basic_usage.py)** - Simple file operations with permission controls
- **[langchain_integration.py](examples/langchain_integration.py)** - Building safe LangChain agents
- **[resource_monitoring.py](examples/resource_monitoring.py)** - Setting and tracking resource limits

## Tech Stack

- **Core**: Python 3.9+ with `asyncio` for concurrent execution
- **Audit Storage**: SQLite for local logging, webhook support for external systems
- **Dashboard**: FastAPI backend + React frontend
- **Integrations**: Native support for LangChain, CrewAI, AutoGPT frameworks

## Configuration

Create `sandbox_config.yaml` for project-wide settings:

```yaml
default_permissions:
  max_memory_mb: 1024
  max_cpu_seconds: 60
  network_enabled: false

audit:
  log_file: "./agent_audit.db"
  webhook_url: "https://your-siem.com/webhook"
  
dashboard:
  enabled: true
  port: 8080
```

## CLI Commands

```bash
# View audit logs
agent-sandbox logs --last 100

# Analyze permission violations
agent-sandbox analyze --violations-only

# Export audit data
agent-sandbox export --format json --output audit_report.json
```

## Why Not Containers?

While Docker provides strong isolation, it adds significant overhead:
- ❌ Slow startup times (seconds vs milliseconds)
- ❌ Complex orchestration for parallel agents
- ❌ Heavy resource footprint
- ❌ Platform compatibility issues (Windows, ARM Macs)

**agent-sandbox-sdk** gives you 80% of the security with 5% of the complexity—perfect for AI agents that need selective access, not full OS isolation.

## Security Model

This SDK uses Python's built-in security features plus custom syscall monitoring:
- Path traversal prevention
- Import restrictions for dangerous modules (`os.system`, `subprocess` without approval)
- Network socket filtering
- Resource quota enforcement via `resource` module (Unix) and `psutil` (cross-platform)

**Not a replacement for**: Running completely untrusted code from unknown sources. For that, use proper containerization or VMs.

## Contributing

Contributions welcome! Areas we'd love help with:
- Windows syscall monitoring improvements
- Additional framework integrations (Haystack, Semantic Kernel)
- Advanced audit analytics

See `CONTRIBUTING.md` for guidelines.

## License

MIT License - see [LICENSE](LICENSE) for details.

---

**Built for developers who need to give AI agents superpowers, not root access.**