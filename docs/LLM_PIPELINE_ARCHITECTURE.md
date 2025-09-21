# LLM 파이프라인 아키텍처 문서

## 📋 목차
1. [시스템 개요](#시스템-개요)
2. [아키텍처 구조](#아키텍처-구조)
3. [핵심 컴포넌트](#핵심-컴포넌트)
4. [워크플로우 상세](#워크플로우-상세)
5. [모델 관리](#모델-관리)
6. [키워드 추출 강화](#키워드-추출-강화)
7. [API 인터페이스](#api-인터페이스)
8. [성능 최적화](#성능-최적화)
9. [설정 및 배포](#설정-및-배포)

---

## 🎯 시스템 개요

### 목적
뉴스 크롤링 및 AI 기반 콘텐츠 분석을 위한 통합 LLM 파이프라인 시스템

### 주요 기능
- **카테고리 분류**: 정치, 경제, 사회, 문화 4개 카테고리
- **감성 분석**: 긍정/부정/중립 감성 분석
- **편향성 분석**: 정치적 편향성 및 객관성 평가
- **키워드 추출**: ChromaDB + 웹 검색 기반 강화된 키워드 분석
- **요약 생성**: 핵심 내용 요약 및 내용 유형 분석

### 기술 스택
- **LangChain/LangGraph**: 2025년 9월 기준 최신 문법
- **Vertex AI**: Google Cloud 기반 LLM 서비스
- **ChromaDB**: 벡터 데이터베이스
- **Sentence Transformers**: 임베딩 모델
- **TypedDict**: 타입 안전성 보장

---

## 🏗️ 아키텍처 구조

```mermaid
graph TB
    A[뉴스 입력] --> B[LLM 뉴스 분석기]
    B --> C[분석 워크플로우]
    C --> D[카테고리 분류]
    C --> E[감성 분석]
    C --> F[편향성 분석]
    C --> G[키워드 추출]
    C --> H[요약 생성]
    
    G --> I[ChromaDB 벡터 검색]
    G --> J[웹 검색 강화]
    
    D --> K[결과 통합]
    E --> K
    F --> K
    G --> K
    H --> K
    
    K --> L[JSON 결과 출력]
```

### 디렉토리 구조
```
domains/content_analysis/
├── __init__.py                 # 모듈 초기화
├── analysis_workflow.py        # LangGraph 기반 워크플로우
├── llm_model_factory.py       # 모델 팩토리 패턴
├── llm_news_analyzer.py       # 메인 분석기
├── vector_keyword_extractor.py # 벡터 기반 키워드 추출
└── enhanced_keyword_extractor.py # ChromaDB + 웹 검색 강화
```

---

## 🔧 핵심 컴포넌트

### 1. AnalysisState (TypedDict)
```python
class AnalysisState(TypedDict):
    # 입력 데이터
    text: str
    crawled_category: Optional[str]
    title: Optional[str]
    url: Optional[str]
    outlet: Optional[str]
    author: Optional[str]
    
    # 메시지 체인
    messages: Annotated[List, add_messages]
    
    # 분석 결과들
    category_result: Optional[Dict[str, Any]]
    sentiment_result: Optional[Dict[str, Any]]
    bias_analysis: Optional[Dict[str, Any]]
    keyword_result: Optional[Dict[str, Any]]
    summary_result: Optional[Dict[str, Any]]
    final_result: Optional[Dict[str, Any]]
    
    # 메타데이터
    analysis_id: str
    timestamp: str
    models_used: List[str]
    processing_steps: List[str]
    error_messages: List[str]
```

### 2. LLM 모델 팩토리
```python
class ModelProvider(Enum):
    VERTEX_AI = "vertex"
    HUGGINGFACE = "huggingface"

class LLMModelFactory:
    def get_primary_model() -> BaseChatModel
    def get_secondary_model() -> BaseChatModel
    def create_model(provider: ModelProvider) -> BaseChatModel
```

### 3. 강화된 키워드 추출기
```python
class EnhancedKeywordExtractor:
    def __init__(self, chroma_persist_directory: str, embedding_model: str)
    async def extract_enhanced_keywords(self, text: str, keywords: List[str]) -> List[Dict[str, Any]]
    async def _store_sentences_in_chroma(self, sentences: List[str])
    async def _analyze_keyword_with_chroma(self, keyword: str, original_text: str) -> Dict[str, Any]
    async def _enhance_keyword_with_web_search(self, keyword: str, max_results: int) -> Dict[str, Any]
```

---

## 🔄 워크플로우 상세

### LangGraph 노드 구조
```python
workflow = StateGraph(AnalysisState)
workflow.set_entry_point("initialize")
workflow.add_edge("initialize", "categorize")
workflow.add_conditional_edges("categorize", _should_continue_analysis, 
                              {"continue": "analyze_sentiment", "error": "handle_error"})
workflow.add_conditional_edges("analyze_sentiment", _should_continue_analysis,
                              {"continue": "analyze_bias", "error": "handle_error"})
workflow.add_conditional_edges("analyze_bias", _should_continue_analysis,
                              {"continue": "extract_keywords", "error": "handle_error"})
workflow.add_conditional_edges("extract_keywords", _should_continue_analysis,
                              {"continue": "generate_summary", "error": "handle_error"})
workflow.add_conditional_edges("generate_summary", _should_continue_analysis,
                              {"continue": "finalize", "error": "handle_error"})
workflow.add_edge("finalize", END)
workflow.add_edge("handle_error", END)
```

### 노드별 상세 기능

#### 1. 카테고리 분류 노드
```python
async def _analyze_category(self, state: AnalysisState) -> Dict[str, Any]:
    category_prompt = ChatPromptTemplate.from_messages([
        ("system", """당신은 한국어 뉴스 카테고리 분류 전문가입니다.
        다음 카테고리 중 하나로만 분류해주세요:
        - 정치: 정부, 국회, 선거, 정책, 정치인 관련
        - 경제: 기업, 금융, 시장, 산업, 경제정책 관련
        - 사회: 사회 이슈, 사건사고, 사회문제, 복지 관련
        - 문화: 문화, 예술, 교육, 종교, 전통 관련"""),
        ("human", "뉴스 제목: {title}\n\n뉴스 내용: {text}")
    ])
```

#### 2. 감성 분석 노드
```python
async def _analyze_sentiment(self, state: AnalysisState) -> Dict[str, Any]:
    sentiment_prompt = ChatPromptTemplate.from_messages([
        ("system", """당신은 한국어 뉴스 감성 분석 전문가입니다.
        뉴스의 전체적인 감성을 분석하고 다음 JSON 형식으로 응답하세요:
        {"sentiment": "긍정/부정/중립", "confidence": 0.95}"""),
        ("human", "다음 뉴스의 감성을 분석해주세요:\n\n{text}")
    ])
```

#### 3. 편향성 분석 노드
```python
async def _analyze_bias(self, state: AnalysisState) -> Dict[str, Any]:
    bias_prompt = ChatPromptTemplate.from_messages([
        ("system", """당신은 한국어 뉴스 편향성 분석 전문가입니다.
        뉴스의 정치적 편향성과 객관성을 분석하고 다음 JSON 형식으로 응답하세요:
        {"political_bias": "보수/진보/중립", "bias_score": 0.3, 
         "bias_indicators": ["특정 정당 지지"], "objectivity_score": 0.8, 
         "factual_content_ratio": 0.7}"""),
        ("human", "다음 뉴스의 편향성을 분석해주세요:\n\n제목: {title}\n언론사: {outlet}\n\n내용:\n{text}")
    ])
```

#### 4. 키워드 추출 노드 (ChromaDB 강화)
```python
async def _extract_keywords(self, state: AnalysisState) -> Dict[str, Any]:
    # 1. LLM으로 기본 키워드 추출
    keyword_prompt = ChatPromptTemplate.from_messages([
        ("system", """당신은 한국어 뉴스 키워드 추출 전문가입니다.
        뉴스에서 가장 중요한 키워드 5-8개를 추출하여 다음 JSON 형식으로 응답하세요:
        {"keywords": ["키워드1", "키워드2", "키워드3", "키워드4", "키워드5"]}"""),
        ("human", "다음 뉴스에서 핵심 키워드 5-8개를 추출해주세요:\n\n{text}")
    ])
    
    # 2. ChromaDB + 웹 검색 기반 키워드 강화
    enhanced_keywords = await enhanced_extractor.extract_enhanced_keywords(
        text, raw_keywords, enable_web_search=True, max_web_results=3
    )
```

#### 5. 요약 생성 노드
```python
async def _generate_summary(self, state: AnalysisState) -> Dict[str, Any]:
    summary_prompt = ChatPromptTemplate.from_messages([
        ("system", """당신은 한국어 뉴스 요약 전문가입니다.
        뉴스를 2-3줄로 간결하게 요약하고 요약의 내용 유형을 분석하여 다음 JSON 형식으로 응답하세요:
        {"summary": "요약 내용", "content_type": "사실/추론/의견", 
         "key_points": ["핵심 포인트1", "핵심 포인트2", "핵심 포인트3"]}"""),
        ("human", "다음 뉴스를 요약하고 요약의 내용 유형을 분석해주세요:\n\n{text}")
    ])
```

---

## 🤖 모델 관리

### Vertex AI 모델 구성
```python
VERTEX_MODELS = {
    "primary": {
        "model_name": "gemini-2.5-flash",
        "temperature": 0.1,
        "max_tokens": 2048,
        "top_p": 0.8,
        "top_k": 40
    },
    "secondary": {
        "model_name": "gemini-2.5-flash-lite", 
        "temperature": 0.1,
        "max_tokens": 1024,
        "top_p": 0.8,
        "top_k": 40
    },
    "specialized": {
        "category_classifier": "gemini-2.5-flash",
        "sentiment_analyzer": "gemini-2.5-flash-lite",
        "summarizer": "gemini-2.5-pro",
        "keyword_extractor": "gemini-2.5-flash"
    }
}
```

### 모델 초기화 및 설정
```python
def _load_default_configs(self) -> Dict[str, Dict[str, Any]]:
    configs = {}
    
    # Vertex AI 모델들
    for model_name, config in VERTEX_MODELS.items():
        if isinstance(config, dict) and "model_name" in config:
            configs[f"vertex_{model_name}"] = {
                "provider": ModelProvider.VERTEX_AI,
                "model_name": config["model_name"],
                "temperature": config.get("temperature", 0.1),
                "max_tokens": config.get("max_tokens", 2048),
                "top_p": config.get("top_p", 0.8),
                "top_k": config.get("top_k", 40),
            }
    
    return configs
```

---

## 🔍 키워드 추출 강화

### ChromaDB 벡터 데이터베이스
```python
class EnhancedKeywordExtractor:
    def __init__(self, chroma_persist_directory: str = "./chroma_db"):
        # ChromaDB 클라이언트 초기화
        self.chroma_client = chromadb.PersistentClient(
            path=chroma_persist_directory,
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True,
                is_persistent=True
            )
        )
        
        # 컬렉션 생성
        self.collection = self.chroma_client.get_or_create_collection(
            name="news_sentences",
            metadata={"description": "뉴스 문장 임베딩 저장소"}
        )
        
        # 임베딩 모델 초기화
        self.embedding_model = SentenceTransformer(
            "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
        )
```

### 벡터 기반 키워드 분석
```python
async def _analyze_keyword_with_chroma(self, keyword: str, original_text: str) -> Dict[str, Any]:
    # ChromaDB에서 유사한 문장 검색
    results = self.collection.query(
        query_texts=[keyword],
        n_results=5,
        include=["documents", "distances", "metadatas"]
    )
    
    # 최적 문장 선택
    best_sentence = results["documents"][0][0]
    best_distance = results["distances"][0][0]
    similarity_score = max(0.0, 1.0 - best_distance)
    
    # 중요도 계산
    importance = self._calculate_enhanced_importance(
        keyword, best_sentence, similarity_score, original_text
    )
    
    return {
        "term": keyword,
        "importance": float(importance),
        "sentence": best_sentence
    }
```

### 웹 검색 강화
```python
async def _enhance_keyword_with_web_search(self, keyword: str, max_results: int = 3) -> Dict[str, Any]:
    # 네이버 검색
    search_results = await self._search_naver(keyword, max_results)
    
    if search_results:
        web_context = self._analyze_web_results(search_results, keyword)
        enhanced_importance = self._calculate_web_enhanced_importance(keyword, web_context)
        
        return {
            "web_enhancement": {
                "search_results_count": len(search_results),
                "related_context": web_context,
                "search_engine": "naver",
                "enhanced_importance": enhanced_importance
            }
        }
```

### 중요도 계산 알고리즘
```python
def _calculate_enhanced_importance(self, keyword: str, sentence: str, similarity_score: float, original_text: str) -> float:
    # 1. 벡터 유사도 점수 (40% 가중치)
    vector_score = similarity_score * 0.4
    
    # 2. 빈도 점수 (20% 가중치)
    total_chars = len(original_text)
    keyword_count = original_text.count(keyword)
    frequency_score = min(keyword_count / (total_chars / 1000), 1.0) * 0.2
    
    # 3. 문장 길이 가중치 (20% 가중치)
    sentence_length = len(sentence)
    length_score = min(sentence_length / 100, 1.0) * 0.2
    
    # 4. 키워드 길이 가중치 (20% 가중치)
    keyword_length = len(keyword)
    keyword_score = min(keyword_length / 20, 1.0) * 0.2
    
    total_importance = vector_score + frequency_score + length_score + keyword_score
    
    return min(max(total_importance, 0.0), 1.0)
```

---

## 🔌 API 인터페이스

### 메인 분석기 인터페이스
```python
class LLMNewsAnalyzer:
    def __init__(self):
        self.workflow = ImprovedNewsAnalysisWorkflow()
    
    async def analyze_crawled_news(self, news_data: Dict[str, Any]) -> CrawlerAnalysisResponse:
        """크롤링된 뉴스 데이터를 분석"""
        try:
            # 초기 상태 설정
            initial_state = {
                "text": news_data.get("content", ""),
                "crawled_category": news_data.get("category"),
                "title": news_data.get("title"),
                "url": news_data.get("url"),
                "outlet": news_data.get("outlet"),
                "author": news_data.get("author"),
                "messages": [],
                "category_result": None,
                "sentiment_result": None,
                "bias_analysis": None,
                "keyword_result": None,
                "summary_result": None,
                "final_result": None,
                "analysis_id": str(uuid.uuid4()),
                "timestamp": datetime.now().isoformat(),
                "models_used": [],
                "processing_steps": [],
                "error_messages": []
            }
            
            # 워크플로우 실행
            result = await self.workflow.analyze_news_async(initial_state)
            
            return CrawlerAnalysisResponse(
                success=True,
                result=NewsAnalysisResult(final_result=result),
                models_used=result.get("models_used", []),
                processing_time=0.0,
                error=None
            )
            
        except Exception as e:
            return CrawlerAnalysisResponse(
                success=False,
                result=None,
                models_used=[],
                processing_time=0.0,
                error=str(e)
            )
```

### 입력 데이터 형식
```python
news_data = {
    "title": "뉴스 제목",
    "content": "뉴스 본문 내용",
    "url": "https://example.com/news",
    "published_at": "2025-01-20T10:30:00Z",
    "outlet": "언론사명",
    "author": "기자명"
}
```

### 출력 데이터 형식
```python
{
    "timestamp": "2025-09-19T23:30:54.953895",
    "news": { ... },
    "analysis": {
        "category": {
            "category": "경제",
            "confidence": 0.98,
            "alternatives": [{"category": "사회", "confidence": 0.9}]
        },
        "sentiment": {
            "sentiment": "긍정",
            "confidence": 0.98
        },
        "bias_analysis": {
            "political_bias": "중립",
            "bias_score": 0.0,
            "bias_indicators": [],
            "objectivity_score": 0.9,
            "factual_content_ratio": 0.8
        },
        "keywords": {
            "keywords": [
                {
                    "term": "AI 일자리 대전환",
                    "importance": 0.5,
                    "sentence": "정부가 인공지능(AI) 시대를 대비한 일자리 대전환 정책을 발표했다"
                }
            ]
        },
        "summary": {
            "summary": "정부가 AI 시대에 대비하여...",
            "content_type": "사실",
            "key_points": ["핵심 포인트1", "핵심 포인트2"]
        }
    }
}
```

---

## ⚡ 성능 최적화

### 1. 비동기 처리
- 모든 LLM 호출을 `async/await` 패턴으로 구현
- 병렬 처리를 통한 응답 시간 단축

### 2. 배치 처리
```python
# ChromaDB 저장 시 배치 처리
batch_size = 10
for i in range(0, len(new_sentences), batch_size):
    batch_items = new_sentences[i:i + batch_size]
    batch_texts = texts[i:i + batch_size]
    batch_embeddings = embeddings[i:i + batch_size]
    
    self.collection.add(
        ids=[item["id"] for item in batch_items],
        embeddings=batch_embeddings.tolist(),
        documents=batch_texts,
        metadatas=[item["metadata"] for item in batch_items]
    )
```

### 3. 캐싱 및 중복 방지
```python
# 중복 텍스트 방지
processed_texts = set()
for sentence in sentences:
    if normalized_sentence in processed_texts:
        continue
    processed_texts.add(normalized_sentence)
```

### 4. 오류 처리 및 Fallback
```python
# 다단계 Fallback 시스템
try:
    # ChromaDB 벡터 검색
    result = await self._analyze_keyword_with_chroma(keyword, text)
except Exception:
    # 기본 키워드 분석
    result = self._fallback_keyword_info(keyword, sentences)
```

### 5. 성능 메트릭
- **처리 시간**: 평균 10-15초
- **메모리 사용량**: ChromaDB 임베딩 캐싱으로 최적화
- **정확도**: 벡터 검색 + 웹 검색 강화로 향상

---

## ⚙️ 설정 및 배포

### 환경 변수 설정
```bash
# Vertex AI 설정
export GOOGLE_APPLICATION_CREDENTIALS="path/to/service-account.json"
export GOOGLE_CLOUD_PROJECT="your-project-id"

# ChromaDB 설정
export CHROMA_PERSIST_DIRECTORY="./chroma_db"

# 임베딩 모델 설정
export EMBEDDING_MODEL="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
```

### 의존성 설치
```bash
# Poetry를 사용한 의존성 관리
poetry install

# 추가 패키지 설치
poetry add chromadb sentence-transformers requests beautifulsoup4
```

### 서비스 계정 설정
```json
{
  "type": "service_account",
  "project_id": "your-project-id",
  "private_key_id": "...",
  "private_key": "...",
  "client_email": "...",
  "client_id": "...",
  "auth_uri": "https://accounts.google.com/o/oauth2/auth",
  "token_uri": "https://oauth2.googleapis.com/token"
}
```

### Docker 배포 (선택사항)
```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY pyproject.toml poetry.lock ./
RUN pip install poetry && poetry install --no-dev

COPY . .
EXPOSE 8000

CMD ["poetry", "run", "python", "main_worker.py"]
```

---

## 📊 모니터링 및 로깅

### 로깅 설정
```python
import logging

logger = logging.getLogger(__name__)

# ChromaDB 작업 로깅
logger.info(f"ChromaDB에 {len(new_sentences)}개 문장 저장 완료")
logger.warning(f"ChromaDB 쿼리 실패, fallback 사용: {e}")
logger.error(f"ChromaDB 키워드 분석 실패 ({keyword}): {e}")
```

### 성능 모니터링
```python
# 처리 시간 측정
start_time = asyncio.get_event_loop().time()
result = await analyzer.analyze_crawled_news(test_news)
total_time = asyncio.get_event_loop().time() - start_time

# 메트릭 수집
metrics = {
    "processing_time": total_time,
    "models_used": result.models_used,
    "processing_steps": len(result.result.final_result["meta"]["processing_steps"]),
    "success_rate": 1.0 if result.success else 0.0
}
```

---

## 🔧 트러블슈팅

### 일반적인 문제 및 해결책

#### 1. ChromaDB 초기화 실패
```python
# 문제: ChromaDB 컬렉션 생성 실패
# 해결: 안전한 컬렉션 생성
try:
    self.collection = self.chroma_client.get_collection("news_sentences")
except Exception:
    self.collection = self.chroma_client.create_collection(
        name="news_sentences",
        metadata={"description": "뉴스 문장 임베딩 저장소"}
    )
```

#### 2. Vertex AI 인증 오류
```bash
# 문제: 서비스 계정 인증 실패
# 해결: 환경 변수 설정 확인
export GOOGLE_APPLICATION_CREDENTIALS="path/to/service-account.json"
```

#### 3. 메모리 부족
```python
# 문제: 대용량 임베딩 처리 시 메모리 부족
# 해결: 배치 크기 조정
batch_size = 5  # 기본 10에서 5로 감소
```

#### 4. 네트워크 타임아웃
```python
# 문제: 웹 검색 타임아웃
# 해결: 타임아웃 설정
response = requests.get(search_url, headers=headers, timeout=10)
```

---

## 📈 향후 개선 계획

### 단기 개선사항
1. **모델 다양화**: 추가 LLM 제공자 지원
2. **캐싱 시스템**: Redis 기반 결과 캐싱
3. **배치 처리**: 대량 뉴스 동시 처리
4. **모니터링**: Prometheus/Grafana 대시보드

### 장기 개선사항
1. **ML 파이프라인**: MLOps 통합
2. **실시간 분석**: 스트리밍 데이터 처리
3. **다국어 지원**: 영어, 중국어 등 확장
4. **사용자 피드백**: 학습 기반 모델 개선

---

## 📚 참고 자료

- [LangChain 공식 문서](https://python.langchain.com/)
- [LangGraph 공식 문서](https://langchain-ai.github.io/langgraph/)
- [ChromaDB 공식 문서](https://docs.trychroma.com/)
- [Vertex AI 공식 문서](https://cloud.google.com/vertex-ai)
- [Sentence Transformers 문서](https://www.sbert.net/)

---

*문서 작성일: 2025년 9월 19일*  
*최종 업데이트: 2025년 9월 19일*  
*버전: 1.0.0*
