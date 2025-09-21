"""
네이버 언론사별 기사 크롤러 - 원본 코드 DDD 통합
Naver Media Crawler by Office and Category
"""

import asyncio
import logging
import random
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Any

# 공통 인터페이스 import
sys.path.append(str(Path(__file__).parent.parent.parent))
from shared.interfaces.crawler_interface import ICrawler, IContentExtractor, \
    IBrowserManager, CrawlRequest, CrawlResult

logger = logging.getLogger(__name__)


class NaverMediaExtractor(IContentExtractor):
    """네이버 언론사 기사 추출기 - 원본 ArticleExtractor 로직"""

    def __init__(self, request_config: Dict[str, Any]):
        self.request_config = request_config

    async def extract(self, html: str, url: str) -> Dict[str, Any]:
        """개별 기사 페이지에서 상세 데이터를 추출"""
        try:
            from bs4 import BeautifulSoup
            import html as html_util
            import re

            soup = BeautifulSoup(html, 'html.parser')

            # 제목 추출
            title = await self._extract_title(soup)

            # 본문 추출 (include_content 옵션 확인)
            content = "No content"
            if self.request_config.get('include_content', True):
                content = await self._extract_content(soup)

            # 필수 데이터 검증
            if not title or not content:
                logger.warning(f"필수 데이터(제목/본문)가 없어 추출을 중단합니다: {url}")
                return {'error': 'Missing required data', 'url': url}

            # 추가 메타데이터 추출
            author_name = await self._extract_author_name(soup)
            published_at = await self._extract_published_date(soup)
            media_name = await self._extract_media_name(soup)

            # URL에서 메타데이터 추출
            office_id, article_id = self._extract_metadata_from_url(url)

            return {
                'url': url,
                'title': title,
                'content': content,
                'author_name': author_name,
                'published_at': published_at,
                'crawled_at': datetime.now(timezone.utc).isoformat(),
                # 크롤링 시점 추가
                'metadata': {
                    'office_id': office_id or self.request_config.get(
                        'office_id'),
                    'category_id': self.request_config.get('category_id',
                                                           '000'),
                    'article_id': article_id,
                    'source_url': url,
                    'additional_data': {"mediaName": media_name or ""}
                },
                'type': 'naver_media_article',
                'content_length': len(content)
            }

        except Exception as e:
            logger.error(f"기사 상세 데이터 추출 실패: {url}, 오류: {e}")
            return {'error': str(e), 'url': url}

    async def _extract_title(self, soup) -> Optional[str]:
        """제목 추출 - 원본 로직"""
        selectors = [".media_end_head_headline span",
                     ".media_end_head_headline", "#title_area span", "h1", "h2"]
        for selector in selectors:
            elements = soup.select(selector)
            for elem in elements:
                title = elem.get_text().strip()
                if title:
                    return self._clean_text(title)

        # 페이지 타이틀 사용
        title_tag = soup.find('title')
        return self._clean_text(title_tag.get_text()) if title_tag else ""

    async def _extract_content(self, soup) -> Optional[str]:
        """본문 추출 - 원본 로직"""
        selectors = ["#dic_area", ".go_trans._article_content",
                     "._article_content", ".newsct_article"]
        for selector in selectors:
            elem = soup.select_one(selector)
            if elem:
                # HTML 태그 보존을 위해 inner_html 사용하지만 텍스트로 변환
                content = elem.get_text().strip()
                if content:
                    return self._clean_text(content)

        logger.warning("본문 내용을 찾을 수 없습니다")
        return "No content found"

    async def _extract_author_name(self, soup) -> Optional[str]:
        """기자명 추출 - 원본 로직"""
        selectors = [
            ".media_end_head_journalist .media_end_head_journalist_name",
            ".newsct_body .byline_s",
            ".byline .byline_p",
            ".reporter",
        ]
        authors = []
        for selector in selectors:
            elements = soup.select(selector)
            for elem in elements:
                author_text = elem.get_text().strip()
                if author_text:
                    clean_author = self._clean_author_name(author_text)
                    if clean_author and clean_author not in authors:
                        authors.append(clean_author)

        return ", ".join(sorted(list(set(authors)))) if authors else None

    async def _extract_media_name(self, soup) -> Optional[str]:
        """언론사명 추출 - 원본 로직"""
        selectors = [
            ".media_end_head_top_logo .media_end_head_top_logo_img",
            ".media_end_head_top_logo img"
        ]
        for selector in selectors:
            elem = soup.select_one(selector)
            if elem:
                for attr in ["alt", "title"]:
                    media_name = elem.get(attr)
                    if media_name and media_name.strip():
                        return self._clean_text(media_name, basic=True)
        return None

    async def _extract_published_date(self, soup) -> Optional[str]:
        """발행일 추출 - ISO 8601 포맷으로 반환"""
        elem = soup.select_one("._ARTICLE_DATE_TIME")
        if elem:
            date_str = elem.get("data-date-time")
            if date_str:
                try:
                    # datetime 객체로 파싱 후 ISO 8601 형식으로 반환
                    dt = datetime.strptime(date_str,
                                           "%Y-%m-%d %H:%M:%S").replace(
                        tzinfo=timezone.utc)
                    return dt.isoformat()
                except ValueError:
                    pass

        # 현재 시간을 ISO 8601 형식으로 반환
        return datetime.now(timezone.utc).isoformat()

    def _extract_metadata_from_url(self, url: str) -> tuple:
        """URL에서 메타데이터(언론사ID, 기사ID) 추출 - 원본 로직"""
        office_id, article_id = None, None
        try:
            if "/article/" in url:
                parts = url.split("/article/")[1].split("?")[0].split("/")
                if len(parts) >= 2:
                    office_id, article_id = parts[0], parts[1]
        except Exception as e:
            logger.debug(f"URL에서 메타데이터 추출 실패: {e}")
        return office_id, article_id

    def _clean_text(self, text: str, basic: bool = False) -> str:
        """HTML 엔티티 처리 및 공백 정리를 포함한 텍스트 정제 - 원본 로직"""
        if not text or not text.strip():
            return ""

        import html as html_util
        import re

        cleaned = html_util.unescape(text)
        cleaned = re.sub(r'<[^>]+>', '', cleaned)  # HTML 태그 제거
        cleaned = cleaned.replace("\\n", " ").replace("\\t", " ")
        cleaned = re.sub(r'\\s+', ' ', cleaned).strip()
        # 추가: 이중 따옴표를 이스케이프 처리
        cleaned = cleaned.replace('"', '')
        cleaned = cleaned.replace('\\\\', '')
        return cleaned

    def _clean_author_name(self, text: str) -> Optional[str]:
        """기자 이름에서 불필요한 정보 제거 - 원본 로직"""
        if not text:
            return None

        import re

        cleaned = re.sub(r'[\\w\\.-]+@[\\w\\.-]+\\.\\w+', '', text)  # 이메일 제거
        cleaned = cleaned.replace("기자", "").strip()
        if len(cleaned) < 2 or not cleaned:
            return None
        return cleaned


