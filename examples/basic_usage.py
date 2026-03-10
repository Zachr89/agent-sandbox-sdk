"""Basic usage examples of the Agent Sandbox SDK."""

import asyncio
from pathlib import Path
from agent_sandbox import (
    Sandbox,
    sandboxed,
    FileSystemPermission,
    NetworkPermission,
    ResourceLimits,
    AuditLogger,
)


# Example 1: Simple decorator usage
@sandboxed(
    permissions=[
        FileSystemPermission.read_only(["/tmp"]),
    ],
    resource_limits=ResourceLimits.strict(),
)
def read_file(filepath: str) -> str:
    """Read a file with sandboxing."""
    with open(filepath, 'r') as f:
        return f.read()


# Example 2: Async function with network permissions
@sandboxed(
    permissions=[
        NetworkPermission.https_only(["api.github.com", "*.openai.com"]),
    ],
    resource_limits=ResourceLimits.default(),
)
async def fetch_data(url: str) -> str:
    """Fetch data from allowed domains."""
    # In real usage, you'd use aiohttp or httpx here
    return f"Would fetch: {url}"


# Example 3: Context manager usage
async def manual_sandbox_example():
    """Example using sandbox as context manager."""
    audit_logger = AuditLogger(log_to_stdout=True)
    
    sandbox = Sandbox(
        permissions=[
            FileSystemPermission.read_write(["/tmp/sandbox_test"]),
        ],
        resource_limits=ResourceLimits(
            max_execution_time=30.0,
            max_memory_mb=256,
        ),
        audit_logger=audit_logger,
    )
    
    async with sandbox:
        # All operations here are sandboxed
        result = await sandbox.execute(
            write_test_file,
            "/tmp/sandbox_test/test.txt",
            "Hello from sandbox!"
        )
        print(f"Result: {result}")


def write_test_file(filepath: str, content: str) -> str:
    """Helper function for testing."""
    with open(filepath, 'w') as f:
        f.write(content)
    return f"Wrote {len(content)} bytes to {filepath}"


# Example 4: Multiple permissions
@sandboxed(
    permissions=[
        FileSystemPermission.read_write(["/tmp/agent_workspace"]),
        NetworkPermission.https_only(["*.anthropic.com", "api.openai.com"]),
    ],
    resource_limits=ResourceLimits.generous(),
)
async def agent_task(prompt: str) -> dict:
    """Simulated agent task with filesystem and network access."""
    # Agent could:
    # 1. Read/write files in /tmp/agent_workspace
    # 2. Make HTTPS calls to allowed AI APIs
    # 3. All operations are logged
    
    return {
        "status": "completed",
        "prompt": prompt,
        "output": "Agent completed task successfully"
    }


async def main():
    """Run examples."""
    print("=" * 60)
    print("Agent Sandbox SDK - Basic Examples")
    print("=" * 60)
    
    # Example 1: Try to read allowed file
    print("\n1. Reading allowed file...")
    try:
        # Create test file first
        Path("/tmp/test.txt").write_text("Test content")
        content = read_file("/tmp/test.txt")
        print(f"✓ Success: Read {len(content)} bytes")
    except Exception as e:
        print(f"✗ Error: {e}")
    
    # Example 2: Try to read denied file
    print("\n2. Attempting to read denied file...")
    try:
        content = read_file("/etc/passwd")
        print(f"✗ Should have been denied!")
    except Exception as e:
        print(f"✓ Correctly denied: {type(e).__name__}")
    
    # Example 3: Async function
    print("\n3. Testing async function with network permissions...")
    try:
        result = await fetch_data("https://api.github.com/users/octocat")
        print(f"✓ Success: {result}")
    except Exception as e:
        print(f"✗ Error: {e}")
    
    # Example 4: Context manager
    print("\n4. Using sandbox as context manager...")
    try:
        Path("/tmp/sandbox_test").mkdir(exist_ok=True)
        await manual_sandbox_example()
        print("✓ Context manager example completed")
    except Exception as e:
        print(f"✗ Error: {e}")
    
    # Example 5: Agent task
    print("\n5. Running simulated agent task...")
    try:
        Path("/tmp/agent_workspace").mkdir(exist_ok=True)
        result = await agent_task("Analyze data and generate report")
        print(f"✓ Success: {result['status']}")
    except Exception as e:
        print(f"✗ Error: {e}")
    
    print("\n" + "=" * 60)
    print("Examples completed! Check sandbox_audit.db for full logs.")
    print("Run 'agent-sandbox audit' to view audit logs.")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
