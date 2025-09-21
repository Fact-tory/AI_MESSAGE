# LangChain & LangGraph 2025 최신 기능 및 베스트 프랙티스 분석

## 1. LangChain 메시지 처리 최신 방식

### 2025 메시지 아키텍처 개요
LangChain에서 메시지는 채팅 모델 간 통신의 기본 단위입니다. 각 메시지는 역할(role)과 콘텐츠(content), 그리고 제공자별 메타데이터를 포함합니다.

### 메시지 클래스 베스트 프랙티스

#### SystemMessage 최적 사용법
```python
from langchain_core.messages import SystemMessage, HumanMessage

# 권장: 명확한 컨텍스트와 페르소나 설정
system_msg = SystemMessage(content="You are a helpful assistant specializing in news analysis")

# SystemMessage는 항상 채팅 히스토리의 첫 번째 메시지여야 함
messages = [
    SystemMessage(content="시스템 명령어"),
    HumanMessage(content="사용자 질문")
]
```

**주요 원칙:**
- SystemMessage는 AI 모델의 행동을 프라이밍하는 역할
- 대부분의 주요 채팅 모델 제공자가 시스템 명령을 지원
- LangChain이 제공자 능력에 따라 자동으로 적응
- `include_system=True` 설정으로 채팅 히스토리에 포함

#### HumanMessage 구조화
```python
# 자동 변환: 문자열 입력시 자동으로 HumanMessage 생성
response = model.invoke("사용자 입력")

# 명시적 생성
human_msg = HumanMessage(content="뉴스 기사를 분석해주세요")
```

### 메시지 히스토리 관리
```python
# 권장 구조: SystemMessage → HumanMessage로 시작
# HumanMessage 또는 ToolMessage로 종료
messages = [
    SystemMessage(content="시스템 설정"),
    HumanMessage(content="첫 번째 질문"),
    # ... 대화 히스토리 ...
    HumanMessage(content="마지막 질문")  # 또는 ToolMessage
]
```

### 컨텍스트 윈도우 최적화
```python
from langchain_core.messages import trim_messages

# 토큰 수 기반 메시지 트리밍
trimmed_messages = trim_messages(
    messages,
    max_tokens=4000,
    strategy="last",  # 최근 메시지 유지
    token_counter=model,
    include_system=True,  # SystemMessage 포함
    start_on="human"  # HumanMessage로 시작 보장
)
```

## 2. LangGraph 워크플로우 설계 2025

### 핵심 아키텍처 컴포넌트

#### 상태 관리 시스템
```python
from typing_extensions import TypedDict
from langgraph.graph import StateGraph, START, END

class NewsAnalysisState(TypedDict):
    content: str
    category: str
    sentiment: str
    keywords: list[str]
    summary: str
    confidence_scores: dict
    error_messages: list[str]
```

#### 노드 기반 파이프라인 구조
```python
def create_news_analysis_workflow():
    workflow = StateGraph(NewsAnalysisState)

    # 분석 노드들
    workflow.add_node("categorize", categorize_news)
    workflow.add_node("analyze_sentiment", analyze_sentiment)
    workflow.add_node("extract_keywords", extract_keywords)
    workflow.add_node("generate_summary", generate_summary)
    workflow.add_node("error_handler", handle_errors)

    # 워크플로우 라우팅
    workflow.add_edge(START, "categorize")
    workflow.add_conditional_edges(
        "categorize",
        should_continue,
        {
            "continue": "analyze_sentiment",
            "error": "error_handler"
        }
    )

    return workflow.compile()
```

### 동적 워크플로우 설계 패턴

#### 조건부 분기 및 에러 핸들링
```python
def should_continue(state: NewsAnalysisState) -> str:
    if state.get("error_messages"):
        return "error"
    if not state.get("category"):
        return "retry"
    return "continue"

def conditional_routing(state: NewsAnalysisState):
    """동적 라우팅 로직"""
    confidence = state.get("confidence_scores", {})

    if confidence.get("category", 0) < 0.7:
        return "recategorize"
    elif confidence.get("sentiment", 0) < 0.8:
        return "reanalyze_sentiment"
    else:
        return "proceed"
```

