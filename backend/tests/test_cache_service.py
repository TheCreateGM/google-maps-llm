"""
Unit tests for the cache service with TTL support.

Tests cover cache hit/miss scenarios, TTL expiration, memory management,
and thread safety.
"""

import asyncio
import json
import pytest
import threading
import time
from datetime import datetime, timedelta
from unittest.mock import patch

from app.services.cache_service import CacheService, CacheEntry, get_cache_service


class TestCacheEntry:
    """Test the CacheEntry model."""
    
    def test_cache_entry_creation(self):
        """Test creating a cache entry."""
        data = {"test": "data"}
        entry = CacheEntry(
            data=data,
            created_at=datetime.now(),
            ttl_seconds=300
        )
        
        assert entry.data == data
        assert entry.ttl_seconds == 300
        assert isinstance(entry.created_at, datetime)
    
    def test_cache_entry_not_expired(self):
        """Test that a fresh cache entry is not expired."""
        entry = CacheEntry(
            data={"test": "data"},
            created_at=datetime.now(),
            ttl_seconds=300
        )
        
        assert not entry.is_expired()
    
    def test_cache_entry_expired(self):
        """Test that an old cache entry is expired."""
        old_time = datetime.now() - timedelta(seconds=400)
        entry = CacheEntry(
            data={"test": "data"},
            created_at=old_time,
            ttl_seconds=300
        )
        
        assert entry.is_expired()
    
    def test_cache_entry_just_expired(self):
        """Test edge case where entry just expired."""
        # Create entry that expires in 1 second
        entry = CacheEntry(
            data={"test": "data"},
            created_at=datetime.now() - timedelta(seconds=1),
            ttl_seconds=1
        )
        
        # Should be expired
        assert entry.is_expired()


