"""
pytest 설정 및 공통 fixture
pytest Configuration and Common Fixtures
"""

import os
import asyncio
import pytest
import warnings
import logging
from typing import Dict, Any, AsyncGenerator
from datetime import datetime

# Jupyter 경고 해결
os.environ["JUPYTER_PLATFORM_DIRS"] = "1"

# 로깅 설정 - WARNING 이상만 표시
logging.basicConfig(level=logging.WARNING)

# 모든 경고 완전 제거
warnings.filterwarnings("ignore")
warnings.simplefilter("ignore")

# 환경 변수로 경고 제거
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"
os.environ["CUDA_VISIBLE_DEVICES"] = ""
os.environ["TOKENIZERS_PARALLELISM"] = "false"

# 특정 라이브러리 경고 제거
warnings.filterwarnings("ignore", category=DeprecationWarning)
warnings.filterwarnings("ignore", category=FutureWarning)
warnings.filterwarnings("ignore", category=PendingDeprecationWarning)
warnings.filterwarnings("ignore", category=UserWarning)
warnings.filterwarnings("ignore", category=RuntimeWarning)
warnings.filterwarnings("ignore", message=".*clean_up_tokenization_spaces.*")
warnings.filterwarnings("ignore", message=".*json_encoders.*")
warnings.filterwarnings("ignore", message=".*class-based config.*")
warnings.filterwarnings("ignore", message=".*Jupyter is migrating.*")
warnings.filterwarnings("ignore", message=".*builtin type.*")
warnings.filterwarnings("ignore", message=".*ALTS creds ignored.*")
warnings.filterwarnings("ignore", message=".*Other threads are currently calling.*")
warnings.filterwarnings("ignore", message=".*transformers.*")
warnings.filterwarnings("ignore", message=".*torch.*")
warnings.filterwarnings("ignore", message=".*tensorflow.*")

# Vertex AI 전용 환경 변수 설정
os.environ.setdefault("CRAWLER_PRIMARY_PROVIDER", "vertex")
os.environ.setdefault("CRAWLER_SECONDARY_PROVIDER", "vertex")
os.environ.setdefault("CRAWLER_GOOGLE_CLOUD_PROJECT", "decoded-pivot-466101-c1")
os.environ.setdefault("CRAWLER_GOOGLE_CLOUD_REGION", "us-central1")
os.environ.setdefault("CRAWLER_VERTEX_MODEL", "gemini-2.5-flash-lite")
os.environ.setdefault("CRAWLER_SECONDARY_VERTEX_MODEL", "gemini-2.5-flash")
os.environ.setdefault("CRAWLER_TERTIARY_VERTEX_MODEL", "gemini-pro")


@pytest.fixture(scope="session")
def event_loop():
    """세션 범위 이벤트 루프"""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
def vertex_models() -> Dict[str, str]:
    """Vertex AI 모델 설정 fixture"""
    models = {
        "primary": os.getenv("CRAWLER_VERTEX_MODEL", "gemini-2.5-flash"),
        "secondary": os.getenv("CRAWLER_SECONDARY_VERTEX_MODEL", "gemini-2.0-flash"),
        "tertiary": os.getenv("CRAWLER_TERTIARY_VERTEX_MODEL", "gemini-2.5-pro"),
    }
    return models


@pytest.fixture
def model_factory():
    """모델 팩토리 fixture"""
    from domains.content_analysis.llm_model_factory import LLMModelFactory

    factory = LLMModelFactory()
    return factory


@pytest.fixture
def news_analyzer():
    """뉴스 분석기 fixture"""
    from domains.content_analysis.llm_news_analyzer import LLMNewsAnalyzer

    analyzer = LLMNewsAnalyzer()
    return analyzer


@pytest.fixture
def sample_news_data() -> Dict[str, Any]:
    """샘플 뉴스 데이터 fixture"""
    from shared.fixtures.news_samples import get_test_news_data

    return get_test_news_data()


@pytest.fixture
def batch_news_data() -> list[Dict[str, Any]]:
    """배치 테스트용 뉴스 데이터 fixture"""
    from shared.fixtures.news_samples import get_batch_test_data

    return get_batch_test_data()


@pytest.fixture
def test_config() -> Dict[str, Any]:
    """테스트 설정 fixture"""
    return {
        "timeout": 30,
        "max_retries": 3,
        "batch_size": 5,
        "enable_logging": True,
    }


# pytest 설정
def pytest_configure(config):
    """pytest 시작 시 설정"""
    print("\n🚀 Starting Vertex AI Crawler Tests...")
    print("📋 Available Vertex AI Models:")
    print(f"   Primary: {os.getenv('CRAWLER_VERTEX_MODEL')}")
    print(f"   Secondary: {os.getenv('CRAWLER_SECONDARY_VERTEX_MODEL')}")
    print(f"   Tertiary: {os.getenv('CRAWLER_TERTIARY_VERTEX_MODEL')}")


def pytest_sessionfinish(session, exitstatus):
    """pytest 종료 시 정리"""
    print(f"\n✅ Tests completed with exit status: {exitstatus}")
