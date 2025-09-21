"""
LangChain/LangGraph 에러 핸들링 개선 가이드
Error Handling Improvement Guide for LangChain/LangGraph

2025년 공식 패턴을 기반으로 한 종합적인 에러 핸들링 전략
"""

import asyncio
import logging
import traceback
from typing import Any, Dict, Optional, Union, Callable
from enum import Enum
from dataclasses import dataclass
from contextlib import asynccontextmanager

from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_core.language_models.chat_models import BaseChatModel
from langgraph.graph import StateGraph


class ErrorType(Enum):
    """에러 타입 분류"""
    # LangGraph 관련
    STATE_ACCESS_ERROR = "state_access_error"
    ADDABLE_VALUES_DICT_ERROR = "addable_values_dict_error"
    NODE_EXECUTION_ERROR = "node_execution_error"
    GRAPH_COMPILATION_ERROR = "graph_compilation_error"

    # LangChain 관련
    MODEL_INVOCATION_ERROR = "model_invocation_error"
    MESSAGE_PROCESSING_ERROR = "message_processing_error"
    TOKEN_LIMIT_ERROR = "token_limit_error"
    AUTHENTICATION_ERROR = "authentication_error"

    # Vertex AI 관련
    VERTEX_QUOTA_ERROR = "vertex_quota_error"
    VERTEX_PERMISSION_ERROR = "vertex_permission_error"
    VERTEX_MODEL_ERROR = "vertex_model_error"

    # 일반적 에러
    JSON_PARSING_ERROR = "json_parsing_error"
    TIMEOUT_ERROR = "timeout_error"
    NETWORK_ERROR = "network_error"
    UNKNOWN_ERROR = "unknown_error"


@dataclass
class ErrorContext:
    """에러 컨텍스트 정보"""
    error_type: ErrorType
    original_error: Exception
    message: str
    context: Dict[str, Any]
    timestamp: str
    traceback: str
    recoverable: bool = True


class LangGraphErrorHandler:
    """LangGraph 전용 에러 핸들러"""

    def __init__(self):
        self.logger = logging.getLogger(__name__)

    @asynccontextmanager
    async def handle_node_execution(self, node_name: str, state: Any):
        """노드 실행 에러 핸들링"""
        try:
            yield
        except AttributeError as e:
            if "AddableValuesDict" in str(e) or "text" in str(e):
                self.logger.error(f"State access error in {node_name}: {e}")
                raise self._create_state_access_error(e, node_name, state)
            else:
                raise self._create_node_error(e, node_name)
        except KeyError as e:
            self.logger.error(f"State key error in {node_name}: {e}")
            raise self._create_state_key_error(e, node_name, state)
        except Exception as e:
            self.logger.error(f"Unexpected error in {node_name}: {e}")
            raise self._create_node_error(e, node_name)

    def _create_state_access_error(self, error: Exception, node_name: str, state: Any) -> ErrorContext:
        """AddableValuesDict 접근 에러 생성"""
        return ErrorContext(
            error_type=ErrorType.ADDABLE_VALUES_DICT_ERROR,
            original_error=error,
            message=f"State access error in {node_name}. Use dict-style access: state['key'] instead of state.key",
            context={
                "node_name": node_name,
                "state_type": type(state).__name__,
                "state_keys": list(state.keys()) if hasattr(state, 'keys') else "No keys",
                "error_detail": str(error)
            },
            timestamp=self._get_timestamp(),
            traceback=traceback.format_exc(),
            recoverable=True
        )

    def _create_node_error(self, error: Exception, node_name: str) -> ErrorContext:
        """일반 노드 에러 생성"""
        return ErrorContext(
            error_type=ErrorType.NODE_EXECUTION_ERROR,
            original_error=error,
            message=f"Node execution failed: {node_name}",
            context={"node_name": node_name},
            timestamp=self._get_timestamp(),
            traceback=traceback.format_exc(),
            recoverable=True
        )

    def _create_state_key_error(self, error: Exception, node_name: str, state: Any) -> ErrorContext:
        """상태 키 에러 생성"""
        return ErrorContext(
            error_type=ErrorType.STATE_ACCESS_ERROR,
            original_error=error,
            message=f"State key missing in {node_name}: {error}",
            context={
                "node_name": node_name,
                "available_keys": list(state.keys()) if hasattr(state, 'keys') else [],
                "missing_key": str(error)
            },
            timestamp=self._get_timestamp(),
            traceback=traceback.format_exc(),
            recoverable=True
        )

    @staticmethod
    def _get_timestamp() -> str:
        """현재 타임스탬프 반환"""
        from datetime import datetime
        return datetime.utcnow().isoformat() + "Z"


