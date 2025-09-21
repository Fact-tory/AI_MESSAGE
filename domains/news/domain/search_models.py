"""
뉴스 검색 모델
News Search Models
"""

from typing import Optional, List, Literal
from datetime import datetime
from .article import NewsArticle


class NewsSearchQuery(dict):
    """뉴스 검색 쿼리"""

    keyword: str
    date_from: Optional[datetime]
    date_to: Optional[datetime]
    category: Optional[str]
    outlet: Optional[str]
    sort_by: Literal["relevance", "date", "popularity"]
    limit: int


class NewsSearchResult(dict):
    """뉴스 검색 결과"""

    query: NewsSearchQuery
    articles: List[NewsArticle]
    total_count: int
    has_more: bool
    next_page_token: Optional[str]