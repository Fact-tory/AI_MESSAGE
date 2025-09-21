#!/usr/bin/env python3
"""
카테고리 정보 모델
Category Information Model
"""

from typing import TypedDict


class CategoryInfo(TypedDict):
    """카테고리 정보 모델"""

    category: str  # 분류된 카테고리
    confidence: float  # 신뢰도 (0.0-1.0)