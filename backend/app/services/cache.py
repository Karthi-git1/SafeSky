"""Thread-safe in-memory TTL cache with LRU eviction for external API responses and geocoding.

This module provides an efficient caching layer that:
- Uses LRU (Least Recently Used) eviction policy to retain frequently accessed items
- Tracks cache hit/miss statistics for monitoring performance
- Provides thread-safe operations with proper locking
- Supports TTL (Time To Live) for automatic expiration of stale data
"""

from collections import OrderedDict
from threading import Lock
import time
from typing import Any, Dict, Optional

from app.constants import DEFAULT_CACHE_MAX_ITEMS, DEFAULT_CACHE_TTL_SECONDS


class TTLCache:
    """Thread-safe bounded TTL cache with LRU eviction policy and statistics tracking.
    
    The cache automatically evicts least recently used items when at capacity,
    ensuring frequently accessed data remains available. All operations are
    thread-safe and track hit/miss statistics for performance monitoring.
    
    Attributes:
        _store: Ordered dictionary mapping keys to (expiration_time, value) tuples
        _max_items: Maximum number of items before eviction
        _lock: Thread lock for safe concurrent access
        _hits: Number of successful cache retrievals
        _misses: Number of cache misses (key not found or expired)
    """

    def __init__(self, max_items: int = DEFAULT_CACHE_MAX_ITEMS) -> None:
        """Initialize cache with LRU eviction policy.
        
        Args:
            max_items: Maximum number of items to store before eviction.
                      Defaults to DEFAULT_CACHE_MAX_ITEMS (512).
        """
        self._store: OrderedDict[str, tuple[float, Any]] = OrderedDict()
        self._max_items = max_items
        self._lock = Lock()
        self._hits = 0
        self._misses = 0

    def get(self, key: str) -> Optional[Any]:
        """Retrieve value from cache and update LRU order.
        
        If the key exists and hasn't expired, moves it to the end of the
        OrderedDict (marking it as most recently used) and increments hit counter.
        If the key is missing or expired, increments miss counter.
        
        Args:
            key: Cache key to retrieve
            
        Returns:
            Cached value if found and not expired, None otherwise
        """
        now = time.monotonic()
        with self._lock:
            if key not in self._store:
                self._misses += 1
                return None
            
            expires_at, value = self._store[key]
            if now >= expires_at:
                del self._store[key]
                self._misses += 1
                return None
            
            # Move to end (most recently used)
            self._store.move_to_end(key)
            self._hits += 1
            return value

    def set(self, key: str, value: Any, ttl_seconds: int = DEFAULT_CACHE_TTL_SECONDS) -> None:
        """Store value with TTL, evicting LRU item if necessary.
        
        If the cache is at capacity after evicting expired entries,
        removes the least recently used (first) item. Updates existing
        keys move them to the end (most recently used position).
        
        Args:
            key: Cache key
            value: Value to store
            ttl_seconds: Time to live in seconds. Defaults to DEFAULT_CACHE_TTL_SECONDS (300).
        """
        expires_at = time.monotonic() + ttl_seconds
        with self._lock:
            if key in self._store:
                # Update existing key and move to end
                self._store.move_to_end(key)
                self._store[key] = (expires_at, value)
                return
            
            if len(self._store) >= self._max_items:
                # Evict expired entries first
                now = time.monotonic()
                expired = [k for k, (exp, _) in self._store.items() if now >= exp]
                for k in expired:
                    del self._store[k]
                
                # Evict LRU (first item) if still at capacity
                if len(self._store) >= self._max_items:
                    self._store.popitem(last=False)  # Remove least recently used
            
            self._store[key] = (expires_at, value)

    def clear(self) -> None:
        """Remove all entries from cache and reset statistics.
        
        This operation is thread-safe and resets hit/miss counters.
        """
        with self._lock:
            self._store.clear()
            self._hits = 0
            self._misses = 0

    def get_stats(self) -> Dict[str, Any]:
        """Return cache performance statistics.
        
        Provides insights into cache effectiveness for monitoring and optimization.
        Thread-safe operation that doesn't modify cache state.
        
        Returns:
            Dictionary containing:
                - hits: Number of successful cache retrievals
                - misses: Number of cache misses
                - total_requests: Total number of get() calls
                - hit_rate_percent: Percentage of requests served from cache
                - current_size: Current number of items in cache
                - max_size: Maximum cache capacity
        """
        with self._lock:
            total = self._hits + self._misses
            hit_rate = (self._hits / total * 100) if total > 0 else 0.0
            return {
                "hits": self._hits,
                "misses": self._misses,
                "total_requests": total,
                "hit_rate_percent": round(hit_rate, 2),
                "current_size": len(self._store),
                "max_size": self._max_items,
            }


# Global cache instance used throughout the application
api_cache = TTLCache(max_items=DEFAULT_CACHE_MAX_ITEMS)

