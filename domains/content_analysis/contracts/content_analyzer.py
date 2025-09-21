"""
컨텐츠 분석기 인터페이스
Content Analyzer Interface
"""

from abc import ABC, abstractmethod
from typing import List
from ..domain import AnalysisRequest, AnalysisResult, BatchAnalysisRequest, BatchAnalysisResult


class IContentAnalyzer(ABC):
    """컨텐츠 분석기 인터페이스"""

    @abstractmethod
    async def analyze(self, request: AnalysisRequest) -> AnalysisResult:
        """단일 컨텐츠 분석"""
        pass

    @abstractmethod
    async def analyze_batch(self, request: BatchAnalysisRequest) -> BatchAnalysisResult:
        """배치 컨텐츠 분석"""
        pass

    @abstractmethod
    def get_supported_analysis_types(self) -> List[str]:
        """지원하는 분석 타입 목록"""
        pass

    @abstractmethod
    def get_supported_content_types(self) -> List[str]:
        """지원하는 컨텐츠 타입 목록"""
        pass