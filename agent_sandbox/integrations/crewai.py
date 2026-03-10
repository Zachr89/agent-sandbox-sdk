"""CrewAI integration for sandboxed tool execution."""

from typing import Optional, List, Any, Callable
from agent_sandbox.sandbox import Sandbox
from agent_sandbox.permissions import Permission, ResourceLimits
from agent_sandbox.audit import AuditLogger


class SandboxedCrewAITool:
    """Wrapper for CrewAI tools that adds sandboxing."""
    
    def __init__(
        self,
        name: str,
        description: str,
        func: Callable,
        permissions: Optional[List[Permission]] = None,
        resource_limits: Optional[ResourceLimits] = None,
        audit_logger: Optional[AuditLogger] = None,
    ):
        self.name = name
        self.description = description
        self._func = func
        self.sandbox = Sandbox(
            permissions=permissions,
            resource_limits=resource_limits,
            audit_logger=audit_logger,
        )
    
    async def _run(self, *args, **kwargs) -> Any:
        """Execute the tool function in sandbox."""
        async with self.sandbox:
            return await self.sandbox.execute(self._func, *args, **kwargs)
    
    def __call__(self, *args, **kwargs) -> Any:
        """Make the tool callable."""
        import asyncio
        return asyncio.run(self._run(*args, **kwargs))
