"""Permission system for controlling agent access to system resources."""

from typing import List, Optional, Set, Union
from enum import Enum
from pathlib import Path
from dataclasses import dataclass, field
import re


class PermissionType(Enum):
    """Types of permissions that can be granted."""
    FILESYSTEM_READ = "filesystem.read"
    FILESYSTEM_WRITE = "filesystem.write"
    FILESYSTEM_DELETE = "filesystem.delete"
    NETWORK_HTTP = "network.http"
    NETWORK_HTTPS = "network.https"
    NETWORK_SOCKET = "network.socket"
    PROCESS_SPAWN = "process.spawn"
    PROCESS_KILL = "process.kill"


@dataclass
class Permission:
    """Base class for all permissions."""
    
    type: PermissionType
    description: str = ""
    
    def allows(self, operation: str, resource: str) -> bool:
        """Check if this permission allows the given operation on the resource."""
        raise NotImplementedError


@dataclass
class FileSystemPermission(Permission):
    """Permission for filesystem operations."""
    
    allowed_paths: Set[Path] = field(default_factory=set)
    denied_paths: Set[Path] = field(default_factory=set)
    allow_subdirs: bool = True
    
    def __post_init__(self):
        # Normalize paths
        self.allowed_paths = {Path(p).resolve() for p in self.allowed_paths}
        self.denied_paths = {Path(p).resolve() for p in self.denied_paths}
    
    def allows(self, operation: str, resource: str) -> bool:
        """Check if filesystem operation is allowed."""
        target_path = Path(resource).resolve()
        
        # Check denied paths first
        for denied in self.denied_paths:
            if self.allow_subdirs:
                try:
                    target_path.relative_to(denied)
                    return False
                except ValueError:
                    pass
            elif target_path == denied:
                return False
        
        # Check allowed paths
        for allowed in self.allowed_paths:
            if self.allow_subdirs:
                try:
                    target_path.relative_to(allowed)
                    return True
                except ValueError:
                    pass
            elif target_path == allowed:
                return True
        
        return False
    
    @classmethod
    def read_only(cls, paths: List[Union[str, Path]]) -> "FileSystemPermission":
        """Create a read-only filesystem permission."""
        return cls(
            type=PermissionType.FILESYSTEM_READ,
            allowed_paths=set(paths),
            description="Read-only filesystem access"
        )
    
    @classmethod
    def read_write(cls, paths: List[Union[str, Path]]) -> "FileSystemPermission":
        """Create a read-write filesystem permission."""
        return cls(
            type=PermissionType.FILESYSTEM_WRITE,
            allowed_paths=set(paths),
            description="Read-write filesystem access"
        )


@dataclass
class NetworkPermission(Permission):
    """Permission for network operations."""
    
    allowed_domains: Set[str] = field(default_factory=set)
    allowed_ips: Set[str] = field(default_factory=set)
    denied_domains: Set[str] = field(default_factory=set)
    allow_localhost: bool = False
    
    def allows(self, operation: str, resource: str) -> bool:
        """Check if network operation is allowed."""
        # Extract domain/IP from resource (URL or address)
        target = self._extract_host(resource)
        
        # Check localhost
        if target in ("localhost", "127.0.0.1", "::1"):
            return self.allow_localhost
        
        # Check denied domains
        for denied in self.denied_domains:
            if self._matches_domain(target, denied):
                return False
        
        # Check allowed domains
        for allowed in self.allowed_domains:
            if self._matches_domain(target, allowed):
                return True
        
        # Check allowed IPs
        if target in self.allowed_ips:
            return True
        
        return False
    
    def _extract_host(self, resource: str) -> str:
        """Extract hostname or IP from a URL or address."""
        # Simple extraction - in production would use urllib.parse
        if "://" in resource:
            resource = resource.split("://", 1)[1]
        if "/" in resource:
            resource = resource.split("/", 1)[0]
        if ":" in resource and not resource.startswith("["):
            resource = resource.split(":", 1)[0]
        return resource.lower()
    
    def _matches_domain(self, target: str, pattern: str) -> bool:
        """Check if target matches domain pattern (supports wildcards)."""
        if pattern.startswith("*."):
            # Wildcard subdomain
            base = pattern[2:]
            return target == base or target.endswith("." + base)
        return target == pattern
    
    @classmethod
    def https_only(cls, domains: List[str]) -> "NetworkPermission":
        """Create HTTPS-only network permission."""
        return cls(
            type=PermissionType.NETWORK_HTTPS,
            allowed_domains=set(domains),
            description=f"HTTPS access to: {', '.join(domains)}"
        )


@dataclass
class ProcessPermission(Permission):
    """Permission for process spawning operations."""
    
    allowed_commands: Set[str] = field(default_factory=set)
    allow_shell: bool = False
    
    def allows(self, operation: str, resource: str) -> bool:
        """Check if process operation is allowed."""
        if operation == "shell" and not self.allow_shell:
            return False
        
        # Extract command name from resource
        cmd = resource.split()[0] if resource else ""
        
        # Check if command is in allowed list
        return cmd in self.allowed_commands or "*" in self.allowed_commands
    
    @classmethod
    def allow_commands(cls, commands: List[str]) -> "ProcessPermission":
        """Create permission for specific commands."""
        return cls(
            type=PermissionType.PROCESS_SPAWN,
            allowed_commands=set(commands),
            description=f"Process spawning: {', '.join(commands)}"
        )


@dataclass
class ResourceLimits:
    """Resource limits for sandboxed execution."""
    
    max_execution_time: Optional[float] = None  # seconds
    max_memory_mb: Optional[int] = None
    max_cpu_percent: Optional[float] = None
    max_disk_read_mb: Optional[int] = None
    max_disk_write_mb: Optional[int] = None
    max_network_kb: Optional[int] = None
    
    @classmethod
    def default(cls) -> "ResourceLimits":
        """Create default resource limits."""
        return cls(
            max_execution_time=300.0,  # 5 minutes
            max_memory_mb=512,
            max_cpu_percent=50.0,
            max_disk_write_mb=100,
        )
    
    @classmethod
    def generous(cls) -> "ResourceLimits":
        """Create generous resource limits."""
        return cls(
            max_execution_time=1800.0,  # 30 minutes
            max_memory_mb=2048,
            max_cpu_percent=80.0,
            max_disk_write_mb=1000,
        )
    
    @classmethod
    def strict(cls) -> "ResourceLimits":
        """Create strict resource limits."""
        return cls(
            max_execution_time=60.0,  # 1 minute
            max_memory_mb=128,
            max_cpu_percent=25.0,
            max_disk_write_mb=10,
        )
