"""Core sandbox implementation for safe agent execution."""

import asyncio
import functools
import os
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Optional, List, Set
import psutil

from agent_sandbox.permissions import (
    Permission,
    FileSystemPermission,
    NetworkPermission,
    ProcessPermission,
    ResourceLimits,
    PermissionType,
)
from agent_sandbox.audit import AuditLogger, AuditEvent, AuditEventType
from agent_sandbox.exceptions import (
    PermissionDenied,
    ResourceLimitExceeded,
    SandboxTimeout,
    SandboxInitializationError,
)


class ResourceMonitor:
    """Monitors resource usage during sandbox execution."""
    
    def __init__(self, limits: ResourceLimits):
        self.limits = limits
        self.process = psutil.Process()
        self.start_time = None
        self.start_memory = None
        self.start_disk_read = None
        self.start_disk_write = None
    
    def start(self):
        """Start monitoring resources."""
        self.start_time = time.time()
        self.start_memory = self.process.memory_info().rss / 1024 / 1024  # MB
        io_counters = self.process.io_counters()
        self.start_disk_read = io_counters.read_bytes / 1024 / 1024  # MB
        self.start_disk_write = io_counters.write_bytes / 1024 / 1024  # MB
    
    def check(self) -> Optional[str]:
        """Check if any limits are exceeded. Returns error message if exceeded."""
        if not self.start_time:
            return None
        
        # Check execution time
        if self.limits.max_execution_time:
            elapsed = time.time() - self.start_time
            if elapsed > self.limits.max_execution_time:
                return f"Execution time limit exceeded: {elapsed:.2f}s > {self.limits.max_execution_time}s"
        
        # Check memory
        if self.limits.max_memory_mb:
            current_memory = self.process.memory_info().rss / 1024 / 1024
            if current_memory > self.limits.max_memory_mb:
                return f"Memory limit exceeded: {current_memory:.2f}MB > {self.limits.max_memory_mb}MB"
        
        # Check CPU
        if self.limits.max_cpu_percent:
            cpu_percent = self.process.cpu_percent(interval=0.1)
            if cpu_percent > self.limits.max_cpu_percent:
                return f"CPU limit exceeded: {cpu_percent:.1f}% > {self.limits.max_cpu_percent}%"
        
        # Check disk write
        if self.limits.max_disk_write_mb:
            io_counters = self.process.io_counters()
            disk_write = (io_counters.write_bytes / 1024 / 1024) - self.start_disk_write
            if disk_write > self.limits.max_disk_write_mb:
                return f"Disk write limit exceeded: {disk_write:.2f}MB > {self.limits.max_disk_write_mb}MB"
        
        return None


