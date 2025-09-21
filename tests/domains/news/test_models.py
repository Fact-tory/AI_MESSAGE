"""
뉴스 도메인 모델 테스트
Tests for News Domain Models
"""

import pytest
from datetime import datetime
from typing import List

from domains.news.models import (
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


class TestNewsArticle:
    """NewsArticle 모델 테스트"""

    def test_create_minimal_article(self):
        """최소 필수 필드로 기사 생성 테스트"""
        article: NewsArticle = {
            "title": "테스트 뉴스",
            "content": "테스트 내용입니다.",
            "url": "https://example.com/news/1",
            "outlet": None,
            "author": None,
            "published_at": None,
            "category": None,
            "crawled_at": None,
            "source_type": None
        }

        assert article["title"] == "테스트 뉴스"
        assert article["content"] == "테스트 내용입니다."
        assert article["url"] == "https://example.com/news/1"

    def test_create_full_article(self):
        """모든 필드가 있는 기사 생성 테스트"""
        now = datetime.now()

        article: NewsArticle = {
            "title": "완전한 뉴스 기사",
            "content": "상세한 뉴스 내용입니다.",
            "url": "https://news.example.com/article/123",
            "outlet": "예시뉴스",
            "author": "김기자",
            "published_at": now,
            "category": "정치",
            "crawled_at": now,
            "source_type": "naver_news"
        }

        assert article["outlet"] == "예시뉴스"
        assert article["author"] == "김기자"
        assert article["category"] == "정치"
        assert article["source_type"] == "naver_news"


class TestNewsCrawlRequest:
    """NewsCrawlRequest 모델 테스트"""

    def test_create_crawl_request(self):
        """크롤링 요청 생성 테스트"""
        request: NewsCrawlRequest = {
            "url": "https://news.naver.com/article/123",
            "crawler_type": "naver_news",
            "options": {"timeout": 30},
            "max_articles": 10,
            "include_content": True,
            "include_comments": False
        }

        assert request["crawler_type"] == "naver_news"
        assert request["max_articles"] == 10
        assert request["include_content"] is True
        assert request["include_comments"] is False

    def test_crawler_type_validation(self):
        """크롤러 타입 검증 테스트"""
        valid_types = ["naver_news", "naver_search", "naver_media"]

        for crawler_type in valid_types:
            request: NewsCrawlRequest = {
                "url": "https://example.com",
                "crawler_type": crawler_type,
                "options": None,
                "max_articles": None,
                "include_content": True,
                "include_comments": False
            }
            assert request["crawler_type"] in valid_types


class TestNewsAnalysisRequest:
    """NewsAnalysisRequest 모델 테스트"""

    def test_create_analysis_request(self):
        """분석 요청 생성 테스트"""
        article: NewsArticle = {
            "title": "테스트",
            "content": "내용",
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
            "analysis_types": ["category", "sentiment", "keywords"],
            "use_enhanced_analysis": True,
            "category_hint": "정치"
        }

        assert len(request["analysis_types"]) == 3
        assert "category" in request["analysis_types"]
        assert request["use_enhanced_analysis"] is True
        assert request["category_hint"] == "정치"

    def test_analysis_types_validation(self):
        """분석 타입 검증 테스트"""
        valid_types = ["category", "sentiment", "keywords", "summary", "bias"]

        article: NewsArticle = {
            "title": "테스트",
            "content": "내용",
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
            "analysis_types": valid_types,
            "use_enhanced_analysis": False,
            "category_hint": None
        }

        for analysis_type in request["analysis_types"]:
            assert analysis_type in valid_types


class TestNewsKeyword:
    """NewsKeyword 모델 테스트"""

    def test_create_keyword(self):
        """키워드 생성 테스트"""
        keyword: NewsKeyword = {
            "term": "인공지능",
            "importance": 0.85,
            "type": "entity",
            "context": "AI 기술 발전"
        }

        assert keyword["term"] == "인공지능"
        assert keyword["importance"] == 0.85
        assert keyword["type"] == "entity"
        assert keyword["context"] == "AI 기술 발전"

    def test_keyword_types(self):
        """키워드 타입 검증 테스트"""
        valid_types = ["entity", "concept", "action", "compound"]

        for keyword_type in valid_types:
            keyword: NewsKeyword = {
                "term": "테스트",
                "importance": 0.5,
                "type": keyword_type,
                "context": "테스트 컨텍스트"
            }
            assert keyword["type"] in valid_types


class TestNewsSentiment:
    """NewsSentiment 모델 테스트"""

    def test_create_sentiment(self):
        """감성 분석 결과 생성 테스트"""
        sentiment: NewsSentiment = {
            "label": "POSITIVE",
            "score": 0.75,
            "confidence": 0.9
        }

        assert sentiment["label"] == "POSITIVE"
        assert sentiment["score"] == 0.75
        assert sentiment["confidence"] == 0.9

    def test_sentiment_labels(self):
        """감성 라벨 검증 테스트"""
        valid_labels = ["POSITIVE", "NEGATIVE", "NEUTRAL"]

        for label in valid_labels:
            sentiment: NewsSentiment = {
                "label": label,
                "score": 0.5,
                "confidence": 0.8
            }
            assert sentiment["label"] in valid_labels


class TestNewsBiasAnalysis:
    """NewsBiasAnalysis 모델 테스트"""

    def test_create_bias_analysis(self):
        """편향성 분석 결과 생성 테스트"""
        bias: NewsBiasAnalysis = {
            "political_bias": "neutral",
            "bias_score": 0.1,
            "objectivity_score": 0.85,
            "factual_ratio": 0.9
        }

        assert bias["political_bias"] == "neutral"
        assert bias["bias_score"] == 0.1
        assert bias["objectivity_score"] == 0.85
        assert bias["factual_ratio"] == 0.9

    def test_political_bias_types(self):
        """정치적 편향 타입 검증 테스트"""
        valid_types = ["progressive", "conservative", "neutral"]

        for bias_type in valid_types:
            bias: NewsBiasAnalysis = {
                "political_bias": bias_type,
                "bias_score": 0.0,
                "objectivity_score": 1.0,
                "factual_ratio": 1.0
            }
            assert bias["political_bias"] in valid_types


class TestNewsSearchQuery:
    """NewsSearchQuery 모델 테스트"""

    def test_create_search_query(self):
        """검색 쿼리 생성 테스트"""
        query: NewsSearchQuery = {
            "keyword": "인공지능",
            "date_from": None,
            "date_to": None,
            "category": "IT",
            "outlet": "테크뉴스",
            "sort_by": "relevance",
            "limit": 20
        }

        assert query["keyword"] == "인공지능"
        assert query["category"] == "IT"
        assert query["outlet"] == "테크뉴스"
        assert query["sort_by"] == "relevance"
        assert query["limit"] == 20

    def test_sort_options(self):
        """정렬 옵션 검증 테스트"""
        valid_sorts = ["relevance", "date", "popularity"]

        for sort_by in valid_sorts:
            query: NewsSearchQuery = {
                "keyword": "테스트",
                "date_from": None,
                "date_to": None,
                "category": None,
                "outlet": None,
                "sort_by": sort_by,
                "limit": 10
            }
            assert query["sort_by"] in valid_sorts


@pytest.fixture
def sample_article() -> NewsArticle:
    """테스트용 샘플 기사"""
    return {
        "title": "테스트 뉴스 기사",
        "content": "이것은 테스트용 뉴스 기사입니다.",
        "url": "https://example.com/news/test",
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
            "term": "키워드1",
            "importance": 0.9,
            "type": "entity",
            "context": "컨텍스트1"
        },
        {
            "term": "키워드2",
            "importance": 0.7,
            "type": "concept",
            "context": "컨텍스트2"
        }
    ]