#### 병렬 처리 최적화
```python
from langgraph.constants import Send

def orchestrator_node(state: NewsAnalysisState):
    """병렬 분석 작업 조정"""
    return [
        Send("sentiment_analysis", {"content": state["content"]}),
        Send("keyword_extraction", {"content": state["content"]}),
        Send("topic_modeling", {"content": state["content"]})
    ]

# 멀티 에이전트 병렬 처리
workflow.add_node("orchestrator", orchestrator_node)
workflow.add_node("sentiment_analysis", analyze_sentiment_parallel)
workflow.add_node("keyword_extraction", extract_keywords_parallel)
workflow.add_node("topic_modeling", model_topics_parallel)
```

### 2025 LangGraph 핵심 기능

#### 지속적 상태 관리
```python
# 자동 상태 업데이트 방식
def update_state_node(state: NewsAnalysisState):
    # 완전 속성 덮어쓰기
    state["category"] = "politics"

    # 추가적 업데이트 (기존 데이터에 추가)
    if "keywords" not in state:
        state["keywords"] = []
    state["keywords"].extend(["election", "policy"])

    return state
```

#### 캐싱 및 성능 최적화
```python
# 노드별 캐싱 설정
workflow = create_workflow()
compiled_app = workflow.compile(
    checkpointer=MemorySaver(),  # 체크포인팅
    cache=True  # 입력 기반 캐싱 활성화
)

# 노드별 캐시 정책
@cached_node(cache_policy="input_hash")
def expensive_analysis_node(state):
    # 비용이 많이 드는 분석 작업
    return perform_deep_analysis(state)
```

## 3. AddableValuesDict 오류 해결 방법

### 오류 원인 분석
`AddableValuesDict` 오류는 LangGraph의 상태 관리에서 발생하는 메시지 처리 문제입니다.

### 해결 방법

#### 1. 올바른 메시지 접근 패턴
```python
# 잘못된 접근
try:
    text = result.text  # AttributeError 발생
except AttributeError:
    pass

# 올바른 접근
def extract_message_content(result):
    if isinstance(result, dict):
        # AddableValuesDict에서 메시지 추출
        if "messages" in result:
            messages = result["messages"]
            if messages and hasattr(messages[-1], 'content'):
                return messages[-1].content

    # BaseMessage 객체인 경우
    if hasattr(result, 'content'):
        return result.content

    return str(result)
```

#### 2. 사용자 정의 콜백 핸들러
```python
from langchain.callbacks.base import BaseCallbackHandler

class TokenUsageCallback(BaseCallbackHandler):
    def __init__(self):
        self.token_usage = {}

    def on_llm_end(self, response, **kwargs):
        if hasattr(response, 'llm_output') and response.llm_output:
            self.token_usage = response.llm_output.get('token_usage', {})

# 사용 예시
callback = TokenUsageCallback()
result = chain.invoke(input_data, callbacks=[callback])
usage_info = callback.token_usage
```

#### 3. Vertex AI 호환성 개선
```python
from langchain_google_vertexai import ChatVertexAI

# 권장 설정
llm = ChatVertexAI(
    model_name="gemini-2.5-pro",
    temperature=0.1,
    max_output_tokens=1024,
    # 안전한 메시지 처리를 위한 설정
    convert_system_message_to_human=True
)

# 안전한 호출 패턴
def safe_vertex_call(messages):
    try:
        response = llm.invoke(messages)
        # 응답 객체 검증
        if hasattr(response, 'content'):
            return response.content
        elif isinstance(response, dict) and 'content' in response:
            return response['content']
        else:
            return str(response)
    except Exception as e:
        print(f"Vertex AI 호출 오류: {e}")
        return None
```

## 4. 뉴스 분석 워크플로우 최적화

