"""
개선된 분석 워크플로우 - LangGraph 공식 패턴 적용
Improved Analysis Workflow - Applying LangGraph Official Patterns

2025년 LangChain/LangGraph 공식 문서 기준으로 개선된 뉴스 분석 파이프라인
"""

import asyncio
import json
import uuid
from datetime import datetime
from typing import Optional, List, Dict, Any, TypedDict, Annotated

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages

from domains.content_analysis.llm_model_factory import model_factory
from shared.models.news_analysis_models import (
    NewsAnalysisResult,
    AnalysisBlock,
    CategoryResult,
    SentimentResult,
    KeywordItem,
    EmotionScores,
    CategoryAlternative,
)


class AnalysisState(TypedDict):
    """
    분석 상태 - LangGraph 공식 패턴 사용
    TypedDict + Annotated로 상태 관리
    """
    # 메시지 시스템 (LangGraph 공식 패턴)
    messages: Annotated[list, add_messages]

    # 입력 데이터
    text: str
    crawled_category: Optional[str]

    # 중간 분석 결과들
    primary_analysis: Optional[Dict[str, Any]]
    secondary_analysis: Optional[Dict[str, Any]]
    slm_analysis: Optional[Dict[str, Any]]

    # 최종 결과
    fused_analysis: Optional[Dict[str, Any]]
    final_json: Optional[Dict[str, Any]]

    # 메타데이터
    analysis_id: str
    timestamp: str


