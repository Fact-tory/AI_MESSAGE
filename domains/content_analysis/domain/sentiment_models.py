"""
감성 분석 모델
Sentiment Analysis Models
"""

from typing import Optional, Literal


class EmotionScore(dict):
    """감정 점수"""

    joy: float
    sadness: float
    anger: float
    fear: float
    surprise: float
    disgust: float
    trust: float
    anticipation: float


class SentimentResult(dict):
    """감성 분석 결과"""

    label: Literal["POSITIVE", "NEGATIVE", "NEUTRAL"]
    score: float
    confidence: float

    # 세부 감정 분석
    emotions: Optional[EmotionScore]