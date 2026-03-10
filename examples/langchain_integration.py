"""Example of integrating Agent Sandbox with LangChain."""

from pathlib import Path
from agent_sandbox import FileSystemPermission, ResourceLimits, AuditLogger
from agent_sandbox.integrations import SandboxedLangChainTool


def read_local_file(filepath: str) -> str:
    """Read contents of a local file."""
    with open(filepath, 'r') as f:
        return f.read()


def write_local_file(filepath: str, content: str) -> str:
    """Write content to a local file."""
    with open(filepath, 'w') as f:
        f.write(content)
    return f"Successfully wrote {len(content)} bytes to {filepath}"


def main():
    """Example of using sandboxed tools with LangChain."""
    
    # Create sandboxed tools
    audit_logger = AuditLogger(log_to_stdout=True)
    
    # Tool 1: Read files (restricted to specific directory)
    read_tool = SandboxedLangChainTool(
        name="read_file",
        description="Read contents of a file from the workspace",
        func=read_local_file,
        permissions=[
            FileSystemPermission.read_only(["/tmp/langchain_workspace"])
        ],
        resource_limits=ResourceLimits.strict(),
        audit_logger=audit_logger,
    )
    
    # Tool 2: Write files (restricted to output directory)
    write_tool = SandboxedLangChainTool(
        name="write_file",
        description="Write content to a file in the output directory",
        func=write_local_file,
        permissions=[
            FileSystemPermission.read_write(["/tmp/langchain_output"])
        ],
        resource_limits=ResourceLimits.default(),
        audit_logger=audit_logger,
    )
    
    # Setup test environment
    workspace = Path("/tmp/langchain_workspace")
    output = Path("/tmp/langchain_output")
    workspace.mkdir(exist_ok=True)
    output.mkdir(exist_ok=True)
    
    # Create test file
    test_file = workspace / "data.txt"
    test_file.write_text("Sample data for LangChain agent")
    
    print("=" * 60)
    print("LangChain + Agent Sandbox Integration Example")
    print("=" * 60)
    
    # Test reading allowed file
    print("\n1. Reading allowed file...")
    try:
        content = read_tool.run(str(test_file))
        print(f"✓ Success: '{content}'")
    except Exception as e:
        print(f"✗ Error: {e}")
    
    # Test reading denied file
    print("\n2. Attempting to read denied file...")
    try:
        content = read_tool.run("/etc/passwd")
        print(f"✗ Should have been denied!")
    except Exception as e:
        print(f"✓ Correctly denied: {type(e).__name__}")
    
    # Test writing to allowed directory
    print("\n3. Writing to allowed directory...")
    try:
        result = write_tool.run(
            str(output / "result.txt"),
            "Output from LangChain agent"
        )
        print(f"✓ Success: {result}")
    except Exception as e:
        print(f"✗ Error: {e}")
    
    # Test writing to denied directory
    print("\n4. Attempting to write to denied directory...")
    try:
        result = write_tool.run("/tmp/denied.txt", "Malicious content")
        print(f"✗ Should have been denied!")
    except Exception as e:
        print(f"✓ Correctly denied: {type(e).__name__}")
    
    print("\n" + "=" * 60)
    print("Integration example completed!")
    print("All operations were logged to sandbox_audit.db")
    print("=" * 60)


if __name__ == "__main__":
    main()
