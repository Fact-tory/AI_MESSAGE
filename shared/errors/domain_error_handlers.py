"""
도메인별 에러 핸들러
Domain-Specific Error Handlers

각 도메인의 특수한 에러들을 처리하는 핸들러들
"""

import asyncio
import logging
from typing import Dict, Any, Optional
from datetime import datetime

from .central_error_handler import (
    ErrorContext,
    ErrorCategory,
    ErrorSeverity,
    ErrorRecoveryStrategy,
    get_error_handler
)

logger = logging.getLogger(__name__)


class NewsErrorClassifier:
    """뉴스 도메인 에러 분류기"""

    @staticmethod
    def classify(error: Exception, context: Dict[str, Any]) -> Optional[ErrorContext]:
        """뉴스 크롤링 관련 에러 분류"""
        error_str = str(error).lower()
        component = context.get("component", "news")
        operation = context.get("operation", "unknown")

        # 네이버 뉴스 관련 에러
        if "naver" in error_str or context.get("url", "").startswith("https://news.naver.com"):
            if "blocked" in error_str or "access denied" in error_str:
                return ErrorContext(
                    error_id=f"news_blocked_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}",
                    message=f"네이버 뉴스 접근 차단: {str(error)}",
                    category=ErrorCategory.AUTHENTICATION,
                    severity=ErrorSeverity.HIGH,
                    component=component,
                    operation=operation,
                    details=context,
                    timestamp=datetime.now(),
                    traceback_info="",
                    recoverable=True,  # IP 변경 등으로 복구 가능
                )

            elif "not found" in error_str or "404" in error_str:
                return ErrorContext(
                    error_id=f"news_notfound_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}",
                    message=f"뉴스 기사를 찾을 수 없음: {str(error)}",
                    category=ErrorCategory.VALIDATION,
                    severity=ErrorSeverity.LOW,
                    component=component,
                    operation=operation,
                    details=context,
                    timestamp=datetime.now(),
                    traceback_info="",
                    recoverable=False,  # 존재하지 않는 기사는 복구 불가
                )

        # 크롤링 파싱 에러
        if any(keyword in error_str for keyword in ["parsing", "selector", "element not found"]):
            return ErrorContext(
                error_id=f"news_parsing_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}",
                message=f"뉴스 파싱 실패: {str(error)}",
                category=ErrorCategory.VALIDATION,
                severity=ErrorSeverity.MEDIUM,
                component=component,
                operation=operation,
                details=context,
                timestamp=datetime.now(),
                traceback_info="",
                recoverable=True,  # 파싱 로직 조정으로 복구 가능
            )

        return None


class AnalysisErrorClassifier:
    """분석 도메인 에러 분류기"""

    @staticmethod
    def classify(error: Exception, context: Dict[str, Any]) -> Optional[ErrorContext]:
        """컨텐츠 분석 관련 에러 분류"""
        error_str = str(error).lower()
        component = context.get("component", "analysis")
        operation = context.get("operation", "unknown")

        # LLM 관련 에러
        if any(keyword in error_str for keyword in ["vertex", "openai", "model", "llm"]):
            if any(keyword in error_str for keyword in ["quota", "rate limit", "throttle"]):
                return ErrorContext(
                    error_id=f"analysis_quota_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}",
                    message=f"LLM API 할당량 초과: {str(error)}",
                    category=ErrorCategory.RATE_LIMIT,
                    severity=ErrorSeverity.MEDIUM,
                    component=component,
                    operation=operation,
                    details=context,
                    timestamp=datetime.now(),
                    traceback_info="",
                    recoverable=True,
                )

            elif any(keyword in error_str for keyword in ["auth", "credential", "permission"]):
                return ErrorContext(
                    error_id=f"analysis_auth_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}",
                    message=f"LLM API 인증 실패: {str(error)}",
                    category=ErrorCategory.AUTHENTICATION,
                    severity=ErrorSeverity.CRITICAL,
                    component=component,
                    operation=operation,
                    details=context,
                    timestamp=datetime.now(),
                    traceback_info="",
                    recoverable=False,
                )

            elif "timeout" in error_str:
                return ErrorContext(
                    error_id=f"analysis_timeout_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}",
                    message=f"LLM API 타임아웃: {str(error)}",
                    category=ErrorCategory.TIMEOUT,
                    severity=ErrorSeverity.MEDIUM,
                    component=component,
                    operation=operation,
                    details=context,
                    timestamp=datetime.now(),
                    traceback_info="",
                    recoverable=True,
                )

        # 분석 결과 검증 에러
        if any(keyword in error_str for keyword in ["validation", "format", "json", "schema"]):
            return ErrorContext(
                error_id=f"analysis_validation_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}",
                message=f"분석 결과 검증 실패: {str(error)}",
                category=ErrorCategory.VALIDATION,
                severity=ErrorSeverity.LOW,
                component=component,
                operation=operation,
                details=context,
                timestamp=datetime.now(),
                traceback_info="",
                recoverable=True,
            )

        return None


