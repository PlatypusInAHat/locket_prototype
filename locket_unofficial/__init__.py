"""
Locket Unofficial - Unofficial Python wrapper for Locket Camera API.

This package provides an easy-to-use interface for interacting with the Locket Camera API.
It handles authentication, API requests, and response parsing.

Example:
    >>> from locket_unofficial import Auth, LocketClient
    >>> auth = Auth("email@example.com", "password")
    >>> token = auth.get_token()
    >>> client = LocketClient(token)
    >>> moments = client.get_latest_moment_v2()
"""

from .auth import Auth
from .client import LocketClient
from .errors import AuthError, ApiError
from .logger import get_logger, set_log_level
from .rate_limiter import RateLimiter
from .cache import SimpleCache

__version__ = "0.2.0"
__all__ = ["Auth", "LocketClient", "AuthError", "ApiError", "get_logger", "set_log_level", "RateLimiter", "SimpleCache"]


