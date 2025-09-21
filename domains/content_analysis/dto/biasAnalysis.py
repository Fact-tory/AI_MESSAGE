#!/usr/bin/env python3
"""
편향성 분석 정보 모델
Bias Analysis Information Model
"""

from typing import TypedDict


class BiasAnalysis(TypedDict):
    """편향성 분석 정보 모델"""

    politicalBias: str  # 정치적 편향성 (보수/진보/중립)
    biasScore: float  # 편향성 점수 (-1.0~1.0)
    objectivityScore: float  # 객관성 점수 (0.0-1.0)
    factualContentRatio: float  # 사실적 내용 비율 (0.0-1.0)