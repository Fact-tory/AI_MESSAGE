"""
통합 컨텐츠 분석기 구현체
Content Analyzer Implementation
"""

import logging
import hashlib
from typing import List, Optional
from datetime import datetime

from ..contracts import (
    IContentAnalyzer,
    ISentimentAnalyzer,
    ICategoryClassifier,
    IKeywordExtractor,
    ISummarizer,
    IBiasDetector
)
from ..domain import (
    AnalysisRequest,
    AnalysisResult,
    BatchAnalysisRequest,
    BatchAnalysisResult
)
from .mock import (
    MockSentimentAnalyzer,
    MockCategoryClassifier,
    MockKeywordExtractor,
    MockSummarizer,
    MockBiasDetector
)

logger = logging.getLogger(__name__)


class ContentAnalyzer(IContentAnalyzer):
    """통합 컨텐츠 분석기"""

    def __init__(
        self,
        sentiment_analyzer: Optional[ISentimentAnalyzer] = None,
        category_classifier: Optional[ICategoryClassifier] = None,
        keyword_extractor: Optional[IKeywordExtractor] = None,
        summarizer: Optional[ISummarizer] = None,
        bias_detector: Optional[IBiasDetector] = None
    ):
        # Mock 구현체들을 기본값으로 사용
        self.sentiment_analyzer = sentiment_analyzer or MockSentimentAnalyzer()
        self.category_classifier = category_classifier or MockCategoryClassifier()
        self.keyword_extractor = keyword_extractor or MockKeywordExtractor()
        self.summarizer = summarizer or MockSummarizer()
        self.bias_detector = bias_detector or MockBiasDetector()

    async def analyze(self, request: AnalysisRequest) -> AnalysisResult:
        """단일 컨텐츠 분석"""

        start_time = datetime.now()
        request_id = self._generate_request_id(request)

        try:
            content = request["content"]
            analysis_types = request["analysis_types"]

            result: AnalysisResult = {
                "success": True,
                "request_id": request_id,
                "sentiment": None,
                "category": None,
                "keywords": None,
                "summary": None,
                "objectivity": None,
                "bias": None,
                "analyzed_at": datetime.now(),
                "processing_time": 0.0,
                "model_used": request.get("model_name", "mock_model"),
                "model_provider": request.get("model_provider", "mock"),
                "error": None
            }

            # 각 분석 타입별로 실행
            if "sentiment" in analysis_types:
                sentiment_data = await self.sentiment_analyzer.analyze_sentiment(content)
                result["sentiment"] = sentiment_data

            if "category" in analysis_types:
                category_data = await self.category_classifier.classify(
                    content,
                    hint=request.get("category_hint")
                )
                result["category"] = category_data

            if "keywords" in analysis_types:
                keywords_data = await self.keyword_extractor.extract_keywords(content)
                result["keywords"] = keywords_data

            if "summary" in analysis_types:
                summary_data = await self.summarizer.summarize(content)
                result["summary"] = summary_data

            if "bias" in analysis_types:
                bias_data = await self.bias_detector.detect_bias(content)
                result["bias"] = bias_data

            if "objectivity" in analysis_types:
                objectivity_data = await self.bias_detector.analyze_objectivity(content)
                result["objectivity"] = objectivity_data

            # 처리 시간 계산
            result["processing_time"] = (datetime.now() - start_time).total_seconds()

            logger.info(f"컨텐츠 분석 완료: {request_id}")
            return result

        except Exception as e:
            logger.error(f"컨텐츠 분석 실패: {request_id} - {e}")

            return {
                "success": False,
                "request_id": request_id,
                "sentiment": None,
                "category": None,
                "keywords": None,
                "summary": None,
                "objectivity": None,
                "bias": None,
                "analyzed_at": datetime.now(),
                "processing_time": (datetime.now() - start_time).total_seconds(),
                "model_used": "unknown",
                "model_provider": "unknown",
                "error": str(e)
            }

    async def analyze_batch(self, request: BatchAnalysisRequest) -> BatchAnalysisResult:
        """배치 컨텐츠 분석"""

        batch_id = self._generate_batch_id(request)
        start_time = datetime.now()

        try:
            results = []

            for content in request["contents"]:
                analysis_request: AnalysisRequest = {
                    "content": content,
                    "content_type": request["content_type"],
                    "analysis_types": request["analysis_types"],
                    "use_enhanced_analysis": True,
                    "model_provider": request.get("model_provider"),
                    "model_name": request.get("model_name"),
                    "category_hint": None,
                    "language": None
                }

                result = await self.analyze(analysis_request)
                results.append(result)

            successful_count = len([r for r in results if r["success"]])
            failed_count = len(results) - successful_count

            return {
                "success": failed_count == 0,
                "batch_id": batch_id,
                "results": results,
                "total_processed": len(results),
                "successful_analyses": successful_count,
                "failed_analyses": failed_count,
                "started_at": start_time,
                "completed_at": datetime.now(),
                "total_processing_time": (datetime.now() - start_time).total_seconds(),
                "error": None if failed_count == 0 else f"{failed_count}개 분석 실패"
            }

        except Exception as e:
            logger.error(f"배치 분석 실패: {batch_id} - {e}")

            return {
                "success": False,
                "batch_id": batch_id,
                "results": [],
                "total_processed": 0,
                "successful_analyses": 0,
                "failed_analyses": len(request["contents"]),
                "started_at": start_time,
                "completed_at": datetime.now(),
                "total_processing_time": (datetime.now() - start_time).total_seconds(),
                "error": str(e)
            }

    def get_supported_analysis_types(self) -> List[str]:
        """지원하는 분석 타입 목록"""
        return ["sentiment", "emotion", "category", "keywords", "summary", "bias", "objectivity"]

    def get_supported_content_types(self) -> List[str]:
        """지원하는 컨텐츠 타입 목록"""
        return ["news", "article", "blog", "social"]

    def _generate_request_id(self, request: AnalysisRequest) -> str:
        """요청 ID 생성"""
        content_preview = request["content"][:50]
        timestamp = datetime.now().isoformat()
        return f"req_{hashlib.md5(f'{content_preview}_{timestamp}'.encode()).hexdigest()[:8]}"

    def _generate_batch_id(self, request: BatchAnalysisRequest) -> str:
        """배치 ID 생성"""
        content_count = len(request["contents"])
        timestamp = datetime.now().isoformat()
        return f"batch_{hashlib.md5(f'{content_count}_{timestamp}'.encode()).hexdigest()[:8]}"