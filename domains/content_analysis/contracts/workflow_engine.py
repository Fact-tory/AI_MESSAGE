"""
워크플로우 엔진 인터페이스
Workflow Engine Interface
"""

from abc import ABC, abstractmethod
from typing import List, Optional
from ..domain import AnalysisWorkflow, AnalysisRequest, AnalysisResult


class IWorkflowEngine(ABC):
    """워크플로우 엔진 인터페이스"""

    @abstractmethod
    async def execute_workflow(self, workflow: AnalysisWorkflow, request: AnalysisRequest) -> AnalysisResult:
        """워크플로우 실행"""
        pass

    @abstractmethod
    async def register_workflow(self, workflow: AnalysisWorkflow) -> bool:
        """워크플로우 등록"""
        pass

    @abstractmethod
    async def get_workflow(self, workflow_id: str) -> Optional[AnalysisWorkflow]:
        """워크플로우 조회"""
        pass

    @abstractmethod
    async def list_workflows(self) -> List[AnalysisWorkflow]:
        """워크플로우 목록 조회"""
        pass