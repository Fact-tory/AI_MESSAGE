"""
뉴스 도메인 인터페이스 테스트
Tests for News Domain Interfaces
"""

import pytest
from abc import ABC
from unittest.mock import AsyncMock, MagicMock
from datetime import datetime
from typing import List, Optional

from domains.news.interfaces import (
    INewsCrawler,
    INewsAnalyzer,
    INewsRepository,
    INewsCache,
    INewsNotifier
)
from domains.news.models import (
    NewsArticle,
    NewsCrawlRequest,
    NewsCrawlResult,
    NewsAnalysisRequest,
    NewsAnalysisResult,
    NewsSearchQuery,
    NewsSearchResult
)


class TestINewsCrawler:
    """뉴스 크롤러 인터페이스 테스트"""

    def test_interface_is_abstract(self):
        """인터페이스가 추상 클래스인지 테스트"""
        assert issubclass(INewsCrawler, ABC)

        # 직접 인스턴스화 시도하면 에러 발생
        with pytest.raises(TypeError):
            INewsCrawler()

    def test_interface_methods_exist(self):
        """필수 메서드들이 정의되어 있는지 테스트"""
        methods = ['crawl', 'validate_url', 'get_supported_domains']

        for method in methods:
            assert hasattr(INewsCrawler, method)
            assert callable(getattr(INewsCrawler, method))

    @pytest.mark.asyncio
    async def test_mock_implementation(self):
        """목 구현체 테스트"""
        # 목 크롤러 생성
        mock_crawler = AsyncMock(spec=INewsCrawler)

        # 테스트 데이터
        request: NewsCrawlRequest = {
            "url": "https://news.naver.com/test",
            "crawler_type": "naver_news",
            "options": None,
            "max_articles": 1,
            "include_content": True,
            "include_comments": False
        }

        expected_result: NewsCrawlResult = {
            "success": True,
            "request": request,
            "articles": [],
            "total_found": 0,
            "total_crawled": 0,
            "processing_time": 1.0,
            "error": None
        }

        # 목 동작 설정
        mock_crawler.crawl.return_value = expected_result
        mock_crawler.validate_url.return_value = True
        mock_crawler.get_supported_domains.return_value = ["news.naver.com"]

        # 테스트 실행
        result = await mock_crawler.crawl(request)
        url_valid = await mock_crawler.validate_url("https://news.naver.com/test")
        domains = mock_crawler.get_supported_domains()

        # 검증
        assert result == expected_result
        assert url_valid is True
        assert "news.naver.com" in domains


class TestINewsAnalyzer:
    """뉴스 분석기 인터페이스 테스트"""

    def test_interface_is_abstract(self):
        """인터페이스가 추상 클래스인지 테스트"""
        assert issubclass(INewsAnalyzer, ABC)

        with pytest.raises(TypeError):
            INewsAnalyzer()

    def test_interface_methods_exist(self):
        """필수 메서드들이 정의되어 있는지 테스트"""
        methods = ['analyze', 'analyze_batch', 'get_supported_analysis_types']

        for method in methods:
            assert hasattr(INewsAnalyzer, method)
            assert callable(getattr(INewsAnalyzer, method))

    @pytest.mark.asyncio
    async def test_mock_implementation(self):
        """목 구현체 테스트"""
        mock_analyzer = AsyncMock(spec=INewsAnalyzer)

        # 테스트 데이터
        article: NewsArticle = {
            "title": "테스트 뉴스",
            "content": "테스트 내용",
            "url": "https://example.com",
            "outlet": None,
            "author": None,
            "published_at": None,
            "category": None,
            "crawled_at": None,
            "source_type": None
        }

        request: NewsAnalysisRequest = {
            "article": article,
            "analysis_types": ["category", "sentiment"],
            "use_enhanced_analysis": True,
            "category_hint": None
        }

        expected_result: NewsAnalysisResult = {
            "success": True,
            "article_id": "test-123",
            "category": "IT",
            "sentiment": None,
            "keywords": None,
            "summary": None,
            "bias_analysis": None,
            "analyzed_at": datetime.now(),
            "processing_time": 0.5,
            "model_used": "test-model",
            "error": None
        }

        # 목 동작 설정
        mock_analyzer.analyze.return_value = expected_result
        mock_analyzer.analyze_batch.return_value = [expected_result]
        mock_analyzer.get_supported_analysis_types.return_value = ["category", "sentiment", "keywords"]

        # 테스트 실행
        result = await mock_analyzer.analyze(request)
        batch_results = await mock_analyzer.analyze_batch([request])
        types = mock_analyzer.get_supported_analysis_types()

        # 검증
        assert result == expected_result
        assert len(batch_results) == 1
        assert "category" in types


