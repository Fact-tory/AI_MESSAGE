"""
뉴스 도메인 구현체들
News Domain Implementations

뉴스 도메인 인터페이스들의 실제 구현
"""

import logging
import re
import html as html_util
import asyncio
from typing import Dict, List, Any, Optional
from datetime import datetime
from bs4 import BeautifulSoup

from .contracts import INewsCrawler, INewsAnalyzer
from .domain import (
    NewsArticle,
    NewsCrawlRequest,
    NewsCrawlResult,
    NewsAnalysisRequest,
    NewsAnalysisResult,
    NewsKeyword,
    NewsSentiment
)
from .config import get_news_domain_config

logger = logging.getLogger(__name__)


class NaverNewsCrawler(INewsCrawler):
    """네이버 뉴스 크롤러 구현체"""

    def __init__(self, browser_manager=None):
        self.browser_manager = browser_manager
        self.config = get_news_domain_config()

    async def crawl(self, request: NewsCrawlRequest) -> NewsCrawlResult:
        """뉴스 크롤링 실행"""

        start_time = datetime.now()

        try:
            if not await self.validate_url(request["url"]):
                return {
                    "success": False,
                    "request": request,
                    "articles": [],
                    "total_found": 0,
                    "total_crawled": 0,
                    "processing_time": 0.0,
                    "error": "지원하지 않는 URL입니다"
                }

            # 브라우저 페이지 가져오기
            if not self.browser_manager:
                return {
                    "success": False,
                    "request": request,
                    "articles": [],
                    "total_found": 0,
                    "total_crawled": 0,
                    "processing_time": 0.0,
                    "error": "브라우저 매니저가 설정되지 않았습니다"
                }

            page = await self.browser_manager.get_page()

            try:
                # 페이지 이동
                await page.goto(request["url"], timeout=self.config.crawler.browser_timeout)
                await page.wait_for_load_state("domcontentloaded")

                # HTML 컨텐츠 추출
                html_content = await page.content()

                # 기사 파싱
                article = await self._parse_article(html_content, request["url"])

                if article:
                    articles = [article]
                    success = True
                    error = None
                else:
                    articles = []
                    success = False
                    error = "기사 파싱 실패"

                processing_time = (datetime.now() - start_time).total_seconds()

                return {
                    "success": success,
                    "request": request,
                    "articles": articles,
                    "total_found": len(articles),
                    "total_crawled": len(articles),
                    "processing_time": processing_time,
                    "error": error
                }

            finally:
                await page.close()

        except Exception as e:
            logger.error(f"네이버 뉴스 크롤링 실패: {request['url']} - {e}")

            processing_time = (datetime.now() - start_time).total_seconds()

            return {
                "success": False,
                "request": request,
                "articles": [],
                "total_found": 0,
                "total_crawled": 0,
                "processing_time": processing_time,
                "error": str(e)
            }

    async def validate_url(self, url: str) -> bool:
        """URL 유효성 검증"""
        supported_domains = self.get_supported_domains()
        return any(domain in url for domain in supported_domains)

    def get_supported_domains(self) -> List[str]:
        """지원하는 도메인 목록"""
        # config에서 지원하는 도메인을 가져오되, 없으면 기본값 사용
        if hasattr(self.config.crawler, 'supported_domains'):
            return self.config.crawler.supported_domains
        else:
            return [
                "news.naver.com",
                "n.news.naver.com",
                "search.naver.com",
                "news.daum.net",
                "news.kakao.com"
            ]

    async def _parse_article(self, html_content: str, url: str) -> Optional[NewsArticle]:
        """HTML에서 뉴스 기사 정보 추출"""

        try:
            soup = BeautifulSoup(html_content, 'html.parser')

            # 제목 추출
            title = self._extract_title(soup)
            if not title:
                logger.warning(f"제목을 찾을 수 없습니다: {url}")
                return None

            # 내용 추출
            content = self._extract_content(soup)
            if not content:
                logger.warning(f"내용을 찾을 수 없습니다: {url}")
                return None

            # 메타데이터 추출
            outlet = self._extract_outlet(soup)
            author = self._extract_author(soup)
            published_at = self._extract_published_date(soup)
            category = self._extract_category(soup)

            article: NewsArticle = {
                "title": title,
                "content": content,
                "url": url,
                "outlet": outlet,
                "author": author,
                "published_at": published_at,
                "category": category,
                "crawled_at": datetime.now(),
                "source_type": "naver_news"
            }

            return article

        except Exception as e:
            logger.error(f"기사 파싱 실패: {url} - {e}")
            return None

    def _extract_title(self, soup: BeautifulSoup) -> Optional[str]:
        """제목 추출"""

        selectors = [
            '#title_area span',
            '.media_end_head_headline',
            '.end_tit',
            'h1',
            '.article_title',
            '.news_title'
        ]

        for selector in selectors:
            element = soup.select_one(selector)
            if element and element.get_text(strip=True):
                return html_util.unescape(element.get_text(strip=True))

        return None

    def _extract_content(self, soup: BeautifulSoup) -> Optional[str]:
        """내용 추출"""

        selectors = [
            '#dic_area',
            '.go_trans._article_content',
            '.news_article .article_body',
            '.article_body',
            '.news_end_body_container'
        ]

        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                # 스크립트와 스타일 태그 제거
                for script in element(["script", "style"]):
                    script.decompose()

                # 텍스트 추출 및 정리
                content = element.get_text(separator='\n', strip=True)
                content = re.sub(r'\n+', '\n', content)
                content = html_util.unescape(content)

                if len(content) > 50:  # 최소 길이 확인
                    return content

        return None

    def _extract_outlet(self, soup: BeautifulSoup) -> Optional[str]:
        """언론사 추출"""

        selectors = [
            '.media_end_head_top_logo img',
            '.press_logo img',
            '.news_outlet',
            '[data-press-name]'
        ]

        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                # alt 속성 또는 데이터 속성에서 추출
                outlet = (element.get('alt') or
                         element.get('data-press-name') or
                         element.get_text(strip=True))
                if outlet:
                    return outlet.strip()

        return None

    def _extract_author(self, soup: BeautifulSoup) -> Optional[str]:
        """기자 이름 추출"""

        selectors = [
            '.media_end_head_journalist .name',
            '.byline_p',
            '.reporter',
            '.name'
        ]

        for selector in selectors:
            element = soup.select_one(selector)
            if element and element.get_text(strip=True):
                author = element.get_text(strip=True)
                # "기자" 제거
                author = re.sub(r'\s*기자\s*$', '', author)
                if author:
                    return author

        return None

    def _extract_published_date(self, soup: BeautifulSoup) -> Optional[datetime]:
        """발행일 추출"""

        selectors = [
            '.media_end_head_info_datestamp_time',
            '.article_date',
            '.date_time',
            'time'
        ]

        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                date_text = element.get('datetime') or element.get_text(strip=True)
                if date_text:
                    try:
                        # 다양한 날짜 형식 파싱 시도
                        import dateutil.parser
                        return dateutil.parser.parse(date_text)
                    except:
                        continue

        return None

    def _extract_category(self, soup: BeautifulSoup) -> Optional[str]:
        """카테고리 추출"""

        selectors = [
            '.media_end_categorize_item',
            '.article_category',
            '.category'
        ]

        for selector in selectors:
            element = soup.select_one(selector)
            if element and element.get_text(strip=True):
                return element.get_text(strip=True)

        return None


