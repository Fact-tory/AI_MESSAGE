"""
분석 파사드
Analysis Facade

뉴스 분석 관련 복잡한 작업을 단순한 인터페이스로 제공
"""

import logging
from typing import Dict, Any, Optional

from domains.content_analysis.llm_news_analyzer import LLMNewsAnalyzer
from shared.models.news_analysis_models import (
    CrawlerAnalysisRequest,
    CrawlerAnalysisResponse,
    NewsAnalysisResult
)

logger = logging.getLogger(__name__)


class AnalysisFacade:
    """분석 파사드 - 뉴스 분석 작업을 단순한 인터페이스로 제공"""

    def __init__(self):
        self.analyzer = LLMNewsAnalyzer()

    async def analyze_news(
        self,
        title: str,
        content: str,
        url: Optional[str] = None,
        outlet: Optional[str] = None
    ) -> CrawlerAnalysisResponse:
        """뉴스 분석 - 단순한 인터페이스"""
        try:
            # 분석 요청 생성
            request = CrawlerAnalysisRequest(
                text=f"{title}\n\n{content}",
                url=url,
                title=title,
                outlet=outlet,
                crawled_category=None,
                published_at=None,
                use_primary_model=True,
                use_secondary_model=True,
                use_slm_model=False,
                enable_fusion=True
            )

            # 분석 실행
            result = await self.analyzer.analyze_crawled_news(dict(request))

            logger.info(f"뉴스 분석 완료: {title[:50]}...")
            return CrawlerAnalysisResponse(
                success=True,
                result=result,
                error=None
            )

        except Exception as e:
            logger.error(f"뉴스 분석 실패: {title[:50]}... - {e}")
            return CrawlerAnalysisResponse(
                success=False,
                result=None,
                error=str(e)
            )

    async def analyze_batch(self, news_items: list[Dict[str, Any]]) -> list[CrawlerAnalysisResponse]:
        """배치 분석"""
        results = []
        for item in news_items:
            result = await self.analyze_news(
                title=item.get("title", ""),
                content=item.get("content", ""),
                url=item.get("url"),
                outlet=item.get("outlet")
            )
            results.append(result)
        return results

    async def get_health_status(self) -> Dict[str, Any]:
        """분석 서비스 상태 확인"""
        try:
            # 간단한 테스트 분석
            test_result = await self.analyze_news(
                title="테스트 뉴스",
                content="이것은 테스트 내용입니다."
            )

            return {
                "status": "healthy" if test_result["success"] else "unhealthy",
                "models_available": ["gemini-2.5-flash", "gemini-2.0-flash"],
                "last_check": "now"
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e),
                "last_check": "now"
            }