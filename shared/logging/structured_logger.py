"""
구조화된 로깅 시스템
Structured Logging System

- JSON 형태의 구조화된 로그
- 컨텍스트 정보 자동 수집
- 성능 메트릭 통합
- 분산 트레이싱 지원
"""

import json
import logging
import time
import uuid
from datetime import datetime
from typing import Any, Dict, Optional, List, Union
from dataclasses import dataclass, asdict
from contextvars import ContextVar
from enum import Enum
import asyncio
import threading
from pathlib import Path


class LogLevel(Enum):
    """로그 레벨"""
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class LogCategory(Enum):
    """로그 카테고리"""
    SYSTEM = "system"
    BUSINESS = "business"
    SECURITY = "security"
    PERFORMANCE = "performance"
    AUDIT = "audit"
    DEBUG = "debug"


@dataclass
class LogContext:
    """로그 컨텍스트"""
    trace_id: str
    span_id: str
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    request_id: Optional[str] = None
    component: Optional[str] = None
    operation: Optional[str] = None
    correlation_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """딕셔너리로 변환"""
        return {k: v for k, v in asdict(self).items() if v is not None}


@dataclass
class PerformanceMetrics:
    """성능 메트릭"""
    start_time: float
    end_time: Optional[float] = None
    duration_ms: Optional[float] = None
    memory_usage_mb: Optional[float] = None
    cpu_usage_percent: Optional[float] = None

    def finish(self):
        """메트릭 종료"""
        self.end_time = time.time()
        self.duration_ms = (self.end_time - self.start_time) * 1000

    def to_dict(self) -> Dict[str, Any]:
        """딕셔너리로 변환"""
        return {k: v for k, v in asdict(self).items() if v is not None}


@dataclass
class StructuredLogEntry:
    """구조화된 로그 엔트리"""
    timestamp: str
    level: str
    category: str
    message: str
    logger_name: str
    thread_id: str
    process_id: int
    context: Dict[str, Any]
    data: Dict[str, Any]
    metrics: Optional[Dict[str, Any]] = None
    error: Optional[Dict[str, Any]] = None

    def to_json(self) -> str:
        """JSON 문자열로 변환"""
        return json.dumps(asdict(self), ensure_ascii=False, default=str)


# 컨텍스트 변수
_log_context: ContextVar[Optional[LogContext]] = ContextVar('log_context', default=None)
_performance_metrics: ContextVar[Optional[PerformanceMetrics]] = ContextVar('performance_metrics', default=None)


