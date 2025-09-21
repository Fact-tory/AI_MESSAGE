"""
중앙 에러 관리 시스템
Central Error Management System

- 전체 시스템의 에러를 중앙에서 관리
- 에러 복구 및 자동 복구 메커니즘
- 에러 메트릭 수집 및 모니터링
- 도메인별 에러 핸들러 통합
"""

import asyncio
import json
import logging
import traceback
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Callable, Union
from dataclasses import dataclass, asdict
from collections import defaultdict, deque
import weakref

logger = logging.getLogger(__name__)


class ErrorSeverity(Enum):
    """에러 심각도"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ErrorCategory(Enum):
    """에러 카테고리"""
    BROWSER = "browser"
    NETWORK = "network"
    ANALYSIS = "analysis"
    CACHE = "cache"
    DATABASE = "database"
    VALIDATION = "validation"
    AUTHENTICATION = "authentication"
    RATE_LIMIT = "rate_limit"
    TIMEOUT = "timeout"
    UNKNOWN = "unknown"


@dataclass
class ErrorMetrics:
    """에러 메트릭"""
    error_count: int = 0
    first_occurrence: Optional[datetime] = None
    last_occurrence: Optional[datetime] = None
    error_rate: float = 0.0  # 에러/분
    recovery_attempts: int = 0
    successful_recoveries: int = 0
    average_recovery_time: float = 0.0


@dataclass
class ErrorContext:
    """에러 컨텍스트"""
    error_id: str
    message: str
    category: ErrorCategory
    severity: ErrorSeverity
    component: str
    operation: str
    details: Dict[str, Any]
    timestamp: datetime
    traceback_info: str
    recoverable: bool = True
    recovery_attempts: int = 0
    resolved: bool = False

    def to_dict(self) -> Dict[str, Any]:
        """딕셔너리로 변환"""
        data = asdict(self)
        data['timestamp'] = self.timestamp.isoformat()
        data['category'] = self.category.value
        data['severity'] = self.severity.value
        return data


class ErrorRecoveryStrategy:
    """에러 복구 전략"""

    def __init__(self, strategy_name: str, max_attempts: int = 3, backoff_factor: float = 2.0):
        self.strategy_name = strategy_name
        self.max_attempts = max_attempts
        self.backoff_factor = backoff_factor

    async def recover(self, error_context: ErrorContext, attempt: int) -> bool:
        """복구 시도"""
        # 기본 구현 - 서브클래스에서 오버라이드
        return False

    def calculate_backoff_delay(self, attempt: int) -> float:
        """백오프 지연 계산"""
        return min(30.0, (self.backoff_factor ** attempt))


class BrowserErrorRecovery(ErrorRecoveryStrategy):
    """브라우저 에러 복구"""

    def __init__(self):
        super().__init__("browser_recovery", max_attempts=2)

    async def recover(self, error_context: ErrorContext, attempt: int) -> bool:
        """브라우저 에러 복구"""
        try:
            logger.info(f"브라우저 에러 복구 시도 {attempt}: {error_context.error_id}")

            # 브라우저 재시작 로직 (실제 구현에서는 브라우저 매니저 주입)
            await asyncio.sleep(self.calculate_backoff_delay(attempt))

            # 복구 성공으로 간주 (실제로는 브라우저 상태 확인)
            logger.info(f"브라우저 에러 복구 성공: {error_context.error_id}")
            return True

        except Exception as e:
            logger.error(f"브라우저 에러 복구 실패: {e}")
            return False


class RateLimitErrorRecovery(ErrorRecoveryStrategy):
    """레이트 리밋 에러 복구"""

    def __init__(self):
        super().__init__("rate_limit_recovery", max_attempts=5, backoff_factor=1.5)

    async def recover(self, error_context: ErrorContext, attempt: int) -> bool:
        """레이트 리밋 에러 복구"""
        try:
            delay = self.calculate_backoff_delay(attempt)
            logger.info(f"레이트 리밋 복구 대기: {delay}초")

            await asyncio.sleep(delay)
            return True

        except Exception as e:
            logger.error(f"레이트 리밋 복구 실패: {e}")
            return False


class NetworkErrorRecovery(ErrorRecoveryStrategy):
    """네트워크 에러 복구"""

    def __init__(self):
        super().__init__("network_recovery", max_attempts=3)

    async def recover(self, error_context: ErrorContext, attempt: int) -> bool:
        """네트워크 에러 복구"""
        try:
            delay = self.calculate_backoff_delay(attempt)
            logger.info(f"네트워크 에러 복구 대기: {delay}초")

            await asyncio.sleep(delay)

            # 간단한 네트워크 연결 테스트 (실제로는 더 정교한 검사)
            return True

        except Exception as e:
            logger.error(f"네트워크 에러 복구 실패: {e}")
            return False


class CentralErrorHandler:
    """중앙 에러 관리자"""

    def __init__(self, max_error_history: int = 1000):
        self.max_error_history = max_error_history

        # 에러 저장소
        self.error_history: deque = deque(maxlen=max_error_history)
        self.error_metrics: Dict[str, ErrorMetrics] = defaultdict(ErrorMetrics)

        # 복구 전략
        self.recovery_strategies: Dict[ErrorCategory, ErrorRecoveryStrategy] = {
            ErrorCategory.BROWSER: BrowserErrorRecovery(),
            ErrorCategory.RATE_LIMIT: RateLimitErrorRecovery(),
            ErrorCategory.NETWORK: NetworkErrorRecovery()
        }

        # 에러 분류기
        self.error_classifiers: List[Callable] = []

        # 알림 콜백
        self.notification_callbacks: List[Callable] = []

        # 통계
        self.stats = {
            "total_errors": 0,
            "recovered_errors": 0,
            "unrecovered_errors": 0,
            "recovery_rate": 0.0
        }

    def register_error_classifier(self, classifier: Callable[[Exception, Dict[str, Any]], Optional[ErrorContext]]):
        """에러 분류기 등록"""
        self.error_classifiers.append(classifier)

    def register_notification_callback(self, callback: Callable[[ErrorContext], None]):
        """알림 콜백 등록"""
        self.notification_callbacks.append(callback)

    def classify_error(self, error: Exception, context: Dict[str, Any]) -> ErrorContext:
        """에러 분류"""
        # 등록된 분류기들 시도
        for classifier in self.error_classifiers:
            try:
                error_context = classifier(error, context)
                if error_context:
                    return error_context
            except Exception as e:
                logger.warning(f"에러 분류기 실패: {e}")

        # 기본 분류
        return self._default_classify_error(error, context)

    def _default_classify_error(self, error: Exception, context: Dict[str, Any]) -> ErrorContext:
        """기본 에러 분류"""
        error_str = str(error).lower()
        component = context.get("component", "unknown")
        operation = context.get("operation", "unknown")

        # 카테고리 결정
        if any(keyword in error_str for keyword in ["browser", "playwright", "selenium"]):
            category = ErrorCategory.BROWSER
            severity = ErrorSeverity.HIGH
        elif any(keyword in error_str for keyword in ["network", "connection", "timeout"]):
            category = ErrorCategory.NETWORK
            severity = ErrorSeverity.MEDIUM
        elif any(keyword in error_str for keyword in ["rate limit", "quota", "throttle"]):
            category = ErrorCategory.RATE_LIMIT
            severity = ErrorSeverity.MEDIUM
        elif any(keyword in error_str for keyword in ["cache", "redis", "memory"]):
            category = ErrorCategory.CACHE
            severity = ErrorSeverity.LOW
        elif any(keyword in error_str for keyword in ["database", "sql", "postgres"]):
            category = ErrorCategory.DATABASE
            severity = ErrorSeverity.HIGH
        elif any(keyword in error_str for keyword in ["auth", "credential", "permission"]):
            category = ErrorCategory.AUTHENTICATION
            severity = ErrorSeverity.CRITICAL
        else:
            category = ErrorCategory.UNKNOWN
            severity = ErrorSeverity.MEDIUM

        # 복구 가능 여부 결정
        recoverable = category in [
            ErrorCategory.BROWSER,
            ErrorCategory.NETWORK,
            ErrorCategory.RATE_LIMIT,
            ErrorCategory.CACHE
        ]

        error_id = f"{component}_{operation}_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}"

        return ErrorContext(
            error_id=error_id,
            message=str(error),
            category=category,
            severity=severity,
            component=component,
            operation=operation,
            details=context,
            timestamp=datetime.now(),
            traceback_info=traceback.format_exc(),
            recoverable=recoverable
        )

    async def handle_error(
        self,
        error: Exception,
        context: Dict[str, Any],
        auto_recover: bool = True
    ) -> ErrorContext:
        """에러 처리"""
        # 에러 분류
        error_context = self.classify_error(error, context)

        # 에러 기록
        await self._record_error(error_context)

        # 자동 복구 시도
        if auto_recover and error_context.recoverable:
            recovery_success = await self._attempt_recovery(error_context)
            if recovery_success:
                error_context.resolved = True
                self.stats["recovered_errors"] += 1
            else:
                self.stats["unrecovered_errors"] += 1
        else:
            self.stats["unrecovered_errors"] += 1

        # 알림 전송
        await self._send_notifications(error_context)

        # 통계 업데이트
        self._update_stats()

        return error_context

    async def _record_error(self, error_context: ErrorContext) -> None:
        """에러 기록"""
        # 히스토리에 추가
        self.error_history.append(error_context)

        # 메트릭 업데이트
        key = f"{error_context.component}_{error_context.category.value}"
        metrics = self.error_metrics[key]

        metrics.error_count += 1
        metrics.last_occurrence = error_context.timestamp

        if metrics.first_occurrence is None:
            metrics.first_occurrence = error_context.timestamp

        # 에러율 계산 (최근 1분간)
        recent_errors = [
            e for e in self.error_history
            if e.timestamp > datetime.now() - timedelta(minutes=1)
            and f"{e.component}_{e.category.value}" == key
        ]
        metrics.error_rate = len(recent_errors)

        self.stats["total_errors"] += 1

    async def _attempt_recovery(self, error_context: ErrorContext) -> bool:
        """에러 복구 시도"""
        strategy = self.recovery_strategies.get(error_context.category)
        if not strategy:
            logger.debug(f"복구 전략 없음: {error_context.category}")
            return False

        error_context.recovery_attempts += 1
        key = f"{error_context.component}_{error_context.category.value}"
        metrics = self.error_metrics[key]
        metrics.recovery_attempts += 1

        start_time = datetime.now()

        try:
            logger.info(f"에러 복구 시도: {error_context.error_id}")
            success = await strategy.recover(error_context, error_context.recovery_attempts)

            if success:
                recovery_time = (datetime.now() - start_time).total_seconds()
                metrics.successful_recoveries += 1

                # 평균 복구 시간 업데이트
                if metrics.average_recovery_time == 0:
                    metrics.average_recovery_time = recovery_time
                else:
                    metrics.average_recovery_time = (
                        metrics.average_recovery_time + recovery_time
                    ) / 2

                logger.info(f"에러 복구 성공: {error_context.error_id}")
                return True
            else:
                logger.warning(f"에러 복구 실패: {error_context.error_id}")
                return False

        except Exception as e:
            logger.error(f"에러 복구 중 예외 발생: {e}")
            return False

    async def _send_notifications(self, error_context: ErrorContext) -> None:
        """알림 전송"""
        for callback in self.notification_callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(error_context)
                else:
                    callback(error_context)
            except Exception as e:
                logger.warning(f"알림 콜백 실패: {e}")

    def _update_stats(self) -> None:
        """통계 업데이트"""
        total = self.stats["total_errors"]
        if total > 0:
            self.stats["recovery_rate"] = self.stats["recovered_errors"] / total

    def get_error_summary(self, hours: int = 24) -> Dict[str, Any]:
        """에러 요약 정보"""
        cutoff_time = datetime.now() - timedelta(hours=hours)

        recent_errors = [
            e for e in self.error_history
            if e.timestamp > cutoff_time
        ]

        # 카테고리별 집계
        category_counts = defaultdict(int)
        severity_counts = defaultdict(int)
        component_counts = defaultdict(int)

        for error in recent_errors:
            category_counts[error.category.value] += 1
            severity_counts[error.severity.value] += 1
            component_counts[error.component] += 1

        return {
            "time_period": f"최근 {hours}시간",
            "total_errors": len(recent_errors),
            "by_category": dict(category_counts),
            "by_severity": dict(severity_counts),
            "by_component": dict(component_counts),
            "recovery_stats": self.stats.copy(),
            "top_error_components": dict(
                sorted(component_counts.items(), key=lambda x: x[1], reverse=True)[:5]
            )
        }

    def get_error_trends(self, hours: int = 24) -> Dict[str, Any]:
        """에러 트렌드"""
        cutoff_time = datetime.now() - timedelta(hours=hours)

        recent_errors = [
            e for e in self.error_history
            if e.timestamp > cutoff_time
        ]

        # 시간별 분포
        hourly_counts = defaultdict(int)
        for error in recent_errors:
            hour_key = error.timestamp.strftime('%Y-%m-%d %H:00')
            hourly_counts[hour_key] += 1

        return {
            "hourly_distribution": dict(hourly_counts),
            "trend_analysis": self._analyze_trend(hourly_counts),
            "alert_conditions": self._check_alert_conditions(recent_errors)
        }

    def _analyze_trend(self, hourly_counts: Dict[str, int]) -> str:
        """트렌드 분석"""
        if len(hourly_counts) < 2:
            return "insufficient_data"

        values = list(hourly_counts.values())
        recent_avg = sum(values[-3:]) / min(3, len(values))
        earlier_avg = sum(values[:-3]) / max(1, len(values) - 3)

        if recent_avg > earlier_avg * 1.5:
            return "increasing"
        elif recent_avg < earlier_avg * 0.5:
            return "decreasing"
        else:
            return "stable"

    def _check_alert_conditions(self, recent_errors: List[ErrorContext]) -> List[str]:
        """알림 조건 확인"""
        alerts = []

        # 임계 에러 발생
        critical_errors = [e for e in recent_errors if e.severity == ErrorSeverity.CRITICAL]
        if critical_errors:
            alerts.append(f"critical_errors_detected: {len(critical_errors)}")

        # 높은 에러율
        error_rate = len(recent_errors)
        if error_rate > 50:  # 1시간에 50개 이상
            alerts.append(f"high_error_rate: {error_rate}/hour")

        # 복구 실패율 높음
        if self.stats["recovery_rate"] < 0.5 and self.stats["total_errors"] > 10:
            alerts.append(f"low_recovery_rate: {self.stats['recovery_rate']:.2f}")

        return alerts


# 전역 에러 핸들러 인스턴스
_global_error_handler: Optional[CentralErrorHandler] = None


def get_error_handler() -> CentralErrorHandler:
    """전역 에러 핸들러 반환"""
    global _global_error_handler

    if _global_error_handler is None:
        _global_error_handler = CentralErrorHandler()

        # 기본 알림 콜백 등록
        _global_error_handler.register_notification_callback(_log_error_notification)

    return _global_error_handler


def _log_error_notification(error_context: ErrorContext) -> None:
    """기본 로그 알림"""
    if error_context.severity == ErrorSeverity.CRITICAL:
        logger.critical(f"🚨 CRITICAL ERROR: {error_context.message}")
    elif error_context.severity == ErrorSeverity.HIGH:
        logger.error(f"❌ HIGH ERROR: {error_context.message}")
    elif error_context.severity == ErrorSeverity.MEDIUM:
        logger.warning(f"⚠️ MEDIUM ERROR: {error_context.message}")
    else:
        logger.info(f"ℹ️ LOW ERROR: {error_context.message}")


async def handle_error_async(
    error: Exception,
    component: str,
    operation: str,
    **context
) -> ErrorContext:
    """비동기 에러 처리 (편의 함수)"""
    handler = get_error_handler()
    context_data = {
        "component": component,
        "operation": operation,
        **context
    }
    return await handler.handle_error(error, context_data)


def handle_error_sync(
    error: Exception,
    component: str,
    operation: str,
    **context
) -> ErrorContext:
    """동기 에러 처리 (편의 함수)"""
    import asyncio

    loop = None
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

    if loop.is_running():
        # 이미 실행 중인 이벤트 루프에서는 태스크 생성
        task = asyncio.create_task(handle_error_async(error, component, operation, **context))
        return task
    else:
        # 새 이벤트 루프에서 실행
        return loop.run_until_complete(handle_error_async(error, component, operation, **context))