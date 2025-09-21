"""
Playwright 브라우저 매니저 구현 - Infrastructure Layer
Playwright Browser Manager Implementation
"""

import asyncio
import logging
import sys
from pathlib import Path
from typing import Dict, Optional, Any, List
from dataclasses import dataclass
from datetime import datetime

# 인터페이스 import - 도메인 내부 인터페이스 사용
from ..contracts import IBrowserManager

logger = logging.getLogger(__name__)


@dataclass
class BrowserInstance:
    """브라우저 인스턴스 정보"""
    browser: Any
    context: Optional[Any] = None
    is_busy: bool = False
    created_at: datetime = None
    last_used: datetime = None

    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now()
        if self.last_used is None:
            self.last_used = datetime.now()


class PlaywrightBrowserManager(IBrowserManager):
    """Playwright 기반 브라우저 매니저 - Browser Pool 지원"""

    def __init__(self, headless: bool = None, timeout: int = None, pool_size: int = 5):
        import os

        self.headless = (
            headless
            if headless is not None
            else os.getenv("BROWSER_HEADLESS", "true").lower() == "true"
        )
        self.timeout = timeout or int(os.getenv("BROWSER_TIMEOUT", "10000"))
        self.pool_size = max(1, pool_size)

        # Browser Pool
        self.playwright = None
        self.browser_pool: List[BrowserInstance] = []
        self._pool_lock = asyncio.Lock()
        self._pool_semaphore = asyncio.Semaphore(self.pool_size)

        # Legacy single browser support (deprecated)
        self.browser = None

        self._user_agent = (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        )

    async def start(self) -> None:
        """브라우저 풀 시작"""
        if self.browser_pool:
            logger.warning("브라우저 풀이 이미 실행 중입니다")
            return

        try:
            from playwright.async_api import async_playwright

            logger.info(f"🚀 Playwright 브라우저 풀 시작 중... (pool_size: {self.pool_size})")

            self.playwright = await async_playwright().start()

            # 브라우저 풀 초기화
            for i in range(self.pool_size):
                browser = await self.playwright.chromium.launch(
                    headless=self.headless,
                    args=[
                        "--no-sandbox",
                        "--disable-dev-shm-usage",
                        "--disable-blink-features=AutomationControlled",
                        "--disable-web-security",
                    ],
                )
                browser_instance = BrowserInstance(browser=browser)
                self.browser_pool.append(browser_instance)
                logger.debug(f"브라우저 인스턴스 {i+1}/{self.pool_size} 생성 완료")

            # Legacy 지원을 위한 기본 브라우저 설정
            if self.browser_pool:
                self.browser = self.browser_pool[0].browser

            logger.info(f"✅ 브라우저 풀 시작 완료 (headless: {self.headless}, pool_size: {self.pool_size})")

        except Exception as e:
            logger.error(f"❌ 브라우저 풀 시작 실패: {e}")
            await self.stop()
            raise

    async def stop(self) -> None:
        """브라우저 풀 종료"""
        try:
            # 브라우저 풀 종료
            for browser_instance in self.browser_pool:
                try:
                    if browser_instance.context:
                        await browser_instance.context.close()
                    if browser_instance.browser:
                        await browser_instance.browser.close()
                except Exception as e:
                    logger.warning(f"브라우저 인스턴스 종료 중 오류: {e}")

            self.browser_pool.clear()
            self.browser = None

            if self.playwright:
                await self.playwright.stop()
                self.playwright = None
                logger.debug("Playwright 인스턴스 종료")

            logger.info("🛑 브라우저 풀 매니저 종료 완료")

        except Exception as e:
            logger.error(f"브라우저 풀 종료 중 오류: {e}")

    async def get_browser_instance(self) -> Optional[BrowserInstance]:
        """브라우저 인스턴스를 풀에서 가져오기"""
        async with self._pool_semaphore:
            async with self._pool_lock:
                # 사용 가능한 브라우저 찾기
                for browser_instance in self.browser_pool:
                    if not browser_instance.is_busy:
                        browser_instance.is_busy = True
                        browser_instance.last_used = datetime.now()
                        return browser_instance

                # 모든 브라우저가 사용 중인 경우
                logger.warning("모든 브라우저 인스턴스가 사용 중입니다")
                return None

    async def return_browser_instance(self, browser_instance: BrowserInstance) -> None:
        """브라우저 인스턴스를 풀로 반환"""
        async with self._pool_lock:
            browser_instance.is_busy = False
            browser_instance.last_used = datetime.now()

            # 컨텍스트 정리 (메모리 누수 방지)
            if browser_instance.context:
                try:
                    await browser_instance.context.close()
                    browser_instance.context = None
                except Exception as e:
                    logger.warning(f"컨텍스트 정리 중 오류: {e}")

    async def get_page_content_pooled(self, url: str, timeout: int = None) -> Dict[str, Any]:
        """브라우저 풀을 사용한 페이지 콘텐츠 가져오기 (권장)"""
        if not self.browser_pool:
            await self.start()

        timeout = timeout or self.timeout
        browser_instance = await self.get_browser_instance()

        if not browser_instance:
            return {"success": False, "url": url, "error": "브라우저 인스턴스를 가져올 수 없습니다"}

        try:
            # 새 컨텍스트 생성
            context = await browser_instance.browser.new_context(
                user_agent=self._user_agent,
                viewport={"width": 1920, "height": 1080}
            )
            browser_instance.context = context

            page = await context.new_page()

            # 페이지 로딩
            logger.debug(f"페이지 로딩 시작: {url}")
            await page.goto(url, wait_until="domcontentloaded", timeout=timeout)

            # 콘텐츠 추출
            title = await page.title()
            content = await page.content()

            logger.debug(f"페이지 로딩 완료: {len(content)} 문자")

            return {
                "success": True,
                "url": url,
                "title": title,
                "content": content,
                "content_length": len(content),
            }

        except Exception as e:
            logger.error(f"페이지 로딩 실패: {url} - {e}")
            return {"success": False, "url": url, "error": str(e)}

        finally:
            # 브라우저 인스턴스 반환
            await self.return_browser_instance(browser_instance)

    async def get_page_content(self, url: str, timeout: int = None) -> Dict[str, Any]:
        """페이지 콘텐츠 가져오기 (브라우저 풀 사용)"""
        # 새로운 풀 기반 메서드로 리디렉션
        return await self.get_page_content_pooled(url, timeout)

    async def is_healthy(self) -> bool:
        """브라우저 풀 상태 확인"""
        try:
            if not self.playwright or not self.browser_pool:
                return False

            # 모든 브라우저 인스턴스 상태 확인
            healthy_count = 0
            for browser_instance in self.browser_pool:
                try:
                    if browser_instance.browser and browser_instance.browser.is_connected():
                        healthy_count += 1
                except:
                    pass

            # 최소 50% 이상이 건강해야 함
            return healthy_count >= max(1, self.pool_size // 2)

        except:
            return False

    async def restart(self) -> None:
        """브라우저 풀 재시작"""
        logger.info("브라우저 풀 재시작 중...")
        await self.stop()
        await self.start()
        logger.info("브라우저 풀 재시작 완료")

    async def get_pool_status(self) -> Dict[str, Any]:
        """브라우저 풀 상태 정보"""
        busy_count = sum(1 for bi in self.browser_pool if bi.is_busy)
        available_count = len(self.browser_pool) - busy_count

        return {
            "pool_size": self.pool_size,
            "total_instances": len(self.browser_pool),
            "busy_instances": busy_count,
            "available_instances": available_count,
            "pool_utilization": busy_count / len(self.browser_pool) if self.browser_pool else 0,
            "is_healthy": await self.is_healthy()
        }


class MockBrowserManager(IBrowserManager):
    """테스트용 Mock 브라우저 매니저 - Liskov Substitution Principle"""

    def __init__(self):
        self.is_started = False

    async def start(self) -> None:
        """Mock 브라우저 시작"""
        self.is_started = True
        logger.info("🧪 Mock 브라우저 시작")

    async def stop(self) -> None:
        """Mock 브라우저 종료"""
        self.is_started = False
        logger.info("🧪 Mock 브라우저 종료")

    async def get_page_content(self, url: str, timeout: int = None) -> Dict[str, Any]:
        """Mock 페이지 콘텐츠 반환"""
        if not self.is_started:
            await self.start()

        # 간단한 Mock 데이터
        mock_content = f"""
        <html>
            <head><title>Mock Page - {url}</title></head>
            <body>
                <h1>Mock Content for {url}</h1>
                <p>This is mock content for testing purposes.</p>
                <article>
                    <h2>Mock Article Title</h2>
                    <p>Mock article content goes here. This is used for testing the crawler without actually loading web pages.</p>
                </article>
            </body>
        </html>
        """

        return {
            "success": True,
            "url": url,
            "title": f"Mock Page - {url}",
            "content": mock_content,
            "content_length": len(mock_content),
        }


# Factory Pattern으로 브라우저 매니저 생성
class BrowserManagerFactory:
    """브라우저 매니저 팩토리 - Factory Pattern"""

    @staticmethod
    def create_browser_manager(
        manager_type: str = "playwright", **kwargs
    ) -> IBrowserManager:
        """브라우저 매니저 생성"""
        if manager_type == "playwright":
            return PlaywrightBrowserManager(**kwargs)
        elif manager_type == "mock":
            return MockBrowserManager()
        else:
            raise ValueError(f"Unsupported browser manager type: {manager_type}")


# 전역 브라우저 매니저 인스턴스 (Singleton Pattern)
_global_browser_manager: Optional[IBrowserManager] = None


async def get_global_browser_manager(headless: bool = True) -> IBrowserManager:
    """전역 브라우저 매니저 반환"""
    global _global_browser_manager

    if _global_browser_manager is None:
        _global_browser_manager = BrowserManagerFactory.create_browser_manager(
            "playwright", headless=headless
        )
        await _global_browser_manager.start()

    return _global_browser_manager


async def cleanup_global_browser_manager():
    """전역 브라우저 매니저 정리"""
    global _global_browser_manager

    if _global_browser_manager:
        await _global_browser_manager.stop()
        _global_browser_manager = None