class StructuredLogger:
    """구조화된 로거"""

    def __init__(self, name: str, level: LogLevel = LogLevel.INFO):
        self.name = name
        self.level = level
        self._logger = logging.getLogger(name)
        self._logger.setLevel(getattr(logging, level.value))

        # 커스텀 핸들러 설정
        if not self._logger.handlers:
            self._setup_handlers()

    def _setup_handlers(self):
        """핸들러 설정"""
        # 콘솔 핸들러
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(StructuredFormatter())

        # 파일 핸들러 (선택적)
        try:
            log_dir = Path("logs")
            log_dir.mkdir(exist_ok=True)

            file_handler = logging.FileHandler(
                log_dir / f"{self.name}.log",
                encoding='utf-8'
            )
            file_handler.setFormatter(StructuredFormatter())
            self._logger.addHandler(file_handler)

        except Exception as e:
            print(f"파일 핸들러 설정 실패: {e}")

        self._logger.addHandler(console_handler)

    def _create_log_entry(
        self,
        level: LogLevel,
        category: LogCategory,
        message: str,
        data: Optional[Dict[str, Any]] = None,
        error: Optional[Exception] = None
    ) -> StructuredLogEntry:
        """로그 엔트리 생성"""

        # 컨텍스트 정보
        context = _log_context.get()
        context_dict = context.to_dict() if context else {}

        # 성능 메트릭
        metrics = _performance_metrics.get()
        metrics_dict = metrics.to_dict() if metrics else None

        # 에러 정보
        error_dict = None
        if error:
            error_dict = {
                "type": type(error).__name__,
                "message": str(error),
                "traceback": None  # 필요시 traceback 추가
            }

        return StructuredLogEntry(
            timestamp=datetime.now().isoformat(),
            level=level.value,
            category=category.value,
            message=message,
            logger_name=self.name,
            thread_id=str(threading.get_ident()),
            process_id=os.getpid() if 'os' in globals() else 0,
            context=context_dict,
            data=data or {},
            metrics=metrics_dict,
            error=error_dict
        )

    def debug(self, message: str, category: LogCategory = LogCategory.DEBUG, **data):
        """디버그 로그"""
        if self.level.value in ['DEBUG']:
            entry = self._create_log_entry(LogLevel.DEBUG, category, message, data)
            self._logger.debug(entry.to_json())

    def info(self, message: str, category: LogCategory = LogCategory.SYSTEM, **data):
        """정보 로그"""
        entry = self._create_log_entry(LogLevel.INFO, category, message, data)
        self._logger.info(entry.to_json())

    def warning(self, message: str, category: LogCategory = LogCategory.SYSTEM, **data):
        """경고 로그"""
        entry = self._create_log_entry(LogLevel.WARNING, category, message, data)
        self._logger.warning(entry.to_json())

    def error(self, message: str, error: Optional[Exception] = None, category: LogCategory = LogCategory.SYSTEM, **data):
        """에러 로그"""
        entry = self._create_log_entry(LogLevel.ERROR, category, message, data, error)
        self._logger.error(entry.to_json())

    def critical(self, message: str, error: Optional[Exception] = None, category: LogCategory = LogCategory.SYSTEM, **data):
        """심각한 에러 로그"""
        entry = self._create_log_entry(LogLevel.CRITICAL, category, message, data, error)
        self._logger.critical(entry.to_json())

    def business(self, message: str, **data):
        """비즈니스 로그"""
        self.info(message, LogCategory.BUSINESS, **data)

    def security(self, message: str, **data):
        """보안 로그"""
        self.warning(message, LogCategory.SECURITY, **data)

    def performance(self, message: str, **data):
        """성능 로그"""
        self.info(message, LogCategory.PERFORMANCE, **data)

    def audit(self, message: str, **data):
        """감사 로그"""
        self.info(message, LogCategory.AUDIT, **data)


class StructuredFormatter(logging.Formatter):
    """구조화된 로그 포매터"""

    def format(self, record):
        """로그 레코드 포맷팅"""
        try:
            # 이미 JSON 형태라면 그대로 반환
            if record.getMessage().startswith('{'):
                return record.getMessage()
            else:
                # 일반 로그를 구조화된 형태로 변환
                entry = StructuredLogEntry(
                    timestamp=datetime.now().isoformat(),
                    level=record.levelname,
                    category=LogCategory.SYSTEM.value,
                    message=record.getMessage(),
                    logger_name=record.name,
                    thread_id=str(threading.get_ident()),
                    process_id=record.process or 0,
                    context={},
                    data={}
                )
                return entry.to_json()
        except Exception as e:
            # 포맷팅 실패 시 기본 메시지 반환
            return f"LOG_FORMAT_ERROR: {record.getMessage()} | Error: {e}"


class LogContextManager:
    """로그 컨텍스트 매니저"""

    def __init__(
        self,
        component: str,
        operation: str,
        trace_id: Optional[str] = None,
        user_id: Optional[str] = None,
        **context_data
    ):
        self.context = LogContext(
            trace_id=trace_id or str(uuid.uuid4()),
            span_id=str(uuid.uuid4()),
            user_id=user_id,
            component=component,
            operation=operation,
            **context_data
        )
        self.metrics = PerformanceMetrics(start_time=time.time())
        self.token = None
        self.metrics_token = None

    def __enter__(self):
        self.token = _log_context.set(self.context)
        self.metrics_token = _performance_metrics.set(self.metrics)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.metrics.finish()

        if self.token:
            _log_context.reset(self.token)
        if self.metrics_token:
            _performance_metrics.reset(self.metrics_token)

    async def __aenter__(self):
        return self.__enter__()

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        return self.__exit__(exc_type, exc_val, exc_tb)


