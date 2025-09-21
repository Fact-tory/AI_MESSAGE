"""
요약기 인터페이스
Summarizer Interface
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any


class ISummarizer(ABC):
    """요약기 인터페이스"""

    @abstractmethod
    async def summarize(self, content: str, max_length: int = 100, **kwargs) -> Dict[str, Any]:
        """텍스트 요약 실행"""
        pass

    @abstractmethod
    async def extract_key_sentences(self, content: str, top_k: int = 3, **kwargs) -> List[str]:
        """핵심 문장 추출"""
        pass

    @abstractmethod
    def get_summary_types(self) -> List[str]:
        """지원하는 요약 타입 목록"""
        pass