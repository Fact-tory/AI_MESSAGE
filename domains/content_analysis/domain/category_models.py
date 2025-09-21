"""
카테고리 분류 모델
Category Classification Models
"""

from typing import Optional, List, Dict, Literal


class CategoryResult(dict):
    """카테고리 분류 결과"""

    category: str
    confidence: float
    subcategory: Optional[str]

    # 후보 카테고리들
    candidates: Optional[List[Dict[str, float]]]


class Keyword(dict):
    """키워드 추출 결과"""

    term: str
    importance: float
    type: Literal["entity", "concept", "action", "compound"]
    context: str

    # 추가 메타데이터
    frequency: Optional[int]
    position: Optional[int]