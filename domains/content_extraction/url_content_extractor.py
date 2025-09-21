"""
일반 URL 콘텐츠 추출 도메인 - DDD + SOLID 원칙 적용
General URL Content Extraction Domain
"""

import sys
from pathlib import Path
from typing import Dict, List, Optional, Any

# 공통 인터페이스 import
sys.path.append(str(Path(__file__).parent.parent.parent))
from shared.interfaces.crawler_interface import ICrawler, IContentExtractor, IBrowserManager, CrawlRequest, CrawlResult


class GenericContentExtractor(IContentExtractor):
    """일반 웹사이트 콘텐츠 추출기 - Single Responsibility Principle"""
    
    async def extract(self, html: str, url: str) -> Dict[str, Any]:
        """일반 웹사이트에서 주요 콘텐츠 추출"""
        try:
            from bs4 import BeautifulSoup
            
            soup = BeautifulSoup(html, 'html.parser')
            
            # 불필요한 태그 제거
            self._remove_unwanted_elements(soup)
            
            # 콘텐츠 추출
            title = self._extract_title(soup)
            content = self._extract_main_content(soup)
            meta_info = self._extract_meta_info(soup)
            
            return {
                'title': title,
                'content': content,
                'meta': meta_info,
                'url': url,
                'type': 'generic_web',
                'content_length': len(content),
                'original_length': len(html)
            }
            
        except Exception as e:
            return {'error': str(e), 'url': url}
    
    def _remove_unwanted_elements(self, soup):
        """불필요한 요소 제거"""
        unwanted_tags = ['script', 'style', 'nav', 'header', 'footer', 'aside', 'advertisement']
        for tag in unwanted_tags:
            for element in soup.find_all(tag):
                element.decompose()
    
    def _extract_title(self, soup) -> str:
        """제목 추출"""
        # 우선순위에 따른 제목 추출
        selectors = ['h1', 'title', '.title', '.headline', '[class*="title"]']
        
        for selector in selectors:
            elements = soup.select(selector)
            for elem in elements:
                text = elem.get_text().strip()
                if len(text) > 10 and len(text) < 200:  # 적절한 길이의 제목
                    return text
        
        return soup.title.string if soup.title else ""
    
    def _extract_main_content(self, soup) -> str:
        """주요 콘텐츠 추출"""
        content_candidates = []
        
        # 다양한 콘텐츠 선택자
        content_selectors = [
            'article',
            'main',
            '[class*="content"]',
            '[class*="article"]',
            '[class*="post"]',
            '[class*="body"]',
            '[id*="content"]',
            '[id*="article"]'
        ]
        
        for selector in content_selectors:
            elements = soup.select(selector)
            for elem in elements:
                text = elem.get_text().strip()
                if len(text) > 100:  # 충분한 길이의 텍스트만
                    content_candidates.append(text)
        
        # 가장 긴 텍스트를 주요 콘텐츠로 선택
        if content_candidates:
            main_content = max(content_candidates, key=len)
        else:
            # 전체 body 텍스트 사용
            body = soup.find('body')
            main_content = body.get_text() if body else soup.get_text()
        
        return self._clean_text(main_content)
    
    def _extract_meta_info(self, soup) -> Dict[str, str]:
        """메타 정보 추출"""
        meta_info = {}
        
        # 메타 태그에서 정보 추출
        meta_tags = soup.find_all('meta')
        for tag in meta_tags:
            if tag.get('name') == 'description':
                meta_info['description'] = tag.get('content', '')
            elif tag.get('name') == 'keywords':
                meta_info['keywords'] = tag.get('content', '')
            elif tag.get('property') == 'og:title':
                meta_info['og_title'] = tag.get('content', '')
            elif tag.get('property') == 'og:description':
                meta_info['og_description'] = tag.get('content', '')
        
        return meta_info
    
    def _clean_text(self, text: str) -> str:
        """텍스트 정리"""
        if not text:
            return ""
        
        # 연속된 공백과 줄바꿈 정리
        lines = text.split('\n')
        cleaned_lines = []
        
        for line in lines:
            line = line.strip()
            if line and len(line) > 3:  # 너무 짧은 줄 제외
                cleaned_lines.append(line)
        
        return '\n'.join(cleaned_lines)


