"""
컨텐츠 분석 도메인 컨트롤러
Content Analysis Domain Controllers

컨텐츠 분석 도메인의 외부 인터페이스 제공
"""

import logging
from typing import Dict, Any, Optional, List

from .services import ContentAnalysisService, AnalysisAggregationService
from .impls import ContentAnalyzer
from .domain import AnalysisRequest, BatchAnalysisRequest
from .config import get_content_analysis_domain_config

logger = logging.getLogger(__name__)


class ContentAnalysisController:
    """컨텐츠 분석 도메인 컨트롤러"""

    def __init__(self):
        self.config = get_content_analysis_domain_config()

        # 분석기 초기화
        self.analyzer = ContentAnalyzer()

        # 서비스 초기화
        self.analysis_service = ContentAnalysisService(
            sentiment_analyzer=self.analyzer.sentiment_analyzer,
            category_classifier=self.analyzer.category_classifier,
            keyword_extractor=self.analyzer.keyword_extractor,
            summarizer=self.analyzer.summarizer,
            bias_detector=self.analyzer.bias_detector,
            repository=None,  # 향후 구현
            cache=None,  # 향후 구현
            metrics_collector=None  # 향후 구현
        )

        self.aggregation_service = AnalysisAggregationService()

    async def analyze_content(
        self,
        content: str,
        content_type: str = "news",
        analysis_types: Optional[List[str]] = None,
        model_provider: Optional[str] = None,
        model_name: Optional[str] = None,
        category_hint: Optional[str] = None,
        language: Optional[str] = None
    ) -> Dict[str, Any]:
        """단일 컨텐츠 분석"""

        try:
            # 분석 요청 생성
            request: AnalysisRequest = {
                "content": content,
                "content_type": content_type,
                "analysis_types": analysis_types or self.config.analysis.default_analysis_types,
                "use_enhanced_analysis": True,
                "model_provider": model_provider or self.config.analysis.sentiment.model_config.provider,
                "model_name": model_name or self.config.analysis.sentiment.model_config.model_name,
                "category_hint": category_hint,
                "language": language
            }

            # 분석 실행
            result = await self.analysis_service.analyze(request)

            return {
                "success": result["success"],
                "request_id": result["request_id"],
                "analysis": result,
                "processing_time": result["processing_time"],
                "error": result["error"]
            }

        except Exception as e:
            logger.error(f"컨텐츠 분석 실패: {e}")

            return {
                "success": False,
                "request_id": "",
                "analysis": None,
                "processing_time": 0.0,
                "error": str(e)
            }

    async def analyze_batch(
        self,
        contents: List[str],
        content_type: str = "news",
        analysis_types: Optional[List[str]] = None,
        batch_size: int = 10,
        parallel_processing: bool = True,
        model_provider: Optional[str] = None,
        model_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """배치 컨텐츠 분석"""

        try:
            # 배치 요청 생성
            request: BatchAnalysisRequest = {
                "contents": contents,
                "content_type": content_type,
                "analysis_types": analysis_types or self.config.analysis.default_analysis_types,
                "batch_size": min(batch_size, self.config.analysis.max_batch_size),
                "parallel_processing": parallel_processing,
                "model_provider": model_provider,
                "model_name": model_name
            }

            # 배치 분석 실행
            result = await self.analysis_service.analyze_batch(request)

            return {
                "success": result["success"],
                "batch_id": result["batch_id"],
                "results": result["results"],
                "total_processed": result["total_processed"],
                "successful_analyses": result["successful_analyses"],
                "failed_analyses": result["failed_analyses"],
                "total_processing_time": result["total_processing_time"],
                "error": result["error"]
            }

        except Exception as e:
            logger.error(f"배치 분석 실패: {e}")

            return {
                "success": False,
                "batch_id": "",
                "results": [],
                "total_processed": 0,
                "successful_analyses": 0,
                "failed_analyses": len(contents),
                "total_processing_time": 0.0,
                "error": str(e)
            }

    async def analyze_news(
        self,
        title: str,
        content: str,
        category_hint: Optional[str] = None,
        analysis_types: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """뉴스 분석 (기존 API 호환성)"""

        # 제목과 내용을 결합
        full_content = f"{title}\n\n{content}"

        return await self.analyze_content(
            content=full_content,
            content_type="news",
            analysis_types=analysis_types or ["category", "sentiment", "keywords"],
            category_hint=category_hint
        )

    async def get_analysis_trends(self, analysis_results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """분석 결과들에서 트렌드 추출"""

        try:
            # AnalysisResult 형식으로 변환
            converted_results = []
            for result in analysis_results:
                if isinstance(result, dict) and "analysis" in result:
                    converted_results.append(result["analysis"])
                else:
                    converted_results.append(result)

            # 트렌드 분석 실행
            trends = await self.aggregation_service.analyze_trends(converted_results)

            return {
                "success": True,
                "trends": trends,
                "error": None
            }

        except Exception as e:
            logger.error(f"트렌드 분석 실패: {e}")

            return {
                "success": False,
                "trends": None,
                "error": str(e)
            }

    def get_supported_analysis_types(self) -> List[str]:
        """지원하는 분석 타입 목록"""
        return self.analyzer.get_supported_analysis_types()

    def get_supported_content_types(self) -> List[str]:
        """지원하는 컨텐츠 타입 목록"""
        return self.analyzer.get_supported_content_types()

    def get_available_categories(self) -> List[str]:
        """사용 가능한 카테고리 목록"""
        return self.analyzer.category_classifier.get_available_categories()

    def get_analysis_config(self) -> Dict[str, Any]:
        """분석 설정 정보"""
        return {
            "default_analysis_types": self.config.analysis.default_analysis_types,
            "max_batch_size": self.config.analysis.max_batch_size,
            "enable_cache": self.config.analysis.enable_cache,
            "cache_ttl": self.config.analysis.cache_ttl,
            "max_content_length": self.config.analysis.max_content_length,
            "min_content_length": self.config.analysis.min_content_length
        }


class SentimentAnalysisController:
    """감성 분석 전용 컨트롤러"""

    def __init__(self):
        self.controller = ContentAnalysisController()

    async def analyze_sentiment(
        self,
        content: str,
        include_emotions: bool = True
    ) -> Dict[str, Any]:
        """감성 분석 실행"""

        analysis_types = ["sentiment"]
        if include_emotions:
            analysis_types.append("emotion")

        result = await self.controller.analyze_content(
            content=content,
            analysis_types=analysis_types
        )

        if result["success"]:
            analysis = result["analysis"]
            return {
                "success": True,
                "sentiment": analysis.get("sentiment"),
                "emotions": analysis.get("emotions"),
                "processing_time": result["processing_time"],
                "error": None
            }
        else:
            return result

    def get_sentiment_labels(self) -> List[str]:
        """감성 라벨 목록"""
        return self.controller.analyzer.sentiment_analyzer.get_sentiment_labels()


class CategoryClassificationController:
    """카테고리 분류 전용 컨트롤러"""

    def __init__(self):
        self.controller = ContentAnalysisController()

    async def classify_content(
        self,
        content: str,
        category_hint: Optional[str] = None,
        suggest_alternatives: bool = False
    ) -> Dict[str, Any]:
        """카테고리 분류 실행"""

        result = await self.controller.analyze_content(
            content=content,
            analysis_types=["category"],
            category_hint=category_hint
        )

        if result["success"]:
            analysis = result["analysis"]
            response = {
                "success": True,
                "category": analysis.get("category"),
                "processing_time": result["processing_time"],
                "error": None
            }

            # 대안 카테고리 제안
            if suggest_alternatives:
                suggestions = await self.controller.analyzer.category_classifier.suggest_categories(content)
                response["suggestions"] = suggestions

            return response
        else:
            return result

    def get_available_categories(self) -> List[str]:
        """사용 가능한 카테고리 목록"""
        return self.controller.get_available_categories()


class KeywordExtractionController:
    """키워드 추출 전용 컨트롤러"""

    def __init__(self):
        self.controller = ContentAnalysisController()

    async def extract_keywords(
        self,
        content: str,
        max_keywords: int = 10,
        include_entities: bool = True
    ) -> Dict[str, Any]:
        """키워드 추출 실행"""

        analysis_types = ["keywords"]

        result = await self.controller.analyze_content(
            content=content,
            analysis_types=analysis_types
        )

        if result["success"]:
            analysis = result["analysis"]
            response = {
                "success": True,
                "keywords": analysis.get("keywords", [])[:max_keywords],
                "processing_time": result["processing_time"],
                "error": None
            }

            # 개체명 추출 추가
            if include_entities:
                entities = await self.controller.analyzer.keyword_extractor.extract_entities(content)
                response["entities"] = entities

            return response
        else:
            return result

    def get_supported_keyword_types(self) -> List[str]:
        """지원하는 키워드 타입 목록"""
        return self.controller.analyzer.keyword_extractor.get_supported_keyword_types()