class TestCacheService:
    """Test the CacheService class."""
    
    def setup_method(self):
        """Set up a fresh cache service for each test."""
        self.cache = CacheService(max_size=10, cleanup_interval=60)
    
    def test_cache_initialization(self):
        """Test cache service initialization."""
        cache = CacheService(max_size=100, cleanup_interval=300)
        
        assert cache._max_size == 100
        assert cache._cleanup_interval == 300
        assert len(cache._cache) == 0
    
    def test_generate_cache_key_consistency(self):
        """Test that cache key generation is consistent."""
        key1 = self.cache._generate_cache_key("coffee shops", "Paris")
        key2 = self.cache._generate_cache_key("coffee shops", "Paris")
        
        assert key1 == key2
        assert len(key1) == 64  # SHA256 hex length
    
    def test_generate_cache_key_normalization(self):
        """Test that cache keys are normalized."""
        key1 = self.cache._generate_cache_key("Coffee Shops", "PARIS")
        key2 = self.cache._generate_cache_key("coffee shops", "paris")
        key3 = self.cache._generate_cache_key("  coffee shops  ", "  paris  ")
        
        assert key1 == key2 == key3
    
    def test_generate_cache_key_different_params(self):
        """Test that different parameters generate different keys."""
        key1 = self.cache._generate_cache_key("coffee", "Paris")
        key2 = self.cache._generate_cache_key("restaurants", "Paris")
        key3 = self.cache._generate_cache_key("coffee", "London")
        
        assert key1 != key2
        assert key1 != key3
        assert key2 != key3
    
    def test_generate_cache_key_with_kwargs(self):
        """Test cache key generation with additional parameters."""
        key1 = self.cache._generate_cache_key("coffee", "Paris", max_results=5)
        key2 = self.cache._generate_cache_key("coffee", "Paris", max_results=10)
        key3 = self.cache._generate_cache_key("coffee", "Paris")
        
        assert key1 != key2
        assert key1 != key3
    
    def test_cache_set_and_get_success(self):
        """Test successful cache set and get operations."""
        test_data = {"places": [{"name": "Test Cafe"}]}
        
        self.cache.set("test_key", test_data, 300)
        retrieved_data = self.cache.get("test_key")
        
        assert retrieved_data == test_data
    
    def test_cache_get_nonexistent_key(self):
        """Test getting a non-existent key returns None."""
        result = self.cache.get("nonexistent_key")
        assert result is None
    
    def test_cache_get_expired_entry(self):
        """Test that expired entries return None and are removed."""
        test_data = {"test": "data"}
        
        # Set with very short TTL
        self.cache.set("test_key", test_data, 1)
        
        # Wait for expiration
        time.sleep(1.1)
        
        # Should return None and remove the entry
        result = self.cache.get("test_key")
        assert result is None
        
        # Verify entry was removed from internal cache
        assert "test_key" not in self.cache._cache
    
    def test_cache_max_size_eviction(self):
        """Test that cache evicts oldest entries when max size is reached."""
        # Fill cache to max size
        for i in range(10):
            self.cache.set(f"key_{i}", f"data_{i}", 300)
        
        assert len(self.cache._cache) == 10
        
        # Add one more - should evict oldest
        self.cache.set("key_new", "new_data", 300)
        
        assert len(self.cache._cache) == 10
        assert self.cache.get("key_new") == "new_data"
        # First key should be evicted
        assert self.cache.get("key_0") is None
    
    def test_clear_expired_entries(self):
        """Test manual cleanup of expired entries."""
        # Add some entries with different TTLs
        self.cache.set("short_ttl", "data1", 1)
        self.cache.set("long_ttl", "data2", 300)
        
        # Wait for short TTL to expire
        time.sleep(1.1)
        
        # Clear expired entries
        removed_count = self.cache.clear_expired()
        
        assert removed_count == 1
        assert self.cache.get("short_ttl") is None
        assert self.cache.get("long_ttl") == "data2"
    
    def test_clear_all_entries(self):
        """Test clearing all cache entries."""
        # Add some entries
        self.cache.set("key1", "data1", 300)
        self.cache.set("key2", "data2", 300)
        
        assert len(self.cache._cache) == 2
        
        # Clear all
        self.cache.clear_all()
        
        assert len(self.cache._cache) == 0
        assert self.cache.get("key1") is None
        assert self.cache.get("key2") is None
    
    def test_get_or_set_cache_hit(self):
        """Test get_or_set with cache hit."""
        # Pre-populate cache
        test_data = {"cached": "data"}
        cache_key = self.cache._generate_cache_key("coffee", "Paris")
        self.cache.set(cache_key, test_data, 300)
        
        # Mock factory function that should not be called
        def factory_func(query, location, **kwargs):
            pytest.fail("Factory function should not be called on cache hit")
        
        result = self.cache.get_or_set("coffee", "Paris", 300, factory_func)
        assert result == test_data
    
    def test_get_or_set_cache_miss(self):
        """Test get_or_set with cache miss."""
        computed_data = {"computed": "data"}
        
        def factory_func(query, location, **kwargs):
            assert query == "coffee"
            assert location == "Paris"
            return computed_data
        
        result = self.cache.get_or_set("coffee", "Paris", 300, factory_func)
        
        assert result == computed_data
        
        # Verify it was cached
        cache_key = self.cache._generate_cache_key("coffee", "Paris")
        cached_result = self.cache.get(cache_key)
        assert cached_result == computed_data
    
    def test_get_or_set_with_kwargs(self):
        """Test get_or_set with additional keyword arguments."""
        def factory_func(query, location, **kwargs):
            assert kwargs.get("max_results") == 5
            return {"results": "data"}
        
        result = self.cache.get_or_set(
            "coffee", "Paris", 300, factory_func, max_results=5
        )
        
        assert result == {"results": "data"}
    
    def test_cache_stats(self):
        """Test cache statistics reporting."""
        # Add some entries
        self.cache.set("key1", "data1", 300)
        self.cache.set("key2", "data2", 1)  # Short TTL
        
        # Wait for one to expire
        time.sleep(1.1)
        
        stats = self.cache.get_stats()
        
        assert stats["total_entries"] == 2
        assert stats["active_entries"] == 1
        assert stats["expired_entries"] == 1
        assert stats["max_size"] == 10
        assert "memory_usage_estimate" in stats
    
    def test_thread_safety(self):
        """Test that cache operations are thread-safe."""
        results = []
        errors = []
        
        def worker(thread_id):
            try:
                for i in range(100):
                    key = f"thread_{thread_id}_key_{i}"
                    data = f"thread_{thread_id}_data_{i}"
                    
                    # Set data
                    self.cache.set(key, data, 300)
                    
                    # Get data
                    retrieved = self.cache.get(key)
                    if retrieved != data:
                        errors.append(f"Data mismatch in thread {thread_id}")
                    
                    results.append((thread_id, i, retrieved == data))
            except Exception as e:
                errors.append(f"Exception in thread {thread_id}: {e}")
        
        # Create multiple threads
        threads = []
        for i in range(5):
            thread = threading.Thread(target=worker, args=(i,))
            threads.append(thread)
            thread.start()
        
        # Wait for all threads to complete
        for thread in threads:
            thread.join()
        
        # Check results
        assert len(errors) == 0, f"Thread safety errors: {errors}"
        assert len(results) == 500  # 5 threads * 100 operations each
    
    def test_automatic_cleanup_timing(self):
        """Test that automatic cleanup respects the cleanup interval."""
        # Create cache with short cleanup interval
        cache = CacheService(max_size=10, cleanup_interval=1)
        
        # Add expired entry
        cache.set("expired_key", "data", 1)
        time.sleep(1.1)
        
        # Add new entry - should trigger cleanup check
        initial_time = cache._last_cleanup
        cache.set("new_key", "new_data", 300)
        
        # Cleanup time should be updated
        assert cache._last_cleanup > initial_time
    
    def test_memory_management_under_load(self):
        """Test cache behavior under high load."""
        # Create cache with small max size
        cache = CacheService(max_size=5, cleanup_interval=1)
        
        # Add many entries rapidly
        for i in range(20):
            cache.set(f"key_{i}", f"data_{i}", 300)
        
        # Should never exceed max size
        assert len(cache._cache) <= 5
        
        # Should contain the most recent entries
        for i in range(15, 20):
            assert cache.get(f"key_{i}") == f"data_{i}"


