"""
LLM 분석 통합 테스트
LLM Analysis Integration Tests
"""

import pytest
import asyncio
import time
from typing import Dict, Any, List

from domains.content_analysis.llm_news_analyzer import LLMNewsAnalyzer
from shared.models.news_analysis_models import CrawlerAnalysisRequest
from shared.fixtures.news_samples import get_all_news_samples


class TestLLMAnalysisIntegration:
    """LLM 분석 통합 테스트 클래스"""

    @pytest.mark.asyncio
    async def test_single_news_analysis(
        self, news_analyzer: LLMNewsAnalyzer, sample_news_data: Dict[str, Any]
    ):
        """단일 뉴스 분석 테스트"""
        print(f"📰 분석 대상: {sample_news_data['title'][:50]}...")

        start_time = time.time()
        result = await news_analyzer.analyze_crawled_news(
            text=sample_news_data["content"],
            title=sample_news_data["title"],
            url=sample_news_data["url"],
            outlet=sample_news_data["source"],
        )
        analysis_time = time.time() - start_time

        # 기본 검증
        assert result is not None, "분석 결과가 None입니다"
        assert result.success, f"분석 실패: {result.error}"
        assert result.result is not None, "분석 결과 데이터가 없습니다"

        # 성능 검증
        assert analysis_time < 30, f"분석 시간이 너무 오래 걸림: {analysis_time:.2f}초"

        # 결과 구조 검증
        if result.result and result.result.final_result:
            analysis_data = result.result.final_result
            print(f"✅ 분석 완료 ({analysis_time:.2f}초)")
            print(f"   모델 사용: {result.models_used}")
            print(f"   처리 시간: {result.processing_time:.2f}초")

            # 분석 결과 상세 출력
            if isinstance(analysis_data, dict):
                category = analysis_data.get("category", "Unknown")
                sentiment = analysis_data.get("sentiment", "Unknown")
                keywords = analysis_data.get("keywords", [])

                print(f"   카테고리: {category}")
                print(f"   감성: {sentiment}")
                print(f"   키워드: {keywords[:3] if keywords else '없음'}")

    @pytest.mark.asyncio
    async def test_batch_news_analysis(
        self, news_analyzer: LLMNewsAnalyzer, batch_news_data: List[Dict[str, Any]]
    ):
        """배치 뉴스 분석 테스트"""
        print(f"📚 배치 분석 대상: {len(batch_news_data)}개 뉴스")

        start_time = time.time()

        # 배치 분석 실행
        batch_requests = []
        for news in batch_news_data:
            batch_requests.append(
                {
                    "text": news["content"],
                    "title": news["title"],
                    "url": news["url"],
                    "outlet": news["source"],
                }
            )

        # 순차 처리로 분석 (실제 배치 메서드가 있다면 그것을 사용)
        results = []
        for request in batch_requests:
            result = await news_analyzer.analyze_crawled_news(**request)
            results.append(result)

        total_time = time.time() - start_time

        # 결과 검증
        successful_results = [r for r in results if r.success]
        success_rate = len(successful_results) / len(results)

        print(f"✅ 배치 분석 완료 ({total_time:.2f}초)")
        print(
            f"   성공률: {success_rate:.1%} ({len(successful_results)}/{len(results)})"
        )
        print(f"   평균 처리 시간: {total_time/len(results):.2f}초/건")

        # 성공률이 80% 이상이어야 함
        assert success_rate >= 0.8, f"배치 분석 성공률이 낮음: {success_rate:.1%}"

        # 배치 처리 시간이 합리적이어야 함 (건당 15초 이내)
        avg_time_per_item = total_time / len(results)
        assert (
            avg_time_per_item < 15
        ), f"건당 처리 시간이 너무 김: {avg_time_per_item:.2f}초"

    @pytest.mark.asyncio
    async def test_korean_news_categories(self, news_analyzer: LLMNewsAnalyzer):
        """한국어 뉴스 카테고리 분류 테스트"""
        test_cases = [
            {
                "news": TestNewsData.get_korean_tech_news()[0],
                "expected_category": "기술",
            },
            {
                "news": TestNewsData.get_economic_news()[0],
                "expected_category": "경제",
            },
            {
                "news": TestNewsData.get_political_news()[0],
                "expected_category": "정치",
            },
            {
                "news": TestNewsData.get_social_news()[0],
                "expected_category": "사회",
            },
        ]

        correct_predictions = 0
        total_predictions = len(test_cases)

        print("🇰🇷 한국어 카테고리 분류 정확도 테스트:")

        for i, test_case in enumerate(test_cases, 1):
            news = test_case["news"]
            expected = test_case["expected_category"]

            result = await news_analyzer.analyze_crawled_news(
                text=news["content"],
                title=news["title"],
                url=news.get("url", ""),
                outlet=news.get("source", ""),
            )

            if result.success and result.result and result.result.final_result:
                predicted_category = result.result.final_result.get(
                    "category", "Unknown"
                )

                # 카테고리 일치 여부 확인 (유연한 매칭)
                is_correct = self._is_category_match(predicted_category, expected)
                if is_correct:
                    correct_predictions += 1

                status = "✅" if is_correct else "❌"
                print(f"   {i}. {status} 예상: {expected}, 예측: {predicted_category}")
                print(f"      제목: {news['title'][:40]}...")
            else:
                print(f"   {i}. ❌ 분석 실패: {news['title'][:40]}...")

        accuracy = correct_predictions / total_predictions
        print(
            f"\n📊 카테고리 분류 정확도: {accuracy:.1%} ({correct_predictions}/{total_predictions})"
        )

        # 정확도가 60% 이상이어야 함 (LLM의 불확실성 고려)
        assert accuracy >= 0.6, f"카테고리 분류 정확도가 낮음: {accuracy:.1%}"

    @pytest.mark.asyncio
    async def test_sentiment_analysis_accuracy(self, news_analyzer: LLMNewsAnalyzer):
        """감성 분석 정확도 테스트"""
        # 감성이 명확한 뉴스들로 테스트
        sentiment_test_cases = [
            {
                "title": "주식시장 급락, 투자자들 패닉",
                "content": "오늘 주식시장이 급격히 하락하면서 투자자들이 큰 손실을 입었다. 시장 전문가들은 추가 하락을 우려하고 있다.",
                "expected_sentiment": "부정",
            },
            {
                "title": "획기적인 치료법 개발, 환자들에게 희망",
                "content": "새로운 치료법이 개발되어 많은 환자들에게 희망을 주고 있다. 임상시험 결과 효과가 매우 우수한 것으로 나타났다.",
                "expected_sentiment": "긍정",
            },
            {
                "title": "정부 예산안 발표, 국회 심의 예정",
                "content": "정부가 내년도 예산안을 발표했다. 국회에서는 관련 심의를 진행할 예정이다.",
                "expected_sentiment": "중립",
            },
        ]

        correct_sentiments = 0
        total_sentiments = len(sentiment_test_cases)

        print("😊 감성 분석 정확도 테스트:")

        for i, test_case in enumerate(sentiment_test_cases, 1):
            result = await news_analyzer.analyze_crawled_news(
                text=test_case["content"],
                title=test_case["title"],
                url=f"https://test.com/{i}",
                outlet="테스트뉴스",
            )

            if result.success and result.result and result.result.final_result:
                sentiment_data = result.result.final_result.get("sentiment", {})
                predicted_sentiment = self._extract_sentiment_label(sentiment_data)
                expected = test_case["expected_sentiment"]

                is_correct = self._is_sentiment_match(predicted_sentiment, expected)
                if is_correct:
                    correct_sentiments += 1

                status = "✅" if is_correct else "❌"
                print(f"   {i}. {status} 예상: {expected}, 예측: {predicted_sentiment}")
                print(f"      제목: {test_case['title']}")
            else:
                print(f"   {i}. ❌ 감성 분석 실패")

        accuracy = correct_sentiments / total_sentiments
        print(
            f"\n📊 감성 분석 정확도: {accuracy:.1%} ({correct_sentiments}/{total_sentiments})"
        )

        # 감성 분석 정확도가 66% 이상이어야 함
        assert accuracy >= 0.66, f"감성 분석 정확도가 낮음: {accuracy:.1%}"

    @pytest.mark.asyncio
    async def test_concurrent_analysis(self, news_analyzer: LLMNewsAnalyzer):
        """동시 분석 처리 테스트"""
        news_items = TestNewsData.get_all_test_news()[:3]  # 처음 3개만

        async def analyze_single(news: Dict[str, Any], index: int):
            """단일 뉴스 분석"""
            start_time = time.time()
            result = await news_analyzer.analyze_crawled_news(
                text=news["content"],
                title=news["title"],
                url=news.get("url", f"https://test.com/{index}"),
                outlet=news.get("source", "테스트뉴스"),
            )
            processing_time = time.time() - start_time

            return {
                "index": index,
                "success": result.success if result else False,
                "processing_time": processing_time,
                "title": news["title"][:30] + "...",
            }

        print("🚀 동시 분석 처리 테스트:")
        start_time = time.time()

        # 동시 실행
        tasks = [analyze_single(news, i) for i, news in enumerate(news_items)]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        total_time = time.time() - start_time
        successful_results = [
            r for r in results if isinstance(r, dict) and r.get("success")
        ]

        print(f"✅ 동시 분석 완료 ({total_time:.2f}초)")
        print(f"   성공률: {len(successful_results)}/{len(results)}")
        print(f"   평균 처리 시간: {total_time/len(results):.2f}초/건")

        for result in results:
            if isinstance(result, dict):
                status = "✅" if result["success"] else "❌"
                print(
                    f"   {status} {result['title']}: {result['processing_time']:.2f}초"
                )

        # 동시 처리 성공률이 80% 이상이어야 함
        success_rate = len(successful_results) / len(results)
        assert success_rate >= 0.8, f"동시 처리 성공률이 낮음: {success_rate:.1%}"

    def _is_category_match(self, predicted: str, expected: str) -> bool:
        """카테고리 일치 여부 확인 (유연한 매칭)"""
        if not predicted or not expected:
            return False

        # 정확한 일치
        if predicted.lower() == expected.lower():
            return True

        # 부분 일치 (한글)
        category_mappings = {
            "기술": ["IT", "기술", "과학", "테크", "tech"],
            "경제": ["경제", "금융", "증시", "business", "경영"],
            "정치": ["정치", "정부", "politics", "정책"],
            "사회": ["사회", "생활", "society", "일반"],
        }

        expected_lower = expected.lower()
        predicted_lower = predicted.lower()

        if expected_lower in category_mappings:
            return any(
                keyword in predicted_lower
                for keyword in category_mappings[expected_lower]
            )

        return False

    def _extract_sentiment_label(self, sentiment_data: Any) -> str:
        """감성 데이터에서 라벨 추출"""
        if isinstance(sentiment_data, dict):
            return sentiment_data.get("label", "중립")
        elif isinstance(sentiment_data, str):
            return sentiment_data
        else:
            return "중립"

    def _is_sentiment_match(self, predicted: str, expected: str) -> bool:
        """감성 일치 여부 확인"""
        if not predicted or not expected:
            return False

        sentiment_mappings = {
            "긍정": ["positive", "긍정", "좋음", "호의적"],
            "부정": ["negative", "부정", "나쁨", "비관적"],
            "중립": ["neutral", "중립", "보통", "중간"],
        }

        expected_lower = expected.lower()
        predicted_lower = predicted.lower()

        if expected_lower in sentiment_mappings:
            return any(
                keyword in predicted_lower
                for keyword in sentiment_mappings[expected_lower]
            )

        return predicted_lower == expected_lower


