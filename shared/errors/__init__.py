"""
중앙 에러 관리 시스템 패키지
Central Error Management System Package
"""

from .central_error_handler import (
    ErrorSeverity,
    ErrorCategory,
    ErrorContext,
    ErrorRecoveryStrategy,
    CentralErrorHandler,
    get_error_handler,
    handle_error_async,
    handle_error_sync
)

from .domain_error_handlers import (
    NewsErrorClassifier,
    AnalysisErrorClassifier,
    BrowserErrorClassifier,
    NewsErrorRecovery,
    AnalysisErrorRecovery,
    ErrorContextManager,
    with_error_handling,
    setup_domain_error_handlers
)

__all__ = [
    # Central Error Handler
    "ErrorSeverity",
    "ErrorCategory",
    "ErrorContext",
    "ErrorRecoveryStrategy",
    "CentralErrorHandler",
    "get_error_handler",
    "handle_error_async",
    "handle_error_sync",

    # Domain Error Handlers
    "NewsErrorClassifier",
    "AnalysisErrorClassifier",
    "BrowserErrorClassifier",
    "NewsErrorRecovery",
    "AnalysisErrorRecovery",
    "ErrorContextManager",
    "with_error_handling",
    "setup_domain_error_handlers"
]