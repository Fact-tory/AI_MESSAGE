#!/usr/bin/env python3
"""
감성 분석 정보 모델
Sentiment Analysis Information Model
"""

from typing import TypedDict


class SentimentInfo(TypedDict):
    """감성 분석 정보 모델"""

    sentiment: str  # 감성 (긍정/부정/중립)
    confidence: float  # 신뢰도 (0.0-1.0)