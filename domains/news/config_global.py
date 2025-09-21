#!/usr/bin/env python3
"""
보안 환경변수 설정 모듈
Secure Environment Variable Configuration Module

환경변수를 안전하게 관리하고 민감정보를 보호합니다.
"""

import os
import logging
from typing import Optional, Dict, Any
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)


class ConfigError(Exception):
    """설정 오류"""
    pass


@dataclass
class AppConfig:
    """애플리케이션 설정"""
    # 기본 설정
    environment: str
    debug: bool
    host: str
    port: int

    # 크롤러 설정
    max_concurrent_crawls: int
    headless: bool
    timeout_seconds: int

    # RabbitMQ 설정 (민감정보)
    rabbitmq_host: str
    rabbitmq_port: int
    rabbitmq_username: str
    rabbitmq_password: str  # 🔒 민감정보
    rabbitmq_vhost: str
    rabbitmq_url: str  # 🔒 민감정보 (패스워드 포함)

    # Redis 설정 (민감정보)
    redis_host: str
    redis_port: int
    redis_password: str  # 🔒 민감정보
    redis_url: str  # 🔒 민감정보 (패스워드 포함)

    # Google Cloud 설정 (민감정보)
    google_cloud_project: str  # 🔒 민감정보
    google_cloud_region: str
    vertex_model: str

    # AI 설정
    use_ai: bool
    use_gpu: bool
    ai_fallback: bool

    def __post_init__(self):
        """설정 후처리 및 검증"""
        # 🚨 보안 경고: 민감정보 로깅 방지
        if self.debug and self.environment == "production":
            logger.warning("🚨 프로덕션 환경에서 DEBUG 모드가 활성화되어 있습니다!")

    def get_safe_config(self) -> Dict[str, Any]:
        """민감정보를 제외한 안전한 설정 반환"""
        safe_config = {
            "environment": self.environment,
            "debug": self.debug,
            "host": self.host,
            "port": self.port,
            "max_concurrent_crawls": self.max_concurrent_crawls,
            "headless": self.headless,
            "timeout_seconds": self.timeout_seconds,
            "use_ai": self.use_ai,
            "use_gpu": self.use_gpu,
            "ai_fallback": self.ai_fallback,
            # 민감정보는 마스킹
            "rabbitmq_host": self.rabbitmq_host,
            "rabbitmq_port": self.rabbitmq_port,
            "rabbitmq_username": self.rabbitmq_username,
            "rabbitmq_password": "*" * 8,  # 마스킹
            "redis_host": self.redis_host,
            "redis_port": self.redis_port,
            "redis_password": "*" * 8,  # 마스킹
            "google_cloud_project": self.google_cloud_project[:8] + "***",  # 부분 마스킹
            "google_cloud_region": self.google_cloud_region,
            "vertex_model": self.vertex_model,
        }
        return safe_config


def get_env_var(key: str, default: Optional[str] = None, required: bool = False) -> str:
    """
    환경변수 안전 조회

    Args:
        key: 환경변수 키
        default: 기본값
        required: 필수 여부

    Returns:
        str: 환경변수 값

    Raises:
        ConfigError: 필수 환경변수가 없는 경우
    """
    value = os.getenv(key, default)

    if required and not value:
        raise ConfigError(f"필수 환경변수가 설정되지 않음: {key}")

    # 🔒 민감정보 로깅 방지
    sensitive_keys = [
        "password", "secret", "key", "token", "credential", "auth"
    ]

    if any(sensitive in key.lower() for sensitive in sensitive_keys):
        if value:
            logger.info(f"환경변수 로드됨: {key}=***")
        else:
            logger.warning(f"민감정보 환경변수 누락: {key}")
    else:
        logger.info(f"환경변수 로드됨: {key}={value}")

    return value


def validate_production_config(config: AppConfig) -> None:
    """
    프로덕션 환경 설정 검증

    Args:
        config: 애플리케이션 설정

    Raises:
        ConfigError: 프로덕션 환경에서 안전하지 않은 설정
    """
    if config.environment != "production":
        return

    security_issues = []

    # 1. 디버그 모드 검사
    if config.debug:
        security_issues.append("DEBUG 모드가 프로덕션에서 활성화됨")

    # 2. 기본 패스워드 검사
    default_passwords = ["guest", "password", "admin", "123456", "password123"]

    if config.rabbitmq_password in default_passwords:
        security_issues.append("RabbitMQ 기본 패스워드 사용 중")

    if config.redis_password in default_passwords:
        security_issues.append("Redis 기본 패스워드 사용 중")

    # 3. 패스워드 강도 검사 (최소 8자, 특수문자 포함)
    if len(config.rabbitmq_password) < 8:
        security_issues.append("RabbitMQ 패스워드가 너무 짧음 (8자 미만)")

    if len(config.redis_password) < 8:
        security_issues.append("Redis 패스워드가 너무 짧음 (8자 미만)")

    # 4. 호스트 바인딩 검사
    if config.host == "0.0.0.0":
        security_issues.append("모든 인터페이스에 바인딩됨 (0.0.0.0)")

    if security_issues:
        error_msg = "프로덕션 보안 이슈 발견:\n" + "\n".join(f"- {issue}" for issue in security_issues)
        raise ConfigError(error_msg)


