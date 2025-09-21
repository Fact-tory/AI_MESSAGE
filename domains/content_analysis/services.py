"""
컨텐츠 분석 도메인 서비스
Content Analysis Domain Services

컨텐츠 분석 도메인의 비즈니스 로직을 담당하는 서비스들
"""

import logging
import hashlib
import asyncio
from typing import List, Optional, Dict, Any
from datetime import datetime

from .contracts import (
    IContentAnalyzer,
    ISentimentAnalyzer,
    ICategoryClassifier,
    IKeywordExtractor,
    ISummarizer,
    IBiasDetector,
    IModelProvider,
    IAnalysisRepository,
    IAnalysisCache,
    IWorkflowEngine,
    IMetricsCollector
)
from .domain import (
    AnalysisRequest,
    AnalysisResult,
    BatchAnalysisRequest,
    BatchAnalysisResult,
    SentimentResult,
    CategoryResult,
    Keyword,
    SummaryResult,
    ObjectivityResult,
    BiasResult,
    AnalysisWorkflow
)

logger = logging.getLogger(__name__)


class ContentAnalysisService:
    """컨텐츠 분석 통합 서비스"""

    def __init__(
        self,
        sentiment_analyzer: Optional[ISentimentAnalyzer] = None,
        category_classifier: Optional[ICategoryClassifier] = None,
        keyword_extractor: Optional[IKeywordExtractor] = None,
        summarizer: Optional[ISummarizer] = None,
        bias_detector: Optional[IBiasDetector] = None,
        repository: Optional[IAnalysisRepository] = None,
        cache: Optional[IAnalysisCache] = None,
        metrics_collector: Optional[IMetricsCollector] = None
    ):
        self.sentiment_analyzer = sentiment_analyzer
        self.category_classifier = category_classifier
        self.keyword_extractor = keyword_extractor
        self.summarizer = summarizer
        self.bias_detector = bias_detector
        self.repository = repository
        self.cache = cache
        self.metrics_collector = metrics_collector

    async def analyze(self, request: AnalysisRequest) -> AnalysisResult:
        """통합 컨텐츠 분석"""

        start_time = datetime.now()
        request_id = self._generate_request_id(request)

        try:
            # 메트릭 기록
            if self.metrics_collector:
                await self.metrics_collector.record_request(request)

            # 캐시 확인
            if self.cache:
                content_hash = self._generate_content_hash(request["content"])
                cached_result = await self.cache.get_cached_result(content_hash)
                if cached_result:
                    logger.info(f"캐시에서 분석 결과 발견: {request_id}")
                    return cached_result

            # 분석 실행
            result = await self._execute_analysis(request, request_id)

            # 처리 시간 계산
            processing_time = (datetime.now() - start_time).total_seconds()
            result["processing_time"] = processing_time

            # 결과 저장
            if self.repository:
                await self.repository.save_result(result)

            # 캐시 저장
            if self.cache:
                content_hash = self._generate_content_hash(request["content"])
                await self.cache.cache_result(content_hash, result)

            # 메트릭 기록
            if self.metrics_collector:
                await self.metrics_collector.record_result(result)

            logger.info(f"분석 완료: {request_id} - {processing_time:.2f}초")
            return result

        except Exception as e:
            logger.error(f"분석 실패: {request_id} - {e}")

            error_result: AnalysisResult = {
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

            if self.metrics_collector:
                await self.metrics_collector.record_result(error_result)

            return error_result

    async def analyze_batch(self, request: BatchAnalysisRequest) -> BatchAnalysisResult:
        """배치 컨텐츠 분석"""

        batch_id = self._generate_batch_id(request)
        start_time = datetime.now()

        try:
            # 개별 분석 요청 생성
            individual_requests = []
            for content in request["contents"]:
                individual_request: AnalysisRequest = {
                    "content": content,
                    "content_type": request["content_type"],
                    "analysis_types": request["analysis_types"],
                    "use_enhanced_analysis": True,
                    "model_provider": request.get("model_provider"),
                    "model_name": request.get("model_name"),
                    "category_hint": None,
                    "language": None
                }
                individual_requests.append(individual_request)

            # 병렬 처리 vs 순차 처리
            if request.get("parallel_processing", True):
                results = await self._analyze_parallel(individual_requests, request["batch_size"])
            else:
                results = await self._analyze_sequential(individual_requests)

            # 결과 집계
            successful_analyses = len([r for r in results if r["success"]])
            failed_analyses = len(results) - successful_analyses

            batch_result: BatchAnalysisResult = {
                "success": failed_analyses == 0,
                "batch_id": batch_id,
                "results": results,
                "total_processed": len(results),
                "successful_analyses": successful_analyses,
                "failed_analyses": failed_analyses,
                "started_at": start_time,
                "completed_at": datetime.now(),
                "total_processing_time": (datetime.now() - start_time).total_seconds(),
                "error": None if failed_analyses == 0 else f"{failed_analyses}개 분석 실패"
            }

            logger.info(f"배치 분석 완료: {batch_id} - 성공: {successful_analyses}, 실패: {failed_analyses}")
            return batch_result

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

    async def _execute_analysis(self, request: AnalysisRequest, request_id: str) -> AnalysisResult:
        """실제 분석 실행 - 완전 병렬화 및 부분 실패 허용"""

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
            "model_used": request.get("model_name", "default"),
            "model_provider": request.get("model_provider", "default"),
            "error": None,
            "partial_failures": []
        }

        content = request["content"]
        analysis_types = request["analysis_types"]

        # 병렬로 분석 실행 - 각 분석 타입별 독립적 실행
        analysis_tasks = {}

        if "sentiment" in analysis_types and self.sentiment_analyzer:
            analysis_tasks["sentiment"] = self._safe_analysis_task(
                "sentiment", self.sentiment_analyzer.analyze_sentiment(content)
            )

        if "category" in analysis_types and self.category_classifier:
            analysis_tasks["category"] = self._safe_analysis_task(
                "category", self.category_classifier.classify(
                    content, hint=request.get("category_hint")
                )
            )

        if "keywords" in analysis_types and self.keyword_extractor:
            analysis_tasks["keywords"] = self._safe_analysis_task(
                "keywords", self.keyword_extractor.extract_keywords(content)
            )

        if "summary" in analysis_types and self.summarizer:
            analysis_tasks["summary"] = self._safe_analysis_task(
                "summary", self.summarizer.summarize(content)
            )

        if "bias" in analysis_types and self.bias_detector:
            analysis_tasks["bias"] = self._safe_analysis_task(
                "bias", self.bias_detector.detect_bias(content)
            )

        if "objectivity" in analysis_types and self.bias_detector:
            analysis_tasks["objectivity"] = self._safe_analysis_task(
                "objectivity", self.bias_detector.analyze_objectivity(content)
            )

        # 모든 분석을 병렬로 실행 (실패한 것이 있어도 계속 진행)
        if analysis_tasks:
            completed_tasks = await asyncio.gather(
                *analysis_tasks.values(),
                return_exceptions=True
            )

            # 결과 할당 및 부분 실패 추적
            successful_analyses = 0
            total_analyses = len(analysis_tasks)

            for task_name, task_result in zip(analysis_tasks.keys(), completed_tasks):
                if isinstance(task_result, dict) and task_result.get("success", False):
                    result[task_name] = task_result.get("data")
                    successful_analyses += 1
                else:
                    error_msg = task_result.get("error", str(task_result)) if isinstance(task_result, dict) else str(task_result)
                    result["partial_failures"].append({
                        "analysis_type": task_name,
                        "error": error_msg
                    })
                    logger.warning(f"{task_name} 분석 실패: {error_msg}")

            # 성공률에 따른 전체 성공 여부 결정
            success_rate = successful_analyses / total_analyses if total_analyses > 0 else 0
            result["success"] = success_rate >= 0.5  # 50% 이상 성공하면 전체 성공으로 간주
            result["success_rate"] = success_rate

            # 모든 분석이 실패한 경우에만 전체 실패 처리
            if successful_analyses == 0:
                result["error"] = f"모든 분석 실패: {len(result['partial_failures'])}개 분석 타입"

        return result

    async def _safe_analysis_task(self, analysis_type: str, coro) -> Dict[str, Any]:
        """안전한 분석 태스크 래퍼 - 각 분석의 독립적 실행 보장"""
        try:
            start_time = datetime.now()
            analysis_result = await asyncio.wait_for(coro, timeout=30.0)  # 30초 타임아웃
            processing_time = (datetime.now() - start_time).total_seconds()

            return {
                "success": True,
                "data": analysis_result,
                "processing_time": processing_time,
                "analysis_type": analysis_type
            }

        except asyncio.TimeoutError:
            return {
                "success": False,
                "error": f"{analysis_type} 분석 타임아웃 (30초 초과)",
                "analysis_type": analysis_type
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"{analysis_type} 분석 오류: {str(e)}",
                "analysis_type": analysis_type
            }

    async def _analyze_parallel(self, requests: List[AnalysisRequest], batch_size: int) -> List[AnalysisResult]:
        """병렬 분석 실행 - 개선된 배치 처리"""

        results = []

        # 동적 배치 크기 조정 (메모리 및 성능 고려)
        optimal_batch_size = min(batch_size, max(1, 50 // len(requests[0].get("analysis_types", ["sentiment"]))))

        for i in range(0, len(requests), optimal_batch_size):
            batch = requests[i:i + optimal_batch_size]

            # 세마포어를 사용한 동시성 제어
            semaphore = asyncio.Semaphore(optimal_batch_size)

            async def process_single_request(request):
                async with semaphore:
                    return await self.analyze(request)

            # 배치별 병렬 처리
            batch_tasks = [process_single_request(request) for request in batch]
            batch_results = await asyncio.gather(*batch_tasks, return_exceptions=True)

            # 예외 처리 및 결과 수집
            for j, batch_result in enumerate(batch_results):
                if isinstance(batch_result, Exception):
                    error_result: AnalysisResult = {
                        "success": False,
                        "request_id": self._generate_request_id(batch[j]),
                        "sentiment": None,
                        "category": None,
                        "keywords": None,
                        "summary": None,
                        "objectivity": None,
                        "bias": None,
                        "analyzed_at": datetime.now(),
                        "processing_time": 0.0,
                        "model_used": "unknown",
                        "model_provider": "unknown",
                        "error": str(batch_result),
                        "partial_failures": []
                    }
                    results.append(error_result)
                else:
                    results.append(batch_result)

            # 배치 간 잠시 대기 (과부하 방지)
            if i + optimal_batch_size < len(requests):
                await asyncio.sleep(0.1)

        return results

    async def _analyze_sequential(self, requests: List[AnalysisRequest]) -> List[AnalysisResult]:
        """순차 분석 실행"""

        results = []

        for request in requests:
            try:
                result = await self.analyze(request)
                results.append(result)
            except Exception as e:
                error_result: AnalysisResult = {
                    "success": False,
                    "request_id": self._generate_request_id(request),
                    "sentiment": None,
                    "category": None,
                    "keywords": None,
                    "summary": None,
                    "objectivity": None,
                    "bias": None,
                    "analyzed_at": datetime.now(),
                    "processing_time": 0.0,
                    "model_used": "unknown",
                    "model_provider": "unknown",
                    "error": str(e)
                }
                results.append(error_result)

        return results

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

    def _generate_content_hash(self, content: str) -> str:
        """컨텐츠 해시 생성"""
        return hashlib.sha256(content.encode()).hexdigest()


class WorkflowExecutionService:
    """워크플로우 실행 서비스"""

    def __init__(self, content_analysis_service: ContentAnalysisService):
        self.content_analysis_service = content_analysis_service

    async def execute_workflow(self, workflow: AnalysisWorkflow, request: AnalysisRequest) -> AnalysisResult:
        """워크플로우 실행"""

        logger.info(f"워크플로우 실행 시작: {workflow['workflow_id']}")

        # 단계별 실행 vs 병렬 실행
        if workflow.get("parallel_execution", False):
            return await self._execute_parallel_workflow(workflow, request)
        else:
            return await self._execute_sequential_workflow(workflow, request)

    async def _execute_sequential_workflow(self, workflow: AnalysisWorkflow, request: AnalysisRequest) -> AnalysisResult:
        """순차 워크플로우 실행"""

        result: AnalysisResult = {
            "success": True,
            "request_id": self.content_analysis_service._generate_request_id(request),
            "sentiment": None,
            "category": None,
            "keywords": None,
            "summary": None,
            "objectivity": None,
            "bias": None,
            "analyzed_at": datetime.now(),
            "processing_time": 0.0,
            "model_used": workflow["default_model"]["model_name"],
            "model_provider": workflow["default_model"]["provider"],
            "error": None
        }

        start_time = datetime.now()

        try:
            for step in workflow["steps"]:
                if step == "preprocessing":
                    # 전처리 단계
                    request["content"] = self._preprocess_content(request["content"])

                elif step in request["analysis_types"]:
                    # 개별 분석 단계 실행
                    step_request = request.copy()
                    step_request["analysis_types"] = [step]

                    step_result = await self.content_analysis_service._execute_analysis(
                        step_request,
                        result["request_id"]
                    )

                    # 결과 병합
                    if step_result["success"]:
                        if step == "sentiment" and step_result["sentiment"]:
                            result["sentiment"] = step_result["sentiment"]
                        elif step == "category" and step_result["category"]:
                            result["category"] = step_result["category"]
                        elif step == "keywords" and step_result["keywords"]:
                            result["keywords"] = step_result["keywords"]
                        elif step == "summary" and step_result["summary"]:
                            result["summary"] = step_result["summary"]
                        elif step == "bias" and step_result["bias"]:
                            result["bias"] = step_result["bias"]
                        elif step == "objectivity" and step_result["objectivity"]:
                            result["objectivity"] = step_result["objectivity"]
                    else:
                        if workflow.get("fail_fast", True):
                            result["success"] = False
                            result["error"] = f"단계 {step} 실패: {step_result.get('error', '')}"
                            break

            result["processing_time"] = (datetime.now() - start_time).total_seconds()

        except Exception as e:
            result["success"] = False
            result["error"] = str(e)
            result["processing_time"] = (datetime.now() - start_time).total_seconds()

        return result

    async def _execute_parallel_workflow(self, workflow: AnalysisWorkflow, request: AnalysisRequest) -> AnalysisResult:
        """병렬 워크플로우 실행"""

        # 전처리 먼저 실행
        if "preprocessing" in workflow["steps"]:
            request["content"] = self._preprocess_content(request["content"])

        # 분석 단계들을 병렬로 실행
        analysis_steps = [step for step in workflow["steps"] if step != "preprocessing" and step in request["analysis_types"]]

        if analysis_steps:
            parallel_request = request.copy()
            parallel_request["analysis_types"] = analysis_steps
            return await self.content_analysis_service._execute_analysis(
                parallel_request,
                self.content_analysis_service._generate_request_id(request)
            )
        else:
            # 분석할 단계가 없는 경우
            return {
                "success": True,
                "request_id": self.content_analysis_service._generate_request_id(request),
                "sentiment": None,
                "category": None,
                "keywords": None,
                "summary": None,
                "objectivity": None,
                "bias": None,
                "analyzed_at": datetime.now(),
                "processing_time": 0.0,
                "model_used": workflow["default_model"]["model_name"],
                "model_provider": workflow["default_model"]["provider"],
                "error": None
            }

    def _preprocess_content(self, content: str) -> str:
        """컨텐츠 전처리"""

        # 기본적인 전처리
        # - 불필요한 공백 제거
        # - 특수 문자 정리
        # - 길이 제한

        processed = content.strip()
        processed = " ".join(processed.split())  # 여러 공백을 하나로

        # 최대 길이 제한 (예: 10000자)
        if len(processed) > 10000:
            processed = processed[:10000] + "..."
            logger.warning("컨텐츠가 너무 길어 잘렸습니다")

        return processed


class AnalysisAggregationService:
    """분석 결과 집계 서비스"""

    def __init__(self, repository: Optional[IAnalysisRepository] = None):
        self.repository = repository

    async def analyze_trends(self, results: List[AnalysisResult]) -> Dict[str, Any]:
        """트렌드 분석"""

        if not results:
            return {
                "total_analyses": 0,
                "sentiment_distribution": {},
                "top_categories": [],
                "common_keywords": [],
                "average_objectivity": 0.0
            }

        successful_results = [r for r in results if r["success"]]

        # 감성 분포
        sentiment_dist = {"POSITIVE": 0, "NEGATIVE": 0, "NEUTRAL": 0}
        for result in successful_results:
            if result["sentiment"]:
                label = result["sentiment"]["label"]
                sentiment_dist[label] += 1

        # 카테고리 분포
        category_freq = {}
        for result in successful_results:
            if result["category"]:
                category = result["category"]["category"]
                category_freq[category] = category_freq.get(category, 0) + 1

        top_categories = sorted(category_freq.items(), key=lambda x: x[1], reverse=True)[:10]

        # 공통 키워드
        keyword_freq = {}
        for result in successful_results:
            if result["keywords"]:
                for keyword in result["keywords"]:
                    term = keyword["term"]
                    keyword_freq[term] = keyword_freq.get(term, 0) + 1

        common_keywords = sorted(keyword_freq.items(), key=lambda x: x[1], reverse=True)[:20]

        # 평균 객관성
        objectivity_scores = []
        for result in successful_results:
            if result["objectivity"]:
                objectivity_scores.append(result["objectivity"]["objectivity_score"])

        average_objectivity = sum(objectivity_scores) / len(objectivity_scores) if objectivity_scores else 0.0

        return {
            "total_analyses": len(results),
            "successful_analyses": len(successful_results),
            "sentiment_distribution": sentiment_dist,
            "top_categories": top_categories,
            "common_keywords": common_keywords,
            "average_objectivity": average_objectivity,
            "analysis_period": {
                "start": min(r["analyzed_at"] for r in successful_results) if successful_results else None,
                "end": max(r["analyzed_at"] for r in successful_results) if successful_results else None
            }
        }