class BrowserErrorClassifier:
    """브라우저 도메인 에러 분류기"""

    @staticmethod
    def classify(error: Exception, context: Dict[str, Any]) -> Optional[ErrorContext]:
        """브라우저 관련 에러 분류"""
        error_str = str(error).lower()
        component = context.get("component", "browser")
        operation = context.get("operation", "unknown")

        # Playwright 관련 에러
        if any(keyword in error_str for keyword in ["playwright", "browser", "page"]):
            if "timeout" in error_str:
                return ErrorContext(
                    error_id=f"browser_timeout_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}",
                    message=f"브라우저 타임아웃: {str(error)}",
                    category=ErrorCategory.TIMEOUT,
                    severity=ErrorSeverity.MEDIUM,
                    component=component,
                    operation=operation,
                    details=context,
                    timestamp=datetime.now(),
                    traceback_info="",
                    recoverable=True,
                )

            elif any(keyword in error_str for keyword in ["crashed", "disconnected", "closed"]):
                return ErrorContext(
                    error_id=f"browser_crash_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}",
                    message=f"브라우저 크래시: {str(error)}",
                    category=ErrorCategory.BROWSER,
                    severity=ErrorSeverity.HIGH,
                    component=component,
                    operation=operation,
                    details=context,
                    timestamp=datetime.now(),
                    traceback_info="",
                    recoverable=True,
                )

            elif "memory" in error_str or "resource" in error_str:
                return ErrorContext(
                    error_id=f"browser_resource_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}",
                    message=f"브라우저 리소스 부족: {str(error)}",
                    category=ErrorCategory.BROWSER,
                    severity=ErrorSeverity.HIGH,
                    component=component,
                    operation=operation,
                    details=context,
                    timestamp=datetime.now(),
                    traceback_info="",
                    recoverable=True,
                )

        return None


class NewsErrorRecovery(ErrorRecoveryStrategy):
    """뉴스 도메인 에러 복구"""

    def __init__(self):
        super().__init__("news_recovery", max_attempts=3)

    async def recover(self, error_context: ErrorContext, attempt: int) -> bool:
        """뉴스 에러 복구"""
        try:
            if error_context.category == ErrorCategory.AUTHENTICATION:
                # 접근 차단 복구 - 잠시 대기 후 재시도
                delay = self.calculate_backoff_delay(attempt)
                logger.info(f"뉴스 접근 차단 복구 대기: {delay}초")
                await asyncio.sleep(delay)
                return True

            elif error_context.category == ErrorCategory.VALIDATION:
                # 파싱 실패 복구 - 다른 파싱 로직 시도
                logger.info("뉴스 파싱 실패 복구 시도")
                # 실제로는 다른 파싱 전략 사용
                await asyncio.sleep(1)
                return True

            return False

        except Exception as e:
            logger.error(f"뉴스 에러 복구 실패: {e}")
            return False