class TestINewsRepository:
    """뉴스 저장소 인터페이스 테스트"""

    def test_interface_is_abstract(self):
        """인터페이스가 추상 클래스인지 테스트"""
        assert issubclass(INewsRepository, ABC)

        with pytest.raises(TypeError):
            INewsRepository()

    def test_interface_methods_exist(self):
        """필수 메서드들이 정의되어 있는지 테스트"""
        methods = ['save_article', 'get_article', 'search_articles', 'save_analysis_result']

        for method in methods:
            assert hasattr(INewsRepository, method)
            assert callable(getattr(INewsRepository, method))

    @pytest.mark.asyncio
    async def test_mock_implementation(self):
        """목 구현체 테스트"""
        mock_repository = AsyncMock(spec=INewsRepository)

        # 테스트 데이터
        article: NewsArticle = {
            "title": "테스트 뉴스",
            "content": "테스트 내용",
            "url": "https://example.com",
            "outlet": None,
            "author": None,
            "published_at": None,
            "category": None,
            "crawled_at": None,
            "source_type": None
        }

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
            "articles": [article],
            "total_count": 1,
            "has_more": False,
            "next_page_token": None
        }

        # 목 동작 설정
        mock_repository.save_article.return_value = "article-123"
        mock_repository.get_article.return_value = article
        mock_repository.search_articles.return_value = search_result
        mock_repository.save_analysis_result.return_value = "analysis-123"

        # 테스트 실행
        article_id = await mock_repository.save_article(article)
        retrieved_article = await mock_repository.get_article("article-123")
        search_results = await mock_repository.search_articles(query)
        analysis_id = await mock_repository.save_analysis_result({})

        # 검증
        assert article_id == "article-123"
        assert retrieved_article == article
        assert len(search_results["articles"]) == 1
        assert analysis_id == "analysis-123"


class TestINewsCache:
    """뉴스 캐시 인터페이스 테스트"""

    def test_interface_is_abstract(self):
        """인터페이스가 추상 클래스인지 테스트"""
        assert issubclass(INewsCache, ABC)

        with pytest.raises(TypeError):
            INewsCache()

    def test_interface_methods_exist(self):
        """필수 메서드들이 정의되어 있는지 테스트"""
        methods = ['get_cached_article', 'cache_article', 'get_cached_analysis', 'cache_analysis']

        for method in methods:
            assert hasattr(INewsCache, method)
            assert callable(getattr(INewsCache, method))

    @pytest.mark.asyncio
    async def test_mock_implementation(self):
        """목 구현체 테스트"""
        mock_cache = AsyncMock(spec=INewsCache)

        # 테스트 데이터
        article: NewsArticle = {
            "title": "캐시 테스트",
            "content": "캐시 내용",
            "url": "https://cache.example.com",
            "outlet": None,
            "author": None,
            "published_at": None,
            "category": None,
            "crawled_at": None,
            "source_type": None
        }

        analysis_result: NewsAnalysisResult = {
            "success": True,
            "article_id": "cached-123",
            "category": "테스트",
            "sentiment": None,
            "keywords": None,
            "summary": None,
            "bias_analysis": None,
            "analyzed_at": datetime.now(),
            "processing_time": 0.1,
            "model_used": "cache-model",
            "error": None
        }

        # 목 동작 설정
        mock_cache.get_cached_article.return_value = article
        mock_cache.cache_article.return_value = True
        mock_cache.get_cached_analysis.return_value = analysis_result
        mock_cache.cache_analysis.return_value = True

        # 테스트 실행
        cached_article = await mock_cache.get_cached_article("https://cache.example.com")
        cache_success = await mock_cache.cache_article(article, 3600)
        cached_analysis = await mock_cache.get_cached_analysis("cached-123")
        analysis_cache_success = await mock_cache.cache_analysis(analysis_result, 3600)

        # 검증
        assert cached_article == article
        assert cache_success is True
        assert cached_analysis == analysis_result
        assert analysis_cache_success is True


