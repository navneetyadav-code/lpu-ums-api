class LPUException(Exception):
    """Base exception for all LPU UMS API errors."""
    pass

class LPUAuthError(LPUException):
    """Raised when authentication fails (invalid credentials, expired token, etc.)."""
    pass

class LPUAPIError(LPUException):
    """Raised when an API endpoint returns an unexpected error response."""
    pass

class LPUNotAuthenticatedError(LPUException):
    """Raised when attempting an API call without logging in first."""
    pass
