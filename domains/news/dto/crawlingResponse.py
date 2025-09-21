#!/usr/bin/env python3
"""
크롤링 응답 모델
Crawling Response Model
"""

from typing import Dict, Any, Optional, TypedDict


class CrawlingResponse(TypedDict):
    """크롤링 응답 모델"""

    success: bool  # 성공 여부
    messageId: str  # 메시지 ID
    requestType: str  # 요청 타입
    timestamp: str  # 처리 시간
    data: Optional[Dict[str, Any]]  # 크롤링 결과 데이터
    error: Optional[str]  # 오류 메시지