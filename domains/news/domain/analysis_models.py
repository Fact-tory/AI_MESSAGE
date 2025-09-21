"""
뉴스 분석 모델
News Analysis Models
"""

from typing import Optional, List, Literal
from datetime import datetime
from .article import NewsArticle
from .component_models import NewsKeyword, NewsSentiment, NewsBiasAnalysis


class NewsAnalysisRequest(dict):
    """뉴스 분석 요청"""

    article: NewsArticle
    analysis_types: List[Literal["category", "sentiment", "keywords", "summary", "bias"]]

    # 분석 옵션
    use_enhanced_analysis: bool
    category_hint: Optional[str]


class NewsAnalysisResult(dict):
    """뉴스 분석 결과"""

    success: bool
    article_id: str

    # 분석 결과들
    category: Optional[str]
    sentiment: Optional[NewsSentiment]
    keywords: Optional[List[NewsKeyword]]
    summary: Optional[str]
    bias_analysis: Optional[NewsBiasAnalysis]

    # 메타데이터
    analyzed_at: datetime
    processing_time: float
    model_used: str
    error: Optional[str]