class NaverURLDiscoverer:
    """네이버 언론사 페이지에서 기사 URL 목록을 수집 - 원본 URLDiscoverer 로직"""

    def __init__(self, browser_manager: IBrowserManager,
            request_config: Dict[str, Any]):
        self.browser_manager = browser_manager
        self.request_config = request_config

    async def discover(self) -> List[str]:
        """기사 URL 수집 실행 - 원본 로직"""
        if not hasattr(self.browser_manager,
                       'browser') or not self.browser_manager.browser:
            await self.browser_manager.start()

        context = await self.browser_manager.browser.new_context()
        page = await context.new_page()

        try:
            media_page_url = self._build_naver_media_url()
            await page.goto(media_page_url, timeout=20000)
            await page.wait_for_selector("body", timeout=15000)

            discovered_urls = set()
            scroll_attempts = 0
            import os
            max_articles = self.request_config.get('max_articles', 
                int(os.getenv('NAVER_MAX_ARTICLES', '10')))
            max_scroll_attempts = self.request_config.get('max_scroll_attempts',
                int(os.getenv('NAVER_MAX_SCROLL_ATTEMPTS', '5')))

            while len(
                    discovered_urls) < max_articles and scroll_attempts < max_scroll_attempts:
                current_urls = await self._extract_current_page_urls(page)

                before_size = len(discovered_urls)
                discovered_urls.update(current_urls)
                after_size = len(discovered_urls)

                logger.info(
                    f"URL 수집 중... 발견: {after_size} / 목표: {max_articles}")

                if after_size >= max_articles:
                    break

                has_new_content = await self._perform_infinite_scroll(page,
                                                                      scroll_attempts)
                if not has_new_content and after_size == before_size:
                    logger.info("더 이상 새로운 기사가 없어 URL 수집을 중단합니다.")
                    break

                scroll_attempts += 1
                import os
                delay_min = int(os.getenv('NAVER_SCROLL_DELAY_MIN', '1500'))
                delay_max = int(os.getenv('NAVER_SCROLL_DELAY_MAX', '3000'))
                await self._random_delay(delay_min, delay_max)

            return list(discovered_urls)[:max_articles]

        finally:
            await page.close()
            await context.close()

    def _build_naver_media_url(self) -> str:
        """네이버 언론사 페이지 URL 생성 - 원본 로직"""
        office_id = self.request_config.get('office_id')
        category_id = self.request_config.get('category_id', '000')
        return f"https://media.naver.com/press/{office_id}?sid={category_id}"

    async def _extract_current_page_urls(self, page) -> List[str]:
        """현재 페이지에서 유효한 기사 URL들을 추출 - 원본 로직"""
        try:
            # Playwright locator 사용
            links = await page.locator(
                "a[href*='n.news.naver.com/article/']").all()
            urls = []
            for link in links:
                href = await link.get_attribute("href")
                if href:
                    urls.append(href)

            clean_urls = [self._clean_article_url(url) for url in urls if url]
            return [url for url in clean_urls if url]

        except Exception as e:
            logger.warning(f"URL 추출 중 오류 발생: {e}")
            return []

    def _clean_article_url(self, url: str) -> Optional[str]:
        """URL에서 불필요한 파라미터를 제거하고 유효성을 검사 - 원본 로직"""
        if "/comment" in url or "/reaction" in url or "/reply" in url or "?tabFocusDisabled=true" in url:
            return None

        # 쿼리 파라미터 제거
        cleaned_url = url.split("?")[0]
        if "n.news.naver.com/article/" in cleaned_url:
            return cleaned_url
        return None

    async def _perform_infinite_scroll(self, page, attempt: int) -> bool:
        """무한 스크롤 수행 - 원본 로직"""
        try:
            before_count = await page.locator(
                "a[href*='n.news.naver.com/article/']").count()
            await page.evaluate(
                "window.scrollTo(0, document.body.scrollHeight)")
            wait_timeout = min(3000 + (attempt * 500), 10000)
            await self._random_delay(wait_timeout, wait_timeout + 1000)
            after_count = await page.locator(
                "a[href*='n.news.naver.com/article/']").count()
            logger.debug(
                f"스크롤 시도 {attempt}: 이전 {before_count}개, 이후 {after_count}개")
            return after_count > before_count
        except Exception as e:
            logger.warning(f"무한 스크롤 실패: {e}")
            return False

    async def _random_delay(self, min_ms: int, max_ms: int):
        """지능형 차단 방지를 위한 랜덤 딜레이 - 원본 로직"""
        delay = random.randint(min_ms, max_ms) / 1000.0
        await asyncio.sleep(delay)