class LangChainErrorHandler:
    """LangChain 전용 에러 핸들러"""

    def __init__(self):
        self.logger = logging.getLogger(__name__)

    @asynccontextmanager
    async def handle_model_invocation(self, model: BaseChatModel, messages: list):
        """모델 호출 에러 핸들링"""
        try:
            yield
        except Exception as e:
            error_context = self._classify_langchain_error(e, model, messages)
            self.logger.error(f"Model invocation failed: {error_context.message}")
            raise error_context

    def _classify_langchain_error(self, error: Exception, model: BaseChatModel, messages: list) -> ErrorContext:
        """LangChain 에러 분류"""
        error_str = str(error).lower()

        # 인증 에러
        if any(keyword in error_str for keyword in ["authentication", "credentials", "permission"]):
            return ErrorContext(
                error_type=ErrorType.AUTHENTICATION_ERROR,
                original_error=error,
                message="Authentication failed. Check Google Cloud credentials.",
                context={
                    "model_type": type(model).__name__,
                    "messages_count": len(messages)
                },
                timestamp=self._get_timestamp(),
                traceback=traceback.format_exc(),
                recoverable=False
            )

        # 토큰 제한 에러
        if any(keyword in error_str for keyword in ["token", "length", "limit"]):
            return ErrorContext(
                error_type=ErrorType.TOKEN_LIMIT_ERROR,
                original_error=error,
                message="Token limit exceeded. Reduce input size.",
                context={
                    "model_type": type(model).__name__,
                    "input_length": sum(len(str(msg)) for msg in messages)
                },
                timestamp=self._get_timestamp(),
                traceback=traceback.format_exc(),
                recoverable=True
            )

        # Vertex AI 할당량 에러
        if "quota" in error_str or "rate limit" in error_str:
            return ErrorContext(
                error_type=ErrorType.VERTEX_QUOTA_ERROR,
                original_error=error,
                message="Vertex AI quota exceeded. Implement retry with backoff.",
                context={"model_type": type(model).__name__},
                timestamp=self._get_timestamp(),
                traceback=traceback.format_exc(),
                recoverable=True
            )

        # 일반 모델 호출 에러
        return ErrorContext(
            error_type=ErrorType.MODEL_INVOCATION_ERROR,
            original_error=error,
            message=f"Model invocation failed: {str(error)[:100]}",
            context={
                "model_type": type(model).__name__,
                "error_detail": str(error)
            },
            timestamp=self._get_timestamp(),
            traceback=traceback.format_exc(),
            recoverable=True
        )

    @staticmethod
    def _get_timestamp() -> str:
        from datetime import datetime
        return datetime.utcnow().isoformat() + "Z"


class RetryMechanism:
    """재시도 메커니즘"""

    def __init__(self, max_retries: int = 3, base_delay: float = 1.0):
        self.max_retries = max_retries
        self.base_delay = base_delay

    async def retry_with_backoff(
        self,
        func: Callable,
        *args,
        retry_on_errors: tuple = (Exception,),
        **kwargs
    ):
        """지수 백오프를 사용한 재시도"""
        last_exception = None

        for attempt in range(self.max_retries + 1):
            try:
                return await func(*args, **kwargs)
            except retry_on_errors as e:
                last_exception = e
                if attempt == self.max_retries:
                    break

                delay = self.base_delay * (2 ** attempt)
                logging.warning(f"Attempt {attempt + 1} failed, retrying in {delay}s: {e}")
                await asyncio.sleep(delay)

        raise last_exception


class SafeStateAccess:
    """안전한 상태 접근 유틸리티"""

    @staticmethod
    def safe_get(state: Any, key: str, default: Any = None) -> Any:
        """안전한 상태 값 접근"""
        try:
            if hasattr(state, 'get'):
                return state.get(key, default)
            elif hasattr(state, '__getitem__'):
                return state[key] if key in state else default
            else:
                return getattr(state, key, default)
        except (KeyError, AttributeError):
            return default

    @staticmethod
    def safe_update(state: Any, updates: Dict[str, Any]) -> Dict[str, Any]:
        """안전한 상태 업데이트"""
        if isinstance(state, dict):
            return {**state, **updates}
        else:
            # AddableValuesDict 등의 경우
            result = dict(state) if hasattr(state, 'keys') else {}
            result.update(updates)
            return result

    @staticmethod
    def extract_message_content(response: Any) -> str:
        """메시지 내용 안전 추출"""
        try:
            # 표준 LangChain 응답
            if hasattr(response, 'content'):
                return response.content

            # AddableValuesDict의 경우
            if hasattr(response, 'get'):
                messages = response.get('messages', [])
                if messages and hasattr(messages[-1], 'content'):
                    return messages[-1].content

            # 딕셔너리 형태
            if isinstance(response, dict):
                if 'content' in response:
                    return response['content']
                elif 'messages' in response and response['messages']:
                    last_msg = response['messages'][-1]
                    if hasattr(last_msg, 'content'):
                        return last_msg.content
                    elif isinstance(last_msg, dict) and 'content' in last_msg:
                        return last_msg['content']

            return str(response)

        except Exception as e:
            logging.error(f"Failed to extract message content: {e}")
            return f"Error extracting content: {e}"


