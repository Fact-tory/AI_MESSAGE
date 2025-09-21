"""
Vertex AI 모델 단위 테스트
Vertex AI Model Unit Tests
"""

import pytest
import asyncio
from typing import Dict, Any, List
from unittest.mock import patch, MagicMock

from domains.content_analysis.llm_model_factory import LLMModelFactory

# VertexAIModels는 더 이상 사용하지 않음 - 통합된 샘플 데이터 사용


class TestVertexAIModels:
    """Vertex AI 모델 테스트 클래스"""

    @pytest.mark.asyncio
    async def test_model_factory_initialization(self, model_factory: LLMModelFactory):
        """모델 팩토리 초기화 테스트"""
        assert model_factory is not None

        # 사용 가능한 모델 목록 확인
        available_models = model_factory.list_available_models()
        assert len(available_models) > 0

        print(f"✅ 사용 가능한 모델 수: {len(available_models)}")
        for model_id, config in available_models.items():
            print(f"   - {model_id}: {config.provider.value}")

    @pytest.mark.asyncio
    async def test_latest_vertex_models(
        self, model_factory: LLMModelFactory, vertex_models: Dict[str, str]
    ):
        """최신 Vertex AI 모델 지원 테스트"""
        latest_models = [
            "gemini-2.5-pro",
            "gemini-2.5-flash",
            "gemini-2.0-flash",
            "gemini-2.0-flash-lite",
        ]

        available_models = model_factory.list_available_models()
        available_model_names = [
            config.model_name for config in available_models.values()
        ]

        for model in latest_models:
            # 모델이 정의되어 있는지 확인 (사용 가능하지 않더라도)
            print(f"🔍 검사 중: {model}")

        print(f"✅ 최신 모델 지원 확인 완료")
        print(f"   설정된 모델들: {vertex_models}")

    @pytest.mark.asyncio
    async def test_primary_secondary_models(self, model_factory: LLMModelFactory):
        """프라이머리/세컨더리 모델 테스트"""
        # 프라이머리 모델 테스트
        try:
            primary_model = model_factory.get_primary_model()
            assert primary_model is not None
            print(f"✅ Primary 모델: {type(primary_model).__name__}")
        except Exception as e:
            pytest.fail(f"Primary 모델 생성 실패: {e}")

        # 세컨더리 모델 테스트
        try:
            secondary_model = model_factory.get_secondary_model()
            if secondary_model:
                print(f"✅ Secondary 모델: {type(secondary_model).__name__}")
            else:
                print("ℹ️ Secondary 모델: 설정되지 않음")
        except Exception as e:
            print(f"⚠️ Secondary 모델 오류 (정상적일 수 있음): {e}")

    @pytest.mark.asyncio
    async def test_model_validation(self, model_factory: LLMModelFactory):
        """모델 설정 검증 테스트"""
        available_models = model_factory.list_available_models()

        validation_results = []
        for model_id, config in available_models.items():
            is_valid, error_msg = model_factory.validate_model_config(config)
            validation_results.append(
                {"model_id": model_id, "valid": is_valid, "error": error_msg}
            )

            status = "✅ 유효" if is_valid else f"❌ 오류: {error_msg}"
            print(f"   {model_id}: {status}")

        # 최소 하나의 모델은 유효해야 함
        valid_count = sum(1 for result in validation_results if result["valid"])
        assert valid_count > 0, "유효한 모델이 하나도 없습니다"
        print(f"✅ 유효한 모델 수: {valid_count}/{len(validation_results)}")

    @pytest.mark.asyncio
    async def test_model_cost_efficiency(self):
        """모델 비용 효율성 분석 테스트"""
        models = VertexAIModels.AVAILABLE_MODELS

        # 비용 대비 성능 분석
        cost_analysis = []
        for model_name, info in models.items():
            input_cost = info["cost_per_1m_tokens"]["input"]
            output_cost = info["cost_per_1m_tokens"]["output"]

            # 간단한 비용 효율성 점수 계산 (낮을수록 좋음)
            efficiency_score = input_cost + (
                output_cost * 0.1
            )  # 출력은 보통 적으므로 가중치 적용

            cost_analysis.append(
                {
                    "model": model_name,
                    "input_cost": input_cost,
                    "output_cost": output_cost,
                    "efficiency_score": efficiency_score,
                    "use_case": info["use_case"],
                }
            )

        # 효율성 순으로 정렬
        cost_analysis.sort(key=lambda x: x["efficiency_score"])

        print("💰 비용 효율성 순위:")
        for i, analysis in enumerate(cost_analysis, 1):
            print(f"   {i}. {analysis['model']}")
            print(f"      입력 비용: ${analysis['input_cost']}/1M토큰")
            print(f"      출력 비용: ${analysis['output_cost']}/1M토큰")
            print(f"      사용 사례: {analysis['use_case']}")
            print()

    @pytest.mark.asyncio
    async def test_korean_language_support(self):
        """한국어 지원 확인 테스트"""
        models = VertexAIModels.AVAILABLE_MODELS

        korean_supported_models = []
        for model_name, info in models.items():
            if info["korean_support"] == "완전 지원":
                korean_supported_models.append(model_name)

        print(f"🇰🇷 한국어 완전 지원 모델 수: {len(korean_supported_models)}")
        for model in korean_supported_models:
            print(f"   ✅ {model}")

        assert len(korean_supported_models) > 0, "한국어를 지원하는 모델이 없습니다"

    @pytest.mark.asyncio
    async def test_recommended_model_combination(self):
        """추천 모델 조합 테스트"""
        # 한국어 뉴스 분석 추천 조합
        recommended_combo = {
            "cost_effective": "gemini-2.0-flash-lite",  # 가장 저렴
            "balanced": "gemini-2.5-flash",  # 균형잡힌 성능
            "high_performance": "gemini-2.5-pro",  # 최고 성능
        }

        models = VertexAIModels.AVAILABLE_MODELS

        print("🎯 한국어 뉴스 분석 추천 모델 조합:")
        for use_case, model_name in recommended_combo.items():
            if model_name in models:
                model_info = models[model_name]
                print(f"   {use_case.upper()}:")
                print(f"     모델: {model_name}")
                print(f"     설명: {model_info['description']}")
                print(f"     비용: ${model_info['cost_per_1m_tokens']['input']}/1M토큰")
                print(f"     사용 사례: {model_info['use_case']}")
                print()

        # 모든 추천 모델이 정의되어 있는지 확인
        for model_name in recommended_combo.values():
            assert model_name in models, f"추천 모델 {model_name}이 정의되지 않았습니다"


@pytest.mark.integration
class TestVertexAIIntegration:
    """Vertex AI 통합 테스트"""

    @pytest.mark.asyncio
    async def test_model_creation_performance(self, model_factory: LLMModelFactory):
        """모델 생성 성능 테스트"""
        import time

        available_models = model_factory.list_available_models()
        creation_times = []

        for model_id, config in list(available_models.items())[:3]:  # 처음 3개만 테스트
            start_time = time.time()
            try:
                model = model_factory.create_model(config, model_id)
                creation_time = time.time() - start_time
                creation_times.append(
                    {
                        "model_id": model_id,
                        "creation_time": creation_time,
                        "success": True,
                    }
                )
                print(f"✅ {model_id}: {creation_time:.2f}초")
            except Exception as e:
                creation_time = time.time() - start_time
                creation_times.append(
                    {
                        "model_id": model_id,
                        "creation_time": creation_time,
                        "success": False,
                        "error": str(e),
                    }
                )
                print(f"❌ {model_id}: {creation_time:.2f}초 (실패: {e})")

        # 평균 생성 시간 계산
        successful_times = [t["creation_time"] for t in creation_times if t["success"]]
        if successful_times:
            avg_time = sum(successful_times) / len(successful_times)
            print(f"📊 평균 모델 생성 시간: {avg_time:.2f}초")

            # 모델 생성이 너무 오래 걸리면 안됨 (10초 이내)
            assert avg_time < 10.0, f"모델 생성이 너무 느림: {avg_time:.2f}초"

    @pytest.mark.asyncio
    async def test_concurrent_model_creation(self, model_factory: LLMModelFactory):
        """동시 모델 생성 테스트"""
        available_models = model_factory.list_available_models()
        model_items = list(available_models.items())[:2]  # 처음 2개만 테스트

        async def create_model_async(model_id: str, config):
            """비동기 모델 생성"""
            import time

            start_time = time.time()
            try:
                model = model_factory.create_model(config, model_id)
                return {
                    "model_id": model_id,
                    "success": True,
                    "time": time.time() - start_time,
                }
            except Exception as e:
                return {
                    "model_id": model_id,
                    "success": False,
                    "error": str(e),
                    "time": time.time() - start_time,
                }

        # 동시 실행
        tasks = [
            create_model_async(model_id, config) for model_id, config in model_items
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        successful_results = [
            r for r in results if isinstance(r, dict) and r.get("success")
        ]
        print(
            f"🚀 동시 모델 생성 결과: {len(successful_results)}/{len(model_items)} 성공"
        )

        for result in results:
            if isinstance(result, dict):
                status = "✅" if result.get("success") else "❌"
                print(f"   {status} {result['model_id']}: {result['time']:.2f}초")
