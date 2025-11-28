import hashlib
import json
from typing import Optional, Dict, Any
from functools import wraps
import time


class SimpleCache:
    """Simple in-memory cache for API responses with TTL."""
    
    def __init__(self, ttl: int = 300):
        """
        Args:
            ttl: Time to live in seconds (default 5 minutes)
        """
        self.ttl = ttl
        self.cache: Dict[str, Dict[str, Any]] = {}
    
    @staticmethod
    def _make_key(url: str, payload: Dict[str, Any]) -> str:
        """Generate cache key from URL and payload."""
        payload_str = json.dumps(payload, sort_keys=True)
        hash_obj = hashlib.md5(payload_str.encode())
        return f"{url}:{hash_obj.hexdigest()}"
    
    def get(self, url: str, payload: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Get cached response if exists and not expired."""
        key = self._make_key(url, payload)
        if key in self.cache:
            entry = self.cache[key]
            if time.time() - entry['timestamp'] < self.ttl:
                return entry['data']
            else:
                del self.cache[key]  # Remove expired entry
        return None
    
    def set(self, url: str, payload: Dict[str, Any], data: Dict[str, Any]) -> None:
        """Cache API response."""
        key = self._make_key(url, payload)
        self.cache[key] = {
            'data': data,
            'timestamp': time.time()
        }
    
    def clear(self) -> None:
        """Clear all cached entries."""
        self.cache.clear()
    
    def cache_endpoints(*cached_endpoints):
        """
        Decorator to cache specific endpoint responses.
        
        Usage:
            @SimpleCache.cache_endpoints('getLatestMomentV2', 'getAccountInfo')
            def some_method(self, ...):
                ...
        """
        def decorator(func):
            @wraps(func)
            def wrapper(self, *args, **kwargs):
                # Get endpoint name from method name
                endpoint = func.__name__
                
                # Check if this endpoint should be cached
                if endpoint not in cached_endpoints:
                    return func(self, *args, **kwargs)
                
                # For now, simple implementation
                return func(self, *args, **kwargs)
            
            return wrapper
        return decorator
