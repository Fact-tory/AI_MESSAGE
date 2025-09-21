#!/usr/bin/env python3
"""
API 엔드포인트 통합 테스트
API Endpoints Integration Tests

FastAPI 서버의 모든 엔드포인트를 테스트합니다.
"""

import pytest
import requests
import asyncio
from typing import Dict, Any
from datetime import datetime

# 테스트 설정
API_BASE_URL = "http://localhost:8000"
LLM_API_BASE_URL = f"{API_BASE_URL}/llm"

# 테스트 데이터
SAMPLE_NEWS_DATA = {
    "title": "정부, AI 일자리 대전환 정책 발표",
    "content": """정부가 인공지능(AI) 시대를 대비한 일자리 대전환 정책을 발표했다. 
    이번 정책은 AI 기술 발전에 따른 일자리 변화에 대응하기 위해 마련됐다.
    
    주요 내용으로는 AI 관련 교육 프로그램 확대, 재교육 지원 강화, 
    새로운 일자리 창출 방안 등이 포함되어 있다.
    
    정부 관계자는 "AI 기술 발전은 피할 수 없는 현실이며, 
    이를 기회로 삼아 일자리 질을 향상시켜야 한다"고 말했다.""",
    "url": "https://example.com/ai-policy",
    "published_at": "2025-01-20T10:30:00Z",
    "outlet": "테스트뉴스",
    "author": "테스트기자"
}

SAMPLE_BATCH_DATA = [
    {
        "title": "경제 성장률 상승",
        "content": "올해 경제 성장률이 전년 대비 상승했다는 발표가 나왔다.",
        "outlet": "경제뉴스"
    },
    {
        "title": "문화 축제 개최",
        "content": "지역 문화 축제가 성공적으로 개최되었다.",
        "outlet": "문화뉴스"
    }
]


