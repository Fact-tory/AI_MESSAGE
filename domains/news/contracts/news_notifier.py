"""
뉴스 알림 인터페이스
News Notifier Interface
"""

from abc import ABC, abstractmethod
from ..domain import NewsArticle, NewsAnalysisResult


class INewsNotifier(ABC):
    """뉴스 알림 인터페이스"""

    @abstractmethod
    async def notify_new_article(self, article: NewsArticle) -> bool:
        """새 기사 알림"""
        pass

    @abstractmethod
    async def notify_analysis_complete(self, result: NewsAnalysisResult) -> bool:
        """분석 완료 알림"""
        pass