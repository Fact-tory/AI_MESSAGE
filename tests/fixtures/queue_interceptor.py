"""
큐 인터셉트 기능
Queue Interception Functionality

뉴스 분석 요청을 큐에 전달하기 전에 인터셉트하여 검증하고 로깅하는 기능
"""

from typing import Dict, Any, List, Callable, Optional
import logging
from datetime import datetime

# 로깅 설정
logger = logging.getLogger(__name__)


class QueueInterceptor:
    """큐 인터셉트 클래스"""

    def __init__(self):
        self.intercepted_requests: List[Dict[str, Any]] = []
        self.intercept_callbacks: List[Callable] = []
        self.is_enabled = True

    def register_callback(self, callback: Callable[[Dict[str, Any]], bool]):
        """인터셉트 콜백 등록"""
        self.intercept_callbacks.append(callback)

    def intercept_request(self, request_data: Dict[str, Any]) -> bool:
        """요청 인터셉트"""
        if not self.is_enabled:
            return True

        # 요청 데이터 로깅 (간소화)
        logger.debug(f"큐 인터셉트: {request_data.get('title', 'Unknown')}")

        # 인터셉트된 요청 저장
        intercepted_request = {
            "timestamp": datetime.now().isoformat(),
            "data": request_data,
            "processed": False,
        }
        self.intercepted_requests.append(intercepted_request)

        # 콜백 실행
        for callback in self.intercept_callbacks:
            try:
                if not callback(request_data):
                    logger.warning(
                        f"인터셉트 콜백에서 요청 거부: {request_data.get('title')}"
                    )
                    return False
            except Exception as e:
                logger.error(f"인터셉트 콜백 실행 오류: {e}")
                return False

        # 요청 처리 완료 표시
        intercepted_request["processed"] = True
        return True

    def get_intercepted_requests(self) -> List[Dict[str, Any]]:
        """인터셉트된 요청 목록 반환"""
        return self.intercepted_requests.copy()

    def clear_intercepted_requests(self):
        """인터셉트된 요청 목록 초기화"""
        self.intercepted_requests.clear()

    def enable(self):
        """인터셉트 활성화"""
        self.is_enabled = True

    def disable(self):
        """인터셉트 비활성화"""
        self.is_enabled = False


# 전역 인터셉터 인스턴스
global_interceptor = QueueInterceptor()


def intercept_queue_request(request_data: Dict[str, Any]) -> bool:
    """큐 요청 인터셉트 함수"""
    return global_interceptor.intercept_request(request_data)


def register_intercept_callback(callback: Callable[[Dict[str, Any]], bool]):
    """인터셉트 콜백 등록 함수"""
    global_interceptor.register_callback(callback)


def get_intercepted_requests() -> List[Dict[str, Any]]:
    """인터셉트된 요청 목록 반환 함수"""
    return global_interceptor.get_intercepted_requests()


def clear_intercepted_requests():
    """인터셉트된 요청 목록 초기화 함수"""
    global_interceptor.clear_intercepted_requests()


def enable_queue_intercept():
    """큐 인터셉트 활성화 함수"""
    global_interceptor.enable()


def disable_queue_intercept():
    """큐 인터셉트 비활성화 함수"""
    global_interceptor.disable()


# 기본 검증 콜백들
def validate_news_data(request_data: Dict[str, Any]) -> bool:
    """뉴스 데이터 검증 콜백"""
    required_fields = ["title", "content"]

    for field in required_fields:
        if field not in request_data or not request_data[field]:
            logger.warning(f"필수 필드 누락: {field}")
            return False

    # 제목 길이 검증
    if len(request_data["title"]) < 5:
        logger.warning("제목이 너무 짧음")
        return False

    # 내용 길이 검증
    if len(request_data["content"]) < 50:
        logger.warning("내용이 너무 짧음")
        return False

    return True


def log_request_details(request_data: Dict[str, Any]) -> bool:
    """요청 상세 로깅 콜백"""
    logger.debug(f"뉴스 분석 요청: {request_data.get('title', 'Unknown')}")
    logger.debug(f"언론사: {request_data.get('outlet', 'Unknown')}")
    logger.debug(f"기자: {request_data.get('author', 'Unknown')}")
    logger.debug(f"URL: {request_data.get('url', 'Unknown')}")
    return True


# 기본 콜백 등록
register_intercept_callback(validate_news_data)
register_intercept_callback(log_request_details)