class TestCacheServiceSingleton:
    """Test the global cache service singleton."""
    
    def test_get_cache_service_singleton(self):
        """Test that get_cache_service returns the same instance."""
        cache1 = get_cache_service()
        cache2 = get_cache_service()
        
        assert cache1 is cache2
        assert isinstance(cache1, CacheService)
    
    def test_cache_service_persistence(self):
        """Test that the singleton persists data between calls."""
        cache1 = get_cache_service()
        cache1.set("test_key", "test_data", 300)
        
        cache2 = get_cache_service()
        result = cache2.get("test_key")
        
        assert result == "test_data"
    
    def teardown_method(self):
        """Clean up singleton state after each test."""
        # Clear the global cache instance
        import app.services.cache_service
        app.services.cache_service._cache_instance = None


class TestCacheServiceIntegration:
    """Integration tests for cache service with realistic scenarios."""
    
    def setup_method(self):
        """Set up cache service for integration tests."""
        self.cache = CacheService(max_size=100, cleanup_interval=30)
    
    def test_realistic_location_caching(self):
        """Test caching with realistic location data."""
        # Simulate Google Maps API response
        places_data = {
            "places": [
                {
                    "name": "Café de Flore",
                    "address": "172 Boulevard Saint-Germain, Paris",
                    "rating": 4.2,
                    "place_id": "ChIJ123456789"
                },
                {
                    "name": "Les Deux Magots",
                    "address": "6 Place Saint-Germain des Prés, Paris",
                    "rating": 4.1,
                    "place_id": "ChIJ987654321"
                }
            ],
            "center_coordinates": {"lat": 48.8566, "lng": 2.3522}
        }
        
        # Cache the data
        cache_key = self.cache._generate_cache_key(
            "coffee shops", "Saint-Germain, Paris", max_results=5
        )
        self.cache.set(cache_key, places_data, 300)
        
        # Retrieve and verify
        cached_data = self.cache.get(cache_key)
        assert cached_data == places_data
        assert len(cached_data["places"]) == 2
        assert cached_data["places"][0]["name"] == "Café de Flore"
    
    def test_cache_key_collision_resistance(self):
        """Test that similar queries don't cause key collisions."""
        queries = [
            ("coffee", "Paris"),
            ("coffee shop", "Paris"),
            ("coffee", "Paris, France"),
            ("café", "Paris"),
            ("restaurants", "London"),  # Different query and location
        ]
        
        keys = []
        for query, location in queries:
            key = self.cache._generate_cache_key(query, location)
            keys.append(key)
            
            # Cache different data for each
            self.cache.set(key, f"data_for_{query}_{location}", 300)
        
        # All keys should be different
        assert len(set(keys)) == len(keys)
        
        # All data should be retrievable
        for i, (query, location) in enumerate(queries):
            key = keys[i]
            data = self.cache.get(key)
            expected = f"data_for_{query}_{location}"
            assert data == expected
    
    def test_cache_key_normalization_same_result(self):
        """Test that normalized queries produce the same cache key."""
        # These should all produce the same key due to normalization
        queries = [
            ("coffee", "Paris"),
            ("Coffee", "PARIS"),
            ("  coffee  ", "  paris  "),
        ]
        
        keys = []
        for query, location in queries:
            key = self.cache._generate_cache_key(query, location)
            keys.append(key)
        
        # All keys should be the same due to normalization
        assert len(set(keys)) == 1
        
        # Test that caching works correctly with normalization
        self.cache.set(keys[0], "normalized_data", 300)
        
        for query, location in queries:
            key = self.cache._generate_cache_key(query, location)
            data = self.cache.get(key)
            assert data == "normalized_data"
    
    def test_concurrent_cache_operations(self):
        """Test concurrent cache operations with realistic load."""
        import concurrent.futures
        
        def cache_operation(operation_id):
            """Perform a series of cache operations."""
            results = []
            
            for i in range(10):
                query = f"restaurants_{operation_id}_{i}"
                location = f"location_{operation_id}"
                data = {"operation": operation_id, "iteration": i}
                
                # Set data
                self.cache.set(f"key_{operation_id}_{i}", data, 300)
                
                # Get data
                retrieved = self.cache.get(f"key_{operation_id}_{i}")
                results.append(retrieved == data)
                
                # Use get_or_set
                def factory():
                    return {"factory_data": f"{operation_id}_{i}"}
                
                factory_result = self.cache.get_or_set(
                    query, location, 300, lambda q, l, **kw: factory()
                )
                results.append("factory_data" in factory_result)
            
            return all(results)
        
        # Run concurrent operations
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
            futures = [
                executor.submit(cache_operation, i) for i in range(10)
            ]
            
            results = [future.result() for future in futures]
        
        # All operations should succeed
        assert all(results)
        
        # Cache should have reasonable size
        assert len(self.cache._cache) <= 100