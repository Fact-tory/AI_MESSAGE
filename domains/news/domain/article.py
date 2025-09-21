"""
뉴스 기사 모델
News Article Model
"""

from typing import Optional
from datetime import datetime


class NewsArticle(dict):
    """뉴스 기사 모델"""

    # 기본 정보
    title: str
    content: str
    url: str

    # 메타데이터
    outlet: Optional[str]  # 언론사
    author: Optional[str]  # 기자
    published_at: Optional[datetime]
    category: Optional[str]

    # 크롤링 정보
    crawled_at: Optional[datetime]
    source_type: Optional[str]  # naver_news, naver_search, etc.