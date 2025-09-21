"""
뉴스 도메인 서비스
News Domain Services

뉴스 도메인의 비즈니스 로직을 담당하는 서비스들
"""

import logging
from typing import List, Optional
from datetime import datetime

from .contracts import INewsCrawler, INewsAnalyzer, INewsRepository, INewsCache
from .domain import (
    NewsArticle,
    NewsCrawlRequest,
    NewsCrawlResult,
    NewsAnalysisRequest,
    NewsAnalysisResult,
    NewsSearchQuery,
    NewsSearchResult
)
from .config import get_news_domain_config

logger = logging.getLogger(__name__)


class NewsService:
    """뉴스 도메인 서비스 - 비즈니스 로직 조정"""

    def __init__(
        self,
        crawler: INewsCrawler,
        analyzer: INewsAnalyzer,
        repository: Optional[INewsRepository] = None,
        cache: Optional[INewsCache] = None
    ):
        self.crawler = crawler
        self.analyzer = analyzer
        self.repository = repository
        self.cache = cache
        self.config = get_news_domain_config()

    async def crawl_and_analyze(
        self,
        url: str,
        include_analysis: bool = True,
        analysis_types: Optional[List[str]] = None
    ) -> dict:
        """뉴스 크롤링 + 분석 통합 서비스 - 병렬화 최적화"""

        start_time = datetime.now()
        cache_hit = False

        try:
            # 1. 캐시 확인 (비동기)
            cache_task = None
            if self.cache:
                cache_task = asyncio.create_task(self._check_cache(url, include_analysis))

            # 2. 크롤러 타입 결정 (동시 진행)
            crawler_type = self._determine_crawler_type(url)

            # 3. 캐시 결과 확인
            if cache_task:
                cached_result = await cache_task
                if cached_result:
                    cache_hit = True
                    logger.info(f"캐시 히트: {url}")
                    return {
                        **cached_result,
                        "processing_time": (datetime.now() - start_time).total_seconds(),
                        "cache_hit": True
                    }

            # 4. 크롤링과 분석 준비 (병렬)
            crawl_request = NewsCrawlRequest(
                url=url,
                crawler_type=crawler_type,
                options={},
                max_articles=1,
                include_content=True,
                include_comments=False
            )

            # 5. 크롤링 실행
            crawl_result = await self.crawler.crawl(crawl_request)

            if not crawl_result["success"] or not crawl_result["articles"]:
                return {
                    "success": False,
                    "error": crawl_result.get("error", "크롤링 실패"),
                    "processing_time": (datetime.now() - start_time).total_seconds(),
                    "cache_hit": False
                }

            article = crawl_result["articles"][0]

            # 6. 분석과 저장을 병렬로 처리
            tasks = []

            # 저장 태스크
            if self.repository:
                tasks.append(("save_article", self.repository.save_article(article)))

            # 분석 태스크
            analysis_task = None
            if include_analysis:
                analysis_request = NewsAnalysisRequest(
                    article=article,
                    analysis_types=analysis_types or ["category", "sentiment", "keywords"],
                    use_enhanced_analysis=True,
                    category_hint=None
                )
                analysis_task = ("analyze", self.analyzer.analyze(analysis_request))
                tasks.append(analysis_task)

            # 병렬 실행
            if tasks:
                task_names, task_coroutines = zip(*tasks)
                task_results = await asyncio.gather(*task_coroutines, return_exceptions=True)

                # 결과 처리
                article_id = None
                analysis_result = None

                for task_name, task_result in zip(task_names, task_results):
                    if isinstance(task_result, Exception):
                        logger.warning(f"{task_name} 실패: {task_result}")
                        continue

                    if task_name == "save_article":
                        article_id = task_result
                        article["id"] = article_id
                    elif task_name == "analyze":
                        analysis_result = task_result

                # 분석 결과 저장 (필요시)
                if self.repository and analysis_result and analysis_result.get("success"):
                    try:
                        await self.repository.save_analysis_result(analysis_result)
                    except Exception as e:
                        logger.warning(f"분석 결과 저장 실패: {e}")

            else:
                analysis_result = None

            # 7. 캐시 저장 (백그라운드)
            if self.cache:
                asyncio.create_task(self._save_to_cache(article, analysis_result))

            processing_time = (datetime.now() - start_time).total_seconds()

            return {
                "success": True,
                "article": article,
                "analysis": analysis_result,
                "from_cache": False,
                "processing_time": processing_time,
                "cache_hit": False
            }

        except Exception as e:
            processing_time = (datetime.now() - start_time).total_seconds()
            logger.error(f"뉴스 크롤링+분석 실패: {url} - {e}")
            return {
                "success": False,
                "error": str(e),
                "processing_time": processing_time,
                "cache_hit": cache_hit
            }

    async def _check_cache(self, url: str, include_analysis: bool) -> Optional[dict]:
        """캐시 확인 (비동기)"""
        try:
            cached_article = await self.cache.get_cached_article(url)
            if cached_article:
                if include_analysis:
                    cached_analysis = await self.cache.get_cached_analysis(cached_article.get("id", ""))
                    if cached_analysis:
                        return {
                            "success": True,
                            "article": cached_article,
                            "analysis": cached_analysis,
                            "from_cache": True
                        }
                else:
                    return {
                        "success": True,
                        "article": cached_article,
                        "analysis": None,
                        "from_cache": True
                    }
        except Exception as e:
            logger.warning(f"캐시 확인 실패: {e}")
        return None

    async def _save_to_cache(self, article: dict, analysis_result: Optional[dict]) -> None:
        """캐시 저장 (백그라운드)"""
        try:
            await self.cache.cache_article(article)
            if analysis_result:
                await self.cache.cache_analysis(analysis_result)
        except Exception as e:
            logger.warning(f"캐시 저장 실패: {e}")

    async def search_news(self, query: NewsSearchQuery) -> NewsSearchResult:
        """뉴스 검색 서비스"""

        if not self.repository:
            raise ValueError("검색 기능을 사용하려면 repository가 필요합니다")

        try:
            result = await self.repository.search_articles(query)
            logger.info(f"뉴스 검색 완료: {query['keyword']} - {len(result['articles'])}건")
            return result

        except Exception as e:
            logger.error(f"뉴스 검색 실패: {query['keyword']} - {e}")
            raise

    async def analyze_article(
        self,
        article: NewsArticle,
        analysis_types: Optional[List[str]] = None
    ) -> NewsAnalysisResult:
        """기사 분석 서비스"""

        try:
            analysis_request = NewsAnalysisRequest(
                article=article,
                analysis_types=analysis_types or ["category", "sentiment", "keywords"],
                use_enhanced_analysis=True,
                category_hint=None
            )

            result = await self.analyzer.analyze(analysis_request)

            if self.repository and result["success"]:
                await self.repository.save_analysis_result(result)

            return result

        except Exception as e:
            logger.error(f"기사 분석 실패: {article.get('title', '')} - {e}")
            raise

    def _determine_crawler_type(self, url: str) -> str:
        """URL 기반 크롤러 타입 결정"""

        if "news.naver.com" in url or "n.news.naver.com" in url:
            return "naver_news"
        elif "search.naver.com" in url:
            return "naver_search"
        elif any(domain in url for domain in ["daum.net", "kakao.com"]):
            return "naver_media"
        else:
            return "naver_news"  # 기본값

    async def get_trending_keywords(self, limit: int = 10) -> List[str]:
        """인기 키워드 조회 (향후 구현)"""

        # TODO: 실제 구현 필요
        return [
            "정치", "경제", "사회", "국제", "문화",
            "스포츠", "IT", "과학", "연예", "날씨"
        ][:limit]


