#!/usr/bin/env python3
"""
FastAPI 메인 서버
FastAPI Main Server

크롤링 시스템의 REST API 엔드포인트 제공
"""

import asyncio
import logging
import os
import warnings
from typing import Dict, Any
from datetime import datetime

# 모든 경고 제거
warnings.filterwarnings("ignore")
warnings.simplefilter("ignore")

# transformers 특정 경고 제거
warnings.filterwarnings("ignore", message=".*clean_up_tokenization_spaces.*")
warnings.filterwarnings("ignore", category=FutureWarning, module="transformers")
warnings.filterwarnings(
    "ignore", message=".*clean_up_tokenization_spaces.*", category=FutureWarning
)

# 환경 변수로 경고 제거
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"
os.environ["CUDA_VISIBLE_DEVICES"] = ""
os.environ["TOKENIZERS_PARALLELISM"] = "false"
os.environ["TRANSFORMERS_VERBOSITY"] = "error"
os.environ["TRANSFORMERS_NO_ADVISORY_WARNINGS"] = "1"
os.environ["TOKENIZERS_PARALLELISM"] = "false"

try:
    from fastapi import FastAPI, HTTPException, BackgroundTasks
    from fastapi.middleware.cors import CORSMiddleware
except ImportError as e:
    print(f"❌ FastAPI import 오류: {e}")
    print("다음 명령어로 의존성을 설치하세요: poetry install")
    exit(1)

from shared.config.global_settings import get_global_settings, configure_logging
from shared.errors import (
    ErrorCode,
    CrawlerException,
    create_crawler_exception,
    handle_error,
)
# 새로운 도메인 구조 사용
from domains.news import NewsController
from domains.content_analysis import ContentAnalysisController
from infrastructure.browser.playwright_browser_manager import PlaywrightBrowserManager
from api.llm_analysis import get_llm_analysis_router
from api.models import (
    CrawlingRequest,
    CrawlingResponse,
    HealthResponse,
    SupportedTypesResponse,
    NewsAnalysisRequest,
)
from shared.security import validate_crawling_url, UrlSecurityError

# 로깅 설정
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# 서버 생명주기 관리
from contextlib import asynccontextmanager


# 🔒 글로벌 설정 로드 및 로깅 초기화
configure_logging()
global_settings = get_global_settings()

# 도메인 컨트롤러 초기화
browser_manager = PlaywrightBrowserManager(
    headless=global_settings.crawler.headless_mode,
    timeout=global_settings.crawler.browser_timeout
)

news_controller = NewsController(browser_manager)
analysis_controller = ContentAnalysisController()

@asynccontextmanager
async def lifespan(app: FastAPI):
    """서버 생명주기 관리"""
    # 시작 - 모든 초기화 완료 후 로그 출력
    logger.info("🚀 FastAPI 서버 시작")
    logger.info(f"📖 API 문서: http://localhost:8000/docs")
    logger.info(f"🔍 환경: {global_settings.environment.value}")
    logger.info("🤖 LLM 분석 기능 활성화")
    logger.info("📊 ChromaDB + 웹 검색 키워드 강화 활성화")
    logger.info("🔄 통합 크롤링+분석 엔드포인트 활성화")
    logger.info("✅ 모든 서비스 초기화 완료 - 요청 처리 준비됨")

    # 🔒 프로덕션 환경에서 보안 설정 검증
    if config.environment == "production":
        safe_config = config.get_safe_config()
        logger.info(f"🛡️ 프로덕션 보안 설정 검증 완료")
        logger.debug(f"📊 안전한 설정: {safe_config}")

    yield

    # 종료
    logger.info("🔚 FastAPI 서버 종료")


# FastAPI 앱 생성
app = FastAPI(
    title="크롤링 및 LLM 분석 시스템 API",
    description="SOLID 원칙을 적용한 크롤링 시스템 및 LLM 기반 뉴스 분석 REST API",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
    openapi_tags=[
        {"name": "Crawling", "description": "웹 크롤링 관련 API 엔드포인트"},
        {"name": "LLM Analysis", "description": "LLM 기반 뉴스 분석 API 엔드포인트"},
    ],
)

# CORS 미들웨어 추가
# 🚨 PRODUCTION DEPLOYMENT WARNING:
# - allow_origins=["*"] 를 특정 도메인으로 변경 필요 (예: ["https://yourdomain.com"])
# - allow_credentials=True 보안 검토 필요
# - allow_methods를 필요한 메소드만으로 제한 권장 (예: ["GET", "POST"])
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 🔧 DEPLOY: 프로덕션에서는 특정 도메인으로 변경
    allow_credentials=True,  # 🔧 DEPLOY: 보안 검토 후 결정
    allow_methods=["*"],  # 🔧 DEPLOY: 필요한 메소드만 허용
    allow_headers=["*"],
)

# 전역 서비스 인스턴스 (설정은 이미 위에서 로드됨)
crawler_factory = CrawlerFactory(config)
message_tracker = NoOpMessageTracker()
request_processor = CrawlingRequestProcessor(config, crawler_factory, message_tracker)

