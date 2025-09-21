"""
요약 모델
Summary Models
"""

from typing import List, Literal


class SummaryResult(dict):
    """요약 결과"""

    summary: str
    summary_type: Literal["extractive", "abstractive"]
    compression_ratio: float

    # 핵심 문장들
    key_sentences: List[str]
    key_points: List[str]