### 완전한 분석 파이프라인
```python
class NewsAnalysisWorkflow:
    def __init__(self):
        self.llm = ChatVertexAI(
            model_name="gemini-2.5-flash",
            temperature=0.1
        )
        self.workflow = self._create_workflow()

    def _create_workflow(self):
        workflow = StateGraph(NewsAnalysisState)

        # 순차 분석 노드
        workflow.add_node("preprocess", self.preprocess_content)
        workflow.add_node("categorize", self.categorize_news)
        workflow.add_node("sentiment", self.analyze_sentiment)
        workflow.add_node("keywords", self.extract_keywords)
        workflow.add_node("summarize", self.generate_summary)
        workflow.add_node("validate", self.validate_results)

        # 에러 처리
        workflow.add_node("retry", self.retry_analysis)
        workflow.add_node("fallback", self.fallback_analysis)

        # 플로우 정의
        workflow.add_edge(START, "preprocess")
        workflow.add_edge("preprocess", "categorize")

        # 조건부 라우팅
        workflow.add_conditional_edges(
            "categorize",
            self.check_category_confidence,
            {
                "high_confidence": "sentiment",
                "low_confidence": "retry",
                "failed": "fallback"
            }
        )

        # 병렬 처리 섹션
        workflow.add_conditional_edges(
            "sentiment",
            lambda x: "parallel",
            {"parallel": ["keywords", "summarize"]}
        )

        workflow.add_edge(["keywords", "summarize"], "validate")
        workflow.add_edge("validate", END)

        return workflow.compile(
            checkpointer=MemorySaver(),
            cache=True
        )

    def categorize_news(self, state: NewsAnalysisState):
        prompt = """
        뉴스 기사를 다음 카테고리 중 하나로 분류하세요:
        - politics: 정치
        - economy: 경제
        - technology: 기술
        - sports: 스포츠
        - entertainment: 연예
        - international: 국제

        기사 내용: {content}

        응답 형식:
        카테고리: [카테고리명]
        신뢰도: [0.0-1.0]
        """

        try:
            response = self.llm.invoke(prompt.format(content=state["content"]))
            content = self._extract_content(response)

            # 파싱 로직
            category, confidence = self._parse_category_response(content)

            state["category"] = category
            state["confidence_scores"]["category"] = confidence

        except Exception as e:
            state["error_messages"].append(f"카테고리 분류 오류: {str(e)}")

        return state
```

### 실패 처리 및 재시도 로직
```python
def retry_analysis(self, state: NewsAnalysisState):
    """분석 실패시 재시도 로직"""
    retry_count = state.get("retry_count", 0)

    if retry_count >= 3:
        return self.fallback_analysis(state)

    state["retry_count"] = retry_count + 1

    # 더 간단한 프롬프트로 재시도
    simplified_prompt = "이 뉴스의 주제를 한 단어로 표현하세요: {content}"

    try:
        response = self.llm.invoke(simplified_prompt.format(content=state["content"][:500]))
        state["category"] = self._extract_content(response).strip().lower()
        state["confidence_scores"]["category"] = 0.6  # 낮은 신뢰도

    except Exception as e:
        state["error_messages"].append(f"재시도 실패: {str(e)}")

    return state

def fallback_analysis(self, state: NewsAnalysisState):
    """최종 폴백 분석"""
    # 키워드 기반 단순 분류
    content = state["content"].lower()

    if any(word in content for word in ["정치", "선거", "정부"]):
        state["category"] = "politics"
    elif any(word in content for word in ["경제", "주식", "금융"]):
        state["category"] = "economy"
    else:
        state["category"] = "general"

    state["confidence_scores"]["category"] = 0.3
    return state
```

## 5. Vertex AI 최적 설정 및 성능 최적화

### 프롬프트 엔지니어링 최신 기법

