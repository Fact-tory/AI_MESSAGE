"""
로깅 설정
Logging Configuration

전체 시스템의 로깅 설정을 중앙에서 관리
"""

import logging
import logging.config
import os
from pathlib import Path
from typing import Dict, Any

from .structured_logger import LogLevel, get_logger


def setup_logging(
    level: str = "INFO",
    log_dir: str = "logs",
    enable_file_logging: bool = True,
    enable_json_format: bool = True
):
    """로깅 시스템 설정"""

    # 로그 디렉토리 생성
    if enable_file_logging:
        Path(log_dir).mkdir(exist_ok=True)

    # 로깅 설정
    config = {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "standard": {
                "format": "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
            },
            "detailed": {
                "format": "%(asctime)s [%(levelname)s] %(name)s [%(filename)s:%(lineno)d] - %(message)s"
            },
            "json": {
                "()": "shared.logging.structured_logger.StructuredFormatter"
            }
        },
        "handlers": {
            "console": {
                "level": level,
                "class": "logging.StreamHandler",
                "formatter": "json" if enable_json_format else "standard"
            }
        },
        "loggers": {
            "": {  # 루트 로거
                "handlers": ["console"],
                "level": level,
                "propagate": False
            }
        }
    }

    # 파일 핸들러 추가
    if enable_file_logging:
        config["handlers"].update({
            "file_all": {
                "level": "DEBUG",
                "class": "logging.handlers.RotatingFileHandler",
                "filename": f"{log_dir}/all.log",
                "maxBytes": 10485760,  # 10MB
                "backupCount": 5,
                "formatter": "json" if enable_json_format else "detailed",
                "encoding": "utf-8"
            },
            "file_error": {
                "level": "ERROR",
                "class": "logging.handlers.RotatingFileHandler",
                "filename": f"{log_dir}/error.log",
                "maxBytes": 10485760,  # 10MB
                "backupCount": 10,
                "formatter": "json" if enable_json_format else "detailed",
                "encoding": "utf-8"
            }
        })

        # 루트 로거에 파일 핸들러 추가
        config["loggers"][""]["handlers"].extend(["file_all", "file_error"])

    # 로깅 설정 적용
    logging.config.dictConfig(config)

    # 외부 라이브러리 로깅 레벨 조정
    configure_external_loggers()


def configure_external_loggers():
    """외부 라이브러리 로거 설정"""

    # HTTP 관련 로거 (너무 verbose함)
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("requests").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)

    # Playwright 로거
    logging.getLogger("playwright").setLevel(logging.WARNING)

    # asyncio 로거
    logging.getLogger("asyncio").setLevel(logging.WARNING)

    # 기타 외부 라이브러리
    logging.getLogger("selenium").setLevel(logging.WARNING)
    logging.getLogger("transformers").setLevel(logging.ERROR)
    logging.getLogger("torch").setLevel(logging.ERROR)


def get_domain_loggers() -> Dict[str, Any]:
    """도메인별 로거 반환"""
    return {
        "crawler": get_logger("crawler"),
        "news": get_logger("crawler.news"),
        "analysis": get_logger("crawler.analysis"),
        "browser": get_logger("crawler.browser"),
        "cache": get_logger("crawler.cache"),
        "queue": get_logger("crawler.queue"),
        "api": get_logger("crawler.api"),
        "system": get_logger("crawler.system"),
        "performance": get_logger("crawler.performance"),
        "security": get_logger("crawler.security"),
        "business": get_logger("crawler.business")
    }


# 환경별 로깅 설정
LOGGING_CONFIGS = {
    "development": {
        "level": "DEBUG",
        "enable_file_logging": True,
        "enable_json_format": False  # 개발 시에는 읽기 쉬운 형태
    },
    "testing": {
        "level": "INFO",
        "enable_file_logging": False,
        "enable_json_format": True
    },
    "staging": {
        "level": "INFO",
        "enable_file_logging": True,
        "enable_json_format": True
    },
    "production": {
        "level": "WARNING",
        "enable_file_logging": True,
        "enable_json_format": True
    }
}


def setup_logging_for_environment(env: str = None):
    """환경에 맞는 로깅 설정"""
    env = env or os.getenv("ENVIRONMENT", "development")
    config = LOGGING_CONFIGS.get(env, LOGGING_CONFIGS["development"])

    setup_logging(**config)

    # 환경별 추가 설정
    if env == "production":
        # 프로덕션에서는 더 엄격한 로깅
        configure_production_logging()
    elif env == "development":
        # 개발에서는 더 자세한 로깅
        configure_development_logging()


def configure_production_logging():
    """프로덕션 로깅 설정"""
    # 민감한 정보 로깅 방지
    logging.getLogger("crawler.security").addFilter(SensitiveDataFilter())

    # 성능이 중요한 부분의 디버그 로깅 비활성화
    logging.getLogger("crawler.performance").setLevel(logging.WARNING)


def configure_development_logging():
    """개발 로깅 설정"""
    # 모든 로거를 DEBUG 레벨로 설정
    for logger_name in ["crawler", "crawler.news", "crawler.analysis", "crawler.browser"]:
        logging.getLogger(logger_name).setLevel(logging.DEBUG)


class SensitiveDataFilter(logging.Filter):
    """민감한 데이터 필터링"""

    SENSITIVE_KEYS = [
        "password", "token", "secret", "key", "credential",
        "auth", "api_key", "access_token", "refresh_token"
    ]

    def filter(self, record):
        """민감한 데이터 마스킹"""
        try:
            # 로그 메시지에서 민감한 데이터 제거
            message = record.getMessage()
            for key in self.SENSITIVE_KEYS:
                if key in message.lower():
                    # 실제로는 더 정교한 마스킹 로직 필요
                    record.msg = message.replace(key, "***MASKED***")
            return True
        except:
            return True


# 로깅 메트릭 수집
class LoggingMetrics:
    """로깅 메트릭 수집기"""

    def __init__(self):
        self.log_counts = {
            "DEBUG": 0,
            "INFO": 0,
            "WARNING": 0,
            "ERROR": 0,
            "CRITICAL": 0
        }
        self.error_patterns = {}

    def record_log(self, level: str, message: str):
        """로그 기록"""
        self.log_counts[level] = self.log_counts.get(level, 0) + 1

        if level in ["ERROR", "CRITICAL"]:
            # 에러 패턴 분석
            pattern = self._extract_error_pattern(message)
            self.error_patterns[pattern] = self.error_patterns.get(pattern, 0) + 1

    def _extract_error_pattern(self, message: str) -> str:
        """에러 패턴 추출"""
        # 간단한 패턴 추출 (실제로는 더 정교한 로직 필요)
        words = message.split()[:3]  # 첫 3단어
        return " ".join(words)

    def get_metrics(self) -> Dict[str, Any]:
        """메트릭 반환"""
        total_logs = sum(self.log_counts.values())
        error_rate = (self.log_counts.get("ERROR", 0) + self.log_counts.get("CRITICAL", 0)) / max(1, total_logs)

        return {
            "log_counts": self.log_counts.copy(),
            "total_logs": total_logs,
            "error_rate": error_rate,
            "top_error_patterns": dict(
                sorted(self.error_patterns.items(), key=lambda x: x[1], reverse=True)[:5]
            )
        }


# 전역 메트릭 수집기
_logging_metrics = LoggingMetrics()


def get_logging_metrics() -> LoggingMetrics:
    """로깅 메트릭 수집기 반환"""
    return _logging_metrics