# LLM 분석 라우터 등록
llm_analysis_router = get_llm_analysis_router()
app.include_router(llm_analysis_router)


# 모델들은 api.models에서 import됨


# API 엔드포인트들
@app.get("/")
async def root():
    """루트 엔드포인트"""
    return {
        "message": "크롤링 및 LLM 분석 시스템 API",
        "version": "2.0.0",
        "docs": "/docs",
        "health": "/health",
        "llm_health": "/llm/health",
        "features": [
            "웹 크롤링",
            "LLM 기반 뉴스 분석",
            "ChromaDB 키워드 강화",
            "웹 검색 기반 키워드 보정",
            "배치 분석 처리",
        ],
    }


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """헬스 체크 엔드포인트"""
    return HealthResponse(
        status="healthy",
        timestamp=datetime.now().isoformat(),
        version="1.0.0",
        environment=config.environment,
    )


@app.get("/crawlers/types", response_model=SupportedTypesResponse)
async def get_supported_crawler_types():
    """지원하는 크롤러 타입 목록 조회"""
    try:
        supported_types = crawler_factory.get_supported_types()
        return SupportedTypesResponse(
            supported_types=supported_types, total_count=len(supported_types)
        )
    except Exception as e:
        error_result = handle_error(
            create_crawler_exception(
                ErrorCode.CRAWLER_CREATION_ERROR, f"크롤러 타입 조회 실패", {}, e
            ),
            {"service_name": "FastAPI", "operation": "get_supported_crawler_types"},
        )
        raise HTTPException(status_code=500, detail=error_result["message"])


@app.post("/crawlers/crawl", response_model=CrawlingResponse)
async def crawl_content(request: CrawlingRequest, background_tasks: BackgroundTasks):
    """크롤링 요청 처리"""
    try:
        # 메시지 ID 생성
        messageId = (
            request.messageId or f"api-{datetime.now().strftime('%Y%m%d%H%M%S')}"
        )

        # 요청 데이터 구성
        requestData = {
            "requestType": request.requestType,
            "parameters": request.parameters,
            "messageId": messageId,
        }

        # 크롤링 요청 처리
        result = await request_processor.process_request(requestData, "api-queue")

        return CrawlingResponse(
            success=result["success"],
            messageId=result["messageId"],
            requestType=result["requestType"],
            timestamp=result["timestamp"],
            data=result["data"],
            error=result["error"],
        )

    except Exception as e:
        error_result = handle_error(
            create_crawler_exception(
                ErrorCode.CRAWLER_EXECUTION_ERROR,
                f"크롤링 요청 처리 실패",
                {"request": dict(request)},
                e,
            ),
            {"service_name": "FastAPI", "operation": "crawl_content"},
        )
        raise HTTPException(status_code=500, detail=error_result["message"])


@app.post("/crawlers/crawl/url")
async def crawl_url(url: str, enableAi: bool = False):
    """URL 크롤링 간편 엔드포인트"""
    try:
        # URL 보안 검증
        validated_url = validate_crawling_url(url)

        # 새로운 도메인 컨트롤러 사용
        result = await news_controller.crawl_url(validated_url)

        return {
            "success": result["success"],
            "url": result["url"],
            "data": result["data"],
            "processing_time": result["processing_time"],
            "error": result["error"]
        }
    except UrlSecurityError as e:
        # URL 보안 검증 실패
        raise HTTPException(status_code=400, detail=f"Invalid URL: {str(e)}")
    except Exception as e:
        error_result = handle_error(
            create_crawler_exception(
                ErrorCode.CRAWLER_EXECUTION_ERROR,
                f"URL 크롤링 실패",
                {"url": url, "enableAi": enableAi},
                e,
            ),
            {"service_name": "FastAPI", "operation": "crawl_url"},
        )
        raise HTTPException(status_code=500, detail=error_result["message"])


@app.post("/crawlers/crawl/naver-news")
async def crawl_naver_news(url: str):
    """네이버 뉴스 크롤링 간편 엔드포인트"""
    try:
        # URL 보안 검증
        validated_url = validate_crawling_url(url)

        request = CrawlingRequest(
            requestType="NAVER_NEWS_CRAWLING", parameters={"url": validated_url}
        )
        return await crawl_content(request, BackgroundTasks())
    except UrlSecurityError as e:
        # URL 보안 검증 실패
        raise HTTPException(status_code=400, detail=f"Invalid URL: {str(e)}")
    except Exception as e:
        error_result = handle_error(
            create_crawler_exception(
                ErrorCode.CRAWLER_EXECUTION_ERROR,
                f"네이버 뉴스 크롤링 실패",
                {"url": url},
                e,
            ),
            {"service_name": "FastAPI", "operation": "crawl_naver_news"},
        )
        raise HTTPException(status_code=500, detail=error_result["message"])


