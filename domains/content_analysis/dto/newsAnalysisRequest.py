#!/usr/bin/env python3
"""
뉴스 분석 요청 모델
News Analysis Request Model
"""

from typing import Optional, TypedDict
from datetime import datetime


class NewsAnalysisRequest(TypedDict):
    """뉴스 분석 요청 모델"""

    title: str  # 뉴스 제목 (1-500자)
    content: str  # 뉴스 본문 (10자 이상)
    url: Optional[str]  # 뉴스 URL
    publishedAt: Optional[str]  # 발행 시간 (ISO 8601 형식)
    outlet: Optional[str]  # 언론사명
    author: Optional[str]  # 기자명
    category: Optional[str]  # 사전 분류된 카테고리


def validate_published_at(published_at: Optional[str]) -> bool:
    """발행 시간 유효성 검증"""
    if published_at is not None:
        try:
            datetime.fromisoformat(published_at.replace("Z", "+00:00"))
            return True
        except ValueError:
            return False
    return True