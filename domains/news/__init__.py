"""
뉴스 도메인
News Domain

뉴스 도메인의 모든 컴포넌트
"""

from .domain import (
    NewsArticle,
    NewsCrawlRequest,
    NewsCrawlResult,
    NewsAnalysisRequest,
    NewsAnalysisResult,
    NewsKeyword,
    NewsSentiment,
    NewsBiasAnalysis,
    NewsSearchQuery,
    NewsSearchResult
)

from .contracts import (
    IBrowserManager,
    INewsCrawler,
    INewsAnalyzer,
    INewsRepository,
    INewsCache,
    INewsNotifier
)

from .services import (
    NewsService,
    NewsCrawlingService,
    NewsAnalysisService
)

from .implementations import (
    NaverNewsCrawler,
    NaverMediaCrawler,
    MockNewsAnalyzer
)

from .controllers import (
    NewsController,
    NewsCrawlingController
)

from .config import (
    get_news_domain_config,
    NewsDomainConfig,
    NaverCrawlerConfig,
    NewsAnalysisConfig
)

__all__ = [
    # Models
    "NewsArticle",
    "NewsCrawlRequest",
    "NewsCrawlResult",
    "NewsAnalysisRequest",
    "NewsAnalysisResult",
    "NewsKeyword",
    "NewsSentiment",
    "NewsBiasAnalysis",
    "NewsSearchQuery",
    "NewsSearchResult",

    # Interfaces
    "IBrowserManager",
    "INewsCrawler",
    "INewsAnalyzer",
    "INewsRepository",
    "INewsCache",
    "INewsNotifier",

    # Services
    "NewsService",
    "NewsCrawlingService",
    "NewsAnalysisService",

    # Implementations
    "NaverNewsCrawler",
    "NaverMediaCrawler",
    "MockNewsAnalyzer",

    # Controllers
    "NewsController",
    "NewsCrawlingController",

    # Config
    "get_news_domain_config",
    "NewsDomainConfig",
    "NaverCrawlerConfig",
    "NewsAnalysisConfig",
]