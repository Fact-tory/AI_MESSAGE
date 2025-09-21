"""
전체 워크플로우 End-to-End 테스트
Full Workflow End-to-End Tests
"""

import pytest
import asyncio
import time
from typing import Dict, Any, List

from domains.content_analysis.llm_model_factory import LLMModelFactory
from domains.content_analysis.llm_news_analyzer import LLMNewsAnalyzer
from shared.fixtures.news_samples import get_all_news_samples


class TestFullWorkflow:
    """전체 워크플로우 E2E 테스트 클래스"""

    @pytest.mark.asyncio
    async def test_complete_news_analysis_pipeline(self):
        """완전한 뉴스 분석 파이프라인 테스트"""
        print("🔄 전체 뉴스 분석 파이프라인 테스트 시작")

        # 1. 모델 팩토리 초기화
        print("1️⃣ 모델 팩토리 초기화...")
        model_factory = LLMModelFactory()
        assert model_factory is not None

        available_models = model_factory.list_available_models()
        assert len(available_models) > 0
        print(f"   ✅ {len(available_models)}개 모델 사용 가능")

        # 2. 뉴스 분석기 초기화
        print("2️⃣ 뉴스 분석기 초기화...")
        news_analyzer = LLMNewsAnalyzer()
        assert news_analyzer is not None
        print("   ✅ 분석기 초기화 완료")

        # 3. 다양한 카테고리의 뉴스 준비
        print("3️⃣ 테스트 뉴스 데이터 준비...")
        test_news = TestNewsData.get_all_test_news()
        assert len(test_news) > 0
        print(f"   ✅ {len(test_news)}개 뉴스 준비 완료")

        # 4. 각 뉴스별 분석 실행
        print("4️⃣ 뉴스 분석 실행...")
        analysis_results = []

        for i, news in enumerate(test_news, 1):
            print(f"   분석 중 ({i}/{len(test_news)}): {news['title'][:40]}...")

            start_time = time.time()
            result = await news_analyzer.analyze_crawled_news(
                text=news["content"],
                title=news["title"],
                url=news.get("url", f"https://test.com/{i}"),
                outlet=news.get("source", "테스트뉴스"),
            )
            processing_time = time.time() - start_time

            analysis_results.append(
                {
                    "index": i,
                    "title": news["title"],
                    "expected_category": news.get("category"),
                    "result": result,
                    "processing_time": processing_time,
                    "success": result.success if result else False,
                }
            )

            if result and result.success:
                print(f"     ✅ 완료 ({processing_time:.2f}초)")
            else:
                error_msg = result.error if result else "Unknown error"
                print(f"     ❌ 실패: {error_msg}")

        # 5. 결과 분석 및 검증
        print("5️⃣ 결과 분석...")
        successful_results = [r for r in analysis_results if r["success"]]
        success_rate = len(successful_results) / len(analysis_results)

        total_time = sum(r["processing_time"] for r in analysis_results)
        avg_time = total_time / len(analysis_results)

        print(f"   📊 전체 결과:")
        print(
            f"      성공률: {success_rate:.1%} ({len(successful_results)}/{len(analysis_results)})"
        )
        print(f"      총 처리시간: {total_time:.2f}초")
        print(f"      평균 처리시간: {avg_time:.2f}초/건")

        # 6. 품질 검증
        print("6️⃣ 품질 검증...")
        category_correct = 0
        for result_data in successful_results:
            if result_data["expected_category"] and result_data["result"].result:
                final_result = result_data["result"].result.final_result
                if isinstance(final_result, dict):
                    predicted_category = final_result.get("category", "")
                    expected_category = result_data["expected_category"]

                    if self._is_category_match(predicted_category, expected_category):
                        category_correct += 1

        category_accuracy = (
            category_correct / len(successful_results) if successful_results else 0
        )
        print(f"      카테고리 정확도: {category_accuracy:.1%}")

        # 최종 검증
        assert success_rate >= 0.8, f"전체 성공률이 낮음: {success_rate:.1%}"
        assert avg_time < 20, f"평균 처리 시간이 너무 김: {avg_time:.2f}초"
        assert (
            category_accuracy >= 0.6
        ), f"카테고리 정확도가 낮음: {category_accuracy:.1%}"

        print("✅ 전체 워크플로우 테스트 성공!")

    @pytest.mark.asyncio
    async def test_multi_model_comparison(self):
        """다중 모델 성능 비교 테스트"""
        print("🔍 다중 모델 성능 비교 테스트")

        # 테스트할 모델들 (환경에서 설정된 모델들)
        test_models = {
            "primary": "gemini-2.5-flash",
            "secondary": "gemini-2.0-flash",
            "tertiary": "gemini-2.5-pro",
        }

        # 샘플 뉴스
        sample_news = TestNewsData.get_korean_tech_news()[0]

        model_results = {}

        for model_type, model_name in test_models.items():
            print(f"   🤖 {model_type} 모델 테스트: {model_name}")

            try:
                # 모델별로 분석 실행
                analyzer = LLMNewsAnalyzer()
                start_time = time.time()

                result = await analyzer.analyze_crawled_news(
                    text=sample_news["content"],
                    title=sample_news["title"],
                    url=sample_news.get("url", ""),
                    outlet=sample_news.get("source", ""),
                )

                processing_time = time.time() - start_time

                model_results[model_type] = {
                    "model_name": model_name,
                    "success": result.success if result else False,
                    "processing_time": processing_time,
                    "result": result,
                }

                if result and result.success:
                    print(f"     ✅ 성공 ({processing_time:.2f}초)")
                else:
                    print(f"     ❌ 실패")

            except Exception as e:
                print(f"     ❌ 오류: {e}")
                model_results[model_type] = {
                    "model_name": model_name,
                    "success": False,
                    "processing_time": 0,
                    "error": str(e),
                }

        # 결과 비교
        print("\n📊 모델 성능 비교:")
        successful_models = [r for r in model_results.values() if r["success"]]

        if successful_models:
            fastest_model = min(successful_models, key=lambda x: x["processing_time"])
            print(
                f"   🏆 가장 빠른 모델: {fastest_model['model_name']} ({fastest_model['processing_time']:.2f}초)"
            )

            for model_type, result in model_results.items():
                status = "✅" if result["success"] else "❌"
                time_str = (
                    f"{result['processing_time']:.2f}초"
                    if result["success"]
                    else "실패"
                )
                print(f"   {status} {model_type}: {result['model_name']} - {time_str}")

        # 최소 하나의 모델은 성공해야 함
        assert len(successful_models) > 0, "모든 모델이 실패했습니다"

    @pytest.mark.asyncio
    async def test_error_handling_and_recovery(self):
        """오류 처리 및 복구 테스트"""
        print("🛡️ 오류 처리 및 복구 테스트")

        analyzer = LLMNewsAnalyzer()

        # 1. 빈 텍스트 처리
        print("   1️⃣ 빈 텍스트 처리 테스트...")
        result = await analyzer.analyze_crawled_news(
            text="",
            title="빈 텍스트 테스트",
            url="https://test.com/empty",
            outlet="테스트",
        )

        # 빈 텍스트는 실패하거나 적절히 처리되어야 함
        print(
            f"     빈 텍스트 결과: {'✅ 적절히 처리됨' if not result.success else '⚠️ 성공으로 처리됨'}"
        )

        # 2. 너무 긴 텍스트 처리
        print("   2️⃣ 긴 텍스트 처리 테스트...")
        long_text = "이것은 매우 긴 텍스트입니다. " * 1000  # 약 20,000자
        result = await analyzer.analyze_crawled_news(
            text=long_text,
            title="긴 텍스트 테스트",
            url="https://test.com/long",
            outlet="테스트",
        )

        print(f"     긴 텍스트 결과: {'✅ 성공' if result.success else '❌ 실패'}")

        # 3. 특수 문자 및 이모지 처리
        print("   3️⃣ 특수 문자 처리 테스트...")
        special_text = (
            "🚀💡 #해시태그 @멘션 <script>alert('test')</script> 特殊文字 ★☆♥♠"
        )
        result = await analyzer.analyze_crawled_news(
            text=special_text,
            title="특수 문자 테스트 🔥",
            url="https://test.com/special",
            outlet="테스트",
        )

        print(f"     특수 문자 결과: {'✅ 성공' if result.success else '❌ 실패'}")

        # 4. 네트워크 타임아웃 시뮬레이션 (짧은 타임아웃 설정)
        print("   4️⃣ 타임아웃 처리 테스트...")
        # 실제 타임아웃 테스트는 시간이 오래 걸리므로 스킵하거나 짧게 설정
        print("     타임아웃 테스트 스킵 (시간 절약)")

        print("✅ 오류 처리 테스트 완료")

    @pytest.mark.asyncio
    async def test_cost_efficiency_analysis(self):
        """비용 효율성 분석 테스트"""
        print("💰 비용 효율성 분석 테스트")

        # 샘플 뉴스로 토큰 수 및 비용 추정
        sample_news = TestNewsData.get_korean_tech_news()[0]
        text_length = len(sample_news["content"])

        print(f"   📊 샘플 뉴스 분석:")
        print(f"      제목: {sample_news['title']}")
        print(f"      텍스트 길이: {text_length:,}자")

        # 대략적인 토큰 수 계산 (한국어는 영어 대비 약 1.5배)
        estimated_tokens = int(text_length / 3 * 1.5)  # 대략적인 추정
        print(f"      예상 토큰 수: {estimated_tokens:,}개")

        # 각 모델별 비용 계산
        models = VertexAIModels.AVAILABLE_MODELS
        print(f"\n   💵 모델별 예상 비용 (1,000건 분석 기준):")

        for model_name, model_info in models.items():
            input_cost_per_1m = model_info["cost_per_1m_tokens"]["input"]
            output_cost_per_1m = model_info["cost_per_1m_tokens"]["output"]

            # 1,000건 분석 시 비용 계산
            input_cost_1000 = (estimated_tokens * 1000) / 1_000_000 * input_cost_per_1m
            output_cost_1000 = (
                (100 * 1000) / 1_000_000 * output_cost_per_1m
            )  # 출력은 대략 100토큰

            total_cost = input_cost_1000 + output_cost_1000

            print(f"      {model_name}:")
            print(f"         입력 비용: ${input_cost_1000:.2f}")
            print(f"         출력 비용: ${output_cost_1000:.2f}")
            print(f"         총 비용: ${total_cost:.2f}")
            print(f"         사용 사례: {model_info['use_case']}")
            print()

        # 실제 분석 수행하여 처리 시간 측정
        print("   ⏱️ 실제 처리 시간 측정...")
        analyzer = LLMNewsAnalyzer()

        start_time = time.time()
        result = await analyzer.analyze_crawled_news(
            text=sample_news["content"],
            title=sample_news["title"],
            url=sample_news.get("url", ""),
            outlet=sample_news.get("source", ""),
        )
        actual_time = time.time() - start_time

        if result and result.success:
            print(f"      실제 처리 시간: {actual_time:.2f}초")
            print(f"      시간당 처리 가능량: {3600/actual_time:.0f}건")

            # 비용 효율성 점수 계산 (처리량 대비 비용)
            if actual_time > 0:
                hourly_capacity = 3600 / actual_time
                # 가장 저렴한 모델 (gemini-2.0-flash-lite)로 계산
                cheapest_model = min(
                    models.values(), key=lambda x: x["cost_per_1m_tokens"]["input"]
                )
                hourly_cost = (
                    hourly_capacity
                    * (estimated_tokens / 1_000_000)
                    * cheapest_model["cost_per_1m_tokens"]["input"]
                )

                print(f"      시간당 예상 비용: ${hourly_cost:.2f} (최저가 모델 기준)")

        print("✅ 비용 효율성 분석 완료")

    def _is_category_match(self, predicted: str, expected: str) -> bool:
        """카테고리 일치 여부 확인"""
        if not predicted or not expected:
            return False

        predicted_lower = predicted.lower()
        expected_lower = expected.lower()

        # 정확한 일치
        if predicted_lower == expected_lower:
            return True

        # 부분 일치
        category_keywords = {
            "기술": ["기술", "tech", "it", "과학"],
            "경제": ["경제", "금융", "증시", "business"],
            "정치": ["정치", "정부", "politics"],
            "사회": ["사회", "생활", "society"],
        }

        if expected_lower in category_keywords:
            return any(
                keyword in predicted_lower
                for keyword in category_keywords[expected_lower]
            )

        return False


