"""
카테고리 분류기 인터페이스
Category Classifier Interface
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional


class ICategoryClassifier(ABC):
    """카테고리 분류기 인터페이스"""

    @abstractmethod
    async def classify(self, content: str, hint: Optional[str] = None, **kwargs) -> Dict[str, Any]:
        """카테고리 분류 실행"""
        pass

    @abstractmethod
    def get_available_categories(self) -> List[str]:
        """사용 가능한 카테고리 목록"""
        pass

    @abstractmethod
    async def suggest_categories(self, content: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """카테고리 후보 제안"""
        pass