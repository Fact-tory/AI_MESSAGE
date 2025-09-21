"""
뉴스 도메인 서비스 테스트
Tests for News Domain Services
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime
from typing import List

from domains.news.services import (
    NewsService,
    NewsCrawlingService,
    NewsAnalysisService
)
from domains.news.interfaces import (
    INewsCrawler,
    INewsAnalyzer,
    INewsRepository,
    INewsCache
)
from domains.news.models import (
    NewsArticle,
    NewsCrawlRequest,
    NewsCrawlResult,
    NewsAnalysisRequest,
    NewsAnalysisResult,
    NewsKeyword,
    NewsSentiment,
    NewsSearchQuery,
    NewsSearchResult
)


@pytest.fixture
def sample_article() -> NewsArticle:
    """테스트용 샘플 기사"""
    return {
        "title": "테스트 뉴스 기사",
        "content": "이것은 테스트용 뉴스 기사 내용입니다.",
        "url": "https://news.example.com/test-article",
        "outlet": "테스트뉴스",
        "author": "테스트기자",
        "published_at": datetime.now(),
        "category": "테스트",
        "crawled_at": datetime.now(),
        "source_type": "naver_news"
    }


@pytest.fixture
def sample_keywords() -> List[NewsKeyword]:
    """테스트용 키워드 목록"""
    return [
        {
            "term": "테스트",
            "importance": 0.9,
            "type": "entity",
            "context": "테스트 컨텍스트"
        },
        {
            "term": "뉴스",
            "importance": 0.8,
            "type": "concept",
            "context": "뉴스 컨텍스트"
        }
    ]


@pytest.fixture
def mock_crawler():
    """목 크롤러"""
    return AsyncMock(spec=INewsCrawler)


@pytest.fixture
def mock_analyzer():
    """목 분석기"""
    return AsyncMock(spec=INewsAnalyzer)


@pytest.fixture
def mock_repository():
    """목 저장소"""
    return AsyncMock(spec=INewsRepository)


@pytest.fixture
def mock_cache():
    """목 캐시"""
    return AsyncMock(spec=INewsCache)


class TestNewsService:
    """NewsService 테스트"""

    @pytest.fixture
    def news_service(self, mock_crawler, mock_analyzer, mock_repository, mock_cache):
        """뉴스 서비스 인스턴스"""
        with patch('domains.news.services.get_news_domain_config') as mock_config:
            mock_config.return_value = MagicMock()
            return NewsService(
                crawler=mock_crawler,
                analyzer=mock_analyzer,
                repository=mock_repository,
                cache=mock_cache
            )

    @pytest.mark.asyncio
    async def test_crawl_and_analyze_cache_hit(self, news_service, mock_cache, sample_article):
        """캐시 히트 시나리오 테스트"""
        url = "https://news.example.com/cached-article"

        # 캐시된 기사와 분석 결과
        cached_analysis = {
            "success": True,
            "article_id": "cached-123",
            "category": "캐시",
            "sentiment": None,
            "keywords": None,
            "summary": None,
            "bias_analysis": None,
            "analyzed_at": datetime.now(),
            "processing_time": 0.1,
            "model_used": "cache-model",
            "error": None
        }

        # 목 설정
        mock_cache.get_cached_article.return_value = sample_article
        mock_cache.get_cached_analysis.return_value = cached_analysis

        # 테스트 실행
        result = await news_service.crawl_and_analyze(url)

        # 검증
        assert result["success"] is True
        assert result["from_cache"] is True
        assert result["article"] == sample_article
        assert result["analysis"] == cached_analysis

        # 크롤러와 분석기가 호출되지 않았는지 확인
        news_service.crawler.crawl.assert_not_called()
        news_service.analyzer.analyze.assert_not_called()

    @pytest.mark.asyncio
    async def test_crawl_and_analyze_cache_miss(
        self, news_service, mock_crawler, mock_analyzer, mock_repository, mock_cache, sample_article
    ):
        """캐시 미스 시나리오 테스트"""
        url = "https://news.naver.com/new-article"

        # 크롤링 결과
        crawl_result = {
            "success": True,
            "articles": [sample_article],
            "total_found": 1,
            "total_crawled": 1,
            "processing_time": 2.0,
            "error": None
        }

        # 분석 결과
        analysis_result = {
            "success": True,
            "article_id": "new-123",
            "category": "정치",
            "sentiment": {
                "label": "NEUTRAL",
                "score": 0.5,
                "confidence": 0.8
            },
            "keywords": [],
            "summary": "요약",
            "bias_analysis": None,
            "analyzed_at": datetime.now(),
            "processing_time": 1.0,
            "model_used": "analysis-model",
            "error": None
        }

        # 목 설정
        mock_cache.get_cached_article.return_value = None  # 캐시 미스
        mock_crawler.crawl.return_value = crawl_result
        mock_repository.save_article.return_value = "new-123"
        mock_analyzer.analyze.return_value = analysis_result
        mock_repository.save_analysis_result.return_value = "analysis-new-123"
        mock_cache.cache_article.return_value = True
        mock_cache.cache_analysis.return_value = True

        # 테스트 실행
        result = await news_service.crawl_and_analyze(url, include_analysis=True)

        # 검증
        assert result["success"] is True
        assert result["from_cache"] is False
        assert result["article"] == sample_article
        assert result["analysis"] == analysis_result

        # 모든 단계가 호출되었는지 확인
        mock_cache.get_cached_article.assert_called_once_with(url)
        mock_crawler.crawl.assert_called_once()
        mock_repository.save_article.assert_called_once()
        mock_analyzer.analyze.assert_called_once()
        mock_cache.cache_article.assert_called_once()
        mock_cache.cache_analysis.assert_called_once()

    @pytest.mark.asyncio
    async def test_crawl_and_analyze_without_analysis(
        self, news_service, mock_crawler, mock_cache, sample_article
    ):
        """분석 없이 크롤링만 하는 테스트"""
        url = "https://news.example.com/crawl-only"

        crawl_result = {
            "success": True,
            "articles": [sample_article],
            "total_found": 1,
            "total_crawled": 1,
            "processing_time": 1.5,
            "error": None
        }

        # 목 설정
        mock_cache.get_cached_article.return_value = None
        mock_crawler.crawl.return_value = crawl_result

        # 테스트 실행
        result = await news_service.crawl_and_analyze(url, include_analysis=False)

        # 검증
        assert result["success"] is True
        assert result["analysis"] is None
        news_service.analyzer.analyze.assert_not_called()

    @pytest.mark.asyncio
    async def test_crawl_and_analyze_crawling_failure(self, news_service, mock_crawler, mock_cache):
        """크롤링 실패 시나리오 테스트"""
        url = "https://invalid.example.com"

        crawl_result = {
            "success": False,
            "error": "크롤링 실패",
            "articles": []
        }

        # 목 설정
        mock_cache.get_cached_article.return_value = None
        mock_crawler.crawl.return_value = crawl_result

        # 테스트 실행
        result = await news_service.crawl_and_analyze(url)

        # 검증
        assert result["success"] is False
        assert "error" in result
        news_service.analyzer.analyze.assert_not_called()

    @pytest.mark.asyncio
    async def test_search_news(self, news_service, mock_repository, sample_article):
        """뉴스 검색 테스트"""
        query: NewsSearchQuery = {
            "keyword": "테스트",
            "date_from": None,
            "date_to": None,
            "category": None,
            "outlet": None,
            "sort_by": "relevance",
            "limit": 10
        }

        search_result: NewsSearchResult = {
            "query": query,
            "articles": [sample_article],
            "total_count": 1,
            "has_more": False,
            "next_page_token": None
        }

        # 목 설정
        mock_repository.search_articles.return_value = search_result

        # 테스트 실행
        result = await news_service.search_news(query)

        # 검증
        assert result == search_result
        mock_repository.search_articles.assert_called_once_with(query)

    @pytest.mark.asyncio
    async def test_search_news_without_repository(self, mock_crawler, mock_analyzer):
        """저장소 없이 검색 시도 시 에러 테스트"""
        news_service = NewsService(
            crawler=mock_crawler,
            analyzer=mock_analyzer,
            repository=None,
            cache=None
        )

        query: NewsSearchQuery = {
            "keyword": "테스트",
            "date_from": None,
            "date_to": None,
            "category": None,
            "outlet": None,
            "sort_by": "relevance",
            "limit": 10
        }

        # 테스트 실행 및 검증
        with pytest.raises(ValueError, match="검색 기능을 사용하려면 repository가 필요합니다"):
            await news_service.search_news(query)

    def test_determine_crawler_type(self, news_service):
        """크롤러 타입 결정 테스트"""
        test_cases = [
            ("https://news.naver.com/article/123", "naver_news"),
            ("https://n.news.naver.com/article/456", "naver_news"),
            ("https://search.naver.com/search.naver?query=test", "naver_search"),
            ("https://news.daum.net/article/789", "naver_media"),
            ("https://news.kakao.com/article/999", "naver_media"),
            ("https://unknown.site.com/news", "naver_news"),  # 기본값
        ]

        for url, expected_type in test_cases:
            result = news_service._determine_crawler_type(url)
            assert result == expected_type

    @pytest.mark.asyncio
    async def test_get_trending_keywords(self, news_service):
        """인기 키워드 조회 테스트"""
        # 기본 10개
        keywords = await news_service.get_trending_keywords()
        assert len(keywords) == 10
        assert "정치" in keywords

        # 5개 제한
        keywords_limited = await news_service.get_trending_keywords(limit=5)
        assert len(keywords_limited) == 5


class TestNewsCrawlingService:
    """NewsCrawlingService 테스트"""

    @pytest.fixture
    def crawling_service(self, mock_crawler):
        """크롤링 서비스 인스턴스"""
        return NewsCrawlingService(crawler=mock_crawler)

    @pytest.mark.asyncio
    async def test_crawl_multiple_urls_success(self, crawling_service, mock_crawler, sample_article):
        """여러 URL 병렬 크롤링 성공 테스트"""
        urls = [
            "https://news.naver.com/article/1",
            "https://news.naver.com/article/2"
        ]

        # 각 URL에 대한 크롤링 결과
        crawl_results = [
            {
                "success": True,
                "articles": [sample_article],
                "total_found": 1,
                "total_crawled": 1,
                "processing_time": 1.0,
                "error": None
            },
            {
                "success": True,
                "articles": [sample_article],
                "total_found": 1,
                "total_crawled": 1,
                "processing_time": 1.2,
                "error": None
            }
        ]

        # 목 설정
        mock_crawler.crawl.side_effect = crawl_results

        # 테스트 실행
        results = await crawling_service.crawl_multiple_urls(urls)

        # 검증
        assert len(results) == 2
        assert all(result["success"] for result in results)
        assert mock_crawler.crawl.call_count == 2

    @pytest.mark.asyncio
    async def test_crawl_multiple_urls_with_exception(self, crawling_service, mock_crawler, sample_article):
        """일부 URL에서 예외 발생 시 테스트"""
        urls = [
            "https://news.naver.com/article/1",
            "https://invalid.url.com/article/2"
        ]

        # 첫 번째는 성공, 두 번째는 예외
        mock_crawler.crawl.side_effect = [
            {
                "success": True,
                "articles": [sample_article],
                "total_found": 1,
                "total_crawled": 1,
                "processing_time": 1.0,
                "error": None
            },
            Exception("크롤링 실패")
        ]

        # 테스트 실행
        results = await crawling_service.crawl_multiple_urls(urls)

        # 검증
        assert len(results) == 2
        assert results[0]["success"] is True
        assert results[1]["success"] is False
        assert "크롤링 실패" in results[1]["error"]

    def test_determine_crawler_type(self, crawling_service):
        """크롤러 타입 결정 테스트"""
        test_cases = [
            ("https://news.naver.com/article/123", "naver_news"),
            ("https://search.naver.com/search.naver", "naver_search"),
            ("https://news.daum.net/article/789", "naver_media"),
            ("https://unknown.com/news", "naver_news"),
        ]

        for url, expected_type in test_cases:
            result = crawling_service._determine_crawler_type(url)
            assert result == expected_type


class TestNewsAnalysisService:
    """NewsAnalysisService 테스트"""

    @pytest.fixture
    def analysis_service(self, mock_analyzer):
        """분석 서비스 인스턴스"""
        return NewsAnalysisService(analyzer=mock_analyzer)

    @pytest.mark.asyncio
    async def test_batch_analyze(self, analysis_service, mock_analyzer, sample_article):
        """배치 분석 테스트"""
        articles = [sample_article, sample_article]

        analysis_results = [
            {
                "success": True,
                "article_id": "batch-1",
                "category": "테스트1",
                "sentiment": None,
                "keywords": None,
                "summary": None,
                "bias_analysis": None,
                "analyzed_at": datetime.now(),
                "processing_time": 0.5,
                "model_used": "batch-model",
                "error": None
            },
            {
                "success": True,
                "article_id": "batch-2",
                "category": "테스트2",
                "sentiment": None,
                "keywords": None,
                "summary": None,
                "bias_analysis": None,
                "analyzed_at": datetime.now(),
                "processing_time": 0.6,
                "model_used": "batch-model",
                "error": None
            }
        ]

        # 목 설정
        mock_analyzer.analyze_batch.return_value = analysis_results

        # 테스트 실행
        results = await analysis_service.batch_analyze(articles)

        # 검증
        assert len(results) == 2
        assert all(result["success"] for result in results)
        mock_analyzer.analyze_batch.assert_called_once()

    @pytest.mark.asyncio
    async def test_analyze_trends(self, analysis_service, mock_analyzer, sample_article, sample_keywords):
        """트렌드 분석 테스트"""
        articles = [sample_article]

        analysis_results = [
            {
                "success": True,
                "article_id": "trend-1",
                "category": "트렌드",
                "sentiment": {
                    "label": "POSITIVE",
                    "score": 0.8,
                    "confidence": 0.9
                },
                "keywords": sample_keywords,
                "summary": None,
                "bias_analysis": None,
                "analyzed_at": datetime.now(),
                "processing_time": 1.0,
                "model_used": "trend-model",
                "error": None
            }
        ]

        # 목 설정
        mock_analyzer.analyze_batch.return_value = analysis_results

        # 테스트 실행
        trends = await analysis_service.analyze_trends(articles)

        # 검증
        assert "top_keywords" in trends
        assert "sentiment_distribution" in trends
        assert "total_analyzed" in trends
        assert "analysis_success_rate" in trends

        # 키워드 빈도 확인
        assert len(trends["top_keywords"]) > 0
        assert trends["top_keywords"][0][0] in ["테스트", "뉴스"]

        # 감성 분포 확인
        assert trends["sentiment_distribution"]["POSITIVE"] == 1
        assert trends["sentiment_distribution"]["NEGATIVE"] == 0
        assert trends["sentiment_distribution"]["NEUTRAL"] == 0

        # 성공률 확인
        assert trends["analysis_success_rate"] == 1.0

    @pytest.mark.asyncio
    async def test_analyze_trends_with_failures(self, analysis_service, mock_analyzer, sample_article):
        """실패가 포함된 트렌드 분석 테스트"""
        articles = [sample_article, sample_article]

        analysis_results = [
            {
                "success": True,
                "keywords": [{"term": "성공", "importance": 0.9, "type": "entity", "context": "성공 컨텍스트"}],
                "sentiment": {"label": "POSITIVE", "score": 0.8, "confidence": 0.9}
            },
            {
                "success": False,
                "error": "분석 실패",
                "keywords": None,
                "sentiment": None
            }
        ]

        # 목 설정
        mock_analyzer.analyze_batch.return_value = analysis_results

        # 테스트 실행
        trends = await analysis_service.analyze_trends(articles)

        # 검증 - 실패한 분석은 제외되고 성공한 것만 집계
        assert trends["total_analyzed"] == 1
        assert trends["analysis_success_rate"] == 0.5
        assert len(trends["top_keywords"]) == 1
        assert trends["top_keywords"][0][0] == "성공"