class AIEnhancedExtractor(IContentExtractor):
    """AI 강화 콘텐츠 추출기 - Open/Closed Principle으로 확장"""
    
    def __init__(self, base_extractor: IContentExtractor):
        self.base_extractor = base_extractor
    
    async def extract(self, html: str, url: str) -> Dict[str, Any]:
        """AI 강화 추출 (기본 추출기 + AI 개선)"""
        # 기본 추출 수행
        base_result = await self.base_extractor.extract(html, url)
        
        if 'error' in base_result:
            return base_result
        
        try:
            # AI 강화 처리 (여기서는 간단한 개선만)
            enhanced_content = self._enhance_content(base_result['content'])
            enhanced_title = self._enhance_title(base_result['title'])
            
            # 중요도 점수 계산
            importance_score = self._calculate_importance(enhanced_content)
            
            result = base_result.copy()
            result.update({
                'content': enhanced_content,
                'title': enhanced_title,
                'importance_score': importance_score,
                'type': 'ai_enhanced_web',
                'ai_processed': True
            })
            
            return result
            
        except Exception as e:
            # AI 처리 실패시 기본 결과 반환
            base_result['ai_error'] = str(e)
            return base_result
    
    def _enhance_content(self, content: str) -> str:
        """콘텐츠 개선 (실제로는 더 정교한 AI 처리 필요)"""
        if not content:
            return content
        
        # 간단한 텍스트 개선
        lines = content.split('\n')
        enhanced_lines = []
        
        for line in lines:
            # 의미있는 문장만 유지
            if len(line.strip()) > 20 and not self._is_menu_or_navigation(line):
                enhanced_lines.append(line.strip())
        
        return '\n'.join(enhanced_lines)
    
    def _enhance_title(self, title: str) -> str:
        """제목 개선"""
        if not title:
            return title
        
        # 제목에서 불필요한 부분 제거
        unwanted_patterns = [' | ', ' - ', ' :: ', ' - Homepage', ' - Home']
        enhanced_title = title
        
        for pattern in unwanted_patterns:
            if pattern in enhanced_title:
                enhanced_title = enhanced_title.split(pattern)[0]
        
        return enhanced_title.strip()
    
    def _is_menu_or_navigation(self, text: str) -> bool:
        """메뉴나 네비게이션 텍스트인지 판단"""
        nav_keywords = ['menu', 'navigation', 'nav', 'home', 'about', 'contact', 'login', 'register']
        text_lower = text.lower()
        
        # 너무 짧거나 네비게이션 키워드가 많으면 제외
        word_count = len(text.split())
        if word_count < 3:
            return True
        
        nav_count = sum(1 for keyword in nav_keywords if keyword in text_lower)
        return nav_count > word_count * 0.3
    
    def _calculate_importance(self, content: str) -> float:
        """콘텐츠 중요도 점수 계산"""
        if not content:
            return 0.0
        
        # 간단한 중요도 계산 (실제로는 더 정교한 알고리즘 필요)
        score = 0.0
        
        # 길이 점수
        length_score = min(len(content) / 1000, 1.0)
        score += length_score * 0.3
        
        # 문장 수 점수
        sentence_count = content.count('.') + content.count('!') + content.count('?')
        sentence_score = min(sentence_count / 10, 1.0)
        score += sentence_score * 0.3
        
        # 단락 수 점수
        paragraph_count = len([p for p in content.split('\n') if len(p.strip()) > 50])
        paragraph_score = min(paragraph_count / 5, 1.0)
        score += paragraph_score * 0.4
        
        return round(score, 2)


class URLContentCrawler(ICrawler):
    """일반 URL 콘텐츠 크롤러 - Dependency Inversion Principle"""
    
    def __init__(self, browser_manager: IBrowserManager, content_extractor: IContentExtractor):
        self.browser_manager = browser_manager
        self.content_extractor = content_extractor
    
    async def validate_request(self, request: CrawlRequest) -> bool:
        """URL 요청 검증"""
        return request.url.startswith(('http://', 'https://'))
    
    async def crawl(self, request: CrawlRequest) -> CrawlResult:
        """일반 URL 크롤링 실행"""
        if not await self.validate_request(request):
            return CrawlResult(
                success=False,
                url=request.url,
                error="Invalid URL format",
                            )
        
        try:
            # 1. 페이지 콘텐츠 가져오기
            page_result = await self.browser_manager.get_page_content(request.url)
            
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