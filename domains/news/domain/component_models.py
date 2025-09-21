"""
뉴스 구성 요소 모델
News Component Models
"""

from typing import Literal


class NewsKeyword(dict):
    """뉴스 키워드"""

    term: str
    importance: float
    type: Literal["entity", "concept", "action", "compound"]
    context: str


class NewsSentiment(dict):
    """뉴스 감성 분석"""

    label: Literal["POSITIVE", "NEGATIVE", "NEUTRAL"]
    score: float
    confidence: float


class NewsBiasAnalysis(dict):
    """뉴스 편향성 분석"""

    political_bias: Literal["progressive", "conservative", "neutral"]
    bias_score: float  # -1.0 (진보) ~ 1.0 (보수)
    objectivity_score: float  # 0.0 ~ 1.0
    factual_ratio: float  # 사실/의견 비율