"""
뉴스 분석 결과 모델 - Pydantic 기반 데이터 모델
News Analysis Result Models - Pydantic-based Data Models

크롤러 시스템에서 뉴스 분석 결과를 구조화하기 위한 데이터 모델들
Data models for structuring news analysis results in crawler system
"""

from typing import List, Optional, Dict, Any, Literal, TypedDict
from datetime import datetime
import uuid


class EmotionScores(TypedDict):
    """감정 점수 모델 - 4가지 기본 감정의 점수"""

    joy: float  # 기쁨 점수 (0-1)
    trust: float  # 신뢰 점수 (0-1)
    surprise: float  # 놀람 점수 (0-1)
    anger: float  # 분노 점수 (0-1)


class CategoryAlternative(TypedDict):
    """카테고리 대안 모델 - 다른 가능한 카테고리와 점수"""

    category: str  # 카테고리명
    score: float  # 신뢰도 점수 (0-1)


class CategoryResult(TypedDict):
    """카테고리 분석 결과 모델"""

    predicted: str  # 예측된 주 카테고리
    confidence: float  # 신뢰도 (0-1)
    alternatives: List[CategoryAlternative]  # 대안 카테고리들
    source: Literal["crawler", "llm", "slm", "fused", "ensemble"]  # 분석 소스


class SentimentResult(TypedDict):
    """감성 분석 결과 모델"""

    label: Literal["POSITIVE", "NEGATIVE", "NEUTRAL"]  # 감성 라벨
    score: float  # 감성 점수 (0-1)
    emotions: EmotionScores  # 세부 감정 점수들


class KeywordItem(TypedDict):
    """키워드 아이템 모델"""

    term: str  # 키워드 용어
    score: float  # 중요도 점수 (0-1)
    type: Literal["compound", "concept", "entity", "action"]  # 키워드 타입


class AnalysisBlock(TypedDict):
    """분석 블록 모델 - 카테고리, 감성, 키워드 분석 결과를 포함"""

    category: CategoryResult  # 카테고리 분석 결과
    sentiment: SentimentResult  # 감성 분석 결과
    keywords: List[KeywordItem]  # 키워드 분석 결과


class NewsAnalysisResult(TypedDict):
    """뉴스 분석 최종 결과 모델 - 간소화된 버전"""

    # 핵심 분석 결과만 포함
    category: str  # 뉴스 카테고리
    sentiment: str  # 감성 분석 결과
    keywords: List[Dict[str, Any]]  # 키워드 목록
    summary: str  # 뉴스 요약
    bias_analysis: Dict[str, Any]  # 편향성 분석 결과


class AnalysisQualityMetrics(TypedDict):
    """분석 품질 지표 모델"""

    category_confidence: float  # 카테고리 신뢰도 (0-1)
    sentiment_confidence: float  # 감성 신뢰도 (0-1)
    keyword_coverage: float  # 키워드 커버리지 (0-1)
    overall_quality: float  # 전체 품질 점수 (0-1)


def calculate_quality_metrics(analysis: AnalysisBlock) -> AnalysisQualityMetrics:
    """분석 블록에서 품질 지표 계산"""
    cat_conf = max(0.0, min(1.0, analysis["category"]["confidence"]))
    sent_conf = max(0.0, min(1.0, analysis["sentiment"]["score"]))
    kw_cov = min(1.0, len(analysis["keywords"]) / 6.0)
    overall = round(0.5 * cat_conf + 0.4 * sent_conf + 0.1 * kw_cov, 3)

    return AnalysisQualityMetrics(
        category_confidence=cat_conf,
        sentiment_confidence=sent_conf,
        keyword_coverage=kw_cov,
        overall_quality=overall,
    )


class CrawlerAnalysisRequest(TypedDict):
    """크롤러 분석 요청 모델"""

    text: str  # 분석할 텍스트
    crawled_category: Optional[str]  # 크롤러 카테고리 힌트
    url: Optional[str]  # 원본 URL
    title: Optional[str]  # 기사 제목
    outlet: Optional[str]  # 언론사
    published_at: Optional[datetime]  # 발행 시각

    # 분석 옵션
    use_primary_model: bool  # 프라이머리 모델 사용 여부
    use_secondary_model: bool  # 세컨더리 모델 사용 여부
    use_slm_model: bool  # SLM 모델 사용 여부
    enable_fusion: bool  # 결과 융합 사용 여부


class CrawlerAnalysisResponse(TypedDict):
    """크롤러 분석 응답 모델 - 간소화된 버전"""

    success: bool  # 분석 성공 여부
    result: Optional[NewsAnalysisResult]  # 분석 결과
    error: Optional[str]  # 오류 메시지
