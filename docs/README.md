# 크롤링 및 LLM 분석 시스템

## 📋 목차
1. [시스템 개요](#시스템-개요)
2. [아키텍처](#아키텍처)
3. [설치 및 설정](#설치-및-설정)
4. [API 사용법](#api-사용법)
5. [개발 가이드](#개발-가이드)
6. [테스트](#테스트)
7. [배포](#배포)

---

## 🎯 시스템 개요

### 목적
SOLID 원칙을 준수하는 웹 크롤링 및 LLM 기반 뉴스 분석 시스템

### 주요 기능
- **웹 크롤링**: 다양한 소스에서 뉴스 데이터 수집
- **LLM 분석**: 카테고리 분류, 감성 분석, 편향성 분석, 키워드 추출, 요약 생성
- **벡터 강화**: ChromaDB + 웹 검색 기반 키워드 분석
- **REST API**: FastAPI 기반 통합 서비스

### 기술 스택
- **Backend**: FastAPI, Uvicorn
- **AI/ML**: LangChain, LangGraph, Vertex AI, ChromaDB
- **Crawling**: Playwright, BeautifulSoup
- **Testing**: Pytest
- **Dependency Management**: Poetry

---

## 🏗️ 아키텍처

### 디렉토리 구조
```
crawler_system/
├── api/                    # FastAPI 서버
│   ├── __init__.py
│   ├── main.py            # 메인 서버 애플리케이션
│   └── llm_analysis.py   # LLM 분석 API 엔드포인트
├── application/           # 애플리케이션 서비스 레이어
│   └── services/         # 비즈니스 로직 서비스
├── domains/              # 도메인 모델 및 로직
│   └── content_analysis/ # 콘텐츠 분석 도메인
├── infrastructure/       # 인프라스트럭처 레이어
│   └── crawlers/        # 크롤러 구현체
├── shared/              # 공유 컴포넌트
│   ├── config/         # 설정 관리
│   ├── errors/         # 오류 처리
│   └── models/         # 공통 모델
├── tests/              # 테스트 코드
│   ├── unit/          # 단위 테스트
│   ├── integration/   # 통합 테스트
│   └── e2e/           # E2E 테스트
├── docs/              # 문서
│   ├── README.md     # 이 파일
│   └── LLM_PIPELINE_ARCHITECTURE.md
├── pyproject.toml    # 프로젝트 설정
└── main_worker.py    # 워커 프로세스
```

### SOLID 원칙 적용

#### Single Responsibility Principle (SRP)
- 각 클래스는 하나의 책임만 가짐
- `NewsAnalyzer`: 뉴스 분석만 담당
- `KeywordExtractor`: 키워드 추출만 담당
- `CrawlerFactory`: 크롤러 생성만 담당

#### Open/Closed Principle (OCP)
- 인터페이스를 통한 확장 가능한 설계
- 새로운 크롤러 타입 추가 시 기존 코드 수정 없이 확장

#### Liskov Substitution Principle (LSP)
- 모든 크롤러는 `BaseCrawler` 인터페이스를 구현
- 구현체 간 교체 가능

#### Interface Segregation Principle (ISP)
- 필요한 기능만 포함하는 작은 인터페이스들
- `AnalysisService`, `CrawlingService` 등으로 분리

#### Dependency Inversion Principle (DIP)
- 고수준 모듈이 저수준 모듈에 의존하지 않음
- 의존성 주입을 통한 느슨한 결합

---

## ⚙️ 설치 및 설정

### 필수 요구사항
- Python 3.11+
- Poetry
- Google Cloud 계정 (Vertex AI 사용)

### 설치
```bash
# 저장소 클론
git clone <repository-url>
cd crawler_system

# 의존성 설치
poetry install

# 환경 변수 설정
cp .env.example .env
# .env 파일 편집하여 필요한 값 설정
```

### 환경 변수 설정
```bash
# Google Cloud 설정
export GOOGLE_APPLICATION_CREDENTIALS="path/to/service-account.json"
export GOOGLE_CLOUD_PROJECT="your-project-id"

# API 서버 설정
export API_HOST="0.0.0.0"
export API_PORT="8000"
export API_DEBUG="true"

# ChromaDB 설정
export CHROMA_PERSIST_DIRECTORY="./chroma_db"
```

---

## 🔌 API 사용법

### 서버 시작
```bash
# 개발 모드
poetry run python -m api.main

# 프로덕션 모드
poetry run uvicorn api.main:app --host 0.0.0.0 --port 8000
```

### API 문서
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### 주요 엔드포인트

#### LLM 분석 API
```bash
# 단일 뉴스 분석
POST /llm/analyze
{
  "title": "뉴스 제목",
  "content": "뉴스 본문",
  "outlet": "언론사명"
}

# 배치 분석
POST /llm/analyze/batch
{
  "news_items": [...],
  "enable_web_search": true,
  "max_concurrent": 3
}

# 헬스 체크
GET /llm/health
```

#### 통합 크롤링 + 분석
```bash
# URL 크롤링 + 분석
POST /crawl-and-analyze/url?url=https://example.com&enable_ai=true

# 네이버 뉴스 크롤링 + 분석
POST /crawl-and-analyze/naver-news?url=https://n.news.naver.com/...
```

### 사용 예시
```python
import requests

# 뉴스 분석
response = requests.post(
    "http://localhost:8000/llm/analyze",
    json={
        "title": "AI 정책 발표",
        "content": "정부가 AI 정책을 발표했다...",
        "outlet": "테스트뉴스"
    }
)

result = response.json()
print(f"카테고리: {result['category']['category']}")
print(f"감성: {result['sentiment']['sentiment']}")
print(f"키워드: {[kw['term'] for kw in result['keywords']]}")
```

---

## 🛠️ 개발 가이드

### 네이밍 컨벤션

#### 클래스명
- **PascalCase**: `NewsAnalyzer`, `KeywordExtractor`, `CrawlerFactory`
- **명확한 의미**: `LLMNewsAnalyzer` → `NewsAnalyzer`

#### 메서드명
- **snake_case**: `analyze_news()`, `extract_keywords()`, `crawl_content()`
- **동사 + 명사**: `get_analysis_result()`, `create_crawler()`

#### 변수명
- **snake_case**: `news_data`, `analysis_result`, `crawler_instance`
- **의미 명확**: `result` → `analysis_result`

#### 파일명
- **snake_case**: `news_analyzer.py`, `keyword_extractor.py`
- **도메인별 그룹화**: `domains/content_analysis/`

### 코드 구조 예시

#### 서비스 클래스
```python
class NewsAnalysisService:
    """뉴스 분석 서비스 - SRP 준수"""
    
    def __init__(self, analyzer: NewsAnalyzer, keyword_extractor: KeywordExtractor):
        self._analyzer = analyzer
        self._keyword_extractor = keyword_extractor
    
    async def analyze_news(self, news_data: NewsData) -> AnalysisResult:
        """뉴스 분석 실행"""
        # 분석 로직
        pass
```

#### 팩토리 클래스
```python
class CrawlerFactory:
    """크롤러 팩토리 - OCP 준수"""
    
    def create_crawler(self, crawler_type: CrawlerType) -> BaseCrawler:
        """크롤러 타입에 따른 구현체 생성"""
        if crawler_type == CrawlerType.NAVER_NEWS:
            return NaverNewsCrawler()
        elif crawler_type == CrawlerType.URL:
            return UrlCrawler()
        else:
            raise UnsupportedCrawlerTypeError(crawler_type)
```

### 의존성 주입
```python
# 설정 클래스
class AppConfig:
    def __init__(self):
        self.api_host = os.getenv("API_HOST", "0.0.0.0")
        self.api_port = int(os.getenv("API_PORT", "8000"))

# 서비스 컨테이너
class ServiceContainer:
    def __init__(self, config: AppConfig):
        self._config = config
        self._news_analyzer = NewsAnalyzer()
        self._crawler_factory = CrawlerFactory()
    
    def get_news_analyzer(self) -> NewsAnalyzer:
        return self._news_analyzer
```

---

## 🧪 테스트

### 테스트 구조
```
tests/
├── unit/              # 단위 테스트
│   ├── test_news_analyzer.py
│   ├── test_keyword_extractor.py
│   └── test_crawler_factory.py
├── integration/       # 통합 테스트
│   ├── test_api_endpoints.py
│   └── test_llm_workflow.py
├── e2e/              # E2E 테스트
│   └── test_full_workflow.py
├── fixtures/         # 테스트 픽스처
│   └── sample_news.py
└── conftest.py      # Pytest 설정
```

### 테스트 실행
```bash
# 모든 테스트
poetry run pytest

# 단위 테스트만
poetry run pytest tests/unit/

# 통합 테스트만
poetry run pytest tests/integration/

# 커버리지 포함
poetry run pytest --cov=domains --cov=api
```

### 테스트 예시
```python
import pytest
from domains.content_analysis import NewsAnalyzer

class TestNewsAnalyzer:
    """뉴스 분석기 테스트"""
    
    @pytest.fixture
    def news_analyzer(self):
        return NewsAnalyzer()
    
    @pytest.fixture
    def sample_news_data(self):
        return {
            "title": "테스트 뉴스",
            "content": "테스트 내용",
            "outlet": "테스트뉴스"
        }
    
    @pytest.mark.asyncio
    async def test_analyze_news_success(self, news_analyzer, sample_news_data):
        """뉴스 분석 성공 테스트"""
        result = await news_analyzer.analyze_crawled_news(sample_news_data)
        
        assert result.success is True
        assert result.result is not None
        assert "category" in result.result.final_result["data"]["analysis"]
```

---

## 🚀 배포

### Docker 배포
```dockerfile
FROM python:3.11-slim

WORKDIR /app

# 의존성 설치
COPY pyproject.toml poetry.lock ./
RUN pip install poetry && poetry install --no-dev

# 애플리케이션 복사
COPY . .

# 포트 노출
EXPOSE 8000

# 서버 실행
CMD ["poetry", "run", "uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Docker Compose
```yaml
version: '3.8'
services:
  api:
    build: .
    ports:
      - "8000:8000"
    environment:
      - GOOGLE_APPLICATION_CREDENTIALS=/app/credentials.json
      - GOOGLE_CLOUD_PROJECT=your-project-id
    volumes:
      - ./credentials.json:/app/credentials.json:ro
      - ./chroma_db:/app/chroma_db
```

### 프로덕션 설정
```bash
# 환경 변수
export API_DEBUG="false"
export API_HOST="0.0.0.0"
export API_PORT="8000"

# 서버 실행
poetry run uvicorn api.main:app \
  --host 0.0.0.0 \
  --port 8000 \
  --workers 4 \
  --log-level info
```

---

## 📊 모니터링

### 헬스 체크
```bash
# 서버 상태
curl http://localhost:8000/health

# LLM 서비스 상태
curl http://localhost:8000/llm/health
```

### 로깅
- **구조화된 로깅**: JSON 형식으로 로그 출력
- **로그 레벨**: DEBUG, INFO, WARNING, ERROR
- **성능 메트릭**: 응답 시간, 처리량, 오류율

### 성능 지표
- **평균 응답 시간**: 10-15초 (단일 분석)
- **처리량**: 초당 2-3개 요청
- **가용성**: 99.9% 목표

---

## 🔧 트러블슈팅

### 일반적인 문제

#### 1. 서버 시작 실패
```bash
# 의존성 확인
poetry install

# 환경 변수 확인
echo $GOOGLE_APPLICATION_CREDENTIALS
```

#### 2. ChromaDB 오류
```bash
# ChromaDB 재초기화
rm -rf ./chroma_db/
```

#### 3. Vertex AI 인증 오류
```bash
# 서비스 계정 확인
gcloud auth application-default print-access-token
```

---

## 📚 추가 리소스

- [FastAPI 공식 문서](https://fastapi.tiangolo.com/)
- [LangChain 문서](https://python.langchain.com/)
- [SOLID 원칙 가이드](https://en.wikipedia.org/wiki/SOLID)
- [Pytest 문서](https://docs.pytest.org/)

---

*문서 작성일: 2025년 1월 20일*  
*최종 업데이트: 2025년 1월 20일*  
*버전: 2.0.0*
