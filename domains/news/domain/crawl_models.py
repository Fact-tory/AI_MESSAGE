"""
뉴스 크롤링 모델
News Crawling Models
"""

from typing import Optional, List, Dict, Any, Literal
from .article import NewsArticle


class NewsCrawlRequest(dict):
    """뉴스 크롤링 요청"""

    url: str
    crawler_type: Literal["naver_news", "naver_search", "naver_media"]
    options: Optional[Dict[str, Any]]

    # 크롤링 설정
    max_articles: Optional[int]
    include_content: bool
    include_comments: bool


class NewsCrawlResult(dict):
    """뉴스 크롤링 결과"""

    success: bool
    request: NewsCrawlRequest
    articles: List[NewsArticle]

    # 결과 메타데이터
    total_found: int
    total_crawled: int
    processing_time: float
    error: Optional[str]