"""
브라우저 매니저 팩토리 구현
Browser Manager Factory Implementation

SOLID 원칙 적용:
- Factory Pattern: 브라우저 매니저 생성 로직 캡슐화
- Dependency Inversion: 인터페이스에 의존
- Open/Closed: 새로운 브라우저 타입 추가 가능
"""

import logging
from typing import Dict, Any

from shared.interfaces.crawler_interface import IBrowserManagerFactory, IBrowserManager
from shared.config.environment_manager import EnvironmentConfig
from .playwright_browser_manager import PlaywrightBrowserManager

logger = logging.getLogger(__name__)


class PlaywrightBrowserManagerFactory(IBrowserManagerFactory):
    """Playwright 브라우저 매니저 팩토리"""

    def __init__(self, config: EnvironmentConfig):
        self.config = config

    def create_browser_manager(self) -> IBrowserManager:
        """Playwright 기반 브라우저 매니저 생성"""
        return PlaywrightBrowserManager(
            headless=self.config.crawler.headless_mode,
            timeout=self.config.crawler.browser_timeout,
        )


class BrowserManagerFactory(IBrowserManagerFactory):
    """통합 브라우저 매니저 팩토리"""

    def __init__(self, config: EnvironmentConfig, browser_type: str = "playwright"):
        self.config = config
        self.browser_type = browser_type
        self._factories = {
            "playwright": PlaywrightBrowserManagerFactory(config)
        }

    def create_browser_manager(self) -> IBrowserManager:
        """설정된 타입에 따른 브라우저 매니저 생성"""
        if self.browser_type not in self._factories:
            logger.warning(f"지원하지 않는 브라우저 타입: {self.browser_type}, playwright로 대체")
            self.browser_type = "playwright"

        factory = self._factories[self.browser_type]
        logger.info(f"브라우저 매니저 생성: {self.browser_type}")
        return factory.create_browser_manager()

    def register_factory(self, browser_type: str, factory: IBrowserManagerFactory) -> None:
        """새로운 브라우저 팩토리 등록"""
        self._factories[browser_type] = factory
        logger.info(f"브라우저 팩토리 등록: {browser_type}")

    def get_supported_types(self) -> list[str]:
        """지원하는 브라우저 타입 목록"""
        return list(self._factories.keys())