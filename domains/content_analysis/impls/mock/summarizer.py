"""
Mock 요약기
Mock Summarizer
"""

import re
from typing import Dict, List, Any
from ...contracts.summarizer import ISummarizer


class MockSummarizer(ISummarizer):
    """Mock 요약기"""

    async def summarize(self, content: str, max_length: int = 100, **kwargs) -> Dict[str, Any]:
        """텍스트 요약 실행"""

        # 간단한 첫 문장들을 이용한 요약
        sentences = re.split(r'[.!?]\s+', content)
        summary_sentences = sentences[:2]  # 첫 두 문장
        summary = '. '.join(summary_sentences)

        if len(summary) > max_length:
            summary = summary[:max_length] + "..."

        return {
            "summary": summary,
            "summary_type": "extractive",
            "compression_ratio": len(summary) / len(content) if content else 0.0,
            "key_sentences": summary_sentences,
            "key_points": ["주요 포인트 1", "주요 포인트 2"]
        }

    async def extract_key_sentences(self, content: str, top_k: int = 3, **kwargs) -> List[str]:
        """핵심 문장 추출"""

        sentences = re.split(r'[.!?]\s+', content)
        return sentences[:top_k]

    def get_summary_types(self) -> List[str]:
        """지원하는 요약 타입 목록"""
        return ["extractive", "abstractive"]