class PerformanceLogger:
    """성능 로거"""

    def __init__(self, logger: StructuredLogger):
        self.logger = logger

    def log_operation_time(self, operation: str, duration_ms: float, **data):
        """작업 시간 로그"""
        self.logger.performance(
            f"Operation completed: {operation}",
            operation=operation,
            duration_ms=duration_ms,
            **data
        )

    def log_api_call(self, method: str, url: str, status_code: int, duration_ms: float, **data):
        """API 호출 로그"""
        self.logger.performance(
            f"API call: {method} {url}",
            method=method,
            url=url,
            status_code=status_code,
            duration_ms=duration_ms,
            **data
        )

    def log_database_query(self, query_type: str, duration_ms: float, affected_rows: int = 0, **data):
        """데이터베이스 쿼리 로그"""
        self.logger.performance(
            f"Database query: {query_type}",
            query_type=query_type,
            duration_ms=duration_ms,
            affected_rows=affected_rows,
            **data
        )

    def log_cache_operation(self, operation: str, hit: bool, duration_ms: float, **data):
        """캐시 작업 로그"""
        self.logger.performance(
            f"Cache {operation}: {'HIT' if hit else 'MISS'}",
            operation=operation,
            cache_hit=hit,
            duration_ms=duration_ms,
            **data
        )


# 로거 팩토리
_loggers: Dict[str, StructuredLogger] = {}


def get_logger(name: str, level: LogLevel = LogLevel.INFO) -> StructuredLogger:
    """구조화된 로거 반환"""
    if name not in _loggers:
        _loggers[name] = StructuredLogger(name, level)
    return _loggers[name]


def get_performance_logger(name: str) -> PerformanceLogger:
    """성능 로거 반환"""
    logger = get_logger(name)
    return PerformanceLogger(logger)


# 편의 함수들
def with_logging(component: str, operation: str, logger_name: Optional[str] = None):
    """로깅 데코레이터"""
    def decorator(func):
        logger = get_logger(logger_name or component)

        if asyncio.iscoroutinefunction(func):
            async def async_wrapper(*args, **kwargs):
                async with LogContextManager(component, operation):
                    start_time = time.time()
                    try:
                        logger.info(f"Starting {operation}", operation=operation)
                        result = await func(*args, **kwargs)
                        duration = (time.time() - start_time) * 1000
                        logger.info(f"Completed {operation}", operation=operation, duration_ms=duration)
                        return result
                    except Exception as e:
                        duration = (time.time() - start_time) * 1000
                        logger.error(f"Failed {operation}", error=e, operation=operation, duration_ms=duration)
                        raise
            return async_wrapper
        else:
            def sync_wrapper(*args, **kwargs):
                with LogContextManager(component, operation):
                    start_time = time.time()
                    try:
                        logger.info(f"Starting {operation}", operation=operation)
                        result = func(*args, **kwargs)
                        duration = (time.time() - start_time) * 1000
                        logger.info(f"Completed {operation}", operation=operation, duration_ms=duration)
                        return result
                    except Exception as e:
                        duration = (time.time() - start_time) * 1000
                        logger.error(f"Failed {operation}", error=e, operation=operation, duration_ms=duration)
                        raise
            return sync_wrapper
    return decorator


# 사용 예제
async def example_usage():
    """구조화된 로깅 사용 예제"""

    # 기본 로거
    logger = get_logger("crawler.news")

    # 컨텍스트와 함께 로깅
    async with LogContextManager("news", "crawl_article", user_id="user123"):
        logger.info("뉴스 크롤링 시작", url="https://example.com")
        logger.business("사용자 요청 처리", action="crawl_request")
        logger.performance("크롤링 완료", processing_time_ms=1500)

    # 데코레이터 사용
    @with_logging("analysis", "sentiment_analysis")
    async def analyze_sentiment(text: str):
        logger = get_logger("crawler.analysis")
        logger.debug("감정 분석 시작", text_length=len(text))
        # 분석 로직
        await asyncio.sleep(0.1)
        logger.info("감정 분석 완료", result="positive")
        return "positive"

    # 성능 로거
    perf_logger = get_performance_logger("crawler.performance")
    perf_logger.log_api_call("GET", "https://api.example.com", 200, 250.5)
    perf_logger.log_cache_operation("get", True, 5.2)

    result = await analyze_sentiment("좋은 뉴스입니다")
    return result


if __name__ == "__main__":
    import os  # 여기서 os 모듈 import
    asyncio.run(example_usage())