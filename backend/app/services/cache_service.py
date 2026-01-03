"""
Cache service with TTL support for location data.

This module provides an in-memory caching service with Time-To-Live (TTL) functionality
to reduce redundant Google Maps API calls and improve response times.
"""

import hashlib
import json
import threading
from datetime import datetime, timedelta
from typing import Any, Dict, Optional
from pydantic import BaseModel


class CacheEntry(BaseModel):
    """Cache entry with TTL support."""
    data: Any
    created_at: datetime
    ttl_seconds: int
    
    def is_expired(self) -> bool:
        """Check if the cache entry has expired."""
        return (datetime.now() - self.created_at).total_seconds() > self.ttl_seconds


class CacheService:
    """In-memory cache service with TTL support and automatic cleanup."""
    
    def __init__(self, max_size: int = 1000, cleanup_interval: int = 300):
        """
        Initialize the cache service.
        
        Args:
            max_size: Maximum number of entries to store
            cleanup_interval: Interval in seconds for automatic cleanup
        """
        self._cache: Dict[str, CacheEntry] = {}
        self._lock = threading.RLock()
        self._max_size = max_size
        self._cleanup_interval = cleanup_interval
        self._last_cleanup = datetime.now()
    
    def _generate_cache_key(self, query: str, location: str, **kwargs) -> str:
        """
        Generate a cache key based on query parameters.
        
        Args:
            query: Search query
            location: Location context
            **kwargs: Additional parameters to include in key
            
        Returns:
            SHA256 hash of the normalized parameters
        """
        # Normalize parameters for consistent caching
        params = {
            'query': query.lower().strip(),
            'location': location.lower().strip(),
            **kwargs
        }
        
        # Create deterministic string representation
        param_string = json.dumps(params, sort_keys=True)
        
        # Generate hash for cache key
        return hashlib.sha256(param_string.encode()).hexdigest()
    
    def get(self, key: str) -> Optional[Any]:
        """
        Retrieve a value from the cache.
        
        Args:
            key: Cache key
            
        Returns:
            Cached data if found and not expired, None otherwise
        """
        with self._lock:
            entry = self._cache.get(key)
            
            if entry is None:
                return None
            
            if entry.is_expired():
                # Remove expired entry
                del self._cache[key]
                return None
            
            return entry.data
    
    def set(self, key: str, value: Any, ttl: int) -> None:
        """
        Store a value in the cache with TTL.
        
        Args:
            key: Cache key
            value: Data to cache
            ttl: Time-to-live in seconds
        """
        with self._lock:
            # Check if we need to make room
            if len(self._cache) >= self._max_size:
                self._evict_oldest()
            
            # Store the entry
            entry = CacheEntry(
                data=value,
                created_at=datetime.now(),
                ttl_seconds=ttl
            )
            self._cache[key] = entry
            
            # Periodic cleanup
            self._maybe_cleanup()
    
    def get_or_set(self, query: str, location: str, ttl: int, factory_func, **kwargs) -> Any:
        """
        Get cached value or compute and cache it.
        
        Args:
            query: Search query
            location: Location context
            ttl: Time-to-live in seconds
            factory_func: Function to call if cache miss
            **kwargs: Additional parameters for cache key and factory function
            
        Returns:
            Cached or computed data
        """
        cache_key = self._generate_cache_key(query, location, **kwargs)
        
        # Try to get from cache first
        cached_value = self.get(cache_key)
        if cached_value is not None:
            return cached_value
        
        # Cache miss - compute value
        computed_value = factory_func(query, location, **kwargs)
        
        # Store in cache
        self.set(cache_key, computed_value, ttl)
        
        return computed_value
    
    def clear_expired(self) -> int:
        """
        Remove all expired entries from the cache.
        
        Returns:
            Number of entries removed
        """
        with self._lock:
            expired_keys = []
            
            for key, entry in self._cache.items():
                if entry.is_expired():
                    expired_keys.append(key)
            
            for key in expired_keys:
                del self._cache[key]
            
            return len(expired_keys)
    
    def clear_all(self) -> None:
        """Clear all entries from the cache."""
        with self._lock:
            self._cache.clear()
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get cache statistics.
        
        Returns:
            Dictionary with cache statistics
        """
        with self._lock:
            total_entries = len(self._cache)
            expired_count = sum(1 for entry in self._cache.values() if entry.is_expired())
            
            return {
                'total_entries': total_entries,
                'active_entries': total_entries - expired_count,
                'expired_entries': expired_count,
                'max_size': self._max_size,
                'memory_usage_estimate': total_entries * 1024  # Rough estimate
            }
    
    def _evict_oldest(self) -> None:
        """Evict the oldest entry to make room for new ones."""
        if not self._cache:
            return
        
        # Find the oldest entry
        oldest_key = min(self._cache.keys(), 
                        key=lambda k: self._cache[k].created_at)
        del self._cache[oldest_key]
    
    def _maybe_cleanup(self) -> None:
        """Perform cleanup if enough time has passed."""
        now = datetime.now()
        if (now - self._last_cleanup).total_seconds() > self._cleanup_interval:
            self.clear_expired()
            self._last_cleanup = now


# Global cache instance
_cache_instance: Optional[CacheService] = None


def get_cache_service() -> CacheService:
    """
    Get the global cache service instance.
    
    Returns:
        CacheService instance
    """
    global _cache_instance
    if _cache_instance is None:
        _cache_instance = CacheService()
    return _cache_instance