@pytest.mark.slow
class TestLLMPerformance:
    """LLM 성능 테스트 (느린 테스트)"""

    @pytest.mark.asyncio
    async def test_large_batch_analysis(self, news_analyzer: LLMNewsAnalyzer):
        """대용량 배치 분석 테스트"""
        # 테스트 데이터 복제로 대용량 생성
        base_news = TestNewsData.get_all_test_news()
        large_batch = []

        for i in range(10):  # 5개 * 10 = 50개 뉴스
            for j, news in enumerate(base_news):
                modified_news = news.copy()
                modified_news["title"] = f"[배치{i+1}-{j+1}] " + modified_news["title"]
                modified_news["url"] = f"https://test.com/batch/{i+1}/{j+1}"
                large_batch.append(modified_news)

        print(f"📦 대용량 배치 분석 테스트: {len(large_batch)}개 뉴스")

        start_time = time.time()
        successful_count = 0

        # 청크 단위로 처리 (메모리 및 API 제한 고려)
        chunk_size = 5
        for i in range(0, len(large_batch), chunk_size):
            chunk = large_batch[i : i + chunk_size]
            print(
                f"   처리 중: {i+1}-{min(i+chunk_size, len(large_batch))}번째 뉴스..."
            )

            for news in chunk:
                try:
                    result = await news_analyzer.analyze_crawled_news(
                        text=news["content"],
                        title=news["title"],
                        url=news["url"],
                        outlet=news.get("source", "테스트뉴스"),
                    )
                    if result and result.success:
                        successful_count += 1
                except Exception as e:
                    print(f"   ❌ 분석 실패: {e}")

            # 청크 간 잠시 대기 (API 제한 방지)
            await asyncio.sleep(1)

        total_time = time.time() - start_time
        success_rate = successful_count / len(large_batch)

        print(f"✅ 대용량 배치 분석 완료:")
        print(f"   총 시간: {total_time:.2f}초")
        print(f"   성공률: {success_rate:.1%} ({successful_count}/{len(large_batch)})")
        print(f"   평균 처리 시간: {total_time/len(large_batch):.2f}초/건")

        # 대용량 처리에서도 최소 성공률 유지
        assert success_rate >= 0.7, f"대용량 처리 성공률이 낮음: {success_rate:.1%}"
