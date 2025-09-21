"""
Mock 모델 제공자
Mock Model Provider
"""

from typing import Dict, Any
from ...contracts.model_provider import IModelProvider
from ...domain.config_models import ModelConfig


class MockModelProvider(IModelProvider):
    """Mock 모델 제공자"""

    def __init__(self, config: ModelConfig):
        self.config = config

    async def generate_response(self, prompt: str, **kwargs) -> str:
        """응답 생성"""

        # Mock 응답 생성
        return f"Mock response for: {prompt[:50]}..."

    async def generate_structured_response(self, prompt: str, schema: Dict[str, Any], **kwargs) -> Dict[str, Any]:
        """구조화된 응답 생성"""

        # Mock 구조화된 응답
        return {
            "result": f"Mock structured response for: {prompt[:30]}...",
            "confidence": 0.8,
            "metadata": {
                "model": self.config["model_name"],
                "provider": self.config["provider"]
            }
        }

    def get_model_info(self) -> Dict[str, Any]:
        """모델 정보 조회"""

        return {
            "provider": self.config["provider"],
            "model_name": self.config["model_name"],
            "capabilities": ["text_generation", "structured_output"],
            "max_tokens": self.config["max_tokens"],
            "temperature": self.config["temperature"]
        }

    def is_available(self) -> bool:
        """모델 사용 가능 여부"""
        return True