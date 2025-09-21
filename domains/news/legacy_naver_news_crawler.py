"""
네이버 뉴스 크롤러 도메인 - DDD + SOLID 원칙 적용
Naver News Crawler Domain
"""

import logging
import re
import html as html_util
from pathlib import Path
from typing import Dict, List, Any
from bs4 import BeautifulSoup

from shared.interfaces.crawler_interface import (
    ICrawler,
    IContentExtractor,
    IBrowserManager,
    CrawlRequest,
    CrawlResult
)

logger = logging.getLogger(__name__)


class NaverNewsExtractor(IContentExtractor):
    """네이버 뉴스 콘텐츠 추출기 - Single Responsibility Principle"""

    async def extract(self, html: str, url: str) -> Dict[str, Any]:
        """네이버 뉴스에서 기사 정보 추출"""
        try:
            from bs4 import BeautifulSoup
            import html as html_util
            import re

            soup = BeautifulSoup(html, 'html.parser')

            # 네이버 뉴스 특화 추출 로직
            title = self._extract_title(soup)
            content = self._extract_content(soup)
            press = self._extract_press(soup)
            reporter = self._extract_reporter(soup)
            date = self._extract_date(soup)

            # 메타데이터 추가 추출
            office_id, article_id = self._extract_metadata_from_url(url)

            return {
                'title': title,
                'content': content,
                'press': press,
                'reporter': reporter,
                'date': date,
                'url': url,
                'type': 'naver_news',
                'content_length': len(content) if content else 0,
                'office_id': office_id,
                'article_id': article_id
            }

        except Exception as e:
            return {'error': str(e), 'url': url}

    def _extract_title(self, soup) -> str:
        """제목 추출"""
        selectors = [
            '.media_end_head_headline span',
            '.media_end_head_headline',
            '#title_area span',
            'h1',
            'h2'
        ]
        for selector in selectors:
            elem = soup.select_one(selector)
            if elem:
                title = elem.get_text().strip()
                if title:
                    return self._clean_text(title)
        return ""

    def _extract_content(self, soup) -> str:
        """본문 추출"""
        selectors = [
            '#dic_area',
            '.go_trans._article_content',
            '._article_content',
            '.newsct_article',
            '.article_body'
        ]
        for selector in selectors:
            elem = soup.select_one(selector)
            if elem:
                # HTML 태그 제거하고 텍스트만 추출
                content = elem.get_text().strip()
                if content:
                    return self._clean_text(content)
        return ""

    def _extract_press(self, soup) -> str:
        """언론사 추출"""
        selectors = [
            '.media_end_head_top_logo .media_end_head_top_logo_img',
            '.media_end_head_top_logo img',
            '.press_logo img'
        ]
        for selector in selectors:
            elem = soup.select_one(selector)
            if elem:
                for attr in ['alt', 'title']:
                    press = elem.get(attr, '').strip()
                    if press:
                        return self._clean_text(press, basic=True)
        return ""

    def _extract_reporter(self, soup) -> str:
        """기자 추출"""
        selectors = [
            '.media_end_head_journalist .media_end_head_journalist_name',
            '.newsct_body .byline_s',
            '.byline .byline_p',
            '.reporter',
            '.media_end_head_journalist_name',
            '.byline'
        ]
        authors = []
        for selector in selectors:
            elems = soup.select(selector)
            for elem in elems:
                text = elem.get_text().strip()
                if text:
                    clean_author = self._clean_author_name(text)
                    if clean_author and clean_author not in authors:
                        authors.append(clean_author)
        return ', '.join(authors) if authors else ""

    def _extract_date(self, soup) -> str:
        """날짜 추출"""
        # data-date-time 속성에서 추출 시도
        date_elem = soup.select_one('._ARTICLE_DATE_TIME')
        if date_elem:
            date_str = date_elem.get('data-date-time')
            if date_str:
                return date_str

        # 텍스트에서 추출
        selectors = [
            '.media_end_head_info_datestamp_time',
            '.article_date'
        ]
        for selector in selectors:
            elem = soup.select_one(selector)
            if elem:
                return elem.get_text().strip()
        return ""

    def _extract_metadata_from_url(self, url: str) -> tuple:
        """URL에서 언론사ID, 기사ID 추출"""
        office_id, article_id = None, None
        try:
            if "/article/" in url:
                parts = url.split("/article/")[1].split("?")[0].split("/")
                if len(parts) >= 2:
                    office_id, article_id = parts[0], parts[1]
        except Exception:
            pass
        return office_id, article_id

    def _clean_text(self, text: str, basic: bool = False) -> str:
        """HTML 엔티티 처리 및 공백 정리를 포함한 텍스트 정제"""
        if not text or not text.strip():
            return ""

        import html as html_util
        import re

        cleaned = html_util.unescape(text)
        cleaned = re.sub(r'<[^>]+>', '', cleaned)  # HTML 태그 제거
        cleaned = cleaned.replace("\n", " ").replace("\t", " ")
        cleaned = re.sub(r'\s+', ' ', cleaned).strip()
        # 특수 문자 정리
        cleaned = cleaned.replace('"', '').replace('\\', '')
        return cleaned

    def _clean_author_name(self, text: str) -> str:
        """기자 이름에서 불필요한 정보 제거"""
        if not text:
            return ""

        import re

        # 이메일 제거
        cleaned = re.sub(r'[\w\.-]+@[\w\.-]+\.\w+', '', text)
        # "기자" 제거
        cleaned = cleaned.replace("기자", "").strip()
        if len(cleaned) < 2 or not cleaned:
            return ""
        return cleaned


