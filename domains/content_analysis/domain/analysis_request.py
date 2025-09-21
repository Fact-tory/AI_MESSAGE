"""
분석 요청 모델
Analysis Request Models
"""

from typing import Optional, List, Literal
from datetime import datetime


class AnalysisRequest(dict):
    """분석 요청 모델"""

    content: str
    content_type: Literal["news", "article", "blog", "social"]
    analysis_types: List[Literal["sentiment", "emotion", "category", "keywords", "summary", "bias", "objectivity"]]

    # 옵션 설정
    use_enhanced_analysis: bool
    model_provider: Optional[Literal["openai", "anthropic", "huggingface", "local"]]
    model_name: Optional[str]

    # 힌트 정보
    category_hint: Optional[str]
    language: Optional[str]


class BatchAnalysisRequest(dict):
    """배치 분석 요청"""

    contents: List[str]
    content_type: Literal["news", "article", "blog", "social"]
    analysis_types: List[str]

    # 배치 옵션
    batch_size: int
    parallel_processing: bool

    # 모델 설정
    model_provider: Optional[str]
    model_name: Optional[str]