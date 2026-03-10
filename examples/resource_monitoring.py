"""Example demonstrating resource limit enforcement."""

import asyncio
import time
from agent_sandbox import sandboxed, ResourceLimits, AuditLogger


# Example 1: CPU-intensive task that exceeds limits
@sandboxed(
    resource_limits=ResourceLimits(
        max_execution_time=2.0,
        max_cpu_percent=50.0,
    )
)
def cpu_intensive_task():
    """Task that will hit CPU limits."""
    result = 0
    for i in range(10_000_000):
        result += i ** 2
    return result


# Example 2: Memory-intensive task
@sandboxed(
    resource_limits=ResourceLimits(
        max_execution_time=5.0,
        max_memory_mb=100,
    )
)
def memory_intensive_task():
    """Task that may hit memory limits."""
    # Allocate large list
    data = [i for i in range(1_000_000)]
    return len(data)


# Example 3: Long-running task
@sandboxed(
    resource_limits=ResourceLimits(
        max_execution_time=3.0,
    )
)
async def long_running_task():
    """Task that will timeout."""
    await asyncio.sleep(10)
    return "Should not reach here"


# Example 4: Well-behaved task
@sandboxed(
    resource_limits=ResourceLimits.default()
)
def well_behaved_task():
    """Task that stays within limits."""
    time.sleep(0.5)
    return "Completed successfully"


async def main():
    """Run resource monitoring examples."""
    print("=" * 60)
    print("Resource Monitoring Examples")
    print("=" * 60)
    
    # Test 1: CPU intensive
    print("\n1. Testing CPU-intensive task...")
    try:
        result = cpu_intensive_task()
        print(f"✓ Completed: {result}")
    except Exception as e:
        print(f"⚠ Resource limit triggered: {type(e).__name__}")
    
    # Test 2: Memory intensive
    print("\n2. Testing memory-intensive task...")
    try:
        result = memory_intensive_task()
        print(f"✓ Completed: {result} items")
    except Exception as e:
        print(f"⚠ Resource limit triggered: {type(e).__name__}")
    
    # Test 3: Timeout
    print("\n3. Testing long-running task (will timeout)...")
    try:
        result = await long_running_task()
        print(f"✗ Should have timed out!")
    except Exception as e:
        print(f"✓ Correctly timed out: {type(e).__name__}")
    
    # Test 4: Well-behaved
    print("\n4. Testing well-behaved task...")
    try:
        result = well_behaved_task()
        print(f"✓ Success: {result}")
    except Exception as e:
        print(f"✗ Unexpected error: {e}")
    
    print("\n" + "=" * 60)
    print("Resource monitoring examples completed!")
    print("Check audit logs for detailed resource usage metrics.")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
