"""
편향성 탐지기 인터페이스
Bias Detector Interface
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any


class IBiasDetector(ABC):
    """편향성 탐지기 인터페이스"""

    @abstractmethod
    async def detect_bias(self, content: str, **kwargs) -> Dict[str, Any]:
        """편향성 탐지 실행"""
        pass

    @abstractmethod
    async def analyze_objectivity(self, content: str, **kwargs) -> Dict[str, Any]:
        """객관성 분석 실행"""
        pass

    @abstractmethod
    def get_bias_indicators(self) -> List[str]:
        """편향성 지표 목록"""
        pass