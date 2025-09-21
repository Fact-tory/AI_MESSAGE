"""
워크플로우 및 메트릭 모델
Workflow and Metrics Models
"""

from typing import Optional, List, Dict, Any, Literal
from datetime import datetime
from .config_models import ModelConfig


class AnalysisWorkflow(dict):
    """분석 워크플로우 설정"""

    workflow_id: str
    name: str
    description: str

    # 분석 단계들
    steps: List[Literal["preprocessing", "sentiment", "emotion", "category", "keywords", "summary", "bias", "objectivity"]]

    # 워크플로우 옵션
    parallel_execution: bool
    fail_fast: bool
    retry_failed: bool

    # 모델 설정
    default_model: ModelConfig
    step_models: Optional[Dict[str, ModelConfig]]


class AnalysisMetrics(dict):
    """분석 성능 메트릭"""

    metric_id: str

    # 성능 지표
    total_requests: int
    successful_requests: int
    failed_requests: int
    success_rate: float

    # 시간 지표
    average_processing_time: float
    min_processing_time: float
    max_processing_time: float

    # 모델별 통계
    model_usage: Dict[str, int]
    model_performance: Dict[str, float]

    # 분석 타입별 통계
    analysis_type_usage: Dict[str, int]
    analysis_type_success_rate: Dict[str, float]

    # 수집 기간
    period_start: datetime
    period_end: datetime


class AnalysisCache(dict):
    """분석 결과 캐시"""

    cache_key: str
    content_hash: str

    # 캐시된 결과
    result: "AnalysisResult"  # Forward reference

    # 캐시 메타데이터
    cached_at: datetime
    expires_at: datetime
    hit_count: int

    # 캐시 설정
    ttl: int
    tags: List[str]