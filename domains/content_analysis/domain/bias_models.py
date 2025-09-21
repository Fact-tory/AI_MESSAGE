"""
편향성 및 객관성 분석 모델
Bias and Objectivity Analysis Models
"""

from typing import List, Literal


class ObjectivityResult(dict):
    """객관성 분석 결과"""

    objectivity_score: float  # 0.0 ~ 1.0
    subjectivity_score: float  # 0.0 ~ 1.0

    # 세부 분석
    factual_statements: int
    opinion_statements: int
    factual_ratio: float


class BiasResult(dict):
    """편향성 분석 결과"""

    political_bias: Literal["progressive", "conservative", "neutral"]
    bias_score: float  # -1.0 (진보) ~ 1.0 (보수)
    confidence: float

    # 편향 지표들
    loaded_words: List[str]
    neutral_alternatives: List[str]