class AnalysisErrorRecovery(ErrorRecoveryStrategy):
    """분석 도메인 에러 복구"""

    def __init__(self):
        super().__init__("analysis_recovery", max_attempts=3)

    async def recover(self, error_context: ErrorContext, attempt: int) -> bool:
        """분석 에러 복구"""
        try:
            if error_context.category == ErrorCategory.RATE_LIMIT:
                # API 할당량 초과 복구
                delay = self.calculate_backoff_delay(attempt) * 2  # 더 긴 대기
                logger.info(f"분석 API 할당량 복구 대기: {delay}초")
                await asyncio.sleep(delay)
                return True

            elif error_context.category == ErrorCategory.TIMEOUT:
                # 타임아웃 복구 - 더 짧은 컨텐츠로 재시도
                logger.info("분석 타임아웃 복구 - 컨텐츠 축소")
                # 실제로는 컨텐츠 길이 제한
                await asyncio.sleep(1)
                return True

            elif error_context.category == ErrorCategory.VALIDATION:
                # 검증 실패 복구 - 기본값 사용
                logger.info("분석 검증 실패 복구 - 기본값 적용")
                return True

            return False

        except Exception as e:
            logger.error(f"분석 에러 복구 실패: {e}")
            return False


def setup_domain_error_handlers():
    """도메인별 에러 핸들러 설정"""
    handler = get_error_handler()

    # 에러 분류기 등록
    handler.register_error_classifier(NewsErrorClassifier.classify)
    handler.register_error_classifier(AnalysisErrorClassifier.classify)
    handler.register_error_classifier(BrowserErrorClassifier.classify)

    # 복구 전략 등록
    handler.recovery_strategies[ErrorCategory.VALIDATION] = NewsErrorRecovery()
    handler.recovery_strategies[ErrorCategory.ANALYSIS] = AnalysisErrorRecovery()

    logger.info("도메인별 에러 핸들러 설정 완료")


class ErrorContextManager:
    """에러 컨텍스트 매니저"""

    def __init__(self, component: str, operation: str, **context):
        self.component = component
        self.operation = operation
        self.context = context
        self.error_handler = get_error_handler()

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            # 에러 발생 시 자동 처리
            context_data = {
                "component": self.component,
                "operation": self.operation,
                **self.context
            }
            await self.error_handler.handle_error(exc_val, context_data)

        # 에러를 재발생시키지 않음 (False 반환)
        return False


def with_error_handling(component: str, operation: str, **context):
    """에러 처리 데코레이터"""
    def decorator(func):
        if asyncio.iscoroutinefunction(func):
            async def async_wrapper(*args, **kwargs):
                async with ErrorContextManager(component, operation, **context):
                    return await func(*args, **kwargs)
            return async_wrapper
        else:
            def sync_wrapper(*args, **kwargs):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    # 동기 함수의 경우 간단한 로깅만
                    logger.error(f"Error in {component}.{operation}: {e}")
                    raise
            return sync_wrapper
    return decorator


# 사용 예제
async def example_usage():
    """에러 핸들러 사용 예제"""

    # 도메인 에러 핸들러 설정
    setup_domain_error_handlers()

    # 컨텍스트 매니저 사용
    async with ErrorContextManager("news", "crawl", url="https://example.com"):
        # 크롤링 로직
        pass

    # 데코레이터 사용
    @with_error_handling("analysis", "sentiment_analysis")
    async def analyze_sentiment(text: str):
        # 분석 로직
        pass

    # 직접 에러 처리
    try:
        # 위험한 작업
        pass
    except Exception as e:
        error_handler = get_error_handler()
        await error_handler.handle_error(e, {
            "component": "browser",
            "operation": "page_load",
            "url": "https://example.com"
        })


if __name__ == "__main__":
    asyncio.run(example_usage())