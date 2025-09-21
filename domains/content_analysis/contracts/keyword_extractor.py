"""
키워드 추출기 인터페이스
Keyword Extractor Interface
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any


class IKeywordExtractor(ABC):
    """키워드 추출기 인터페이스"""

    @abstractmethod
    async def extract_keywords(self, content: str, max_keywords: int = 10, **kwargs) -> List[Dict[str, Any]]:
        """키워드 추출 실행"""
        pass

    @abstractmethod
    async def extract_entities(self, content: str, **kwargs) -> List[Dict[str, Any]]:
        """개체명 추출 실행"""
        pass

    @abstractmethod
    def get_supported_keyword_types(self) -> List[str]:
        """지원하는 키워드 타입 목록"""
        pass