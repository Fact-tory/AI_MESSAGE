"""
뉴스 저장소 인터페이스
News Repository Interface
"""

from abc import ABC, abstractmethod
from typing import Optional
from ..domain import NewsArticle, NewsSearchQuery, NewsSearchResult, NewsAnalysisResult


class INewsRepository(ABC):
    """뉴스 저장소 인터페이스 (향후 구현 예정)"""

    @abstractmethod
    async def save_article(self, article: NewsArticle) -> str:
        """뉴스 기사 저장"""
        pass

    @abstractmethod
    async def get_article(self, article_id: str) -> Optional[NewsArticle]:
        """뉴스 기사 조회"""
        pass

    @abstractmethod
    async def search_articles(self, query: NewsSearchQuery) -> NewsSearchResult:
        """뉴스 기사 검색"""
        pass

    @abstractmethod
    async def save_analysis_result(self, result: NewsAnalysisResult) -> str:
        """분석 결과 저장"""
        pass