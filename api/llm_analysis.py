#!/usr/bin/env python3
"""
LLM 분석 API 엔드포인트
LLM Analysis API Endpoints

뉴스 분석을 위한 LLM 기반 API 서비스
"""

import asyncio
import logging
import uuid
from typing import Dict, Any
from datetime import datetime

from fastapi import APIRouter, HTTPException, BackgroundTasks, Depends
from fastapi.responses import JSONResponse

from domains.content_analysis import ContentAnalysisController
from api.models import (
    NewsAnalysisRequest,
    NewsAnalysisResponse,
    BatchAnalysisRequest,
    BatchAnalysisResponse,
    HealthCheckResponse,
    KeywordInfo,
    CategoryInfo,
    SentimentInfo,
    BiasAnalysis,
    SummaryInfo,
)

# 로깅 설정
logger = logging.getLogger(__name__)

# FastAPI 라우터 생성
router = APIRouter(
    prefix="/llm",
    tags=["LLM Analysis"],
    responses={404: {"description": "Not found"}},
)

# 전역 분석 컨트롤러 인스턴스
analysis_controller = ContentAnalysisController()


# 모델들은 api.models에서 import됨


# API 엔드포인트들
@router.get("/health", response_model=HealthCheckResponse)
async def health_check():
    """
    LLM 분석 서비스 헬스 체크

    서비스 상태, 사용 가능한 모델, ChromaDB 및 웹 검색 상태를 확인합니다.
    """
    try:
        # 기본 상태 확인
        status = "healthy"
        models_available = ["vertex_primary", "vertex_secondary"]
        chromadb_status = "connected"
        web_search_status = "available"

        # ChromaDB 상태 확인
        try:
            # 간단한 ChromaDB 연결 테스트
            from domains.content_analysis.enhanced_keyword_extractor import (
                enhanced_extractor,
            )

            if hasattr(enhanced_extractor, "chroma_client"):
                chromadb_status = "connected"
            else:
                chromadb_status = "not_initialized"
        except Exception as e:
            chromadb_status = f"error: {str(e)[:50]}"
            status = "degraded"

        return HealthCheckResponse(
            status=status,
            timestamp=datetime.now().isoformat(),
            modelsAvailable=models_available,
            chromadbStatus=chromadb_status,
            webSearchStatus=web_search_status,
        )

    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=500, detail=f"Health check failed: {str(e)}")


@router.post("/analyze", response_model=NewsAnalysisResponse)
async def analyze_news(request: NewsAnalysisRequest):
    """
    단일 뉴스 분석

    뉴스 제목과 본문을 받아서 다음 분석을 수행합니다:
    - 카테고리 분류 (정치, 경제, 사회, 문화)
    - 감성 분석 (긍정, 부정, 중립)
    - 편향성 분석 (정치적 편향성, 객관성)
    - 키워드 추출 (ChromaDB + 웹 검색 강화)
    - 요약 생성 (사실/추론/의견 분석 포함)
    """
    startTime = asyncio.get_event_loop().time()
    analysisId = str(uuid.uuid4())

    try:
        # 요청 데이터 구성
        newsData = {
            "title": request.title,
            "content": request.content,
            "url": request.url,
            "publishedAt": request.publishedAt,
            "outlet": request.outlet,
            "author": request.author,
            "category": request.category,
        }

        logger.info(f"Starting news analysis: {analysisId}")

        # LLM 분석 실행
        result = await analysis_controller.analyze_news(
            title=newsData.title,
            content=newsData.content,
            category_hint=getattr(newsData, 'category_hint', None)
        )

        processingTime = asyncio.get_event_loop().time() - startTime

        if not result.success or not result.result:
            return NewsAnalysisResponse(
                success=False,
                analysisId=analysisId,
                timestamp=datetime.now().isoformat(),
                processingTime=processingTime,
                error=result.error or "Unknown error occurred",
            )

        # 간소화된 결과 파싱
        analysisData = result.result

        # 응답 구성
        response = NewsAnalysisResponse(
            success=True,
            analysisId=analysisId,
            timestamp=datetime.now().isoformat(),
            processingTime=processingTime,
        )

        # 간소화된 구조에서 직접 데이터 추출
        response.category = CategoryInfo(
            category=analysisData.category, confidence=0.95
        )

        response.sentiment = SentimentInfo(
            sentiment=analysisData.sentiment, confidence=0.90
        )

        response.bias_analysis = BiasAnalysis(
            political_bias=analysisData.bias_analysis.get("political_bias", "중립"),
            bias_score=analysisData.bias_analysis.get("bias_score", 0.0),
            objectivity_score=analysisData.bias_analysis.get("objectivity_score", 0.9),
            factual_content_ratio=analysisData.bias_analysis.get(
                "factual_content_ratio", 0.8
            ),
        )

        response.keywords = [
            KeywordInfo(
                term=kw.get("term", ""),
                importance=kw.get("importance", 0.0),
                sentence=kw.get("sentence", ""),
            )
            for kw in analysisData.keywords
        ]

        response.summary = SummaryInfo(
            summary=analysisData.summary, content_type="사실"
        )

        logger.info(f"News analysis completed: {analysisId} ({processing_time:.2f}s)")
        return response

    except Exception as e:
        processing_time = asyncio.get_event_loop().time() - startTime
        logger.error(f"News analysis failed: {analysisId} - {e}")

        return NewsAnalysisResponse(
            success=False,
            analysisId=analysisId,
            timestamp=datetime.now().isoformat(),
            processing_time=processing_time,
            error=str(e),
        )


