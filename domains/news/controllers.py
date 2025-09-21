"""
뉴스 도메인 컨트롤러
News Domain Controllers

뉴스 도메인의 외부 인터페이스 제공
"""

import logging
from typing import Dict, Any, Optional

from .services import NewsService
from .implementations import NaverNewsCrawler, NaverMediaCrawler, MockNewsAnalyzer
from .domain import NewsCrawlRequest, NewsAnalysisRequest
from .config import get_news_domain_config

logger = logging.getLogger(__name__)


class NewsController:
    """뉴스 도메인 컨트롤러 - 외부 요청을 도메인 서비스로 라우팅"""

    def __init__(self, browser_manager=None):
        self.config = get_news_domain_config()
        self.browser_manager = browser_manager

        # 크롤러 초기화
        self.naver_crawler = NaverNewsCrawler(browser_manager)
        self.media_crawler = NaverMediaCrawler(browser_manager)

        # 분석기 초기화 (Mock 사용)
        self.analyzer = MockNewsAnalyzer()

        # 뉴스 서비스 초기화
        self.news_service = NewsService(
            crawler=self.naver_crawler,
            analyzer=self.analyzer,
            repository=None,  # 향후 구현
            cache=None  # 향후 구현
        )

    async def crawl_url(self, url: str, options: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """URL 크롤링 - 외부 API 호출 인터페이스"""

        try:
            # 크롤링 요청 생성
            crawl_request: NewsCrawlRequest = {
                "url": url,
                "crawler_type": self._determine_crawler_type(url),
                "options": options or {},
                "max_articles": options.get("max_articles", self.config.crawler.default_max_articles) if options else self.config.crawler.default_max_articles,
                "include_content": options.get("include_content", True) if options else True,
                "include_comments": options.get("include_comments", False) if options else False
            }

            # 크롤러 선택 및 실행
            crawler = self._select_crawler(crawl_request["crawler_type"])
            result = await crawler.crawl(crawl_request)

            # 응답 형식 변환 (기존 API 호환성)
            return {
                "success": result["success"],
                "url": url,
                "data": result["articles"][0] if result["articles"] else None,
                "total_found": result["total_found"],
                "processing_time": result["processing_time"],
                "error": result["error"]
            }

        except Exception as e:
            logger.error(f"URL 크롤링 실패: {url} - {e}")

            return {
                "success": False,
                "url": url,
                "data": None,
                "total_found": 0,
                "processing_time": 0.0,
                "error": str(e)
            }

    async def crawl_and_analyze(
        self,
        url: str,
        include_analysis: bool = True,
        analysis_types: Optional[list] = None,
        category_hint: Optional[str] = None
    ) -> Dict[str, Any]:
        """크롤링 + 분석 통합 서비스"""

        try:
            result = await self.news_service.crawl_and_analyze(
                url=url,
                include_analysis=include_analysis,
                analysis_types=analysis_types or ["category", "sentiment", "keywords"]
            )

            return result

        except Exception as e:
            logger.error(f"크롤링+분석 실패: {url} - {e}")

            return {
                "success": False,
                "error": str(e),
                "from_cache": False
            }

    async def analyze_article(
        self,
        title: str,
        content: str,
        analysis_types: Optional[list] = None,
        category_hint: Optional[str] = None
    ) -> Dict[str, Any]:
        """기사 분석 서비스"""

        try:
            from datetime import datetime

            # 임시 NewsArticle 생성
            article = {
                "title": title,
                "content": content,
                "url": "manual_input",
                "outlet": None,
                "author": None,
                "published_at": None,
                "category": None,
                "crawled_at": datetime.now(),
                "source_type": "manual"
            }

            # 분석 요청 생성
            analysis_request: NewsAnalysisRequest = {
                "article": article,
                "analysis_types": analysis_types or ["category", "sentiment", "keywords"],
                "use_enhanced_analysis": True,
                "category_hint": category_hint
            }

            # 분석 실행
            result = await self.analyzer.analyze(analysis_request)

            return {
                "success": result["success"],
                "analysis": result,
                "processing_time": result["processing_time"],
                "error": result["error"]
            }

        except Exception as e:
            logger.error(f"기사 분석 실패: {title} - {e}")

            return {
                "success": False,
                "analysis": None,
                "processing_time": 0.0,
                "error": str(e)
            }

    def get_supported_domains(self) -> list:
        """지원하는 도메인 목록"""
        return self.config.crawler.supported_domains

    def get_supported_analysis_types(self) -> list:
        """지원하는 분석 타입 목록"""
        return self.analyzer.get_supported_analysis_types()

    def _determine_crawler_type(self, url: str) -> str:
        """URL 기반 크롤러 타입 결정"""

        if any(domain in url for domain in ["news.naver.com", "n.news.naver.com"]):
            return "naver_news"
        elif "search.naver.com" in url:
            return "naver_search"
        elif any(domain in url for domain in ["news.daum.net", "news.kakao.com"]):
            return "naver_media"
        else:
            return self.config.crawler.default_crawler_type

    def _select_crawler(self, crawler_type: str):
        """크롤러 타입에 따른 크롤러 선택"""

        if crawler_type in ["naver_news", "naver_search"]:
            return self.naver_crawler
        elif crawler_type == "naver_media":
            return self.media_crawler
        else:
            return self.naver_crawler  # 기본값


class NewsCrawlingController:
    """뉴스 크롤링 전용 컨트롤러"""

    def __init__(self, browser_manager=None):
        self.browser_manager = browser_manager
        self.controller = NewsController(browser_manager)

    async def crawl_single_url(self, url: str, options: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """단일 URL 크롤링"""
        return await self.controller.crawl_url(url, options)

    async def crawl_multiple_urls(self, urls: list, options: Optional[Dict[str, Any]] = None) -> list:
        """다중 URL 크롤링"""

        from .services import NewsCrawlingService

        # 크롤링 서비스 초기화
        crawler = self.controller._select_crawler("naver_news")
        crawling_service = NewsCrawlingService(crawler)

        # 병렬 크롤링 실행
        results = await crawling_service.crawl_multiple_urls(urls)

        # 응답 형식 변환
        converted_results = []
        for result in results:
            converted_result = {
                "success": result["success"],
                "url": result["request"]["url"] if result.get("request") else "",
                "data": result["articles"][0] if result.get("articles") else None,
                "total_found": result.get("total_found", 0),
                "processing_time": result.get("processing_time", 0.0),
                "error": result.get("error")
            }
            converted_results.append(converted_result)

        return converted_results

    def get_supported_crawler_types(self) -> list:
        """지원하는 크롤러 타입 목록"""
        return ["naver_news", "naver_search", "naver_media"]