"""
컨텐츠 분석 도메인 설정
Content Analysis Domain Configuration
"""

import os
from dataclasses import dataclass
from typing import Optional, Dict, Any, List


@dataclass
class ModelConfig:
    """모델 설정"""

    provider: str = "openai"
    model_name: str = "gpt-3.5-turbo"
    api_key: Optional[str] = None

    # 모델 파라미터
    temperature: float = 0.7
    max_tokens: int = 1000
    top_p: float = 1.0

    # 제한 설정
    rate_limit: Optional[int] = None
    timeout: int = 30

    @classmethod
    def from_env(cls, prefix: str = "CONTENT_ANALYSIS") -> "ModelConfig":
        """환경변수에서 설정 로드"""
        return cls(
            provider=os.getenv(f"{prefix}_MODEL_PROVIDER", "openai"),
            model_name=os.getenv(f"{prefix}_MODEL_NAME", "gpt-3.5-turbo"),
            api_key=os.getenv(f"{prefix}_API_KEY"),
            temperature=float(os.getenv(f"{prefix}_TEMPERATURE", "0.7")),
            max_tokens=int(os.getenv(f"{prefix}_MAX_TOKENS", "1000")),
            top_p=float(os.getenv(f"{prefix}_TOP_P", "1.0")),
            rate_limit=int(os.getenv(f"{prefix}_RATE_LIMIT")) if os.getenv(f"{prefix}_RATE_LIMIT") else None,
            timeout=int(os.getenv(f"{prefix}_TIMEOUT", "30"))
        )


@dataclass
class AnalysisConfig:
    """분석 설정"""

    # 기본 분석 타입
    default_analysis_types: List[str] = None

    # 캐시 설정
    enable_cache: bool = True
    cache_ttl: int = 3600

    # 배치 처리 설정
    default_batch_size: int = 10
    max_batch_size: int = 100
    enable_parallel_processing: bool = True

    # 재시도 설정
    max_retries: int = 3
    retry_delay: float = 1.0

    # 컨텐츠 제한
    max_content_length: int = 10000
    min_content_length: int = 10

    def __post_init__(self):
        if self.default_analysis_types is None:
            self.default_analysis_types = ["sentiment", "category", "keywords"]

    @classmethod
    def from_env(cls, prefix: str = "CONTENT_ANALYSIS") -> "AnalysisConfig":
        """환경변수에서 설정 로드"""
        default_types = os.getenv(f"{prefix}_DEFAULT_TYPES", "sentiment,category,keywords")

        return cls(
            default_analysis_types=default_types.split(",") if default_types else ["sentiment", "category", "keywords"],
            enable_cache=os.getenv(f"{prefix}_ENABLE_CACHE", "true").lower() == "true",
            cache_ttl=int(os.getenv(f"{prefix}_CACHE_TTL", "3600")),
            default_batch_size=int(os.getenv(f"{prefix}_DEFAULT_BATCH_SIZE", "10")),
            max_batch_size=int(os.getenv(f"{prefix}_MAX_BATCH_SIZE", "100")),
            enable_parallel_processing=os.getenv(f"{prefix}_ENABLE_PARALLEL", "true").lower() == "true",
            max_retries=int(os.getenv(f"{prefix}_MAX_RETRIES", "3")),
            retry_delay=float(os.getenv(f"{prefix}_RETRY_DELAY", "1.0")),
            max_content_length=int(os.getenv(f"{prefix}_MAX_CONTENT_LENGTH", "10000")),
            min_content_length=int(os.getenv(f"{prefix}_MIN_CONTENT_LENGTH", "10"))
        )


@dataclass
class SentimentConfig:
    """감성 분석 설정"""

    # 사용할 모델
    model_config: ModelConfig = None

    # 감성 라벨
    sentiment_labels: List[str] = None

    # 감정 분석 활성화
    enable_emotion_analysis: bool = True

    # 신뢰도 임계값
    confidence_threshold: float = 0.5

    def __post_init__(self):
        if self.model_config is None:
            self.model_config = ModelConfig()
        if self.sentiment_labels is None:
            self.sentiment_labels = ["POSITIVE", "NEGATIVE", "NEUTRAL"]

    @classmethod
    def from_env(cls, prefix: str = "SENTIMENT") -> "SentimentConfig":
        """환경변수에서 설정 로드"""
        labels = os.getenv(f"{prefix}_LABELS", "POSITIVE,NEGATIVE,NEUTRAL")

        return cls(
            model_config=ModelConfig.from_env(prefix),
            sentiment_labels=labels.split(",") if labels else ["POSITIVE", "NEGATIVE", "NEUTRAL"],
            enable_emotion_analysis=os.getenv(f"{prefix}_ENABLE_EMOTION", "true").lower() == "true",
            confidence_threshold=float(os.getenv(f"{prefix}_CONFIDENCE_THRESHOLD", "0.5"))
        )


@dataclass
class CategoryConfig:
    """카테고리 분류 설정"""

    # 사용할 모델
    model_config: ModelConfig = None

    # 카테고리 목록
    available_categories: List[str] = None

    # 다중 카테고리 허용
    allow_multiple_categories: bool = False

    # 신뢰도 임계값
    confidence_threshold: float = 0.5

    def __post_init__(self):
        if self.model_config is None:
            self.model_config = ModelConfig()
        if self.available_categories is None:
            self.available_categories = [
                "정치", "경제", "사회", "문화", "스포츠", "IT", "과학", "국제", "연예", "기타"
            ]

    @classmethod
    def from_env(cls, prefix: str = "CATEGORY") -> "CategoryConfig":
        """환경변수에서 설정 로드"""
        categories = os.getenv(f"{prefix}_CATEGORIES", "정치,경제,사회,문화,스포츠,IT,과학,국제,연예,기타")

        return cls(
            model_config=ModelConfig.from_env(prefix),
            available_categories=categories.split(",") if categories else ["정치", "경제", "사회", "문화", "스포츠", "IT", "과학", "국제", "연예", "기타"],
            allow_multiple_categories=os.getenv(f"{prefix}_ALLOW_MULTIPLE", "false").lower() == "true",
            confidence_threshold=float(os.getenv(f"{prefix}_CONFIDENCE_THRESHOLD", "0.5"))
        )