class Sandbox:
    """A sandbox environment for executing agent code with permissions and limits."""
    
    def __init__(
        self,
        sandbox_id: Optional[str] = None,
        permissions: Optional[List[Permission]] = None,
        resource_limits: Optional[ResourceLimits] = None,
        audit_logger: Optional[AuditLogger] = None,
    ):
        self.sandbox_id = sandbox_id or str(uuid.uuid4())
        self.permissions = permissions or []
        self.resource_limits = resource_limits or ResourceLimits.default()
        self.audit_logger = audit_logger or AuditLogger(log_to_stdout=True)
        self._monitor = ResourceMonitor(self.resource_limits)
        self._original_functions = {}
        self._active = False
    
    async def __aenter__(self):
        """Enter the sandbox context."""
        await self.activate()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Exit the sandbox context."""
        await self.deactivate()
    
    async def activate(self):
        """Activate the sandbox and patch system functions."""
        if self._active:
            return
        
        await self.audit_logger.initialize()
        await self.audit_logger.log(AuditEvent(
            event_type=AuditEventType.SANDBOX_CREATED,
            sandbox_id=self.sandbox_id,
            timestamp=datetime.now(timezone.utc),
            metadata={"permissions": len(self.permissions)},
        ))
        
        # Patch built-in functions
        self._patch_builtins()
        self._active = True
    
    async def deactivate(self):
        """Deactivate the sandbox and restore system functions."""
        if not self._active:
            return
        
        # Restore original functions
        self._restore_builtins()
        
        await self.audit_logger.log(AuditEvent(
            event_type=AuditEventType.SANDBOX_DESTROYED,
            sandbox_id=self.sandbox_id,
            timestamp=datetime.now(timezone.utc),
        ))
        
        self._active = False
    
    def _patch_builtins(self):
        """Patch built-in functions to enforce permissions."""
        import builtins
        
        # Save originals
        self._original_functions['open'] = builtins.open
        
        # Patch open()
        original_open = builtins.open
        
        def sandboxed_open(file, mode='r', *args, **kwargs):
            # Determine operation type
            if 'w' in mode or 'a' in mode or '+' in mode:
                perm_type = PermissionType.FILESYSTEM_WRITE
                operation = "write"
            else:
                perm_type = PermissionType.FILESYSTEM_READ
                operation = "read"
            
            # Check permissions
            if not self._check_permission(perm_type, str(file)):
                asyncio.create_task(self.audit_logger.log(AuditEvent(
                    event_type=AuditEventType.PERMISSION_DENIED,
                    sandbox_id=self.sandbox_id,
                    timestamp=datetime.now(timezone.utc),
                    operation=f"file.{operation}",
                    resource=str(file),
                )))
                raise PermissionDenied(f"file.{operation}", str(file))
            
            asyncio.create_task(self.audit_logger.log(AuditEvent(
                event_type=AuditEventType.OPERATION_STARTED,
                sandbox_id=self.sandbox_id,
                timestamp=datetime.now(timezone.utc),
                operation=f"file.{operation}",
                resource=str(file),
            )))
            
            return original_open(file, mode, *args, **kwargs)
        
        builtins.open = sandboxed_open
    
    def _restore_builtins(self):
        """Restore original built-in functions."""
        import builtins
        
        if 'open' in self._original_functions:
            builtins.open = self._original_functions['open']
    
    def _check_permission(self, perm_type: PermissionType, resource: str) -> bool:
        """Check if an operation is permitted."""
        for permission in self.permissions:
            if permission.type == perm_type:
                return permission.allows(perm_type.value, resource)
        return False
    
    async def execute(
        self,
        func: Callable,
        *args,
        timeout: Optional[float] = None,
        **kwargs
    ) -> Any:
        """Execute a function within the sandbox."""
        if not self._active:
            await self.activate()
        
        # Use timeout from limits if not specified
        if timeout is None and self.resource_limits.max_execution_time:
            timeout = self.resource_limits.max_execution_time
        
        self._monitor.start()
        
        await self.audit_logger.log(AuditEvent(
            event_type=AuditEventType.OPERATION_STARTED,
            sandbox_id=self.sandbox_id,
            timestamp=datetime.now(timezone.utc),
            operation=func.__name__,
            metadata={"args_count": len(args), "kwargs_count": len(kwargs)},
        ))
        
        try:
            # Check if function is async
            if asyncio.iscoroutinefunction(func):
                if timeout:
                    result = await asyncio.wait_for(func(*args, **kwargs), timeout=timeout)
                else:
                    result = await func(*args, **kwargs)
            else:
                # Run sync function in executor with timeout
                loop = asyncio.get_event_loop()
                if timeout:
                    result = await asyncio.wait_for(
                        loop.run_in_executor(None, functools.partial(func, *args, **kwargs)),
                        timeout=timeout
                    )
                else:
                    result = await loop.run_in_executor(
                        None, functools.partial(func, *args, **kwargs)
                    )
            
            # Check resource limits
            limit_error = self._monitor.check()
            if limit_error:
                await self.audit_logger.log(AuditEvent(
                    event_type=AuditEventType.RESOURCE_LIMIT_EXCEEDED,
                    sandbox_id=self.sandbox_id,
                    timestamp=datetime.now(timezone.utc),
                    operation=func.__name__,
                    result="failed",
                    metadata={"error": limit_error},
                ))
                raise ResourceLimitExceeded("execution", 0, 0)
            
            await self.audit_logger.log(AuditEvent(
                event_type=AuditEventType.OPERATION_COMPLETED,
                sandbox_id=self.sandbox_id,
                timestamp=datetime.now(timezone.utc),
                operation=func.__name__,
                result="success",
            ))
            
            return result
            
        except asyncio.TimeoutError:
            await self.audit_logger.log(AuditEvent(
                event_type=AuditEventType.OPERATION_FAILED,
                sandbox_id=self.sandbox_id,
                timestamp=datetime.now(timezone.utc),
                operation=func.__name__,
                result="timeout",
            ))
            raise SandboxTimeout(timeout)
        
        except Exception as e:
            await self.audit_logger.log(AuditEvent(
                event_type=AuditEventType.OPERATION_FAILED,
                sandbox_id=self.sandbox_id,
                timestamp=datetime.now(timezone.utc),
                operation=func.__name__,
                result="error",
                metadata={"error_type": type(e).__name__, "error": str(e)},
            ))
            raise


def sandboxed(
    permissions: Optional[List[Permission]] = None,
    resource_limits: Optional[ResourceLimits] = None,
    audit_logger: Optional[AuditLogger] = None,
):
    """Decorator to wrap a function in a sandbox."""
    
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            sandbox = Sandbox(
                permissions=permissions,
                resource_limits=resource_limits,
                audit_logger=audit_logger,
            )
            async with sandbox:
                return await sandbox.execute(func, *args, **kwargs)
        
        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            # Run async wrapper in event loop
            return asyncio.run(async_wrapper(*args, **kwargs))
        
        # Return appropriate wrapper based on function type
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator
