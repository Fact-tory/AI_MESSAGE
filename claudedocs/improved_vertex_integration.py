"""
개선된 Vertex AI 통합 - 2025년 공식 패턴 적용
Improved Vertex AI Integration - Applying 2025 Official Patterns

LangChain Google Vertex AI 공식 문서 기준으로 개선된 모델 팩토리
"""

import os
import json
from typing import Optional, Dict, Any
from dataclasses import dataclass
from enum import Enum

# LangChain 공식 Vertex AI 통합
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage

try:
    from langchain_google_vertexai import ChatVertexAI
    from google.cloud import aiplatform
    from google.auth import default
except ImportError:
    ChatVertexAI = None
    aiplatform = None
    default = None
    print("Warning: Google Cloud dependencies not installed")


class VertexModelType(Enum):
    """2025년 9월 기준 최신 Vertex AI 모델들"""
    # Gemini 2.5 시리즈 (2025년 최신)
    GEMINI_2_5_FLASH_LITE = "gemini-2.5-flash-lite"  # 가장 빠른 모델
    GEMINI_2_5_FLASH = "gemini-2.5-flash"            # 균형잡힌 모델
    GEMINI_2_5_PRO = "gemini-2.5-pro"                # 최고 품질

    # Gemini 1.5 시리즈 (안정성)
    GEMINI_1_5_FLASH = "gemini-1.5-flash"
    GEMINI_1_5_PRO = "gemini-1.5-pro"


@dataclass
class VertexConfig:
    """Vertex AI 설정 - 공식 패턴"""
    project_id: str
    location: str = "us-central1"
    model_name: str = VertexModelType.GEMINI_2_5_FLASH.value
    temperature: float = 0.1
    max_tokens: Optional[int] = 1024
    top_p: float = 0.95
    top_k: int = 40


class ImprovedVertexModelFactory:
    """
    개선된 Vertex AI 모델 팩토리 클래스

    2025년 LangChain 공식 패턴 적용:
    - 정확한 인증 방법
    - 최신 모델 지원
    - 에러 핸들링 개선
    - 멀티모달 지원
    """

    def __init__(self):
        """팩토리 초기화"""
        self._models: Dict[str, ChatVertexAI] = {}
        self._config = self._load_config()
        self._init_vertex_ai()

    def _load_config(self) -> VertexConfig:
        """설정 로드 - 공식 인증 방법 사용"""
        # 1. 환경 변수에서 프로젝트 ID 확인
        project_id = os.getenv("GOOGLE_CLOUD_PROJECT")

        # 2. service-account.json에서 프로젝트 ID 추출
        if not project_id:
            service_account_path = os.path.join(os.getcwd(), "service-account.json")
            if os.path.exists(service_account_path):
                try:
                    with open(service_account_path, "r") as f:
                        sa_data = json.load(f)
                        project_id = sa_data.get("project_id")
                        # 환경 변수 설정
                        os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = service_account_path
                        print(f"✅ Service account configured: {service_account_path}")
                except Exception as e:
                    print(f"⚠️ Failed to read service-account.json: {e}")

        # 3. Application Default Credentials 시도
        if not project_id:
            try:
                _, project_id = default()
                print(f"✅ Using ADC project: {project_id}")
            except Exception as e:
                print(f"⚠️ ADC not available: {e}")

        if not project_id:
            raise ValueError(
                "Google Cloud project ID not found. Set GOOGLE_CLOUD_PROJECT "
                "environment variable or provide service-account.json"
            )

        return VertexConfig(
            project_id=project_id,
            location=os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1"),
            model_name=os.getenv("VERTEX_MODEL", VertexModelType.GEMINI_2_5_FLASH.value),
        )

    def _init_vertex_ai(self):
        """Vertex AI 초기화 - 공식 패턴"""
        if not aiplatform:
            raise ImportError("google-cloud-aiplatform not installed")

        try:
            aiplatform.init(
                project=self._config.project_id,
                location=self._config.location
            )
            print(f"✅ Vertex AI initialized: {self._config.project_id}")
        except Exception as e:
            print(f"❌ Vertex AI initialization failed: {e}")
            raise

    def create_chat_model(
        self,
        model_type: VertexModelType = VertexModelType.GEMINI_2_5_FLASH,
        **kwargs
    ) -> ChatVertexAI:
        """
        ChatVertexAI 모델 생성 - 공식 패턴

        Args:
            model_type: 사용할 Gemini 모델 타입
            **kwargs: 추가 모델 설정

        Returns:
            ChatVertexAI 인스턴스
        """
        if not ChatVertexAI:
            raise ImportError("langchain-google-vertexai not installed")

        model_key = f"{model_type.value}_{id(kwargs)}"

        if model_key not in self._models:
            # 공식 ChatVertexAI 생성 방법
            model = ChatVertexAI(
                model=model_type.value,
                temperature=kwargs.get("temperature", self._config.temperature),
                max_output_tokens=kwargs.get("max_tokens", self._config.max_tokens),
                top_p=kwargs.get("top_p", self._config.top_p),
                top_k=kwargs.get("top_k", self._config.top_k),
                project=self._config.project_id,
                location=self._config.location,
            )

            # 모델 테스트
            try:
                test_result = model.invoke([HumanMessage(content="Hello")])
                print(f"✅ Model {model_type.value} created and tested successfully")
                self._models[model_key] = model
            except Exception as e:
                print(f"❌ Model {model_type.value} test failed: {e}")
                raise

        return self._models[model_key]

    def create_specialized_models(self) -> Dict[str, ChatVertexAI]:
        """특화된 용도별 모델들 생성"""
        models = {}

        # 1. 카테고리 분류 - 빠른 응답
        models["category_classifier"] = self.create_chat_model(
            VertexModelType.GEMINI_2_5_FLASH_LITE,
            temperature=0.1,
            max_tokens=256
        )

        # 2. 감성 분석 - 정확도 중시
        models["sentiment_analyzer"] = self.create_chat_model(
            VertexModelType.GEMINI_2_5_FLASH,
            temperature=0.05,
            max_tokens=128
        )

        # 3. 키워드 추출 - 균형
        models["keyword_extractor"] = self.create_chat_model(
            VertexModelType.GEMINI_2_5_FLASH,
            temperature=0.2,
            max_tokens=256
        )

        # 4. 요약 생성 - 창의성
        models["summarizer"] = self.create_chat_model(
            VertexModelType.GEMINI_2_5_PRO,
            temperature=0.3,
            max_tokens=512
        )

        # 5. 종합 분석 - 최고 품질
        models["comprehensive_analyzer"] = self.create_chat_model(
            VertexModelType.GEMINI_2_5_PRO,
            temperature=0.1,
            max_tokens=1024
        )

        return models

    async def analyze_with_multimodal(
        self,
        text: str,
        image_urls: Optional[list] = None
    ) -> str:
        """
        멀티모달 분석 - 공식 패턴

        Args:
            text: 분석할 텍스트
            image_urls: 이미지 URL 리스트 (선택적)

        Returns:
            분석 결과
        """
        model = self.create_chat_model(VertexModelType.GEMINI_2_5_FLASH)

        # 멀티모달 메시지 구성
        content = [{"type": "text", "text": text}]

        if image_urls:
            for url in image_urls:
                content.append({
                    "type": "image_url",
                    "image_url": {"url": url}
                })

        message = HumanMessage(content=content)

        try:
            result = await model.ainvoke([message])
            return result.content
        except Exception as e:
            print(f"Multimodal analysis failed: {e}")
            raise

    def get_token_usage(self, response) -> Dict[str, Any]:
        """
        토큰 사용량 추출 - 공식 패턴

        Args:
            response: ChatVertexAI 응답 객체

        Returns:
            토큰 사용량 정보
        """
        try:
            # 2025년 기준 usage_metadata 접근 방법
            if hasattr(response, 'usage_metadata'):
                usage = response.usage_metadata
                return {
                    "input_tokens": getattr(usage, 'input_tokens', 0),
                    "output_tokens": getattr(usage, 'output_tokens', 0),
                    "total_tokens": getattr(usage, 'total_tokens', 0)
                }
            elif hasattr(response, 'response_metadata'):
                # 대안적 접근 방법
                metadata = response.response_metadata
                return metadata.get('token_usage', {})
            else:
                return {"message": "Token usage not available"}
        except Exception as e:
            print(f"Token usage extraction failed: {e}")
            return {"error": str(e)}

    def validate_setup(self) -> Dict[str, Any]:
        """설정 유효성 검사"""
        validation_result = {
            "project_id": self._config.project_id,
            "location": self._config.location,
            "authentication": "unknown",
            "model_access": "unknown",
            "errors": []
        }

        # 1. 인증 확인
        try:
            credentials, project = default()
            validation_result["authentication"] = "success"
        except Exception as e:
            validation_result["authentication"] = "failed"
            validation_result["errors"].append(f"Auth error: {e}")

        # 2. 모델 액세스 확인
        try:
            test_model = self.create_chat_model(VertexModelType.GEMINI_2_5_FLASH_LITE)
            test_response = test_model.invoke([HumanMessage(content="test")])
            validation_result["model_access"] = "success"
            validation_result["test_response_length"] = len(test_response.content)
        except Exception as e:
            validation_result["model_access"] = "failed"
            validation_result["errors"].append(f"Model error: {e}")

        return validation_result


# 사용 예제
def example_usage():
    """개선된 모델 팩토리 사용 예제"""
    try:
        # 팩토리 초기화
        factory = ImprovedVertexModelFactory()

        # 설정 검증
        validation = factory.validate_setup()
        print("Validation:", validation)

        # 특화 모델들 생성
        models = factory.create_specialized_models()

        # 뉴스 분석 예제
        async def analyze_news(text: str):
            # 카테고리 분류
            category_model = models["category_classifier"]
            category_response = await category_model.ainvoke([
                SystemMessage(content="뉴스 카테고리를 정치/경제/사회/문화 중 하나로 분류하세요."),
                HumanMessage(content=text)
            ])

            # 토큰 사용량 확인
            token_usage = factory.get_token_usage(category_response)
            print(f"Token usage: {token_usage}")

            return category_response.content

        return factory, models

    except Exception as e:
        print(f"Factory initialization failed: {e}")
        return None, None


if __name__ == "__main__":
    example_usage()