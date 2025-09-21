#!/usr/bin/env python3
"""
요약 정보 모델
Summary Information Model
"""

from typing import TypedDict


class SummaryInfo(TypedDict):
    """요약 정보 모델"""

    summary: str  # 요약 내용
    contentType: str  # 내용 유형 (사실/추론/의견)