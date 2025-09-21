"""
분석 결과 모델
Analysis Result Models
"""

from typing import Optional, List, Dict, Any
from datetime import datetime
from .sentiment_models import SentimentResult
from .category_models import CategoryResult, Keyword
from .bias_models import ObjectivityResult, BiasResult
from .summary_models import SummaryResult


class AnalysisResult(dict):
    """통합 분석 결과"""

    success: bool
    request_id: str

    # 분석 결과들
    sentiment: Optional[SentimentResult]
    category: Optional[CategoryResult]
    keywords: Optional[List[Keyword]]
    summary: Optional[SummaryResult]
    objectivity: Optional[ObjectivityResult]
    bias: Optional[BiasResult]

    # 메타데이터
    analyzed_at: datetime
    processing_time: float
    model_used: str
    model_provider: str
    error: Optional[str]


class BatchAnalysisResult(dict):
    """배치 분석 결과"""

    success: bool
    batch_id: str

    # 결과들
    results: List[AnalysisResult]

    # 배치 통계
    total_processed: int
    successful_analyses: int
    failed_analyses: int

    # 메타데이터
    started_at: datetime
    completed_at: datetime
    total_processing_time: float
    error: Optional[str]