"""
Mock 카테고리 분류기
Mock Category Classifier
"""

from typing import Dict, List, Any, Optional
from ...contracts.category_classifier import ICategoryClassifier


class MockCategoryClassifier(ICategoryClassifier):
    """Mock 카테고리 분류기"""

    async def classify(self, content: str, hint: Optional[str] = None, **kwargs) -> Dict[str, Any]:
        """카테고리 분류 실행"""

        # 키워드 기반 간단한 분류
        categories_keywords = {
            "정치": ["정치", "국회", "정부", "대통령", "장관", "의원"],
            "경제": ["경제", "기업", "주식", "금융", "투자", "시장"],
            "IT": ["IT", "기술", "소프트웨어", "AI", "인공지능", "컴퓨터"],
            "스포츠": ["스포츠", "축구", "야구", "농구", "경기", "선수"],
            "연예": ["연예", "가수", "배우", "드라마", "영화", "공연"]
        }

        best_category = "기타"
        best_score = 0.3

        for category, keywords in categories_keywords.items():
            score = sum(1 for keyword in keywords if keyword in content)
            if score > best_score:
                best_category = category
                best_score = min(score * 0.2 + 0.3, 1.0)

        # 힌트가 있으면 우선적으로 고려
        if hint and hint in categories_keywords:
            best_category = hint
            best_score = min(best_score + 0.2, 1.0)

        return {
            "category": best_category,
            "confidence": best_score,
            "subcategory": None,
            "candidates": None
        }

    def get_available_categories(self) -> List[str]:
        """사용 가능한 카테고리 목록"""
        return ["정치", "경제", "사회", "문화", "스포츠", "IT", "과학", "국제", "연예", "기타"]

    async def suggest_categories(self, content: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """카테고리 후보 제안"""

        categories = self.get_available_categories()
        suggestions = []

        for category in categories[:top_k]:
            result = await self.classify(content, hint=category)
            suggestions.append({
                "category": category,
                "confidence": result["confidence"]
            })

        return sorted(suggestions, key=lambda x: x["confidence"], reverse=True)