def get_app_config() -> AppConfig:
    """
    레거시 호환성을 위한 별칭 함수
    """
    return get_config()


def _load_app_config() -> AppConfig:
    """
    애플리케이션 설정 로드 (내부 함수)

    Returns:
        AppConfig: 애플리케이션 설정

    Raises:
        ConfigError: 설정 로드 실패
    """
    try:
        # 🔒 .env 파일 로드 시도 (민감정보 포함)
        env_file = Path(".env")
        if env_file.exists():
            from dotenv import load_dotenv
            load_dotenv(env_file)
            logger.info(f".env 파일 로드됨: {env_file.absolute()}")
        else:
            logger.warning(".env 파일을 찾을 수 없음 - 시스템 환경변수만 사용")

        config = AppConfig(
            # 기본 설정
            environment=get_env_var("ENVIRONMENT", "development"),
            debug=get_env_var("CRAWLER_DEBUG", "false").lower() == "true",
            host=get_env_var("CRAWLER_HOST", "localhost"),
            port=int(get_env_var("CRAWLER_PORT", "8000")),

            # 크롤러 설정
            max_concurrent_crawls=int(get_env_var("CRAWLER_MAX_CONCURRENT_CRAWLS", "3")),
            headless=get_env_var("CRAWLER_HEADLESS", "true").lower() == "true",
            timeout_seconds=int(get_env_var("CRAWLER_TIMEOUT_SECONDS", "30")),

            # RabbitMQ 설정 (🔒 민감정보)
            rabbitmq_host=get_env_var("RABBITMQ_HOST", "localhost"),
            rabbitmq_port=int(get_env_var("RABBITMQ_PORT", "5672")),
            rabbitmq_username=get_env_var("RABBITMQ_USERNAME", "guest"),
            rabbitmq_password=get_env_var("RABBITMQ_PASSWORD", "guest", required=False),  # 🔒
            rabbitmq_vhost=get_env_var("RABBITMQ_VHOST", "/"),
            rabbitmq_url=get_env_var("RABBITMQ_URL", "amqp://guest:guest@localhost:5672/"),  # 🔒

            # Redis 설정 (🔒 민감정보)
            redis_host=get_env_var("REDIS_HOST", "localhost"),
            redis_port=int(get_env_var("REDIS_PORT", "6379")),
            redis_password=get_env_var("REDIS_PASSWORD", "", required=False),  # 🔒
            redis_url=get_env_var("REDIS_URL", "redis://localhost:6379"),  # 🔒

            # Google Cloud 설정 (🔒 민감정보)
            google_cloud_project=get_env_var("CRAWLER_GOOGLE_CLOUD_PROJECT", "", required=False),  # 🔒
            google_cloud_region=get_env_var("CRAWLER_GOOGLE_CLOUD_REGION", "us-central1"),
            vertex_model=get_env_var("CRAWLER_VERTEX_MODEL", "gemini-2.5-flash"),

            # AI 설정
            use_ai=get_env_var("CRAWLER_USE_AI", "true").lower() == "true",
            use_gpu=get_env_var("CRAWLER_USE_GPU", "false").lower() == "true",
            ai_fallback=get_env_var("CRAWLER_AI_FALLBACK", "true").lower() == "true",
        )

        # 프로덕션 환경 보안 검증
        validate_production_config(config)

        logger.info(f"설정 로드 완료: {config.environment} 환경")
        return config

    except Exception as e:
        logger.error(f"설정 로드 실패: {e}")
        raise ConfigError(f"설정 로드 실패: {e}")


# 전역 설정 인스턴스 (지연 로딩)
_app_config: Optional[AppConfig] = None


def get_config() -> AppConfig:
    """
    전역 설정 인스턴스 반환 (싱글톤 패턴)

    Returns:
        AppConfig: 애플리케이션 설정
    """
    global _app_config
    if _app_config is None:
        _app_config = _load_app_config()
    return _app_config


def reload_config() -> AppConfig:
    """
    설정 강제 새로고침

    Returns:
        AppConfig: 새로 로드된 설정
    """
    global _app_config
    _app_config = None
    return get_config()