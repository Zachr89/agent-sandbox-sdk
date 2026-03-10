"""LangChain integration for sandboxed tool execution."""

from typing import Optional, List, Any, Callable
from agent_sandbox.sandbox import Sandbox
from agent_sandbox.permissions import Permission, ResourceLimits
from agent_sandbox.audit import AuditLogger


class SandboxedLangChainTool:
    """Wrapper for LangChain tools that adds sandboxing."""
    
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
        self.func = func
        self.sandbox = Sandbox(
            permissions=permissions,
            resource_limits=resource_limits,
            audit_logger=audit_logger,
        )
    
    async def arun(self, *args, **kwargs) -> Any:
        """Async run method for LangChain compatibility."""
        async with self.sandbox:
            return await self.sandbox.execute(self.func, *args, **kwargs)
    
    def run(self, *args, **kwargs) -> Any:
        """Sync run method for LangChain compatibility."""
        import asyncio
        return asyncio.run(self.arun(*args, **kwargs))
    
    @classmethod
    def from_function(
        cls,
        func: Callable,
        permissions: Optional[List[Permission]] = None,
        resource_limits: Optional[ResourceLimits] = None,
        **kwargs
    ):
        """Create a sandboxed tool from a function."""
        return cls(
            name=func.__name__,
            description=func.__doc__ or "",
            func=func,
            permissions=permissions,
            resource_limits=resource_limits,
            **kwargs
        )
