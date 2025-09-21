"""
뉴스 크롤러 인터페이스
News Crawler Interface
"""

from abc import ABC, abstractmethod
from typing import List
from ..domain import NewsCrawlRequest, NewsCrawlResult


class INewsCrawler(ABC):
    """뉴스 크롤러 인터페이스"""

    @abstractmethod
    async def crawl(self, request: NewsCrawlRequest) -> NewsCrawlResult:
        """뉴스 크롤링 실행"""
        pass

    @abstractmethod
    async def validate_url(self, url: str) -> bool:
        """URL 유효성 검증"""
        pass

    @abstractmethod
    def get_supported_domains(self) -> List[str]:
        """지원하는 도메인 목록"""
        pass