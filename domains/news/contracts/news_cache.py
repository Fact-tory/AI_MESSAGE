"""
뉴스 캐시 인터페이스
News Cache Interface
"""

from abc import ABC, abstractmethod
from typing import Optional
from ..domain import NewsArticle, NewsAnalysisResult


class INewsCache(ABC):
    """뉴스 캐시 인터페이스"""

    @abstractmethod
    async def get_cached_article(self, url: str) -> Optional[NewsArticle]:
        """캐시된 기사 조회"""
        pass

    @abstractmethod
    async def cache_article(self, article: NewsArticle, ttl: int = 3600) -> bool:
        """기사 캐시 저장"""
        pass

    @abstractmethod
    async def get_cached_analysis(
        self, article_id: str
    ) -> Optional[NewsAnalysisResult]:
        """캐시된 분석 결과 조회"""
        pass

    @abstractmethod
    async def cache_analysis(self, result: NewsAnalysisResult, ttl: int = 3600) -> bool:
        """분석 결과 캐시 저장"""
        pass