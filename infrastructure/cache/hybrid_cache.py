"""
하이브리드 캐시 시스템 구현
Hybrid Cache System Implementation

L1: 메모리 캐시 (빠른 접근)
L2: Redis 캐시 (확장성)
L3: 데이터베이스 (영구 저장)
"""

import asyncio
import hashlib
import json
import logging
from typing import Any, Dict, Optional, List
from datetime import datetime, timedelta
from dataclasses import dataclass
import weakref

logger = logging.getLogger(__name__)


@dataclass
class CacheEntry:
    """캐시 엔트리"""
    key: str
    value: Any
    created_at: datetime
    expires_at: Optional[datetime] = None
    hit_count: int = 0
    last_accessed: datetime = None

    def __post_init__(self):
        if self.last_accessed is None:
            self.last_accessed = self.created_at

    def is_expired(self) -> bool:
        """만료 여부 확인"""
        if self.expires_at is None:
            return False
        return datetime.now() > self.expires_at

    def touch(self):
        """접근 시간 갱신"""
        self.last_accessed = datetime.now()
        self.hit_count += 1


class MemoryCache:
    """L1: 메모리 캐시"""

    def __init__(self, max_size: int = 1000, default_ttl: int = 3600):
        self.max_size = max_size
        self.default_ttl = default_ttl
        self._cache: Dict[str, CacheEntry] = {}
        self._lock = asyncio.Lock()

    async def get(self, key: str) -> Optional[Any]:
        """캐시에서 값 가져오기"""
        async with self._lock:
            entry = self._cache.get(key)
            if entry is None:
                return None

            if entry.is_expired():
                del self._cache[key]
                return None

            entry.touch()
            return entry.value

    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """캐시에 값 저장"""
        async with self._lock:
            ttl = ttl or self.default_ttl
            expires_at = datetime.now() + timedelta(seconds=ttl) if ttl > 0 else None

            entry = CacheEntry(
                key=key,
                value=value,
                created_at=datetime.now(),
                expires_at=expires_at
            )

            self._cache[key] = entry

            # 캐시 크기 제한
            if len(self._cache) > self.max_size:
                await self._evict_lru()

    async def delete(self, key: str) -> bool:
        """캐시에서 값 삭제"""
        async with self._lock:
            if key in self._cache:
                del self._cache[key]
                return True
            return False

    async def clear(self) -> None:
        """캐시 전체 삭제"""
        async with self._lock:
            self._cache.clear()

    async def _evict_lru(self) -> None:
        """LRU 기반 캐시 제거"""
        if not self._cache:
            return

        # 가장 오래 사용되지 않은 항목 찾기
        oldest_key = min(
            self._cache.keys(),
            key=lambda k: self._cache[k].last_accessed
        )
        del self._cache[oldest_key]
        logger.debug(f"LRU 제거: {oldest_key}")

    async def get_stats(self) -> Dict[str, Any]:
        """캐시 통계"""
        async with self._lock:
            total_hits = sum(entry.hit_count for entry in self._cache.values())
            return {
                "type": "memory",
                "size": len(self._cache),
                "max_size": self.max_size,
                "total_hits": total_hits,
                "utilization": len(self._cache) / self.max_size
            }


class RedisCache:
    """L2: Redis 캐시"""

    def __init__(self, redis_client=None, default_ttl: int = 86400):
        self.redis_client = redis_client
        self.default_ttl = default_ttl
        self.prefix = "crawler:cache:"

    async def get(self, key: str) -> Optional[Any]:
        """Redis에서 값 가져오기"""
        if not self.redis_client:
            return None

        try:
            redis_key = f"{self.prefix}{key}"
            data = await self.redis_client.get(redis_key)
            if data:
                return json.loads(data)
        except Exception as e:
            logger.warning(f"Redis 조회 실패: {e}")
        return None

    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """Redis에 값 저장"""
        if not self.redis_client:
            return

        try:
            redis_key = f"{self.prefix}{key}"
            data = json.dumps(value, ensure_ascii=False, default=str)
            ttl = ttl or self.default_ttl

            if ttl > 0:
                await self.redis_client.setex(redis_key, ttl, data)
            else:
                await self.redis_client.set(redis_key, data)

        except Exception as e:
            logger.warning(f"Redis 저장 실패: {e}")

    async def delete(self, key: str) -> bool:
        """Redis에서 값 삭제"""
        if not self.redis_client:
            return False

        try:
            redis_key = f"{self.prefix}{key}"
            result = await self.redis_client.delete(redis_key)
            return result > 0
        except Exception as e:
            logger.warning(f"Redis 삭제 실패: {e}")
            return False

    async def clear(self) -> None:
        """Redis 캐시 전체 삭제"""
        if not self.redis_client:
            return

        try:
            pattern = f"{self.prefix}*"
            keys = await self.redis_client.keys(pattern)
            if keys:
                await self.redis_client.delete(*keys)
        except Exception as e:
            logger.warning(f"Redis 전체 삭제 실패: {e}")

    async def get_stats(self) -> Dict[str, Any]:
        """Redis 통계"""
        if not self.redis_client:
            return {"type": "redis", "available": False}

        try:
            info = await self.redis_client.info()
            return {
                "type": "redis",
                "available": True,
                "used_memory": info.get("used_memory_human", "N/A"),
                "connected_clients": info.get("connected_clients", 0),
                "keyspace_hits": info.get("keyspace_hits", 0),
                "keyspace_misses": info.get("keyspace_misses", 0)
            }
        except Exception as e:
            logger.warning(f"Redis 통계 조회 실패: {e}")
            return {"type": "redis", "available": False, "error": str(e)}