class NaverNewsCrawler(ICrawler):
    """네이버 뉴스 크롤러 - Dependency Inversion Principle"""

    def __init__(self, browser_manager: IBrowserManager,
            content_extractor: IContentExtractor):
        self.browser_manager = browser_manager
        self.content_extractor = content_extractor

    async def validate_request(self, request: CrawlRequest) -> bool:
        """네이버 뉴스 URL 검증"""
        url = request.url
        naver_domains = ['news.naver.com', 'n.news.naver.com',
                         'search.naver.com']
        return any(domain in url for domain in naver_domains)

    async def crawl(self, request: CrawlRequest) -> CrawlResult:
        """네이버 뉴스 크롤링 실행"""
        if not await self.validate_request(request):
            return CrawlResult(
                success=False,
                url=request.url,
                error="Invalid Naver news URL",
                            )

        try:
            # 1. 페이지 콘텐츠 가져오기
            page_result = await self.browser_manager.get_page_content(
                request.url)

            if not page_result.get('success'):
                return CrawlResult(
                    success=False,
                    url=request.url,
                    error=page_result.get('error', 'Failed to load page'),
                                    )

            # 2. 콘텐츠 추출
            extracted_data = await self.content_extractor.extract(
                page_result['content'],
                request.url
            )

            if 'error' in extracted_data:
                return CrawlResult(
                    success=False,
                    url=request.url,
                    error=extracted_data['error'],
                                    )

            return CrawlResult(
                success=True,
                url=request.url,
                data=extracted_data,
                            )

        except Exception as e:
            return CrawlResult(
                success=False,
                url=request.url,
                error=str(e),
                            )