#### 2025 구조화된 프롬프트 패턴
```python
class OptimizedPromptTemplate:
    def __init__(self):
        self.system_prompt = """
        당신은 뉴스 분석 전문가입니다.

        분석 기준:
        1. 객관성 유지
        2. 감정적 편향 최소화
        3. 구체적 근거 제시

        출력 형식을 엄격히 준수하세요.
        """

    def create_sentiment_prompt(self, content: str) -> str:
        return f"""
        {self.system_prompt}

        작업: 감성 분석

        뉴스 내용:
        {content}

        분석 요구사항:
        - 감성: positive/negative/neutral 중 하나
        - 강도: 1-5 척도 (1: 매우 약함, 5: 매우 강함)
        - 근거: 판단 이유 1-2문장

        응답 형식:
        감성: [감성]
        강도: [숫자]
        근거: [설명]
        """
```

#### 토큰 사용량 최적화
```python
class TokenOptimizedVertexAI:
    def __init__(self):
        self.llm = ChatVertexAI(
            model_name="gemini-2.5-flash",  # 속도 최적화
            temperature=0.1,
            max_output_tokens=512,  # 출력 토큰 제한
            top_p=0.8,
            top_k=40
        )
        self.token_usage = {}

    def optimized_invoke(self, prompt: str, max_input_tokens: int = 2048):
        # 입력 토큰 제한
        if len(prompt) > max_input_tokens * 4:  # 대략적 토큰 추정
            prompt = prompt[:max_input_tokens * 4]

        try:
            response = self.llm.invoke(prompt)

            # 토큰 사용량 추적
            if hasattr(response, 'response_metadata'):
                usage = response.response_metadata.get('usage', {})
                self.token_usage = {
                    'prompt_tokens': usage.get('prompt_token_count', 0),
                    'completion_tokens': usage.get('candidates_token_count', 0),
                    'total_tokens': usage.get('total_token_count', 0)
                }

            return self._extract_content(response)

        except Exception as e:
            print(f"Vertex AI 호출 오류: {e}")
            return None
```

### 비동기 처리 최적화
```python
import asyncio
from typing import List, Dict

class AsyncNewsAnalyzer:
    def __init__(self):
        self.llm = ChatVertexAI(
            model_name="gemini-2.5-flash",
            temperature=0.1
        )

    async def analyze_batch(self, articles: List[str]) -> List[Dict]:
        """배치 분석 처리"""
        tasks = [self.analyze_single(article) for article in articles]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # 결과 정리
        processed_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                processed_results.append({
                    "index": i,
                    "error": str(result),
                    "status": "failed"
                })
            else:
                processed_results.append({
                    "index": i,
                    "result": result,
                    "status": "success"
                })

        return processed_results

    async def analyze_single(self, content: str) -> Dict:
        """단일 기사 분석"""
        prompt = f"""
        뉴스 기사 종합 분석:

        {content[:1000]}  # 토큰 절약을 위한 내용 제한

        다음 정보를 JSON 형식으로 제공:
        {{
            "category": "카테고리",
            "sentiment": "감성",
            "keywords": ["키워드1", "키워드2"],
            "summary": "요약"
        }}
        """

        try:
            response = await self.llm.ainvoke(prompt)
            content = self._extract_content(response)
            return self._parse_json_response(content)
        except Exception as e:
            return {"error": str(e)}
```

### 캐싱 및 메모리 관리
```python
import functools
import time
from typing import Optional

class CachedAnalyzer:
    def __init__(self, cache_ttl: int = 3600):  # 1시간 캐시
        self.cache = {}
        self.cache_ttl = cache_ttl

    def _generate_cache_key(self, content: str) -> str:
        """캐시 키 생성"""
        import hashlib
        return hashlib.md5(content.encode()).hexdigest()

    def _is_cache_valid(self, timestamp: float) -> bool:
        """캐시 유효성 검사"""
        return time.time() - timestamp < self.cache_ttl

    @functools.lru_cache(maxsize=1000)
    def analyze_with_cache(self, content: str) -> Optional[Dict]:
        """캐시를 활용한 분석"""
        cache_key = self._generate_cache_key(content)

        # 캐시 확인
        if cache_key in self.cache:
            cached_result, timestamp = self.cache[cache_key]
            if self._is_cache_valid(timestamp):
                return cached_result
            else:
                del self.cache[cache_key]  # 만료된 캐시 삭제

        # 새로운 분석 수행
        result = self._perform_analysis(content)

        # 캐시 저장
        self.cache[cache_key] = (result, time.time())

        return result
```