class NewsCrawlingService:
    """뉴스 크롤링 전문 서비스"""

    def __init__(self, crawler: INewsCrawler):
        self.crawler = crawler

    async def crawl_multiple_urls(self, urls: List[str]) -> List[NewsCrawlResult]:
        """여러 URL 병렬 크롤링"""

        tasks = []
        for url in urls:
            crawler_type = self._determine_crawler_type(url)
            request = NewsCrawlRequest(
                url=url,
                crawler_type=crawler_type,
                options={},
                max_articles=1,
                include_content=True,
                include_comments=False
            )
            tasks.append(self.crawler.crawl(request))

        import asyncio
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # 예외 처리
        final_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                final_results.append(NewsCrawlResult(
                    success=False,
                    request={"url": urls[i]},
                    articles=[],
                    total_found=0,
                    total_crawled=0,
                    processing_time=0.0,
                    error=str(result)
                ))
            else:
                final_results.append(result)

        return final_results

    def _determine_crawler_type(self, url: str) -> str:
        """URL 기반 크롤러 타입 결정"""

        if "news.naver.com" in url or "n.news.naver.com" in url:
            return "naver_news"
        elif "search.naver.com" in url:
            return "naver_search"
        elif any(domain in url for domain in ["daum.net", "kakao.com"]):
            return "naver_media"
        else:
            return "naver_news"


class NewsAnalysisService:
    """뉴스 분석 전문 서비스"""

    def __init__(self, analyzer: INewsAnalyzer):
        self.analyzer = analyzer

    async def batch_analyze(
        self,
        articles: List[NewsArticle],
        analysis_types: Optional[List[str]] = None
    ) -> List[NewsAnalysisResult]:
        """배치 분석"""

        requests = []
        for article in articles:
            request = NewsAnalysisRequest(
                article=article,
                analysis_types=analysis_types or ["category", "sentiment", "keywords"],
                use_enhanced_analysis=True,
                category_hint=None
            )
            requests.append(request)

        return await self.analyzer.analyze_batch(requests)

    async def analyze_trends(self, articles: List[NewsArticle]) -> dict:
        """트렌드 분석 (키워드, 감성 등)"""

        analysis_results = await self.batch_analyze(articles)

        # 키워드 빈도 분석
        keyword_freq = {}
        sentiment_dist = {"POSITIVE": 0, "NEGATIVE": 0, "NEUTRAL": 0}

        for result in analysis_results:
            if not result["success"]:
                continue

            # 키워드 집계
            if result["keywords"]:
                for keyword in result["keywords"]:
                    term = keyword["term"]
                    keyword_freq[term] = keyword_freq.get(term, 0) + 1

            # 감성 집계
            if result["sentiment"]:
                label = result["sentiment"]["label"]
                sentiment_dist[label] += 1

        # 상위 키워드 정렬
        top_keywords = sorted(keyword_freq.items(), key=lambda x: x[1], reverse=True)[:10]

        return {
            "top_keywords": top_keywords,
            "sentiment_distribution": sentiment_dist,
            "total_analyzed": len([r for r in analysis_results if r["success"]]),
            "analysis_success_rate": len([r for r in analysis_results if r["success"]]) / len(analysis_results) if analysis_results else 0
        }