class ImprovedNewsAnalysisWorkflow:
    """
    개선된 뉴스 분석 워크플로우 클래스

    LangGraph 공식 패턴 적용:
    - TypedDict 상태 관리
    - add_messages 리듀서 사용
    - 올바른 메시지 처리
    - 딕셔너리 기반 상태 접근
    """

    def __init__(self):
        """워크플로우 초기화"""
        self.graph = self._build_analysis_graph()
        self._json_only_system_prompt = (
            "당신은 한국어 뉴스 분석기입니다. 반드시 JSON만 간결히 출력하세요."
        )

    def _build_analysis_graph(self) -> StateGraph:
        """분석 그래프 구성 - 공식 패턴 적용"""
        graph = StateGraph(AnalysisState)

        # 노드 추가
        graph.add_node("analyze_primary", self._analyze_primary_node)
        graph.add_node("analyze_secondary", self._analyze_secondary_node)
        graph.add_node("analyze_slm", self._analyze_slm_node)
        graph.add_node("fuse_results", self._fuse_results_node)
        graph.add_node("finalize_output", self._finalize_output_node)

        # 엣지 연결
        graph.set_entry_point("analyze_primary")
        graph.add_edge("analyze_primary", "analyze_secondary")
        graph.add_edge("analyze_secondary", "analyze_slm")
        graph.add_edge("analyze_slm", "fuse_results")
        graph.add_edge("fuse_results", "finalize_output")
        graph.add_edge("finalize_output", END)

        return graph.compile()

    async def analyze_news(
        self, text: str, crawled_category: Optional[str] = None
    ) -> NewsAnalysisResult:
        """
        뉴스 텍스트 분석 실행

        Args:
            text: 분석할 뉴스 텍스트
            crawled_category: 크롤러에서 제공한 카테고리 힌트

        Returns:
            분석 결과
        """
        try:
            # 분석 상태 초기화 - 공식 패턴
            initial_state: AnalysisState = {
                "messages": [HumanMessage(content=f"뉴스 분석 요청: {text[:100]}...")],
                "text": text,
                "crawled_category": crawled_category,
                "primary_analysis": None,
                "secondary_analysis": None,
                "slm_analysis": None,
                "fused_analysis": None,
                "final_json": None,
                "analysis_id": f"analysis-{uuid.uuid4().hex[:8]}",
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }

            # 워크플로우 실행 - ainvoke 사용
            final_state = await self.graph.ainvoke(initial_state)

            # AddableValuesDict 안전 접근
            return self._convert_to_analysis_result(final_state)

        except Exception as e:
            # 오류 발생시 기본 결과 반환
            return self._create_error_result(text, str(e))

    async def _analyze_primary_node(self, state: AnalysisState) -> Dict[str, Any]:
        """프라이머리 모델 분석 노드 - 공식 패턴 적용"""
        try:
            primary_model = model_factory.get_primary_model()

            # 상태에서 텍스트 추출 - 딕셔너리 접근
            text = state["text"]

            # 메시지 추가
            analysis_message = AIMessage(content="프라이머리 모델 분석 시작")

            # 병렬 분석 수행
            category_task = self._analyze_category(primary_model, text)
            sentiment_task = self._analyze_sentiment(primary_model, text)
            keywords_task = self._analyze_keywords(primary_model, text)

            category_result, sentiment_result, keywords_result = await asyncio.gather(
                category_task, sentiment_task, keywords_task
            )

            # 분석 블록 생성 - 딕셔너리 형태로 저장
            primary_analysis = {
                "category": category_result.model_dump() if hasattr(category_result, 'model_dump') else category_result,
                "sentiment": sentiment_result.model_dump() if hasattr(sentiment_result, 'model_dump') else sentiment_result,
                "keywords": [kw.model_dump() if hasattr(kw, 'model_dump') else kw for kw in keywords_result],
            }

            # 상태 업데이트 반환 - 딕셔너리 형태
            return {
                "messages": [analysis_message],
                "primary_analysis": primary_analysis
            }

        except Exception as e:
            print(f"Primary analysis failed: {e}")
            error_message = AIMessage(content=f"프라이머리 분석 오류: {str(e)}")

            return {
                "messages": [error_message],
                "primary_analysis": self._create_default_analysis_dict()
            }

    async def _analyze_secondary_node(self, state: AnalysisState) -> Dict[str, Any]:
        """세컨더리 모델 분석 노드"""
        try:
            secondary_model = model_factory.get_secondary_model()

            if secondary_model:
                text = state["text"]  # 딕셔너리 접근

                # 병렬 분석 수행
                category_task = self._analyze_category(secondary_model, text)
                sentiment_task = self._analyze_sentiment(secondary_model, text)
                keywords_task = self._analyze_keywords(secondary_model, text)

                category_result, sentiment_result, keywords_result = await asyncio.gather(
                    category_task, sentiment_task, keywords_task
                )

                secondary_analysis = {
                    "category": category_result.model_dump() if hasattr(category_result, 'model_dump') else category_result,
                    "sentiment": sentiment_result.model_dump() if hasattr(sentiment_result, 'model_dump') else sentiment_result,
                    "keywords": [kw.model_dump() if hasattr(kw, 'model_dump') else kw for kw in keywords_result],
                }

                return {
                    "messages": [AIMessage(content="세컨더리 모델 분석 완료")],
                    "secondary_analysis": secondary_analysis
                }
            else:
                return {
                    "messages": [AIMessage(content="세컨더리 모델 사용 불가")],
                    "secondary_analysis": None
                }

        except Exception as e:
            print(f"Secondary analysis failed: {e}")
            return {
                "messages": [AIMessage(content=f"세컨더리 분석 오류: {str(e)}")],
                "secondary_analysis": None
            }

    async def _analyze_slm_node(self, state: AnalysisState) -> Dict[str, Any]:
        """SLM 모델 분석 노드 (현재는 비활성화)"""
        return {
            "messages": [AIMessage(content="SLM 분석 건너뜀")],
            "slm_analysis": None
        }

    async def _fuse_results_node(self, state: AnalysisState) -> Dict[str, Any]:
        """결과 융합 노드"""
        try:
            # 딕셔너리 접근으로 분석 결과 수집
            analysis_blocks = []

            if state["primary_analysis"]:
                analysis_blocks.append(state["primary_analysis"])
            if state["secondary_analysis"]:
                analysis_blocks.append(state["secondary_analysis"])
            if state["slm_analysis"]:
                analysis_blocks.append(state["slm_analysis"])

            if not analysis_blocks:
                raise RuntimeError("No analysis blocks available for fusion")

            # 첫 번째 블록을 기본으로 시작
            fused_block = analysis_blocks[0].copy()

            # 다른 블록들과 융합 (기본 평균 로직)
            if len(analysis_blocks) > 1:
                fused_block = self._fuse_analysis_dicts(analysis_blocks, state["crawled_category"])

            return {
                "messages": [AIMessage(content="분석 결과 융합 완료")],
                "fused_analysis": fused_block
            }

        except Exception as e:
            print(f"Fusion failed: {e}")
            return {
                "messages": [AIMessage(content=f"융합 오류: {str(e)}")],
                "fused_analysis": state["primary_analysis"] or self._create_default_analysis_dict()
            }

    async def _finalize_output_node(self, state: AnalysisState) -> Dict[str, Any]:
        """최종 출력 생성 노드"""
        try:
            # 최종 분석 블록 선택 - 딕셔너리 접근
            final_block = (
                state["fused_analysis"]
                or state["primary_analysis"]
                or state["secondary_analysis"]
                or self._create_default_analysis_dict()
            )

            # 최종 JSON 결과 생성
            final_json = {
                "status": "success",
                "data": {
                    "text": state["text"],
                    "analysis": final_block,
                },
                "meta": {
                    "analysis_id": state["analysis_id"],
                    "timestamp": state["timestamp"],
                    "version": "v2.5.0",
                    "crawled_category": state["crawled_category"],
                },
            }

            return {
                "messages": [AIMessage(content="분석 완료")],
                "final_json": final_json
            }

        except Exception as e:
            print(f"Finalization failed: {e}")
            return {
                "messages": [AIMessage(content=f"최종화 오류: {str(e)}")],
                "final_json": {
                    "status": "error",
                    "error": str(e),
                    "meta": {
                        "analysis_id": state["analysis_id"],
                        "timestamp": state["timestamp"],
                    },
                }
            }

    async def _analyze_category(self, model: BaseChatModel, text: str) -> CategoryResult:
        """카테고리 분석 - 공식 메시지 패턴 사용"""
        schema = '{"predicted":"경제","confidence":0.9,"alternatives":[{"category":"정치","score":0.05}]}'

        # 공식 메시지 패턴 사용
        messages = [
            SystemMessage(content=self._json_only_system_prompt),
            HumanMessage(
                content=f"다음 텍스트의 주 카테고리를 정치/경제/사회/문화 중 하나로 추론하고 신뢰도를 제시하세요.\n"
                f"텍스트:\n{text}\n---\n반드시 JSON만 출력하세요.\n스키마 힌트:\n{schema}"
            )
        ]

        try:
            # 비동기 호출 - 공식 패턴
            output = await asyncio.get_event_loop().run_in_executor(
                None, model.invoke, messages
            )

            # 메시지 내용 접근 - content 속성 사용
            content = output.content.strip()
            result = json.loads(content)

            # 결과 파싱 및 정규화
            predicted = self._normalize_category(result.get("predicted")) or "경제"
            confidence = float(result.get("confidence", 0.5))

            alternatives = []
            for alt in result.get("alternatives", []):
                alt_category = self._normalize_category(alt.get("category"))
                if alt_category and "score" in alt:
                    alternatives.append(
                        CategoryAlternative(
                            category=alt_category, score=float(alt["score"])
                        )
                    )

            return CategoryResult(
                predicted=predicted,
                confidence=confidence,
                alternatives=alternatives,
                source="llm",
            )

        except json.JSONDecodeError as e:
            print(f"JSON parsing failed: {e}")
            return CategoryResult(
                predicted="경제", confidence=0.5, alternatives=[], source="error"
            )
        except Exception as e:
            print(f"Category analysis failed: {e}")
            return CategoryResult(
                predicted="경제", confidence=0.5, alternatives=[], source="error"
            )

    async def _analyze_sentiment(self, model: BaseChatModel, text: str) -> SentimentResult:
        """감성 분석"""
        schema = '{"label":"NEUTRAL","score":0.7,"emotions":{"joy":0.3,"trust":0.3,"surprise":0.2,"anger":0.2}}'

        messages = [
            SystemMessage(content=self._json_only_system_prompt),
            HumanMessage(
                content=f"다음 텍스트의 감성(POSITIVE/NEGATIVE/NEUTRAL)과 감정 점수(joy/trust/surprise/anger; 0~1)를 반환하세요.\n"
                f"텍스트:\n{text}\n---\n반드시 JSON만 출력하세요.\n스키마 힌트:\n{schema}"
            )
        ]

        try:
            output = await asyncio.get_event_loop().run_in_executor(
                None, model.invoke, messages
            )
            content = output.content.strip()
            result = json.loads(content)

            emotions_data = result.get("emotions", {})
            emotions = EmotionScores(
                joy=float(emotions_data.get("joy", 0.25)),
                trust=float(emotions_data.get("trust", 0.25)),
                surprise=float(emotions_data.get("surprise", 0.25)),
                anger=float(emotions_data.get("anger", 0.25)),
            )

            return SentimentResult(
                label=result.get("label", "NEUTRAL"),
                score=float(result.get("score", 0.5)),
                emotions=emotions,
            )

        except Exception as e:
            print(f"Sentiment analysis failed: {e}")
            return SentimentResult(
                label="NEUTRAL",
                score=0.5,
                emotions=EmotionScores(joy=0.25, trust=0.25, surprise=0.25, anger=0.25),
            )

    async def _analyze_keywords(self, model: BaseChatModel, text: str) -> List[KeywordItem]:
        """키워드 분석"""
        schema = '[{"term":"금리동향","score":0.94,"type":"concept"}]'

        messages = [
            SystemMessage(content=self._json_only_system_prompt),
            HumanMessage(
                content=f"다음 텍스트에서 핵심 키워드 상위 3~6개를 term/score/type(compound|concept|entity|action)으로 반환하세요.\n"
                f"텍스트:\n{text}\n---\n반드시 JSON만 출력하세요.\n스키마 힌트:\n{schema}"
            )
        ]

        try:
            output = await asyncio.get_event_loop().run_in_executor(
                None, model.invoke, messages
            )
            content = output.content.strip()
            result = json.loads(content)

            keywords = []
            if isinstance(result, list):
                for kw in result[:6]:
                    if all(key in kw for key in ("term", "score", "type")):
                        keywords.append(
                            KeywordItem(
                                term=str(kw["term"]),
                                score=float(kw["score"]),
                                type=kw["type"],
                            )
                        )

            # 기본 키워드가 없으면 기본값 반환
            if not keywords:
                keywords = [KeywordItem(term="금리동향", score=0.7, type="concept")]

            return keywords

        except Exception as e:
            print(f"Keyword analysis failed: {e}")
            return [KeywordItem(term="금리동향", score=0.7, type="concept")]

    def _normalize_category(self, category: Optional[str]) -> Optional[str]:
        """카테고리 정규화"""
        if not category:
            return None

        category = category.strip()
        canonical_categories = {"정치", "경제", "사회", "문화"}

        # 영어 카테고리를 한국어로 변환
        mapping = {
            "POLITICS": "정치",
            "ECONOMY": "경제",
            "SOCIETY": "사회",
            "CULTURE": "문화",
        }

        category = mapping.get(category.upper(), category)
        return category if category in canonical_categories else None

    def _fuse_analysis_dicts(self, analysis_dicts: List[Dict], crawled_category: Optional[str]) -> Dict:
        """분석 딕셔너리들 융합"""
        if not analysis_dicts:
            return self._create_default_analysis_dict()

        # 간단한 평균 기반 융합 로직
        return analysis_dicts[0]  # 현재는 첫 번째 것을 반환

    def _create_default_analysis_dict(self) -> Dict[str, Any]:
        """기본 분석 딕셔너리 생성"""
        return {
            "category": {
                "predicted": "경제",
                "confidence": 0.5,
                "alternatives": [],
                "source": "default"
            },
            "sentiment": {
                "label": "NEUTRAL",
                "score": 0.5,
                "emotions": {"joy": 0.25, "trust": 0.25, "surprise": 0.25, "anger": 0.25}
            },
            "keywords": [{"term": "금리동향", "score": 0.7, "type": "concept"}]
        }

    def _convert_to_analysis_result(self, final_state) -> NewsAnalysisResult:
        """상태를 분석 결과로 변환 - AddableValuesDict 안전 접근"""
        # 딕셔너리 접근 방식 사용
        text = final_state.get("text", "")
        crawled_category = final_state.get("crawled_category")
        analysis_id = final_state.get("analysis_id", "unknown")
        timestamp_str = final_state.get("timestamp", datetime.utcnow().isoformat() + "Z")

        # 타임스탬프 변환
        try:
            timestamp = datetime.fromisoformat(timestamp_str.replace("Z", "+00:00"))
        except:
            timestamp = datetime.utcnow()

        return NewsAnalysisResult(
            text=text,
            crawled_category=crawled_category,
            primary_analysis=final_state.get("primary_analysis"),
            secondary_analysis=final_state.get("secondary_analysis"),
            slm_analysis=final_state.get("slm_analysis"),
            fused_analysis=final_state.get("fused_analysis"),
            final_result=final_state.get("final_json"),
            analysis_id=analysis_id,
            timestamp=timestamp,
        )

    def _create_error_result(self, text: str, error: str) -> NewsAnalysisResult:
        """오류 결과 생성"""
        return NewsAnalysisResult(
            text=text,
            final_result={
                "status": "error",
                "error": error,
                "meta": {
                    "analysis_id": f"error-{uuid.uuid4().hex[:8]}",
                    "timestamp": datetime.utcnow().isoformat() + "Z",
                },
            },
        )