@dataclass
class KeywordConfig:
    """키워드 추출 설정"""

    # 사용할 모델
    model_config: ModelConfig = None

    # 최대 키워드 수
    max_keywords: int = 10

    # 최소 중요도
    min_importance: float = 0.3

    # 키워드 타입들
    keyword_types: List[str] = None

    # 개체명 인식 활성화
    enable_ner: bool = True

    def __post_init__(self):
        if self.model_config is None:
            self.model_config = ModelConfig()
        if self.keyword_types is None:
            self.keyword_types = ["entity", "concept", "action", "compound"]

    @classmethod
    def from_env(cls, prefix: str = "KEYWORD") -> "KeywordConfig":
        """환경변수에서 설정 로드"""
        types = os.getenv(f"{prefix}_TYPES", "entity,concept,action,compound")

        return cls(
            model_config=ModelConfig.from_env(prefix),
            max_keywords=int(os.getenv(f"{prefix}_MAX_KEYWORDS", "10")),
            min_importance=float(os.getenv(f"{prefix}_MIN_IMPORTANCE", "0.3")),
            keyword_types=types.split(",") if types else ["entity", "concept", "action", "compound"],
            enable_ner=os.getenv(f"{prefix}_ENABLE_NER", "true").lower() == "true"
        )


@dataclass
class SummaryConfig:
    """요약 설정"""

    # 사용할 모델
    model_config: ModelConfig = None

    # 요약 타입
    summary_type: str = "abstractive"

    # 최대 요약 길이
    max_summary_length: int = 200

    # 압축 비율
    target_compression_ratio: float = 0.3

    # 핵심 문장 수
    key_sentences_count: int = 3

    def __post_init__(self):
        if self.model_config is None:
            self.model_config = ModelConfig()

    @classmethod
    def from_env(cls, prefix: str = "SUMMARY") -> "SummaryConfig":
        """환경변수에서 설정 로드"""
        return cls(
            model_config=ModelConfig.from_env(prefix),
            summary_type=os.getenv(f"{prefix}_TYPE", "abstractive"),
            max_summary_length=int(os.getenv(f"{prefix}_MAX_LENGTH", "200")),
            target_compression_ratio=float(os.getenv(f"{prefix}_COMPRESSION_RATIO", "0.3")),
            key_sentences_count=int(os.getenv(f"{prefix}_KEY_SENTENCES", "3"))
        )


@dataclass
class BiasConfig:
    """편향성 분석 설정"""

    # 사용할 모델
    model_config: ModelConfig = None

    # 편향성 지표들
    bias_indicators: List[str] = None

    # 객관성 임계값
    objectivity_threshold: float = 0.6

    # 편향성 신뢰도 임계값
    bias_confidence_threshold: float = 0.7

    def __post_init__(self):
        if self.model_config is None:
            self.model_config = ModelConfig()
        if self.bias_indicators is None:
            self.bias_indicators = [
                "loaded_words", "emotional_language", "one_sided_perspective",
                "unbalanced_sources", "cherry_picking"
            ]

    @classmethod
    def from_env(cls, prefix: str = "BIAS") -> "BiasConfig":
        """환경변수에서 설정 로드"""
        indicators = os.getenv(f"{prefix}_INDICATORS", "loaded_words,emotional_language,one_sided_perspective,unbalanced_sources,cherry_picking")

        return cls(
            model_config=ModelConfig.from_env(prefix),
            bias_indicators=indicators.split(",") if indicators else ["loaded_words", "emotional_language", "one_sided_perspective", "unbalanced_sources", "cherry_picking"],
            objectivity_threshold=float(os.getenv(f"{prefix}_OBJECTIVITY_THRESHOLD", "0.6")),
            bias_confidence_threshold=float(os.getenv(f"{prefix}_CONFIDENCE_THRESHOLD", "0.7"))
        )


@dataclass
class ContentAnalysisDomainConfig:
    """컨텐츠 분석 도메인 전체 설정"""

    analysis: AnalysisConfig
    sentiment: SentimentConfig
    category: CategoryConfig
    keyword: KeywordConfig
    summary: SummaryConfig
    bias: BiasConfig

    @classmethod
    def from_env(cls) -> "ContentAnalysisDomainConfig":
        """환경변수에서 설정 로드"""
        return cls(
            analysis=AnalysisConfig.from_env(),
            sentiment=SentimentConfig.from_env(),
            category=CategoryConfig.from_env(),
            keyword=KeywordConfig.from_env(),
            summary=SummaryConfig.from_env(),
            bias=BiasConfig.from_env()
        )


# 설정 인스턴스
_content_analysis_config: Optional[ContentAnalysisDomainConfig] = None


def get_content_analysis_domain_config() -> ContentAnalysisDomainConfig:
    """컨텐츠 분석 도메인 설정 가져오기"""
    global _content_analysis_config
    if _content_analysis_config is None:
        _content_analysis_config = ContentAnalysisDomainConfig.from_env()
    return _content_analysis_config