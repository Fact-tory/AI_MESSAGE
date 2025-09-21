"""
크롤러 파사드
Crawler Facade

복잡한 크롤링 작업을 단순한 인터페이스로 제공
"""

import logging
from typing import Dict, Any, Optional

from shared.interfaces.crawler_interface import CrawlRequest, CrawlResult
from shared.config.environment_manager import get_environment_config
from application.services.crawler_factory import CrawlerFactory
from application.services.message_tracker import NoOpMessageTracker
from infrastructure.browser.playwright_browser_manager import PlaywrightBrowserManager

logger = logging.getLogger(__name__)


class CrawlerFacade:
    """크롤러 파사드 - 복잡한 크롤링 로직을 단순한 인터페이스로 제공"""

    def __init__(self):
        self.config = get_environment_config()
        self.browser_manager = PlaywrightBrowserManager(
            headless=self.config.crawler.headless_mode,
            timeout=self.config.crawler.browser_timeout
        )
        self.crawler_factory = CrawlerFactory(
            config=self.config,
            browser_manager_factory=lambda: self.browser_manager
        )
        self.message_tracker = NoOpMessageTracker()

    async def crawl_url(self, url: str, options: Optional[Dict[str, Any]] = None) -> CrawlResult:
        """URL 크롤링 - 단순한 인터페이스"""
        try:
            # 요청 생성
            request = CrawlRequest(url=url, options=options or {})

            # 크롤러 타입 결정
            crawler_type = self._determine_crawler_type(url)

            # 크롤러 생성 및 실행
            crawler = await self.crawler_factory.create_crawler(crawler_type, {"url": url})
            if not crawler:
                return CrawlResult(
                    success=False,
                    url=url,
                    data=None,
                    error=f"지원하지 않는 URL: {url}"
                )

            # 크롤링 실행
            result = await crawler.crawl(request)
            logger.info(f"크롤링 완료: {url} - 성공: {result['success']}")
            return result

        except Exception as e:
            logger.error(f"크롤링 실패: {url} - {e}")
            return CrawlResult(
                success=False,
                url=url,
                data=None,
                error=str(e)
            )

    async def crawl_batch(self, urls: list[str], options: Optional[Dict[str, Any]] = None) -> list[CrawlResult]:
        """배치 크롤링"""
        results = []
        for url in urls:
            result = await self.crawl_url(url, options)
            results.append(result)
        return results

    def _determine_crawler_type(self, url: str) -> str:
        """URL 기반 크롤러 타입 결정"""
        if "news.naver.com" in url or "n.news.naver.com" in url:
            return "naver_news"
        elif "search.naver.com" in url:
            return "naver_search"
        elif any(domain in url for domain in ["daum.net", "kakao.com"]):
            return "naver_media"  # 범용 크롤러로 처리
        else:
            return "generic_url"

    async def get_supported_sites(self) -> list[str]:
        """지원하는 사이트 목록"""
        return await self.crawler_factory.get_supported_types()

    async def cleanup(self):
        """리소스 정리"""
        try:
            await self.browser_manager.stop()
            logger.info("크롤러 파사드 정리 완료")
        except Exception as e:
            logger.error(f"정리 중 오류: {e}")