import time
from typing import Callable, Any
from functools import wraps


class RateLimiter:
    """
    Simple rate limiter to prevent API abuse.
    
    Tracks request timing and enforces minimum time between requests
    to the same endpoint.
    """
    
    def __init__(self, requests_per_second: float = 2.0):
        """
        Args:
            requests_per_second: Maximum requests per second (default: 2)
        """
        self.min_interval = 1.0 / requests_per_second
        self.last_request_time: float = 0.0
        self.endpoint_times: dict = {}
    
    def wait_if_needed(self) -> None:
        """Wait if necessary to maintain rate limit."""
        elapsed = time.time() - self.last_request_time
        if elapsed < self.min_interval:
            time.sleep(self.min_interval - elapsed)
        self.last_request_time = time.time()
    
    def wait_for_endpoint(self, endpoint: str, min_interval: float = 0.5) -> None:
        """
        Wait if necessary to respect per-endpoint rate limits.
        
        Args:
            endpoint: API endpoint identifier
            min_interval: Minimum seconds between same endpoint calls
        """
        current_time = time.time()
        last_time = self.endpoint_times.get(endpoint, 0)
        elapsed = current_time - last_time
        
        if elapsed < min_interval:
            time.sleep(min_interval - elapsed)
        
        self.endpoint_times[endpoint] = time.time()
    
    def throttle(self, func: Callable) -> Callable:
        """
        Decorator to add rate limiting to a function.
        
        Usage:
            @rate_limiter.throttle
            def api_call():
                ...
        """
        @wraps(func)
        def wrapper(*args, **kwargs):
            self.wait_if_needed()
            return func(*args, **kwargs)
        return wrapper
    
    def reset(self) -> None:
        """Reset rate limiter state."""
        self.last_request_time = 0.0
        self.endpoint_times.clear()