class NaverMediaCrawler(ICrawler):
    """네이버 언론사별 기사 크롤러 - 원본 오케스트레이터 로직 통합"""

    def __init__(self, browser_manager: IBrowserManager):
        self.browser_manager = browser_manager

    async def validate_request(self, request: CrawlRequest) -> bool:
        """요청 검증"""
        options = request.options or {}
        return options.get('office_id') is not None

    async def crawl(self, request: CrawlRequest) -> CrawlResult:
        """네이버 언론사 크롤링 실행 - 원본 오케스트레이터 로직"""
        if not await self.validate_request(request):
            return CrawlResult(
                success=False,
                url=request.url,
                error="office_id가 필요합니다"
            )

        try:
            options = request.options
            start_time = time.time()

            # 1. URL 수집
            logger.info(
                f"기사 URL 수집 시작: {options.get('office_id')}/{options.get('category_id', '000')}")

            discoverer = NaverURLDiscoverer(self.browser_manager, options)
            article_urls = await discoverer.discover()

            if not article_urls:
                logger.warning("수집된 기사 URL이 없습니다.")
                return CrawlResult(
                    success=True,
                    url="",
                    data={
                        'articles': [],
                        'total_count': 0,
                        'message': '수집할 기사가 없습니다'
                    }
                )

            logger.info(f"{len(article_urls)}개 URL 발견")

            # 2. 기사 상세 데이터 추출 (병렬 처리)
            extractor = NaverMediaExtractor(options)

            # 각 URL에 대해 페이지 로딩 후 추출
            articles = []
            success_count = 0
            fail_count = 0

            for i, url in enumerate(article_urls, 1):
                try:
                    # 네이버 차단 방지 랜덤 딜레이
                    import os
                    delay_min = float(os.getenv('NAVER_ARTICLE_DELAY_MIN', '500')) / 1000.0
                    delay_max = float(os.getenv('NAVER_ARTICLE_DELAY_MAX', '1500')) / 1000.0
                    await asyncio.sleep(random.uniform(delay_min, delay_max))

                    # 페이지 콘텐츠 가져오기
                    page_result = await self.browser_manager.get_page_content(
                        url)

                    if page_result.get('success'):
                        # 추출 실행
                        article_data = await extractor.extract(
                            page_result['content'], url)

                        if 'error' not in article_data:
                            articles.append(article_data)
                            success_count += 1
                            logger.info(
                                f"기사 추출 성공 [{i}/{len(article_urls)}]: {article_data.get('title', '')[:30]}...")
                        else:
                            fail_count += 1
                            logger.warning(
                                f"기사 추출 실패 [{i}/{len(article_urls)}]: {article_data['error']}")
                    else:
                        fail_count += 1
                        logger.warning(
                            f"페이지 로딩 실패 [{i}/{len(article_urls)}]: {page_result.get('error', 'Unknown')}")

                except Exception as e:
                    fail_count += 1
                    logger.error(f"기사 처리 실패 [{i}/{len(article_urls)}]: {e}")

            duration = time.time() - start_time
            logger.info(
                f"크롤링 완료: 최종 {len(articles)}개 기사 수집 (소요시간: {duration:.2f}초)")

            return CrawlResult(
                success=True,
                url="",
                data={
                    'articles': articles,
                    'total_count': len(articles),
                    'success_count': success_count,
                    'fail_count': fail_count,
                    'duration': duration,
                    'office_id': options.get('office_id'),
                    'category_id': options.get('category_id', '000')
                }
            )

        except Exception as e:
            logger.error(f"크롤링 오케스트레이션 실패: {e}")
            return CrawlResult(
                success=False,
                url=request.url,
                error=str(e)
            )
