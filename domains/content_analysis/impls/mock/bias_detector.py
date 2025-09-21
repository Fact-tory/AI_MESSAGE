"""
Mock 편향성 탐지기
Mock Bias Detector
"""

import re
from typing import Dict, List, Any
from ...contracts.bias_detector import IBiasDetector


class MockBiasDetector(IBiasDetector):
    """Mock 편향성 탐지기"""

    async def detect_bias(self, content: str, **kwargs) -> Dict[str, Any]:
        """편향성 탐지 실행"""

        # 간단한 키워드 기반 편향성 분석
        progressive_words = ["진보", "개혁", "변화", "혁신"]
        conservative_words = ["보수", "전통", "안정", "질서"]

        progressive_count = sum(1 for word in progressive_words if word in content)
        conservative_count = sum(1 for word in conservative_words if word in content)

        if progressive_count > conservative_count:
            political_bias = "progressive"
            bias_score = -0.3 - (progressive_count - conservative_count) * 0.1
        elif conservative_count > progressive_count:
            political_bias = "conservative"
            bias_score = 0.3 + (conservative_count - progressive_count) * 0.1
        else:
            political_bias = "neutral"
            bias_score = 0.0

        return {
            "political_bias": political_bias,
            "bias_score": max(-1.0, min(1.0, bias_score)),
            "confidence": 0.7,
            "loaded_words": [],
            "neutral_alternatives": []
        }

    async def analyze_objectivity(self, content: str, **kwargs) -> Dict[str, Any]:
        """객관성 분석 실행"""

        # 문장 유형 기반 간단한 객관성 분석
        sentences = re.split(r'[.!?]\s+', content)
        factual_indicators = ["~이다", "~했다", "~된다", "~라고", "발표", "보고"]
        opinion_indicators = ["~것 같다", "~라고 생각", "~해야", "~겠다"]

        factual_count = 0
        opinion_count = 0

        for sentence in sentences:
            if any(indicator in sentence for indicator in factual_indicators):
                factual_count += 1
            elif any(indicator in sentence for indicator in opinion_indicators):
                opinion_count += 1

        total_statements = factual_count + opinion_count
        if total_statements > 0:
            factual_ratio = factual_count / total_statements
            objectivity_score = factual_ratio
            subjectivity_score = 1.0 - objectivity_score
        else:
            factual_ratio = 0.5
            objectivity_score = 0.5
            subjectivity_score = 0.5

        return {
            "objectivity_score": objectivity_score,
            "subjectivity_score": subjectivity_score,
            "factual_statements": factual_count,
            "opinion_statements": opinion_count,
            "factual_ratio": factual_ratio
        }

    def get_bias_indicators(self) -> List[str]:
        """편향성 지표 목록"""
        return [
            "loaded_words", "emotional_language", "one_sided_perspective",
            "unbalanced_sources", "cherry_picking"
        ]