class TestINewsNotifier:
    """뉴스 알림 인터페이스 테스트"""

    def test_interface_is_abstract(self):
        """인터페이스가 추상 클래스인지 테스트"""
        assert issubclass(INewsNotifier, ABC)

        with pytest.raises(TypeError):
            INewsNotifier()

    def test_interface_methods_exist(self):
        """필수 메서드들이 정의되어 있는지 테스트"""
        methods = ['notify_new_article', 'notify_analysis_complete']

        for method in methods:
            assert hasattr(INewsNotifier, method)
            assert callable(getattr(INewsNotifier, method))

    @pytest.mark.asyncio
    async def test_mock_implementation(self):
        """목 구현체 테스트"""
        mock_notifier = AsyncMock(spec=INewsNotifier)

        # 테스트 데이터
        article: NewsArticle = {
            "title": "알림 테스트",
            "content": "알림 내용",
            "url": "https://notification.example.com",
            "outlet": None,
            "author": None,
            "published_at": None,
            "category": None,
            "crawled_at": None,
            "source_type": None
        }

        analysis_result: NewsAnalysisResult = {
            "success": True,
            "article_id": "notification-123",
            "category": "알림",
            "sentiment": None,
            "keywords": None,
            "summary": None,
            "bias_analysis": None,
            "analyzed_at": datetime.now(),
            "processing_time": 0.3,
            "model_used": "notify-model",
            "error": None
        }

        # 목 동작 설정
        mock_notifier.notify_new_article.return_value = True
        mock_notifier.notify_analysis_complete.return_value = True

        # 테스트 실행
        article_notify_success = await mock_notifier.notify_new_article(article)
        analysis_notify_success = await mock_notifier.notify_analysis_complete(analysis_result)

        # 검증
        assert article_notify_success is True
        assert analysis_notify_success is True


class TestInterfaceIntegration:
    """인터페이스 통합 테스트"""

    @pytest.mark.asyncio
    async def test_full_workflow_with_mocks(self):
        """모든 인터페이스를 사용한 완전한 워크플로우 테스트"""
        # 모든 인터페이스 목 생성
        mock_crawler = AsyncMock(spec=INewsCrawler)
        mock_analyzer = AsyncMock(spec=INewsAnalyzer)
        mock_repository = AsyncMock(spec=INewsRepository)
        mock_cache = AsyncMock(spec=INewsCache)
        mock_notifier = AsyncMock(spec=INewsNotifier)

        # 테스트 데이터
        url = "https://example.com/news/1"

        article: NewsArticle = {
            "title": "통합 테스트 뉴스",
            "content": "통합 테스트 내용",
            "url": url,
            "outlet": "통합뉴스",
            "author": "통합기자",
            "published_at": datetime.now(),
            "category": "통합",
            "crawled_at": datetime.now(),
            "source_type": "naver_news"
        }

        crawl_request: NewsCrawlRequest = {
            "url": url,
            "crawler_type": "naver_news",
            "options": None,
            "max_articles": 1,
            "include_content": True,
            "include_comments": False
        }

        crawl_result: NewsCrawlResult = {
            "success": True,
            "request": crawl_request,
            "articles": [article],
            "total_found": 1,
            "total_crawled": 1,
            "processing_time": 2.0,
            "error": None
        }

        analysis_result: NewsAnalysisResult = {
            "success": True,
            "article_id": "integration-123",
            "category": "통합",
            "sentiment": None,
            "keywords": None,
            "summary": "통합 테스트 요약",
            "bias_analysis": None,
            "analyzed_at": datetime.now(),
            "processing_time": 1.0,
            "model_used": "integration-model",
            "error": None
        }

        # 목 동작 설정
        mock_cache.get_cached_article.return_value = None  # 캐시 미스
        mock_crawler.crawl.return_value = crawl_result
        mock_repository.save_article.return_value = "integration-123"
        mock_analyzer.analyze.return_value = analysis_result
        mock_repository.save_analysis_result.return_value = "analysis-integration-123"
        mock_cache.cache_article.return_value = True
        mock_cache.cache_analysis.return_value = True
        mock_notifier.notify_new_article.return_value = True
        mock_notifier.notify_analysis_complete.return_value = True

        # 워크플로우 실행
        # 1. 캐시 확인
        cached = await mock_cache.get_cached_article(url)
        assert cached is None

        # 2. 크롤링
        crawled = await mock_crawler.crawl(crawl_request)
        assert crawled["success"] is True
        assert len(crawled["articles"]) == 1

        # 3. 저장
        article_id = await mock_repository.save_article(article)
        assert article_id == "integration-123"

        # 4. 분석
        analyzed = await mock_analyzer.analyze({
            "article": article,
            "analysis_types": ["category", "summary"],
            "use_enhanced_analysis": True,
            "category_hint": None
        })
        assert analyzed["success"] is True

        # 5. 분석 결과 저장
        analysis_id = await mock_repository.save_analysis_result(analysis_result)
        assert analysis_id == "analysis-integration-123"

        # 6. 캐시 저장
        cache_success = await mock_cache.cache_article(article)
        cache_analysis_success = await mock_cache.cache_analysis(analysis_result)
        assert cache_success is True
        assert cache_analysis_success is True

        # 7. 알림
        notify_article_success = await mock_notifier.notify_new_article(article)
        notify_analysis_success = await mock_notifier.notify_analysis_complete(analysis_result)
        assert notify_article_success is True
        assert notify_analysis_success is True

        # 모든 단계가 성공적으로 완료됨을 확인
        assert True