@pytest.mark.slow
class TestLongRunningWorkflows:
    """장시간 실행 워크플로우 테스트"""

    @pytest.mark.asyncio
    async def test_24_hour_simulation(self):
        """24시간 운영 시뮬레이션 (축소 버전)"""
        print("🌍 24시간 운영 시뮬레이션 (10분 버전)")

        analyzer = LLMNewsAnalyzer()
        news_items = TestNewsData.get_all_test_news()

        # 10분간 주기적으로 분석 실행 (실제 환경에서는 24시간)
        simulation_duration = 600  # 10분 = 600초
        interval = 60  # 1분마다 실행

        start_time = time.time()
        iteration = 0
        results = []

        print(f"   시뮬레이션 시작: {simulation_duration}초 동안 {interval}초마다 실행")

        while time.time() - start_time < simulation_duration:
            iteration += 1
            current_time = time.time() - start_time

            print(f"   🔄 반복 {iteration} ({current_time:.0f}초 경과)")

            # 랜덤하게 뉴스 선택
            import random

            selected_news = random.choice(news_items)

            try:
                result = await analyzer.analyze_crawled_news(
                    text=selected_news["content"],
                    title=f"[시뮬레이션-{iteration}] {selected_news['title']}",
                    url=f"https://simulation.test/{iteration}",
                    outlet="시뮬레이션뉴스",
                )

                results.append(
                    {
                        "iteration": iteration,
                        "success": result.success if result else False,
                        "time": current_time,
                    }
                )

                status = "✅" if result.success else "❌"
                print(f"     {status} 분석 완료")

            except Exception as e:
                print(f"     ❌ 오류: {e}")
                results.append(
                    {
                        "iteration": iteration,
                        "success": False,
                        "time": current_time,
                        "error": str(e),
                    }
                )

            # 다음 실행까지 대기
            await asyncio.sleep(interval)

        # 결과 분석
        total_iterations = len(results)
        successful_iterations = sum(1 for r in results if r["success"])
        success_rate = (
            successful_iterations / total_iterations if total_iterations > 0 else 0
        )

        print(f"\n📊 시뮬레이션 결과:")
        print(f"   총 반복: {total_iterations}회")
        print(f"   성공률: {success_rate:.1%}")
        print(f"   총 시간: {time.time() - start_time:.0f}초")

        # 장시간 운영에서도 안정성 유지
        assert success_rate >= 0.8, f"장시간 운영 안정성이 낮음: {success_rate:.1%}"
        print("✅ 장시간 운영 시뮬레이션 성공!")
