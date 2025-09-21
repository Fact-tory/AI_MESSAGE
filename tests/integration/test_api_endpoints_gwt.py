#!/usr/bin/env python3
"""
API 엔드포인트 통합 테스트 (Given-When-Then 패턴)
API Endpoints Integration Tests (Given-When-Then Pattern)

실제 뉴스 기사를 사용한 모킹 기반 통합 테스트를 수행합니다.
"""

import pytest
import asyncio
from unittest.mock import AsyncMock, patch, MagicMock
from typing import Dict, Any, List
from datetime import datetime

from shared.fixtures.news_samples import (
    get_all_news_samples,
    get_news_sample_by_category,
)
from domains.content_analysis import LLMNewsAnalyzer
from shared.models.news_analysis_models import (
    CrawlerAnalysisResponse,
    NewsAnalysisResult,
)


class TestNewsAnalysisIntegration:
    """뉴스 분석 통합 테스트 클래스"""

    @pytest.fixture
    def real_news_samples(self):
        """실제 뉴스 샘플 픽스처"""
        return get_all_news_samples()

    @pytest.fixture
    def mock_analysis_response(self):
        """모킹된 분석 응답 픽스처"""
        return {
            "status": "success",
            "data": {
                "analysis": {
                    "category": {
                        "category": "경제",
                        "confidence": 0.95,
                        "alternatives": [{"category": "정치", "confidence": 0.75}],
                    },
                    "sentiment": {"sentiment": "부정", "confidence": 0.88},
                    "bias_analysis": {
                        "political_bias": "중립",
                        "bias_score": 0.0,
                        "bias_indicators": [],
                        "objectivity_score": 0.9,
                        "factual_content_ratio": 0.8,
                    },
                    "keywords": {
                        "keywords": [
                            {
                                "term": "기준금리",
                                "importance": 0.92,
                                "sentence": "한국은행이 19일 기준금리를 3.5%로 동결했다고 발표했습니다.",
                            },
                            {
                                "term": "고금리",
                                "importance": 0.85,
                                "sentence": "하지만 시장에서는 고금리 정책이 장기화될 수 있다는 우려가 확산되고 있습니다.",
                            },
                        ]
                    },
                    "summary": {
                        "summary": "한국은행이 기준금리를 3.5%로 동결했지만, 고금리 정책 장기화에 대한 우려가 확산되고 있습니다.",
                        "content_type": "사실",
                    },
                }
            },
            "meta": {
                "analysis_id": "test-analysis-001",
                "models_used": ["primary", "primary", "primary"],
                "processing_steps": [
                    "categorize",
                    "analyze_sentiment",
                    "extract_keywords",
                    "generate_summary",
                ],
            },
        }

    @pytest.mark.asyncio
    async def test_economic_news_analysis_given_when_then(
        self, real_news_samples, mock_analysis_response
    ):
        """
        Given: 경제 뉴스 기사가 주어졌을 때
        When: LLM 분석을 수행하면
        Then: 정확한 경제 카테고리와 키워드가 추출되어야 한다
        """
        # Given: 경제 뉴스 기사 준비
        economic_news = get_news_sample_by_category("경제")[0]

        # Given: LLM 분석기와 워크플로우 모킹 설정
        analyzer = LLMNewsAnalyzer()

        with patch.object(
            analyzer.workflow, "analyze_news_async", new_callable=AsyncMock
        ) as mock_workflow:
            mock_workflow.return_value = mock_analysis_response

            # When: 뉴스 분석 수행
            result = await analyzer.analyze_crawled_news(economic_news)

            # Then: 결과 검증
            assert result.success is True, "분석이 성공해야 함"
            assert result.result is not None, "분석 결과가 존재해야 함"
            assert result.error is None, "오류가 없어야 함"

            # Then: 카테고리 검증
            analysis_data = result.result.final_result["data"]["analysis"]
            assert (
                analysis_data["category"]["category"] == "경제"
            ), "경제 카테고리로 분류되어야 함"
            assert (
                analysis_data["category"]["confidence"] >= 0.9
            ), "높은 신뢰도를 가져야 함"

            # Then: 키워드 검증
            keywords = analysis_data["keywords"]["keywords"]
            assert len(keywords) >= 2, "최소 2개 이상의 키워드가 추출되어야 함"

            # Then: 워크플로우 호출 검증
            mock_workflow.assert_called_once()
            call_args = mock_workflow.call_args[1]
            assert (
                call_args["text"] == economic_news["content"]
            ), "올바른 텍스트가 전달되어야 함"
            assert (
                call_args["title"] == economic_news["title"]
            ), "올바른 제목이 전달되어야 함"

    @pytest.mark.asyncio
    async def test_political_news_analysis_given_when_then(
        self, real_news_samples, mock_analysis_response
    ):
        """
        Given: 정치 뉴스 기사가 주어졌을 때
        When: LLM 분석을 수행하면
        Then: 정확한 정치 카테고리와 편향성 분석이 수행되어야 한다
        """
        # Given: 정치 뉴스 기사 준비
        political_news = get_news_sample_by_category("정치")[0]

        # Given: 정치 뉴스용 모킹 응답 설정
        political_mock_response = mock_analysis_response.copy()
        political_mock_response["data"]["analysis"]["category"]["category"] = "정치"
        political_mock_response["data"]["analysis"]["bias_analysis"][
            "political_bias"
        ] = "중립"

        # Given: LLM 분석기와 워크플로우 모킹 설정
        analyzer = LLMNewsAnalyzer()

        with patch.object(
            analyzer.workflow, "analyze_news_async", new_callable=AsyncMock
        ) as mock_workflow:
            mock_workflow.return_value = political_mock_response

            # When: 뉴스 분석 수행
            result = await analyzer.analyze_crawled_news(political_news)

            # Then: 결과 검증
            assert result.success is True, "분석이 성공해야 함"

            # Then: 정치 카테고리 검증
            analysis_data = result.result.final_result["data"]["analysis"]
            assert (
                analysis_data["category"]["category"] == "정치"
            ), "정치 카테고리로 분류되어야 함"

            # Then: 편향성 분석 검증
            bias_analysis = analysis_data["bias_analysis"]
            assert (
                "political_bias" in bias_analysis
            ), "정치적 편향성 분석이 포함되어야 함"
            assert "objectivity_score" in bias_analysis, "객관성 점수가 포함되어야 함"

    @pytest.mark.asyncio
    async def test_social_news_analysis_given_when_then(
        self, real_news_samples, mock_analysis_response
    ):
        """
        Given: 사회 뉴스 기사가 주어졌을 때
        When: LLM 분석을 수행하면
        Then: 정확한 사회 카테고리와 감성 분석이 수행되어야 한다
        """
        # Given: 사회 뉴스 기사 준비
        social_news = get_news_sample_by_category("사회")[0]

        # Given: 사회 뉴스용 모킹 응답 설정
        social_mock_response = mock_analysis_response.copy()
        social_mock_response["data"]["analysis"]["category"]["category"] = "사회"
        social_mock_response["data"]["analysis"]["sentiment"]["sentiment"] = "부정"

        # Given: LLM 분석기와 워크플로우 모킹 설정
        analyzer = LLMNewsAnalyzer()

        with patch.object(
            analyzer.workflow, "analyze_news_async", new_callable=AsyncMock
        ) as mock_workflow:
            mock_workflow.return_value = social_mock_response

            # When: 뉴스 분석 수행
            result = await analyzer.analyze_crawled_news(social_news)

            # Then: 결과 검증
            assert result.success is True, "분석이 성공해야 함"

            # Then: 사회 카테고리 검증
            analysis_data = result.result.final_result["data"]["analysis"]
            assert (
                analysis_data["category"]["category"] == "사회"
            ), "사회 카테고리로 분류되어야 함"

            # Then: 감성 분석 검증
            sentiment = analysis_data["sentiment"]
            assert "sentiment" in sentiment, "감성 분석이 포함되어야 함"
            assert "confidence" in sentiment, "신뢰도가 포함되어야 함"

    @pytest.mark.asyncio
    async def test_cultural_news_analysis_given_when_then(
        self, real_news_samples, mock_analysis_response
    ):
        """
        Given: 문화 뉴스 기사가 주어졌을 때
        When: LLM 분석을 수행하면
        Then: 정확한 문화 카테고리와 요약이 생성되어야 한다
        """
        # Given: 문화 뉴스 기사 준비
        cultural_news = get_news_sample_by_category("문화")[0]

        # Given: 문화 뉴스용 모킹 응답 설정
        cultural_mock_response = mock_analysis_response.copy()
        cultural_mock_response["data"]["analysis"]["category"]["category"] = "문화"
        cultural_mock_response["data"]["analysis"]["summary"][
            "summary"
        ] = "BTS 정국이 군 복무 중에도 세계적인 영향력을 지속하고 있습니다."

        # Given: LLM 분석기와 워크플로우 모킹 설정
        analyzer = LLMNewsAnalyzer()

        with patch.object(
            analyzer.workflow, "analyze_news_async", new_callable=AsyncMock
        ) as mock_workflow:
            mock_workflow.return_value = cultural_mock_response

            # When: 뉴스 분석 수행
            result = await analyzer.analyze_crawled_news(cultural_news)

            # Then: 결과 검증
            assert result.success is True, "분석이 성공해야 함"

            # Then: 문화 카테고리 검증
            analysis_data = result.result.final_result["data"]["analysis"]
            assert (
                analysis_data["category"]["category"] == "문화"
            ), "문화 카테고리로 분류되어야 함"

            # Then: 요약 검증
            summary = analysis_data["summary"]
            assert "summary" in summary, "요약이 포함되어야 함"
            assert "content_type" in summary, "콘텐츠 타입이 포함되어야 함"
            assert len(summary["summary"]) > 10, "요약이 충분한 길이여야 함"

    @pytest.mark.asyncio
    async def test_batch_news_analysis_given_when_then(
        self, real_news_samples, mock_analysis_response
    ):
        """
        Given: 여러 뉴스 기사가 주어졌을 때
        When: 배치 분석을 수행하면
        Then: 모든 기사가 성공적으로 분석되어야 한다
        """
        # Given: 다양한 카테고리의 뉴스 기사들 준비
        test_news_samples = real_news_samples[:3]  # 처음 3개만 테스트

        # Given: LLM 분석기와 워크플로우 모킹 설정
        analyzer = LLMNewsAnalyzer()

        with patch.object(
            analyzer.workflow, "analyze_news_async", new_callable=AsyncMock
        ) as mock_workflow:
            mock_workflow.return_value = mock_analysis_response

            # When: 배치 분석 수행
            results = []
            for news_sample in test_news_samples:
                result = await analyzer.analyze_crawled_news(news_sample)
                results.append(result)

            # Then: 모든 분석이 성공해야 함
            assert len(results) == 3, "3개의 분석 결과가 있어야 함"
            for result in results:
                assert result.success is True, "모든 분석이 성공해야 함"
                assert result.result is not None, "모든 분석 결과가 존재해야 함"

            # Then: 워크플로우가 3번 호출되어야 함
            assert mock_workflow.call_count == 3, "워크플로우가 3번 호출되어야 함"

    @pytest.mark.asyncio
    async def test_news_analysis_error_handling_given_when_then(
        self, real_news_samples
    ):
        """
        Given: 잘못된 뉴스 데이터가 주어졌을 때
        When: LLM 분석을 수행하면
        Then: 적절한 오류 처리가 되어야 한다
        """
        # Given: 잘못된 뉴스 데이터 준비 (큐 인터셉트를 통과할 수 있도록 충분한 길이의 데이터 포함)
        invalid_news_data = {
            "title": "테스트 제목입니다",  # 최소 길이 충족
            "content": "테스트 내용입니다. 충분한 길이를 가진 내용입니다. 이 내용은 큐 인터셉트를 통과할 수 있을 만큼 충분히 긴 내용을 포함하고 있습니다. 실제 뉴스 기사와 유사한 길이의 텍스트를 제공합니다.",  # 충분한 길이
            "url": "invalid-url",
            "outlet": None,
            "author": None,
        }

        # Given: LLM 분석기와 워크플로우 모킹 설정 (오류 발생)
        analyzer = LLMNewsAnalyzer()

        with patch.object(
            analyzer.workflow, "analyze_news_async", new_callable=AsyncMock
        ) as mock_workflow:
            mock_workflow.side_effect = Exception("분석 오류 발생")

            # When: 뉴스 분석 수행
            result = await analyzer.analyze_crawled_news(invalid_news_data)

            # Then: 오류 처리가 적절히 되어야 함
            assert result.success is False, "분석이 실패해야 함"
            assert result.error is not None, "오류 메시지가 있어야 함"
            assert result.result is None, "분석 결과가 없어야 함"
            assert "분석 오류 발생" in result.error, "적절한 오류 메시지가 있어야 함"

    @pytest.mark.asyncio
    async def test_news_analysis_performance_given_when_then(
        self, real_news_samples, mock_analysis_response
    ):
        """
        Given: 뉴스 분석 요청이 주어졌을 때
        When: 분석을 수행하면
        Then: 적절한 성능을 보여야 한다
        """
        # Given: 뉴스 기사 준비
        news_sample = real_news_samples[0]

        # Given: LLM 분석기와 워크플로우 모킹 설정
        analyzer = LLMNewsAnalyzer()

        with patch.object(
            analyzer.workflow, "analyze_news_async", new_callable=AsyncMock
        ) as mock_workflow:
            mock_workflow.return_value = mock_analysis_response

            # When: 뉴스 분석 수행 (성능 측정)
            import time

            start_time = time.time()
            result = await analyzer.analyze_crawled_news(news_sample)
            end_time = time.time()

            processing_time = end_time - start_time

            # Then: 성능 검증
            assert result.success is True, "분석이 성공해야 함"
            assert processing_time < 5.0, "분석 시간이 5초 이내여야 함"
            assert result.processing_time > 0, "처리 시간이 기록되어야 함"
            assert (
                result.processing_time < processing_time + 0.1
            ), "처리 시간이 정확해야 함"


