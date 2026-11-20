"""
LPU UMS API (Unofficial)
A lightweight, modern Python library for Lovely Professional University (LPU) student services.
"""

from .client import LPUClient
from .exceptions import LPUException, LPUAuthError, LPUAPIError, LPUNotAuthenticatedError

__version__ = "1.0.0"
__all__ = ["LPUClient", "LPUException", "LPUAuthError", "LPUAPIError", "LPUNotAuthenticatedError"]