class HybridCache:
    """하이브리드 캐시 시스템 (L1: Memory + L2: Redis)"""

    def __init__(
        self,
        redis_client=None,
        memory_max_size: int = 1000,
        memory_ttl: int = 3600,  # 1시간
        redis_ttl: int = 86400   # 24시간
    ):
        self.memory_cache = MemoryCache(memory_max_size, memory_ttl)
        self.redis_cache = RedisCache(redis_client, redis_ttl)
        self.memory_ttl = memory_ttl
        self.redis_ttl = redis_ttl

        # 통계
        self.stats = {
            "memory_hits": 0,
            "redis_hits": 0,
            "misses": 0,
            "writes": 0
        }

    async def get(self, key: str) -> Optional[Any]:
        """캐시에서 값 가져오기 (L1 → L2 순서)"""
        # L1: 메모리 캐시 확인
        value = await self.memory_cache.get(key)
        if value is not None:
            self.stats["memory_hits"] += 1
            return value

        # L2: Redis 캐시 확인
        value = await self.redis_cache.get(key)
        if value is not None:
            self.stats["redis_hits"] += 1
            # L1에 다시 저장 (캐시 워밍)
            await self.memory_cache.set(key, value, self.memory_ttl)
            return value

        self.stats["misses"] += 1
        return None

    async def set(self, key: str, value: Any, memory_ttl: Optional[int] = None, redis_ttl: Optional[int] = None) -> None:
        """캐시에 값 저장 (L1 + L2 동시)"""
        memory_ttl = memory_ttl or self.memory_ttl
        redis_ttl = redis_ttl or self.redis_ttl

        # 병렬로 양쪽 캐시에 저장
        await asyncio.gather(
            self.memory_cache.set(key, value, memory_ttl),
            self.redis_cache.set(key, value, redis_ttl),
            return_exceptions=True
        )

        self.stats["writes"] += 1

    async def delete(self, key: str) -> bool:
        """캐시에서 값 삭제 (L1 + L2)"""
        results = await asyncio.gather(
            self.memory_cache.delete(key),
            self.redis_cache.delete(key),
            return_exceptions=True
        )

        # 적어도 하나에서 삭제 성공하면 True
        return any(isinstance(r, bool) and r for r in results)

    async def clear(self) -> None:
        """전체 캐시 삭제"""
        await asyncio.gather(
            self.memory_cache.clear(),
            self.redis_cache.clear(),
            return_exceptions=True
        )

    def generate_key(self, prefix: str, *args, **kwargs) -> str:
        """캐시 키 생성"""
        key_parts = [prefix]
        key_parts.extend(str(arg) for arg in args)

        if kwargs:
            sorted_kwargs = sorted(kwargs.items())
            for k, v in sorted_kwargs:
                key_parts.append(f"{k}={v}")

        key_string = ":".join(key_parts)

        # 키가 너무 길면 해시 사용
        if len(key_string) > 200:
            key_hash = hashlib.md5(key_string.encode()).hexdigest()
            return f"{prefix}:hash:{key_hash}"

        return key_string

    async def get_stats(self) -> Dict[str, Any]:
        """캐시 통계"""
        memory_stats = await self.memory_cache.get_stats()
        redis_stats = await self.redis_cache.get_stats()

        total_requests = sum(self.stats.values())
        hit_rate = (self.stats["memory_hits"] + self.stats["redis_hits"]) / total_requests if total_requests > 0 else 0

        return {
            "total_stats": {
                "memory_hits": self.stats["memory_hits"],
                "redis_hits": self.stats["redis_hits"],
                "misses": self.stats["misses"],
                "writes": self.stats["writes"],
                "hit_rate": hit_rate,
                "total_requests": total_requests
            },
            "memory_cache": memory_stats,
            "redis_cache": redis_stats
        }


class CacheManager:
    """캐시 매니저 - 도메인별 캐시 관리"""

    def __init__(self, redis_client=None):
        self.redis_client = redis_client
        self._caches: Dict[str, HybridCache] = {}

    def get_cache(self, domain: str, **kwargs) -> HybridCache:
        """도메인별 캐시 인스턴스 반환"""
        if domain not in self._caches:
            self._caches[domain] = HybridCache(
                redis_client=self.redis_client,
                **kwargs
            )
        return self._caches[domain]

    async def get_all_stats(self) -> Dict[str, Any]:
        """모든 캐시 통계"""
        stats = {}
        for domain, cache in self._caches.items():
            stats[domain] = await cache.get_stats()
        return stats

    async def clear_all(self) -> None:
        """모든 캐시 삭제"""
        for cache in self._caches.values():
            await cache.clear()


# 전역 캐시 매니저 인스턴스
_global_cache_manager: Optional[CacheManager] = None


def get_cache_manager(redis_client=None) -> CacheManager:
    """전역 캐시 매니저 반환"""
    global _global_cache_manager

    if _global_cache_manager is None:
        _global_cache_manager = CacheManager(redis_client)

    return _global_cache_manager


def get_news_cache(redis_client=None) -> HybridCache:
    """뉴스 도메인 캐시 반환"""
    manager = get_cache_manager(redis_client)
    return manager.get_cache("news", memory_max_size=500, memory_ttl=1800, redis_ttl=43200)


def get_analysis_cache(redis_client=None) -> HybridCache:
    """분석 도메인 캐시 반환"""
    manager = get_cache_manager(redis_client)
    return manager.get_cache("analysis", memory_max_size=1000, memory_ttl=3600, redis_ttl=86400)