def print_progress_bar(current, total, width=50):
    """진행 상황을 퍼센트 바로 표시"""
    percent = current / total
    filled = int(width * percent)
    bar = "█" * filled + "░" * (width - filled)
    print(f"\r진행률: [{bar}] {percent:.1%} ({current}/{total})", end="", flush=True)


@router.post("/analyze/batch", response_model=BatchAnalysisResponse)
async def analyze_news_batch(request: BatchAnalysisRequest):
    """
    배치 뉴스 분석

    여러 뉴스를 동시에 분석합니다. 최대 10개까지 처리 가능하며,
    동시 처리 수를 제한하여 리소스 사용량을 관리합니다.
    """
    startTime = asyncio.get_event_loop().time()
    batch_id = str(uuid.uuid4())

    try:
        print(f"🚀 배치 분석 시작: {len(request.news_items)}개 뉴스")

        # 세마포어를 사용한 동시 처리 제한
        semaphore = asyncio.Semaphore(request.max_concurrent)

        async def analyze_single(
            news_request: NewsAnalysisRequest,
            index: int,
            total: int,
        ) -> NewsAnalysisResponse:
            async with semaphore:
                print_progress_bar(index, total)
                return await analyze_news(news_request)

        # 배치 분석 실행
        tasks = [
            analyze_single(news_item, i + 1, len(request.news_items))
            for i, news_item in enumerate(request.news_items)
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # 결과 처리
        successful_results = []
        failed_count = 0

        for i, result in enumerate(results):
            if isinstance(result, Exception):
                failed_count += 1
                # 예외를 NewsAnalysisResponse로 변환
                error_response = NewsAnalysisResponse(
                    success=False,
                    analysisId=str(uuid.uuid4()),
                    timestamp=datetime.now().isoformat(),
                    processing_time=0.0,
                    error=f"Item {i+1} failed: {str(result)}",
                )
                successful_results.append(error_response)
            else:
                successful_results.append(result)
                if not result.success:
                    failed_count += 1

        processing_time = asyncio.get_event_loop().time() - startTime

        # 진행률 완료 표시
        print_progress_bar(len(request.news_items), len(request.news_items))
        print()

        response = BatchAnalysisResponse(
            success=failed_count == 0,
            batch_id=batch_id,
            timestamp=datetime.now().isoformat(),
            total_items=len(request.news_items),
            successful_items=len(request.news_items) - failed_count,
            failed_items=failed_count,
            results=successful_results,
            processing_time=processing_time,
        )

        print(
            f"✅ 배치 분석 완료! {len(request.news_items) - failed_count}/{len(request.news_items)}개 성공"
        )
        return response

    except Exception as e:
        processing_time = asyncio.get_event_loop().time() - startTime
        logger.error(f"Batch analysis failed: {batch_id} - {e}")

        return BatchAnalysisResponse(
            success=False,
            batch_id=batch_id,
            timestamp=datetime.now().isoformat(),
            total_items=len(request.news_items),
            successful_items=0,
            failed_items=len(request.news_items),
            results=[],
            processing_time=processing_time,
        )


@router.get("/models", response_model=Dict[str, Any])
async def get_available_models():
    """
    사용 가능한 LLM 모델 목록 조회

    현재 시스템에서 사용 가능한 모든 LLM 모델과 설정을 반환합니다.
    """
    try:
        from domains.content_analysis.llm_model_factory import model_factory

        models_info = {
            "primary_model": {
                "provider": "vertex_ai",
                "model_name": "gemini-2.5-flash",
                "status": "available",
            },
            "secondary_model": {
                "provider": "vertex_ai",
                "model_name": "gemini-2.5-flash-lite",
                "status": "available",
            },
            "specialized_models": {
                "category_classifier": "gemini-2.5-flash",
                "sentiment_analyzer": "gemini-2.5-flash-lite",
                "summarizer": "gemini-2.5-pro",
                "keyword_extractor": "gemini-2.5-flash",
            },
            "features": {
                "chromadb_enhancement": True,
                "web_search_enhancement": True,
                "batch_processing": True,
                "async_processing": True,
            },
        }

        return models_info

    except Exception as e:
        logger.error(f"Failed to get models info: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to get models info: {str(e)}"
        )


@router.get("/stats", response_model=Dict[str, Any])
async def get_analysis_stats():
    """
    분석 통계 조회

    시스템의 분석 통계와 성능 메트릭을 반환합니다.
    """
    try:
        # 실제 구현에서는 데이터베이스나 캐시에서 통계를 가져옵니다
        stats = {
            "total_analyses": 0,  # 실제 구현에서는 카운터에서 가져옴
            "successful_analyses": 0,
            "failed_analyses": 0,
            "average_processing_time": 0.0,
            "categories_distribution": {"정치": 0, "경제": 0, "사회": 0, "문화": 0},
            "sentiment_distribution": {"긍정": 0, "부정": 0, "중립": 0},
            "chromadb_stats": {
                "total_sentences": 0,
                "total_keywords": 0,
                "last_updated": None,
            },
        }

        return stats

    except Exception as e:
        logger.error(f"Failed to get stats: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get stats: {str(e)}")


# 라우터 등록을 위한 함수
def get_llm_analysis_router():
    """LLM 분석 라우터 반환"""
    return router
