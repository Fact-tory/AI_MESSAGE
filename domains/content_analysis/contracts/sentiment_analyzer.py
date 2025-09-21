"""
감성 분석기 인터페이스
Sentiment Analyzer Interface
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any


class ISentimentAnalyzer(ABC):
    """감성 분석기 인터페이스"""

    @abstractmethod
    async def analyze_sentiment(self, content: str, **kwargs) -> Dict[str, Any]:
        """감성 분석 실행"""
        pass

    @abstractmethod
    async def analyze_emotions(self, content: str, **kwargs) -> Dict[str, Any]:
        """감정 분석 실행"""
        pass

    @abstractmethod
    def get_sentiment_labels(self) -> List[str]:
        """감성 라벨 목록"""
        pass