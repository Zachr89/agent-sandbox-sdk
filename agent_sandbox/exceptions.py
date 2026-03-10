"""Custom exceptions for the sandbox SDK."""


class SandboxException(Exception):
    """Base exception for all sandbox-related errors."""
    pass


class PermissionDenied(SandboxException):
    """Raised when an operation is not permitted."""
    
    def __init__(self, operation: str, resource: str, reason: str = ""):
        self.operation = operation
        self.resource = resource
        self.reason = reason
        message = f"Permission denied: {operation} on {resource}"
        if reason:
            message += f" - {reason}"
        super().__init__(message)


class ResourceLimitExceeded(SandboxException):
    """Raised when a resource limit is exceeded."""
    
    def __init__(self, resource: str, limit: float, actual: float):
        self.resource = resource
        self.limit = limit
        self.actual = actual
        super().__init__(
            f"Resource limit exceeded: {resource} limit={limit}, actual={actual}"
        )


class SandboxTimeout(SandboxException):
    """Raised when an operation times out."""
    
    def __init__(self, timeout: float):
        self.timeout = timeout
        super().__init__(f"Operation timed out after {timeout} seconds")


class SandboxInitializationError(SandboxException):
    """Raised when sandbox initialization fails."""
    pass
