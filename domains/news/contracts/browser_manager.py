"""
브라우저 매니저 인터페이스
Browser Manager Interface
"""

from abc import ABC, abstractmethod
from typing import Dict, Any


class IBrowserManager(ABC):
    """브라우저 매니저 인터페이스"""

    @abstractmethod
    async def start(self) -> None:
        """브라우저 시작"""
        pass

    @abstractmethod
    async def stop(self) -> None:
        """브라우저 종료"""
        pass

    @abstractmethod
    async def get_page_content(self, url: str, timeout: int = None) -> Dict[str, Any]:
        """페이지 콘텐츠 가져오기"""
        pass

    @abstractmethod
    async def is_healthy(self) -> bool:
        """브라우저 상태 확인"""
        pass

    @abstractmethod
    async def restart(self) -> None:
        """브라우저 재시작"""
        pass