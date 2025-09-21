#!/usr/bin/env python3
"""
크롤링 요청 모델
Crawling Request Model
"""

from typing import Dict, Any, Optional, TypedDict


class CrawlingRequest(TypedDict):
    """크롤링 요청 모델"""

    requestType: str  # 크롤링 요청 타입
    parameters: Dict[str, Any]  # 크롤링 파라미터
    messageId: Optional[str]  # 메시지 ID