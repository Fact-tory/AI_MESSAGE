"""
모델 제공자 인터페이스
Model Provider Interface
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any
from ..domain import ModelConfig


class IModelProvider(ABC):
    """모델 제공자 인터페이스"""

    @abstractmethod
    async def generate_response(self, prompt: str, **kwargs) -> str:
        """응답 생성"""
        pass

    @abstractmethod
    async def generate_structured_response(self, prompt: str, schema: Dict[str, Any], **kwargs) -> Dict[str, Any]:
        """구조화된 응답 생성"""
        pass

    @abstractmethod
    def get_model_info(self) -> Dict[str, Any]:
        """모델 정보 조회"""
        pass

    @abstractmethod
    def is_available(self) -> bool:
        """모델 사용 가능 여부"""
        pass


class IModelFactory(ABC):
    """모델 팩토리 인터페이스"""

    @abstractmethod
    def create_model(self, config: ModelConfig) -> IModelProvider:
        """모델 인스턴스 생성"""
        pass

    @abstractmethod
    def get_available_providers(self) -> List[str]:
        """사용 가능한 제공자 목록"""
        pass

    @abstractmethod
    def get_available_models(self, provider: str) -> List[str]:
        """제공자별 사용 가능한 모델 목록"""
        pass