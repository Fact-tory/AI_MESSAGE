#!/usr/bin/env python3
"""
뉴스 분석 응답 모델
News Analysis Response Model
"""

from typing import List, Optional, TypedDict

from .keywordInfo import KeywordInfo
from .categoryInfo import CategoryInfo
from .sentimentInfo import SentimentInfo
from .biasAnalysis import BiasAnalysis
from .summaryInfo import SummaryInfo


class NewsAnalysisResponse(TypedDict):
    """뉴스 분석 응답 모델"""

    success: bool  # 성공 여부
    analysisId: str  # 분석 ID
    timestamp: str  # 분석 시간
    processingTime: float  # 처리 시간 (초)

    # 분석 결과
    category: Optional[CategoryInfo]  # 카테고리 분석 결과
    sentiment: Optional[SentimentInfo]  # 감성 분석 결과
    biasAnalysis: Optional[BiasAnalysis]  # 편향성 분석 결과
    keywords: Optional[List[KeywordInfo]]  # 키워드 추출 결과
    summary: Optional[SummaryInfo]  # 요약 생성 결과

    # 메타데이터
    error: Optional[str]  # 오류 메시지