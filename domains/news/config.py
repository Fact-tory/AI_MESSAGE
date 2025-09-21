"""
뉴스 도메인 설정
News Domain Configuration
"""

import os
from dataclasses import dataclass
from typing import Dict, Any


@dataclass
class NaverCrawlerConfig:
    """네이버 크롤러 설정"""

    # 크롤링 제한
    max_articles: int = 10
    max_scroll_attempts: int = 5

    # 딜레이 설정 (밀리초)
    scroll_delay_min: int = 1500
    scroll_delay_max: int = 3000
    article_delay_min: int = 500
    article_delay_max: int = 1500

    # 타임아웃 설정
    page_timeout: int = 20000
    navigation_timeout: int = 15000
    extraction_timeout: int = 10000

    @classmethod
    def from_env(cls) -> "NaverCrawlerConfig":
        """환경변수에서 설정 로드"""
        return cls(
            max_articles=int(os.getenv("NAVER_MAX_ARTICLES", "10")),
            max_scroll_attempts=int(os.getenv("NAVER_MAX_SCROLL_ATTEMPTS", "5")),
            scroll_delay_min=int(os.getenv("NAVER_SCROLL_DELAY_MIN", "1500")),
            scroll_delay_max=int(os.getenv("NAVER_SCROLL_DELAY_MAX", "3000")),
            article_delay_min=int(os.getenv("NAVER_ARTICLE_DELAY_MIN", "500")),
            article_delay_max=int(os.getenv("NAVER_ARTICLE_DELAY_MAX", "1500")),
            page_timeout=int(os.getenv("CRAWLER_PAGE_TIMEOUT", "20000")),
            navigation_timeout=int(os.getenv("CRAWLER_NAVIGATION_TIMEOUT", "15000")),
            extraction_timeout=int(os.getenv("CRAWLER_EXTRACTION_TIMEOUT", "10000"))
        )


@dataclass
class NewsAnalysisConfig:
    """뉴스 분석 설정"""

    # LLM 설정
    primary_provider: str = "vertex"
    secondary_provider: str = "vertex"
    primary_model: str = "gemini-2.5-flash"
    secondary_model: str = "gemini-2.0-flash"
    tertiary_model: str = "gemini-2.5-pro"

    # 분석 설정
    timeout: int = 60
    batch_size: int = 10
    enable_logging: bool = True
    default_category_hint: str = ""

    # Google Cloud 설정
    google_cloud_project: str = ""
    google_cloud_region: str = "us-central1"

    @classmethod
    def from_env(cls) -> "NewsAnalysisConfig":
        """환경변수에서 설정 로드"""
        return cls(
            primary_provider=os.getenv("CRAWLER_PRIMARY_PROVIDER", "vertex"),
            secondary_provider=os.getenv("CRAWLER_SECONDARY_PROVIDER", "vertex"),
            primary_model=os.getenv("CRAWLER_VERTEX_MODEL", "gemini-2.5-flash"),
            secondary_model=os.getenv("CRAWLER_SECONDARY_VERTEX_MODEL", "gemini-2.0-flash"),
            tertiary_model=os.getenv("CRAWLER_TERTIARY_VERTEX_MODEL", "gemini-2.5-pro"),
            timeout=int(os.getenv("CRAWLER_ANALYSIS_TIMEOUT", "60")),
            batch_size=int(os.getenv("CRAWLER_BATCH_SIZE", "10")),
            enable_logging=os.getenv("CRAWLER_ENABLE_ANALYSIS_LOGGING", "true").lower() == "true",
            default_category_hint=os.getenv("CRAWLER_DEFAULT_CATEGORY_HINT", ""),
            google_cloud_project=os.getenv("CRAWLER_GOOGLE_CLOUD_PROJECT", ""),
            google_cloud_region=os.getenv("CRAWLER_GOOGLE_CLOUD_REGION", "us-central1")
        )


@dataclass
class NewsDomainConfig:
    """뉴스 도메인 전체 설정"""

    crawler: NaverCrawlerConfig
    analysis: NewsAnalysisConfig

    @classmethod
    def from_env(cls) -> "NewsDomainConfig":
        """환경변수에서 설정 로드"""
        return cls(
            crawler=NaverCrawlerConfig.from_env(),
            analysis=NewsAnalysisConfig.from_env()
        )


# 도메인 설정 인스턴스
_news_config: NewsAnalysisConfig = None


def get_news_domain_config() -> NewsDomainConfig:
    """뉴스 도메인 설정 가져오기"""
    global _news_config
    if _news_config is None:
        _news_config = NewsDomainConfig.from_env()
    return _news_config