"""
메트릭 수집기 인터페이스
Metrics Collector Interface
"""

from abc import ABC, abstractmethod
from typing import Optional
from ..domain import AnalysisRequest, AnalysisResult, AnalysisMetrics


class IMetricsCollector(ABC):
    """메트릭 수집기 인터페이스"""

    @abstractmethod
    async def record_request(self, request: AnalysisRequest) -> None:
        """요청 기록"""
        pass

    @abstractmethod
    async def record_result(self, result: AnalysisResult) -> None:
        """결과 기록"""
        pass

    @abstractmethod
    async def get_metrics(self, period_start: Optional[str] = None, period_end: Optional[str] = None) -> AnalysisMetrics:
        """메트릭 조회"""
        pass

    @abstractmethod
    async def reset_metrics(self) -> bool:
        """메트릭 초기화"""
        pass