class TestQueueInterception:
    """큐 인터셉트 테스트 클래스"""

    @pytest.fixture
    def real_news_samples(self):
        """실제 뉴스 샘플 픽스처"""
        return get_all_news_samples()

    @pytest.fixture
    def mock_analysis_response(self):
        """모킹된 분석 응답 픽스처"""
        return {
            "status": "success",
            "data": {
                "analysis": {
                    "category": {
                        "category": "경제",
                        "confidence": 0.95,
                        "alternatives": [{"category": "정치", "confidence": 0.75}],
                    },
                    "sentiment": {"sentiment": "부정", "confidence": 0.88},
                    "bias_analysis": {
                        "political_bias": "중립",
                        "bias_score": 0.0,
                        "bias_indicators": [],
                        "objectivity_score": 0.9,
                        "factual_content_ratio": 0.8,
                    },
                    "keywords": {
                        "keywords": [
                            {
                                "term": "기준금리",
                                "importance": 0.92,
                                "sentence": "한국은행이 19일 기준금리를 3.5%로 동결했다고 발표했습니다.",
                            }
                        ]
                    },
                    "summary": {
                        "summary": "한국은행이 기준금리를 3.5%로 동결했지만, 고금리 정책 장기화에 대한 우려가 확산되고 있습니다.",
                        "content_type": "사실",
                    },
                }
            },
            "meta": {
                "analysis_id": "test-analysis-001",
                "models_used": ["primary", "primary", "primary"],
                "processing_steps": [
                    "categorize",
                    "analyze_sentiment",
                    "extract_keywords",
                    "generate_summary",
                ],
            },
        }

    @pytest.mark.asyncio
    async def test_queue_interception_given_when_then(
        self, real_news_samples, mock_analysis_response
    ):
        """
        Given: 뉴스 분석 요청이 큐에 전달될 때
        When: 큐 인터셉트가 활성화되면
        Then: 요청이 적절히 인터셉트되어야 한다
        """
        # Given: 뉴스 기사와 큐 인터셉트 설정
        news_sample = real_news_samples[0]
        intercepted_requests = []

        # Given: 큐 인터셉트 함수 정의
        def intercept_queue_request(request_data):
            intercepted_requests.append(request_data)
            return True  # 인터셉트 성공

        # Given: LLM 분석기와 큐 인터셉트 모킹 설정
        analyzer = LLMNewsAnalyzer()

        with patch.object(
            analyzer.workflow, "analyze_news_async", new_callable=AsyncMock
        ) as mock_workflow:
            mock_workflow.return_value = mock_analysis_response

            # When: 큐 인터셉트가 활성화된 상태에서 분석 수행
            with patch(
                "tests.fixtures.queue_interceptor.intercept_queue_request",
                side_effect=intercept_queue_request,
            ):
                result = await analyzer.analyze_crawled_news(news_sample)

            # Then: 인터셉트가 적절히 작동해야 함
            assert result.success is True, "분석이 성공해야 함"
            assert len(intercepted_requests) > 0, "요청이 인터셉트되어야 함"

            # Then: 인터셉트된 요청 데이터 검증
            intercepted_request = intercepted_requests[0]
            assert "title" in intercepted_request, "제목이 인터셉트되어야 함"
            assert "content" in intercepted_request, "내용이 인터셉트되어야 함"
            assert (
                intercepted_request["title"] == news_sample["title"]
            ), "올바른 제목이 인터셉트되어야 함"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
