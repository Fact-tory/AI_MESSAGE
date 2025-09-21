"""
Mock 키워드 추출기
Mock Keyword Extractor
"""

import re
from typing import Dict, List, Any
from ...contracts.keyword_extractor import IKeywordExtractor


class MockKeywordExtractor(IKeywordExtractor):
    """Mock 키워드 추출기"""

    async def extract_keywords(self, content: str, max_keywords: int = 10, **kwargs) -> List[Dict[str, Any]]:
        """키워드 추출 실행"""

        # 간단한 빈도 기반 키워드 추출
        words = re.findall(r'\b\w+\b', content)
        word_freq = {}

        for word in words:
            if len(word) > 1:  # 한 글자 단어 제외
                word_freq[word] = word_freq.get(word, 0) + 1

        # 상위 키워드 선택
        top_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)[:max_keywords]

        keywords = []
        for i, (word, freq) in enumerate(top_words):
            keyword = {
                "term": word,
                "importance": max(0.9 - i * 0.1, 0.1),
                "type": "entity" if i % 2 == 0 else "concept",
                "context": f"{word} 관련 컨텍스트"
            }
            keywords.append(keyword)

        return keywords

    async def extract_entities(self, content: str, **kwargs) -> List[Dict[str, Any]]:
        """개체명 추출 실행"""

        # 간단한 패턴 기반 개체명 추출
        entities = []

        # 인명 패턴 (가정)
        names = re.findall(r'[가-힣]{2,4}(?=\s*(?:씨|님|기자|대표|교수|의원))', content)
        for name in set(names):
            entities.append({
                "term": name,
                "importance": 0.8,
                "type": "entity",
                "context": "인명"
            })

        return entities

    def get_supported_keyword_types(self) -> List[str]:
        """지원하는 키워드 타입 목록"""
        return ["entity", "concept", "action", "compound"]