class ComprehensiveErrorHandler:
    """종합 에러 핸들러"""

    def __init__(self):
        self.langgraph_handler = LangGraphErrorHandler()
        self.langchain_handler = LangChainErrorHandler()
        self.retry_mechanism = RetryMechanism()
        self.safe_access = SafeStateAccess()

    async def handle_workflow_error(self, error: Exception, context: Dict[str, Any]) -> Dict[str, Any]:
        """워크플로우 에러 종합 처리"""
        try:
            # 에러 타입 분류
            error_type = self._classify_error(error)

            # 복구 가능 여부 판단
            recoverable = self._is_recoverable(error_type, error)

            # 복구 시도
            if recoverable:
                recovery_result = await self._attempt_recovery(error, context)
                if recovery_result:
                    return recovery_result

            # 에러 로깅
            self._log_error(error, error_type, context)

            # 기본 응답 생성
            return self._create_fallback_response(error, context)

        except Exception as recovery_error:
            logging.error(f"Error handler itself failed: {recovery_error}")
            return self._create_emergency_response(error, recovery_error)

    def _classify_error(self, error: Exception) -> ErrorType:
        """에러 분류"""
        error_str = str(error).lower()

        if "addablevaluesdict" in error_str or "'text'" in error_str:
            return ErrorType.ADDABLE_VALUES_DICT_ERROR
        elif "state" in error_str and "attribute" in error_str:
            return ErrorType.STATE_ACCESS_ERROR
        elif "authentication" in error_str or "credentials" in error_str:
            return ErrorType.AUTHENTICATION_ERROR
        elif "quota" in error_str or "rate limit" in error_str:
            return ErrorType.VERTEX_QUOTA_ERROR
        elif "json" in error_str and "decode" in error_str:
            return ErrorType.JSON_PARSING_ERROR
        elif "timeout" in error_str:
            return ErrorType.TIMEOUT_ERROR
        else:
            return ErrorType.UNKNOWN_ERROR

    def _is_recoverable(self, error_type: ErrorType, error: Exception) -> bool:
        """복구 가능 여부 판단"""
        non_recoverable = {
            ErrorType.AUTHENTICATION_ERROR,
            ErrorType.VERTEX_PERMISSION_ERROR
        }
        return error_type not in non_recoverable

    async def _attempt_recovery(self, error: Exception, context: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """에러 복구 시도"""
        error_type = self._classify_error(error)

        if error_type == ErrorType.ADDABLE_VALUES_DICT_ERROR:
            return await self._recover_state_access_error(context)
        elif error_type == ErrorType.VERTEX_QUOTA_ERROR:
            return await self._recover_quota_error(context)
        elif error_type == ErrorType.JSON_PARSING_ERROR:
            return await self._recover_json_error(context)

        return None

    async def _recover_state_access_error(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """상태 접근 에러 복구"""
        # 기본 상태 구조 생성
        return {
            "status": "recovered",
            "message": "State access error recovered with default values",
            "data": context.get("default_data", {}),
            "recovery_method": "default_state"
        }

    async def _recover_quota_error(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """할당량 에러 복구 - 대기 후 재시도"""
        await asyncio.sleep(2)  # 2초 대기
        return {
            "status": "retry_ready",
            "message": "Ready for retry after quota wait",
            "retry_after": 2
        }

    async def _recover_json_error(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """JSON 파싱 에러 복구"""
        return {
            "status": "recovered",
            "message": "JSON parsing failed, using default structure",
            "data": {
                "predicted": "경제",
                "confidence": 0.5,
                "source": "fallback"
            }
        }

    def _log_error(self, error: Exception, error_type: ErrorType, context: Dict[str, Any]):
        """에러 로깅"""
        logging.error(
            f"Error: {error_type.value} | "
            f"Message: {str(error)[:200]} | "
            f"Context: {context.get('component', 'unknown')}"
        )

    def _create_fallback_response(self, error: Exception, context: Dict[str, Any]) -> Dict[str, Any]:
        """기본 응답 생성"""
        return {
            "status": "error",
            "error_type": self._classify_error(error).value,
            "message": str(error)[:200],
            "fallback_data": context.get("default_data", {}),
            "timestamp": self.langgraph_handler._get_timestamp()
        }

    def _create_emergency_response(self, original_error: Exception, handler_error: Exception) -> Dict[str, Any]:
        """비상 응답 생성"""
        return {
            "status": "critical_error",
            "original_error": str(original_error)[:100],
            "handler_error": str(handler_error)[:100],
            "message": "Multiple error handler failures",
            "timestamp": self.langgraph_handler._get_timestamp()
        }


# 사용 예제
async def example_usage():
    """에러 핸들러 사용 예제"""
    handler = ComprehensiveErrorHandler()

    # 1. LangGraph 노드에서 사용
    async def safe_analysis_node(state):
        async with handler.langgraph_handler.handle_node_execution("analysis", state):
            # 안전한 상태 접근
            text = handler.safe_access.safe_get(state, "text", "")

            # 분석 로직...

            # 안전한 상태 업데이트
            return handler.safe_access.safe_update(state, {
                "analysis_result": "completed"
            })

    # 2. LangChain 모델 호출에서 사용
    async def safe_model_call(model, messages):
        async with handler.langchain_handler.handle_model_invocation(model, messages):
            response = await model.ainvoke(messages)
            return handler.safe_access.extract_message_content(response)

    return handler


if __name__ == "__main__":
    # 예제 실행
    asyncio.run(example_usage())