@app.post("/crawlers/search/naver-news")
async def search_naver_news(keyword: str):
    """네이버 뉴스 검색 간편 엔드포인트"""
    try:
        request = CrawlingRequest(
            requestType="NAVER_NEWS_SEARCH", parameters={"keyword": keyword}
        )
        return await crawl_content(request, BackgroundTasks())
    except Exception as e:
        error_result = handle_error(
            create_crawler_exception(
                ErrorCode.CRAWLER_EXECUTION_ERROR,
                f"네이버 뉴스 검색 실패",
                {"keyword": keyword},
                e,
            ),
            {"service_name": "FastAPI", "operation": "search_naver_news"},
        )
        raise HTTPException(status_code=500, detail=error_result["message"])


@app.post("/crawlers/crawl/naver-media")
async def crawl_naver_media(officeId: str):
    """네이버 언론사 크롤링 간편 엔드포인트"""
    try:
        request = CrawlingRequest(
            requestType="NAVER_MEDIA_CRAWLING", parameters={"officeId": officeId}
        )
        return await crawl_content(request, BackgroundTasks())
    except Exception as e:
        error_result = handle_error(
            create_crawler_exception(
                ErrorCode.CRAWLER_EXECUTION_ERROR,
                f"네이버 언론사 크롤링 실패",
                {"officeId": officeId},
                e,
            ),
            {"service_name": "FastAPI", "operation": "crawl_naver_media"},
        )
        raise HTTPException(status_code=500, detail=error_result["message"])


# 통합 크롤링 + LLM 분석 엔드포인트
@app.post("/crawl-and-analyze/url")
async def crawl_and_analyze_url(url: str, enableAi: bool = True):
    """
    URL 크롤링 + LLM 분석 통합 엔드포인트

    URL을 크롤링한 후 자동으로 LLM 분석을 수행합니다.
    """
    try:
        # URL 보안 검증
        validated_url = validate_crawling_url(url)

        # 새로운 도메인 컨트롤러를 사용한 통합 크롤링+분석
        result = await news_controller.crawl_and_analyze(
            url=validated_url,
            include_analysis=enableAi,
            analysis_types=["category", "sentiment", "keywords"] if enableAi else None
        )

        return result

    except UrlSecurityError as e:
        # URL 보안 검증 실패
        raise HTTPException(status_code=400, detail=f"Invalid URL: {str(e)}")
    except Exception as e:
        error_result = handle_error(
            create_crawler_exception(
                ErrorCode.CRAWLER_EXECUTION_ERROR,
                f"통합 크롤링+분석 실패",
                {"url": url, "enableAi": enableAi},
                e,
            ),
            {"service_name": "FastAPI", "operation": "crawl_and_analyze_url"},
        )
        raise HTTPException(status_code=500, detail=error_result["message"])


@app.post("/crawl-and-analyze/naver-news")
async def crawl_and_analyze_naver_news(url: str):
    """
    네이버 뉴스 크롤링 + LLM 분석 통합 엔드포인트

    네이버 뉴스 URL을 크롤링한 후 자동으로 LLM 분석을 수행합니다.
    """
    try:
        # URL 보안 검증
        validated_url = validate_crawling_url(url)
        # 1. 네이버 뉴스 크롤링
        crawlRequest = CrawlingRequest(
            requestType="NAVER_NEWS_CRAWLING", parameters={"url": validated_url}
        )
        crawlResult = await crawl_content(crawlRequest, BackgroundTasks())

        if not crawlResult.success:
            return {
                "success": False,
                "error": f"Naver news crawling failed: {crawlResult.error}",
                "crawlResult": crawlResult,
            }

        # 2. LLM 분석 수행
        if crawlResult.data:
            # 크롤링 결과에서 뉴스 데이터 추출
            newsData = crawlResult.data
            analysisRequest = NewsAnalysisRequest(
                title=newsData.get("title", ""),
                content=newsData.get("content", ""),
                url=url,
                outlet=newsData.get("outlet"),
                author=newsData.get("author"),
            )

            # LLM 분석 실행
            from domains.content_analysis import LLMNewsAnalyzer

            analyzer = LLMNewsAnalyzer()
            analysisResult = await analyzer.analyze_crawled_news(
                dict(analysisRequest)
            )

            return {
                "success": True,
                "crawlResult": crawlResult,
                "analysisResult": analysisResult,
                "integrated": True,
            }
        else:
            return {
                "success": True,
                "crawlResult": crawlResult,
                "analysisResult": None,
                "integrated": False,
            }

    except UrlSecurityError as e:
        # URL 보안 검증 실패
        raise HTTPException(status_code=400, detail=f"Invalid URL: {str(e)}")
    except Exception as e:
        error_result = handle_error(
            create_crawler_exception(
                ErrorCode.CRAWLER_EXECUTION_ERROR,
                f"네이버 뉴스 통합 크롤링+분석 실패",
                {"url": url},
                e,
            ),
            {"service_name": "FastAPI", "operation": "crawl_and_analyze_naver_news"},
        )
        raise HTTPException(status_code=500, detail=error_result["message"])


if __name__ == "__main__":
    try:
        import uvicorn

        uvicorn.run(
            "api.main:app",
            host=config.api.host,
            port=config.api.port,
            reload=config.api.debug_mode,
            log_level="info",
        )
    except ImportError as e:
        print(f"❌ Uvicorn import 오류: {e}")
        print("다음 명령어로 의존성을 설치하세요: poetry install")
        exit(1)