class NaverMediaCrawler(NaverNewsCrawler):
    """네이버 미디어 크롤러 구현체 - 네이버 뉴스 크롤러 상속"""

    def get_supported_domains(self) -> List[str]:
        """미디어 크롤러가 지원하는 도메인"""
        return ["news.daum.net", "news.kakao.com"]

    async def _parse_article(self, html_content: str, url: str) -> Optional[NewsArticle]:
        """미디어 사이트별 파싱 로직"""

        if "daum.net" in url:
            return await self._parse_daum_article(html_content, url)
        elif "kakao.com" in url:
            return await self._parse_kakao_article(html_content, url)
        else:
            # 기본 네이버 파싱 사용
            return await super()._parse_article(html_content, url)

    async def _parse_daum_article(self, html_content: str, url: str) -> Optional[NewsArticle]:
        """다음 뉴스 파싱"""
        # 다음 뉴스 특화 파싱 로직 구현
        return await super()._parse_article(html_content, url)

    async def _parse_kakao_article(self, html_content: str, url: str) -> Optional[NewsArticle]:
        """카카오 뉴스 파싱"""
        # 카카오 뉴스 특화 파싱 로직 구현
        return await super()._parse_article(html_content, url)


class MockNewsAnalyzer(INewsAnalyzer):
    """Mock 뉴스 분석기 - 테스트 및 개발용"""

    async def analyze(self, request: NewsAnalysisRequest) -> NewsAnalysisResult:
        """Mock 분석 실행"""

        start_time = datetime.now()

        try:
            article = request["article"]
            analysis_types = request["analysis_types"]

            result: NewsAnalysisResult = {
                "success": True,
                "article_id": f"mock_{hash(article['url'])}",
                "category": None,
                "sentiment": None,
                "keywords": None,
                "summary": None,
                "bias_analysis": None,
                "analyzed_at": datetime.now(),
                "processing_time": 0.0,
                "model_used": "mock_model",
                "error": None
            }

            # Mock 분석 결과 생성
            if "category" in analysis_types:
                result["category"] = "테스트"

            if "sentiment" in analysis_types:
                result["sentiment"] = {
                    "label": "NEUTRAL",
                    "score": 0.5,
                    "confidence": 0.8
                }

            if "keywords" in analysis_types:
                keywords: List[NewsKeyword] = [
                    {
                        "term": "테스트",
                        "importance": 0.9,
                        "type": "entity",
                        "context": "테스트 컨텍스트"
                    },
                    {
                        "term": "뉴스",
                        "importance": 0.7,
                        "type": "concept",
                        "context": "뉴스 관련"
                    }
                ]
                result["keywords"] = keywords

            # 처리 시간 계산
            result["processing_time"] = (datetime.now() - start_time).total_seconds()

            logger.info(f"Mock 분석 완료: {article['title']}")
            return result

        except Exception as e:
            logger.error(f"Mock 분석 실패: {e}")

            return {
                "success": False,
                "article_id": "",
                "category": None,
                "sentiment": None,
                "keywords": None,
                "summary": None,
                "bias_analysis": None,
                "analyzed_at": datetime.now(),
                "processing_time": (datetime.now() - start_time).total_seconds(),
                "model_used": "mock_model",
                "error": str(e)
            }

    async def analyze_batch(self, requests: List[NewsAnalysisRequest]) -> List[NewsAnalysisResult]:
        """배치 분석 - 각각을 개별적으로 분석"""

        results = []
        for request in requests:
            result = await self.analyze(request)
            results.append(result)

        return results

    def get_supported_analysis_types(self) -> List[str]:
        """지원하는 분석 타입들"""
        return ["category", "sentiment", "keywords", "summary", "bias"]