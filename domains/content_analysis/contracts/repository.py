"""
저장소 및 캐시 인터페이스
Repository and Cache Interfaces
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from ..domain import AnalysisResult


class IAnalysisRepository(ABC):
    """분석 결과 저장소 인터페이스"""

    @abstractmethod
    async def save_result(self, result: AnalysisResult) -> str:
        """분석 결과 저장"""
        pass

    @abstractmethod
    async def get_result(self, result_id: str) -> Optional[AnalysisResult]:
        """분석 결과 조회"""
        pass

    @abstractmethod
    async def search_results(self, filters: Dict[str, Any]) -> List[AnalysisResult]:
        """분석 결과 검색"""
        pass

    @abstractmethod
    async def delete_result(self, result_id: str) -> bool:
        """분석 결과 삭제"""
        pass


class IAnalysisCache(ABC):
    """분석 결과 캐시 인터페이스"""

    @abstractmethod
    async def get_cached_result(self, content_hash: str) -> Optional[AnalysisResult]:
        """캐시된 분석 결과 조회"""
        pass

    @abstractmethod
    async def cache_result(self, content_hash: str, result: AnalysisResult, ttl: int = 3600) -> bool:
        """분석 결과 캐시 저장"""
        pass

    @abstractmethod
    async def invalidate_cache(self, content_hash: str) -> bool:
        """캐시 무효화"""
        pass

    @abstractmethod
    async def clear_expired_cache(self) -> int:
        """만료된 캐시 정리"""
        pass