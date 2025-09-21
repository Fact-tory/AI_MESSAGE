#!/usr/bin/env python3
"""
키워드 정보 모델
Keyword Information Model
"""

from typing import TypedDict


class KeywordInfo(TypedDict):
    """키워드 정보 모델"""

    term: str  # 키워드
    importance: float  # 중요도 (0.0 이상)
    sentence: str  # 키워드가 포함된 문장