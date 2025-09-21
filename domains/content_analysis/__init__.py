"""
컨텐츠 분석 도메인
Content Analysis Domain

컨텐츠 분석 도메인의 모든 컴포넌트
"""

from .domain import (
    AnalysisRequest,
    AnalysisResult,
    BatchAnalysisRequest,
    BatchAnalysisResult,
    SentimentResult,
    EmotionScore,
    CategoryResult,
    Keyword,
    SummaryResult,
    ObjectivityResult,
    BiasResult,
    ModelConfig,
    AnalysisWorkflow,
    AnalysisMetrics,
    AnalysisCache
)

from .contracts import (
    IContentAnalyzer,
    ISentimentAnalyzer,
    ICategoryClassifier,
    IKeywordExtractor,
    ISummarizer,
    IBiasDetector,
    IModelProvider,
    IModelFactory,
    IAnalysisRepository,
    IAnalysisCache,
    IWorkflowEngine,
    IMetricsCollector,
    IAnalysisNotifier
)

from .services import (
    ContentAnalysisService,
    WorkflowExecutionService,
    AnalysisAggregationService
)

from .impls import (
    ContentAnalyzer,
    MockSentimentAnalyzer,
    MockCategoryClassifier,
    MockKeywordExtractor,
    MockSummarizer,
    MockBiasDetector,
    MockModelProvider
)

from .controllers import (
    ContentAnalysisController,
    SentimentAnalysisController,
    CategoryClassificationController,
    KeywordExtractionController
)

from .config import (
    get_content_analysis_domain_config,
    ContentAnalysisDomainConfig,
    AnalysisConfig,
    SentimentConfig,
    CategoryConfig,
    KeywordConfig,
    SummaryConfig,
    BiasConfig
)

__all__ = [
    # Models
    "AnalysisRequest",
    "AnalysisResult",
    "BatchAnalysisRequest",
    "BatchAnalysisResult",
    "SentimentResult",
    "EmotionScore",
    "CategoryResult",
    "Keyword",
    "SummaryResult",
    "ObjectivityResult",
    "BiasResult",
    "ModelConfig",
    "AnalysisWorkflow",
    "AnalysisMetrics",
    "AnalysisCache",

    # Interfaces
    "IContentAnalyzer",
    "ISentimentAnalyzer",
    "ICategoryClassifier",
    "IKeywordExtractor",
    "ISummarizer",
    "IBiasDetector",
    "IModelProvider",
    "IModelFactory",
    "IAnalysisRepository",
    "IAnalysisCache",
    "IWorkflowEngine",
    "IMetricsCollector",
    "IAnalysisNotifier",

    # Services
    "ContentAnalysisService",
    "WorkflowExecutionService",
    "AnalysisAggregationService",

    # Implementations
    "ContentAnalyzer",
    "MockSentimentAnalyzer",
    "MockCategoryClassifier",
    "MockKeywordExtractor",
    "MockSummarizer",
    "MockBiasDetector",
    "MockModelProvider",

    # Controllers
    "ContentAnalysisController",
    "SentimentAnalysisController",
    "CategoryClassificationController",
    "KeywordExtractionController",

    # Config
    "get_content_analysis_domain_config",
    "ContentAnalysisDomainConfig",
    "AnalysisConfig",
    "SentimentConfig",
    "CategoryConfig",
    "KeywordConfig",
    "SummaryConfig",
    "BiasConfig",
]