## 6. 에러 핸들링 및 재시도 전략

### 포괄적 에러 처리 시스템
```python
from enum import Enum
import time
import random

class ErrorType(Enum):
    NETWORK_ERROR = "network"
    RATE_LIMIT = "rate_limit"
    CONTENT_ERROR = "content"
    PARSING_ERROR = "parsing"
    UNKNOWN = "unknown"

class RobustAnalyzer:
    def __init__(self):
        self.max_retries = 3
        self.base_delay = 1.0
        self.max_delay = 60.0

    def analyze_with_retry(self, content: str) -> Dict:
        """재시도 로직이 포함된 분석"""
        for attempt in range(self.max_retries + 1):
            try:
                return self._attempt_analysis(content)

            except Exception as e:
                error_type = self._classify_error(e)

                if attempt == self.max_retries:
                    return self._create_error_response(e, error_type)

                delay = self._calculate_backoff_delay(attempt, error_type)
                print(f"분석 실패 (시도 {attempt + 1}/{self.max_retries + 1}), "
                      f"{delay:.1f}초 후 재시도: {str(e)}")

                time.sleep(delay)

    def _classify_error(self, error: Exception) -> ErrorType:
        """에러 타입 분류"""
        error_str = str(error).lower()

        if "network" in error_str or "connection" in error_str:
            return ErrorType.NETWORK_ERROR
        elif "rate limit" in error_str or "quota" in error_str:
            return ErrorType.RATE_LIMIT
        elif "content" in error_str or "length" in error_str:
            return ErrorType.CONTENT_ERROR
        elif "parse" in error_str or "json" in error_str:
            return ErrorType.PARSING_ERROR
        else:
            return ErrorType.UNKNOWN

    def _calculate_backoff_delay(self, attempt: int, error_type: ErrorType) -> float:
        """지수 백오프 지연 계산"""
        base_delay = self.base_delay

        # 에러 타입별 지연 조정
        if error_type == ErrorType.RATE_LIMIT:
            base_delay *= 2  # 레이트 제한시 더 긴 대기
        elif error_type == ErrorType.NETWORK_ERROR:
            base_delay *= 1.5

        # 지수 백오프 + 지터
        delay = base_delay * (2 ** attempt)
        jitter = random.uniform(0.1, 0.3) * delay

        return min(delay + jitter, self.max_delay)

    def _create_error_response(self, error: Exception, error_type: ErrorType) -> Dict:
        """에러 응답 생성"""
        return {
            "status": "error",
            "error_type": error_type.value,
            "error_message": str(error),
            "fallback_result": self._generate_fallback_result()
        }

    def _generate_fallback_result(self) -> Dict:
        """폴백 결과 생성"""
        return {
            "category": "unknown",
            "sentiment": "neutral",
            "keywords": [],
            "summary": "분석을 완료할 수 없습니다",
            "confidence": 0.0
        }
```

## 결론 및 권장사항

### 2025년 LangChain/LangGraph 모범 사례 요약

1. **메시지 처리**: 구조화된 메시지 패턴과 적절한 trim_messages 사용
2. **상태 관리**: TypedDict 기반 명확한 상태 정의와 자동 업데이트 활용
3. **워크플로우**: 조건부 분기와 병렬 처리를 통한 효율적 파이프라인 구성
4. **에러 처리**: 포괄적 재시도 전략과 폴백 메커니즘 구현
5. **성능 최적화**: 캐싱, 비동기 처리, 토큰 사용량 관리

### AddableValuesDict 오류 해결 핵심
- 메시지 객체의 올바른 속성 접근
- 사용자 정의 콜백 핸들러 활용
- Vertex AI 호환성을 위한 안전한 호출 패턴 구현

이러한 접근 방식을 통해 안정적이고 효율적인 뉴스 분석 시스템을 구축할 수 있습니다.