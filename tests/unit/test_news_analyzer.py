#!/usr/bin/env python3
"""
뉴스 분석기 단위 테스트
News Analyzer Unit Tests

NewsAnalyzer 클래스의 단위 테스트를 수행합니다.
"""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime

from domains.content_analysis import LLMNewsAnalyzer
from shared.models.news_analysis_models import CrawlerAnalysisResponse


class TestNewsAnalyzer:
    """뉴스 분석기 테스트 클래스"""

    @pytest.fixture
    def news_analyzer(self):
        """뉴스 분석기 픽스처"""
        return LLMNewsAnalyzer()

    @pytest.fixture
    def sample_news_data(self):
        """샘플 뉴스 데이터 픽스처"""
        from shared.fixtures.news_samples import get_unit_test_sample_data

        return get_unit_test_sample_data()

    @pytest.fixture
    def mock_analysis_result(self):
        """모의 분석 결과 픽스처"""
        return {
            "status": "success",  # 성공 상태 추가
            "data": {
                "analysis": {
                    "category": {"category": "경제", "confidence": 0.95},
                    "sentiment": {"sentiment": "긍정", "confidence": 0.90},
                    "keywords": {
                        "keywords": [
                            {
                                "term": "테스트",
                                "importance": 0.8,
                                "sentence": "테스트 뉴스 제목",
                            }
                        ]
                    },
                    "summary": {"summary": "테스트 뉴스 요약", "content_type": "사실"},
                }
            },
            "meta": {
                "analysis_id": "test-analysis-id",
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
    async def test_analyze_crawled_news_success(
        self, news_analyzer, sample_news_data, mock_analysis_result
    ):
        """뉴스 분석 성공 테스트"""
        # 워크플로우 모킹
        with patch.object(
            news_analyzer.workflow, "analyze_news_async", new_callable=AsyncMock
        ) as mock_workflow:
            mock_workflow.return_value = mock_analysis_result

            # 분석 실행
            result = await news_analyzer.analyze_crawled_news(sample_news_data)

            # 디버깅을 위한 출력
            print(f"Result success: {result.success}")
            print(f"Result error: {result.error}")
            print(f"Result result: {result.result}")
            print(f"Mock called: {mock_workflow.called}")

            # 결과 검증
            assert isinstance(result, CrawlerAnalysisResponse)
            assert result.success is True
            assert result.result is not None
            assert result.error is None

            # 워크플로우 호출 검증
            mock_workflow.assert_called_once()
            # 호출된 인수 확인
            call_args = mock_workflow.call_args[1]  # 키워드 인수
            assert call_args["text"] == sample_news_data["content"]
            assert call_args["title"] == sample_news_data["title"]
            assert call_args["url"] == sample_news_data["url"]

    @pytest.mark.asyncio
    async def test_analyze_crawled_news_workflow_error(
        self, news_analyzer, sample_news_data
    ):
        """워크플로우 오류 테스트"""
        # 워크플로우에서 예외 발생 시뮬레이션
        with patch.object(
            news_analyzer.workflow, "analyze_news_async", new_callable=AsyncMock
        ) as mock_workflow:
            mock_workflow.side_effect = Exception("워크플로우 오류")

            # 분석 실행
            result = await news_analyzer.analyze_crawled_news(sample_news_data)

            # 결과 검증
            assert isinstance(result, CrawlerAnalysisResponse)
            assert result.success is False
            assert result.result is None
            assert "워크플로우 오류" in result.error

    @pytest.mark.asyncio
    async def test_analyze_crawled_news_invalid_data(self, news_analyzer):
        """잘못된 데이터 테스트"""
        invalid_data = {"title": "", "content": "짧음"}  # 빈 제목  # 너무 짧은 내용

        # 분석 실행
        result = await news_analyzer.analyze_crawled_news(invalid_data)

        # 결과 검증 (실제 구현에 따라 다를 수 있음)
        assert isinstance(result, CrawlerAnalysisResponse)
        # 빈 제목이나 짧은 내용에 대한 처리는 구현에 따라 다름

    @pytest.mark.asyncio
    async def test_analyze_crawled_news_missing_fields(self, news_analyzer):
        """필수 필드 누락 테스트"""
        incomplete_data = {
            "title": "제목만 있음"
            # content 필드 누락
        }

        # 분석 실행
        result = await news_analyzer.analyze_crawled_news(incomplete_data)

        # 결과 검증
        assert isinstance(result, CrawlerAnalysisResponse)
        # 필수 필드 누락에 대한 처리는 구현에 따라 다름

    def test_news_analyzer_initialization(self):
        """뉴스 분석기 초기화 테스트"""
        analyzer = LLMNewsAnalyzer()

        # 초기화 검증
        assert analyzer is not None
        assert hasattr(analyzer, "workflow")
        assert analyzer.workflow is not None

    @pytest.mark.asyncio
    async def test_analyze_crawled_news_with_optional_fields(
        self, news_analyzer, mock_analysis_result
    ):
        """선택적 필드 포함 테스트"""
        from shared.fixtures.news_samples import get_optional_fields_test_data

        news_data_with_optionals = get_optional_fields_test_data()

        with patch.object(
            news_analyzer.workflow, "analyze_news_async", new_callable=AsyncMock
        ) as mock_workflow:
            mock_workflow.return_value = mock_analysis_result

            # 분석 실행
            result = await news_analyzer.analyze_crawled_news(news_data_with_optionals)

            # 결과 검증
            assert result.success is True

            # 워크플로우 호출 검증
            call_args = mock_workflow.call_args[1]  # 키워드 인수
            assert call_args["crawled_category"] == "사전분류된카테고리"

    @pytest.mark.asyncio
    async def test_analyze_crawled_news_processing_time(
        self, news_analyzer, sample_news_data, mock_analysis_result
    ):
        """처리 시간 측정 테스트"""
        with patch.object(
            news_analyzer.workflow, "analyze_news_async", new_callable=AsyncMock
        ) as mock_workflow:
            # 처리 시간 시뮬레이션
            async def delayed_workflow(**kwargs):
                await asyncio.sleep(0.1)  # 100ms 지연
                return mock_analysis_result

            mock_workflow.side_effect = delayed_workflow

            # 분석 실행
            start_time = asyncio.get_event_loop().time()
            result = await news_analyzer.analyze_crawled_news(sample_news_data)
            end_time = asyncio.get_event_loop().time()

            # 처리 시간 검증
            processing_time = end_time - start_time
            assert processing_time >= 0.1  # 최소 100ms
            assert result.success is True

    @pytest.mark.asyncio
    async def test_analyze_crawled_news_result_structure(
        self, news_analyzer, sample_news_data, mock_analysis_result
    ):
        """결과 구조 테스트"""
        with patch.object(
            news_analyzer.workflow, "analyze_news_async", new_callable=AsyncMock
        ) as mock_workflow:
            mock_workflow.return_value = mock_analysis_result

            # 분석 실행
            result = await news_analyzer.analyze_crawled_news(sample_news_data)

            # 결과 구조 검증
            assert result.success is True
            assert result.result is not None
            assert hasattr(result.result, "final_result")

            final_result = result.result.final_result
            assert "data" in final_result
            assert "meta" in final_result

            analysis_data = final_result["data"]["analysis"]
            assert "category" in analysis_data
            assert "sentiment" in analysis_data
            assert "keywords" in analysis_data
            assert "summary" in analysis_data


# 테스트 실행을 위한 메인 함수
def main():
    """테스트 실행 메인 함수"""
    print("🧪 뉴스 분석기 단위 테스트")
    print()

    # pytest 실행
    pytest.main([__file__, "-v", "--tb=short"])


if __name__ == "__main__":
    main()
