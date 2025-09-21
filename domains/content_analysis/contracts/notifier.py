"""
알림 인터페이스
Notifier Interface
"""

from abc import ABC, abstractmethod
from ..domain import AnalysisRequest, AnalysisResult, BatchAnalysisResult


class IAnalysisNotifier(ABC):
    """분석 알림 인터페이스"""

    @abstractmethod
    async def notify_analysis_started(self, request: AnalysisRequest) -> bool:
        """분석 시작 알림"""
        pass

    @abstractmethod
    async def notify_analysis_completed(self, result: AnalysisResult) -> bool:
        """분석 완료 알림"""
        pass

    @abstractmethod
    async def notify_analysis_failed(self, request: AnalysisRequest, error: str) -> bool:
        """분석 실패 알림"""
        pass

    @abstractmethod
    async def notify_batch_completed(self, result: BatchAnalysisResult) -> bool:
        """배치 분석 완료 알림"""
        pass