class TestAPIServer:
    """API 서버 테스트 클래스"""
    
    @pytest.fixture(scope="class")
    def api_session(self):
        """API 세션 픽스처"""
        session = requests.Session()
        yield session
        session.close()
    
    def test_server_health(self, api_session):
        """서버 헬스 체크 테스트"""
        response = api_session.get(f"{API_BASE_URL}/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data
        assert "version" in data
    
    def test_root_endpoint(self, api_session):
        """루트 엔드포인트 테스트"""
        response = api_session.get(f"{API_BASE_URL}/")
        
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "version" in data
        assert "features" in data
        assert len(data["features"]) > 0


class TestLLMAnalysisAPI:
    """LLM 분석 API 테스트 클래스"""
    
    @pytest.fixture(scope="class")
    def api_session(self):
        """API 세션 픽스처"""
        session = requests.Session()
        yield session
        session.close()
    
    def test_llm_health(self, api_session):
        """LLM 분석 서비스 헬스 체크 테스트"""
        response = api_session.get(f"{LLM_API_BASE_URL}/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "models_available" in data
        assert "chromadb_status" in data
        assert "web_search_status" in data
    
    def test_news_analysis(self, api_session):
        """뉴스 분석 테스트"""
        response = api_session.post(
            f"{LLM_API_BASE_URL}/analyze",
            json=SAMPLE_NEWS_DATA,
            headers={"Content-Type": "application/json"}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # 기본 필드 확인
        assert data["success"] is True
        assert "analysis_id" in data
        assert "timestamp" in data
        assert "processing_time" in data
        
        # 분석 결과 확인
        if data.get("category"):
            assert "category" in data["category"]
            assert "confidence" in data["category"]
        
        if data.get("sentiment"):
            assert "sentiment" in data["sentiment"]
            assert "confidence" in data["sentiment"]
        
        if data.get("keywords"):
            assert isinstance(data["keywords"], list)
            for keyword in data["keywords"]:
                assert "term" in keyword
                assert "importance" in keyword
                assert "sentence" in keyword
    
    def test_batch_analysis(self, api_session):
        """배치 분석 테스트"""
        batch_request = {
            "news_items": SAMPLE_BATCH_DATA,
            "enable_web_search": True,
            "max_concurrent": 2
        }
        
        response = api_session.post(
            f"{LLM_API_BASE_URL}/analyze/batch",
            json=batch_request,
            headers={"Content-Type": "application/json"}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # 배치 결과 확인
        assert "batch_id" in data
        assert "total_items" in data
        assert "successful_items" in data
        assert "failed_items" in data
        assert "results" in data
        assert len(data["results"]) == len(SAMPLE_BATCH_DATA)
    
    def test_models_info(self, api_session):
        """모델 정보 조회 테스트"""
        response = api_session.get(f"{LLM_API_BASE_URL}/models")
        
        assert response.status_code == 200
        data = response.json()
        
        # 모델 정보 확인
        assert "primary_model" in data
        assert "secondary_model" in data
        assert "specialized_models" in data
        assert "features" in data
        
        # 기능 확인
        features = data["features"]
        assert "chromadb_enhancement" in features
        assert "web_search_enhancement" in features
        assert "batch_processing" in features
        assert "async_processing" in features
    
    def test_stats(self, api_session):
        """통계 조회 테스트"""
        response = api_session.get(f"{LLM_API_BASE_URL}/stats")
        
        assert response.status_code == 200
        data = response.json()
        
        # 통계 필드 확인
        assert "total_analyses" in data
        assert "successful_analyses" in data
        assert "failed_analyses" in data
        assert "average_processing_time" in data
        assert "categories_distribution" in data
        assert "sentiment_distribution" in data


class TestIntegratedCrawlingAnalysis:
    """통합 크롤링+분석 API 테스트 클래스"""
    
    @pytest.fixture(scope="class")
    def api_session(self):
        """API 세션 픽스처"""
        session = requests.Session()
        yield session
        session.close()
    
    def test_crawl_and_analyze_url(self, api_session):
        """URL 크롤링+분석 통합 테스트"""
        test_url = "https://example.com/test-news"
        
        response = api_session.post(
            f"{API_BASE_URL}/crawl-and-analyze/url",
            params={"url": test_url, "enable_ai": True}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # 통합 결과 확인
        assert "success" in data
        assert "crawl_result" in data
        assert "analysis_result" in data
        assert "integrated" in data
    
    def test_crawl_and_analyze_naver_news(self, api_session):
        """네이버 뉴스 크롤링+분석 통합 테스트"""
        test_url = "https://n.news.naver.com/article/123/456789"
        
        response = api_session.post(
            f"{API_BASE_URL}/crawl-and-analyze/naver-news",
            params={"url": test_url}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # 통합 결과 확인
        assert "success" in data
        assert "crawl_result" in data
        assert "analysis_result" in data
        assert "integrated" in data


class TestErrorHandling:
    """오류 처리 테스트 클래스"""
    
    @pytest.fixture(scope="class")
    def api_session(self):
        """API 세션 픽스처"""
        session = requests.Session()
        yield session
        session.close()
    
    def test_invalid_news_data(self, api_session):
        """잘못된 뉴스 데이터 테스트"""
        invalid_data = {
            "title": "",  # 빈 제목
            "content": "짧음"  # 너무 짧은 내용
        }
        
        response = api_session.post(
            f"{LLM_API_BASE_URL}/analyze",
            json=invalid_data,
            headers={"Content-Type": "application/json"}
        )
        
        # 422 Unprocessable Entity 예상
        assert response.status_code == 422
    
    def test_missing_required_fields(self, api_session):
        """필수 필드 누락 테스트"""
        incomplete_data = {
            "title": "제목만 있음"
            # content 필드 누락
        }
        
        response = api_session.post(
            f"{LLM_API_BASE_URL}/analyze",
            json=incomplete_data,
            headers={"Content-Type": "application/json"}
        )
        
        # 422 Unprocessable Entity 예상
        assert response.status_code == 422
    
    def test_invalid_batch_request(self, api_session):
        """잘못된 배치 요청 테스트"""
        invalid_batch = {
            "news_items": [],  # 빈 목록
            "max_concurrent": 0  # 잘못된 값
        }
        
        response = api_session.post(
            f"{LLM_API_BASE_URL}/analyze/batch",
            json=invalid_batch,
            headers={"Content-Type": "application/json"}
        )
        
        # 422 Unprocessable Entity 예상
        assert response.status_code == 422


# 테스트 실행을 위한 메인 함수
def main():
    """테스트 실행 메인 함수"""
    print("🧪 API 엔드포인트 통합 테스트")
    print("서버가 실행 중인지 확인하세요: http://localhost:8000")
    print()
    
    # pytest 실행
    pytest.main([__file__, "-v", "--tb=short"])


if __name__ == "__main__":
    main()