class NaverSearchCrawler(ICrawler):
    """네이버 뉴스 검색 크롤러 - Open/Closed Principle"""

    def __init__(self, browser_manager: IBrowserManager):
        self.browser_manager = browser_manager

    async def validate_request(self, request: CrawlRequest) -> bool:
        """검색 요청 검증"""
        return request.options and 'keyword' in request.options

    async def crawl(self, request: CrawlRequest) -> CrawlResult:
        """네이버 뉴스 검색 실행"""
        if not await self.validate_request(request):
            return CrawlResult(
                success=False,
                url=request.url,
                error="Keyword required for search",
                            )

        try:
            keyword = request.options['keyword']
            limit = request.options.get('limit', 10)

            # 더 정확한 네이버 뉴스 검색 URL
            search_url = f"https://search.naver.com/search.naver?where=news&sm=tab_jum&query={keyword}&sort=1&photo=0&field=0&pd=0&ds=&de=&cluster_rank=45&mynews=0&office_type=0&office_section_code=0&news_office_checked=&office_category=0&service_area=0"

            # 페이지 컨텐츠 가져오기 (더 긴 타임아웃과 네트워크 대기)
            page_result = await self._get_search_page_content(search_url)

            if not page_result.get('success'):
                return CrawlResult(
                    success=False,
                    url=search_url,
                    error=page_result.get('error'),
                                    )

            # 검색 결과 추출
            articles = await self._extract_search_results(
                page_result['content'], limit)

            return CrawlResult(
                success=True,
                url=search_url,
                data={
                    'keyword': keyword,
                    'articles': articles,
                    'total_count': len(articles)
                },
                            )

        except Exception as e:
            return CrawlResult(
                success=False,
                url=request.url,
                error=str(e),
                            )

    async def _get_search_page_content(self, url: str) -> Dict[str, Any]:
        """검색 페이지 컨텐츠 가져오기 (JavaScript 렌더링 대기)"""
        try:
            # 브라우저 매니저에서 직접 페이지 처리
            if not hasattr(self.browser_manager,
                           'browser') or not self.browser_manager.browser:
                await self.browser_manager.start()

            context = await self.browser_manager.browser.new_context(
                user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                viewport={'width': 1920, 'height': 1080},
                locale='ko-KR'
            )

            page = await context.new_page()

            try:
                # 페이지 로드 (networkidle까지 대기 - 중요!)
                await page.goto(url, wait_until='networkidle', timeout=30000)

                # 뉴스 결과가 로드될 때까지 대기
                try:
                    await page.wait_for_selector(
                        '.news_area, .api_ani_send, .list_news', timeout=10000)
                    logger.debug("뉴스 결과 영역 감지됨")
                except:
                    logger.warning("뉴스 결과 영역 대기 타임아웃 - 계속 진행")

                # 추가 대기 (JavaScript 완전 렌더링)
                await page.wait_for_timeout(3000)

                # 페이지 스크롤 (더 많은 결과 로드)
                await page.evaluate(
                    "window.scrollTo(0, document.body.scrollHeight)")
                await page.wait_for_timeout(2000)

                # 컨텐츠 추출
                content = await page.content()
                title = await page.title()

                logger.debug(f"페이지 로딩 완료: {len(content)} 문자")

                return {
                    'success': True,
                    'url': url,
                    'title': title,
                    'content': content,
                    'content_length': len(content)
                }

            finally:
                await page.close()
                await context.close()

        except Exception as e:
            logger.error(f"검색 페이지 로딩 실패: {url} - {e}")
            return {
                'success': False,
                'url': url,
                'error': str(e)
            }

    async def _extract_search_results(self, html: str, limit: int) -> List[
        Dict]:
        """검색 결과에서 뉴스 목록 추출"""
        try:
            from bs4 import BeautifulSoup

            soup = BeautifulSoup(html, 'html.parser')
            articles = []

            # 다양한 뉴스 아이템 선택자 시도
            news_selectors = [
                '.news_area',  # 기본 뉴스 영역
                '.list_news .bx',  # 리스트 형태
                '.group_news .news_tit',  # 그룹 형태
                'li.bx',  # 리스트 아이템
                '.api_ani_send'  # API 결과
            ]

            for selector in news_selectors:
                items = soup.select(selector)[:limit]
                if items:
                    break

            if not items:
                # 방법 1: 뉴스 영역에서 직접 추출
                news_areas = soup.select('.news_area, .bx')
                logger.debug(f"뉴스 영역 {len(news_areas)}개 발견")

                for area in news_areas[:limit]:
                    # 제목 링크 찾기
                    title_link = area.select_one(
                        'a.news_tit, a[href*="news.naver.com"]')
                    if not title_link:
                        continue

                    title = title_link.get_text().strip()
                    url = title_link.get('href', '')

                    if not title or len(title) < 5:
                        continue

                    # 언론사 찾기
                    press_elem = area.select_one('.press')
                    press = press_elem.get_text().strip() if press_elem else ''

                    # 날짜 찾기
                    date_elem = area.select_one('.info')
                    date = date_elem.get_text().strip() if date_elem else ''

                    articles.append({
                        'title': title,
                        'url': url,
                        'press': press,
                        'date': date,
                        'summary': ''
                    })

                # 방법 2: 만약 위에서 결과가 없다면 다른 접근
                if not articles:
                    logger.debug("대체 방법으로 링크 추출 시도")

                    # 모든 뉴스 링크 찾기
                    import re
                    all_links = soup.find_all('a', href=re.compile(
                        r'news\.naver\.com'))
                    logger.debug(f"총 {len(all_links)}개 뉴스 링크 발견")

                    for link in all_links[:limit * 2]:  # 더 많이 시도
                        href = link.get('href', '')
                        text = link.get_text().strip()

                        # 기사 링크인지 확인
                        if 'article' in href and len(text) > 10:
                            # 주변에서 실제 제목 찾기
                            parent = link.parent
                            actual_title = text

                            # 부모 요소에서 더 나은 제목 찾기
                            if parent:
                                for elem in parent.find_all(
                                        ['strong', 'span', 'div'],
                                        class_=re.compile('title|headline')):
                                    elem_text = elem.get_text().strip()
                                    if len(elem_text) > len(actual_title):
                                        actual_title = elem_text
                                        break

                            articles.append({
                                'title': actual_title,
                                'url': href,
                                'press': '',
                                'date': '',
                                'summary': ''
                            })

                            if len(articles) >= limit:
                                break

                # 방법 3: 스크립트 태그에서 JSON 데이터 찾기 (핵심!)
                if not articles:
                    logger.debug("스크립트에서 데이터 추출 시도")

                    scripts = soup.find_all('script')
                    for script in scripts:
                        if script.string and 'news' in script.string.lower():
                            content = script.string

                            # JSON 패턴 찾기
                            import json
                            try:
                                # 간단한 JSON 추출 시도
                                if '{' in content and '}' in content:
                                    # 제목 패턴 찾기
                                    import re
                                    title_matches = re.findall(
                                        r'"title":\s*"([^"]{10,100})"', content)
                                    url_matches = re.findall(
                                        r'"url":\s*"([^"]*news\.naver\.com[^"]*)"',
                                        content)

                                    for i, title in enumerate(
                                            title_matches[:limit]):
                                        url = url_matches[i] if i < len(
                                            url_matches) else ''
                                        articles.append({
                                            'title': title,
                                            'url': url,
                                            'press': '',
                                            'date': '',
                                            'summary': ''
                                        })

                                    if articles:
                                        logger.debug("스크립트에서 데이터 추출 성공")
                                        break
                            except:
                                continue

                logger.info(f"최종 {len(articles)}개 기사 추출 완료")
                return articles[:limit]

            for item in items[:limit]:
                # 제목과 링크 추출
                title_elem = item.select_one('.news_tit') or item.select_one(
                    'a[href*="news.naver.com"]') or item
                if not title_elem:
                    continue

                if title_elem.name == 'a':
                    title = title_elem.get_text().strip()
                    link = title_elem.get('href')
                else:
                    title_link = title_elem.select_one('a')
                    if title_link:
                        title = title_link.get_text().strip()
                        link = title_link.get('href')
                    else:
                        title = title_elem.get_text().strip()
                        link = ''

                if not title or len(title) < 5:
                    continue

                # 언론사 추출
                press_selectors = ['.info_group .press', '.press', '.cp']
                press = ''
                for ps in press_selectors:
                    press_elem = item.select_one(ps)
                    if press_elem:
                        press = press_elem.get_text().strip()
                        break

                # 날짜 추출
                date_selectors = ['.info_group .info', '.date', '.info']
                date = ''
                for ds in date_selectors:
                    date_elem = item.select_one(ds)
                    if date_elem:
                        date = date_elem.get_text().strip()
                        break

                # 요약 추출
                summary_selectors = ['.dsc_wrap', '.news_dsc', '.dsc']
                summary = ''
                for ss in summary_selectors:
                    summary_elem = item.select_one(ss)
                    if summary_elem:
                        summary = summary_elem.get_text().strip()
                        break

                articles.append({
                    'title': title,
                    'url': link,
                    'press': press,
                    'date': date,
                    'summary': summary
                })

            return articles[:limit]

        except Exception as e:
            logger.error(f"검색 결과 추출 실패: {e}")
            return []
