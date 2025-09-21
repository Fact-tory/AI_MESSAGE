"""
뉴스 분석기 인터페이스
News Analyzer Interface
"""

from abc import ABC, abstractmethod
from typing import List
from ..domain import NewsAnalysisRequest, NewsAnalysisResult


class INewsAnalyzer(ABC):
    """뉴스 분석기 인터페이스"""

    @abstractmethod
    async def analyze(self, request: NewsAnalysisRequest) -> NewsAnalysisResult:
        """뉴스 분석 실행"""
        pass

    @abstractmethod
    async def analyze_batch(
        self, requests: List[NewsAnalysisRequest]
    ) -> List[NewsAnalysisResult]:
        """배치 뉴스 분석"""
        pass

    @abstractmethod
    def get_supported_analysis_types(self) -> List[str]:
        """지원하는 분석 타입들"""
        pass