class TestComplexModels:
    """복합 모델 테스트"""

    def test_crawl_result_with_articles(self, sample_article):
        """기사가 포함된 크롤링 결과 테스트"""
        request: NewsCrawlRequest = {
            "url": "https://example.com",
            "crawler_type": "naver_news",
            "options": None,
            "max_articles": 1,
            "include_content": True,
            "include_comments": False
        }

        result: NewsCrawlResult = {
            "success": True,
            "request": request,
            "articles": [sample_article],
            "total_found": 1,
            "total_crawled": 1,
            "processing_time": 2.5,
            "error": None
        }

        assert result["success"] is True
        assert len(result["articles"]) == 1
        assert result["articles"][0]["title"] == "테스트 뉴스 기사"

    def test_analysis_result_with_all_components(self, sample_keywords):
        """모든 분석 결과가 포함된 테스트"""
        sentiment: NewsSentiment = {
            "label": "POSITIVE",
            "score": 0.8,
            "confidence": 0.95
        }

        bias: NewsBiasAnalysis = {
            "political_bias": "neutral",
            "bias_score": 0.0,
            "objectivity_score": 0.9,
            "factual_ratio": 0.85
        }

        result: NewsAnalysisResult = {
            "success": True,
            "article_id": "test-123",
            "category": "IT",
            "sentiment": sentiment,
            "keywords": sample_keywords,
            "summary": "테스트 요약",
            "bias_analysis": bias,
            "analyzed_at": datetime.now(),
            "processing_time": 1.5,
            "model_used": "test-model",
            "error": None
        }

        assert result["success"] is True
        assert result["category"] == "IT"
        assert result["sentiment"]["label"] == "POSITIVE"
        assert len(result["keywords"]) == 2
        assert result["bias_analysis"]["political_bias"] == "neutral"

    def test_search_result_with_articles(self, sample_article):
        """기사가 포함된 검색 결과 테스트"""
        query: NewsSearchQuery = {
            "keyword": "테스트",
            "date_from": None,
            "date_to": None,
            "category": None,
            "outlet": None,
            "sort_by": "relevance",
            "limit": 10
        }

        result: NewsSearchResult = {
            "query": query,
            "articles": [sample_article],
            "total_count": 1,
            "has_more": False,
            "next_page_token": None
        }

        assert result["query"]["keyword"] == "테스트"
        assert len(result["articles"]) == 1
        assert result["has_more"] is False