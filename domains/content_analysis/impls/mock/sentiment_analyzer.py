"""
Mock 감성 분석기
Mock Sentiment Analyzer
"""

from typing import Dict, List, Any
from ...contracts.sentiment_analyzer import ISentimentAnalyzer


class MockSentimentAnalyzer(ISentimentAnalyzer):
    """Mock 감성 분석기 - 테스트 및 개발용"""

    async def analyze_sentiment(self, content: str, **kwargs) -> Dict[str, Any]:
        """감성 분석 실행"""

        # 간단한 키워드 기반 감성 분석
        positive_words = ["좋은", "훌륭한", "성공", "긍정", "성장", "발전"]
        negative_words = ["나쁜", "실패", "문제", "위험", "감소", "하락"]

        positive_count = sum(1 for word in positive_words if word in content)
        negative_count = sum(1 for word in negative_words if word in content)

        if positive_count > negative_count:
            label = "POSITIVE"
            score = min(0.6 + (positive_count - negative_count) * 0.1, 1.0)
        elif negative_count > positive_count:
            label = "NEGATIVE"
            score = min(0.6 + (negative_count - positive_count) * 0.1, 1.0)
        else:
            label = "NEUTRAL"
            score = 0.5

        return {
            "label": label,
            "score": score,
            "confidence": 0.8
        }

    async def analyze_emotions(self, content: str, **kwargs) -> Dict[str, Any]:
        """감정 분석 실행"""

        # 간단한 감정 점수 생성
        emotions = {
            "joy": 0.3,
            "sadness": 0.2,
            "anger": 0.1,
            "fear": 0.1,
            "surprise": 0.1,
            "disgust": 0.1,
            "trust": 0.1,
            "anticipation": 0.1
        }

        return emotions

    def get_sentiment_labels(self) -> List[str]:
        """감성 라벨 목록"""
        return ["POSITIVE", "NEGATIVE", "NEUTRAL"]