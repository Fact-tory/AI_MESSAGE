"""
캐시 구현체들
Cache Implementations

뉴스 도메인과 분석 도메인을 위한 캐시 구현체들
"""

import asyncio
import hashlib
import json
import logging
from typing import Any, Dict, Optional, List
from datetime import datetime

from .hybrid_cache import HybridCache, get_news_cache, get_analysis_cache
from ..domains.news.interfaces import INewsCache
from ..domains.content_analysis.interfaces import IAnalysisCache

logger = logging.getLogger(__name__)


class HybridNewsCache(INewsCache):
    """뉴스 도메인용 하이브리드 캐시 구현체"""

    def __init__(self, redis_client=None):
        self.cache = get_news_cache(redis_client)

    async def get_cached_article(self, url: str) -> Optional[Dict[str, Any]]:
        """캐시된 기사 조회"""
        try:
            cache_key = self.cache.generate_key("article", url)
            return await self.cache.get(cache_key)
        except Exception as e:
            logger.warning(f"기사 캐시 조회 실패: {e}")
            return None

    async def cache_article(self, article: Dict[str, Any], ttl: Optional[int] = None) -> None:
        """기사 캐시 저장"""
        try:
            url = article.get("url")
            if not url:
                logger.warning("기사 URL이 없어 캐시하지 않습니다")
                return

            cache_key = self.cache.generate_key("article", url)

            # 캐시용 데이터 정리 (불필요한 필드 제거)
            cache_data = {
                "id": article.get("id"),
                "url": url,
                "title": article.get("title"),
                "content": article.get("content"),
                "author": article.get("author"),
                "outlet": article.get("outlet"),
                "published_date": article.get("published_date"),
                "crawled_at": article.get("crawled_at", datetime.now().isoformat()),
                "cached_at": datetime.now().isoformat()
            }

            await self.cache.set(cache_key, cache_data, memory_ttl=ttl, redis_ttl=ttl)
            logger.debug(f"기사 캐시 저장: {url}")

        except Exception as e:
            logger.warning(f"기사 캐시 저장 실패: {e}")

    async def get_cached_analysis(self, article_id: str) -> Optional[Dict[str, Any]]:
        """캐시된 분석 결과 조회"""
        try:
            cache_key = self.cache.generate_key("analysis", article_id)
            return await self.cache.get(cache_key)
        except Exception as e:
            logger.warning(f"분석 캐시 조회 실패: {e}")
            return None

    async def cache_analysis(self, analysis_result: Dict[str, Any]) -> None:
        """분석 결과 캐시 저장"""
        try:
            article_id = analysis_result.get("article_id")
            if not article_id:
                logger.warning("분석 결과에 article_id가 없어 캐시하지 않습니다")
                return

            cache_key = self.cache.generate_key("analysis", article_id)

            # 캐시용 데이터 정리
            cache_data = {
                "article_id": article_id,
                "sentiment": analysis_result.get("sentiment"),
                "category": analysis_result.get("category"),
                "keywords": analysis_result.get("keywords"),
                "summary": analysis_result.get("summary"),
                "objectivity": analysis_result.get("objectivity"),
                "bias": analysis_result.get("bias"),
                "analyzed_at": analysis_result.get("analyzed_at", datetime.now().isoformat()),
                "cached_at": datetime.now().isoformat()
            }

            await self.cache.set(cache_key, cache_data)
            logger.debug(f"분석 결과 캐시 저장: {article_id}")

        except Exception as e:
            logger.warning(f"분석 결과 캐시 저장 실패: {e}")

    async def invalidate_article(self, url: str) -> bool:
        """기사 캐시 무효화"""
        try:
            cache_key = self.cache.generate_key("article", url)
            return await self.cache.delete(cache_key)
        except Exception as e:
            logger.warning(f"기사 캐시 무효화 실패: {e}")
            return False

    async def invalidate_analysis(self, article_id: str) -> bool:
        """분석 결과 캐시 무효화"""
        try:
            cache_key = self.cache.generate_key("analysis", article_id)
            return await self.cache.delete(cache_key)
        except Exception as e:
            logger.warning(f"분석 캐시 무효화 실패: {e}")
            return False

    async def clear_all(self) -> None:
        """모든 캐시 삭제"""
        try:
            await self.cache.clear()
            logger.info("뉴스 캐시 전체 삭제 완료")
        except Exception as e:
            logger.error(f"뉴스 캐시 전체 삭제 실패: {e}")

    async def get_cache_stats(self) -> Dict[str, Any]:
        """캐시 통계"""
        try:
            return await self.cache.get_stats()
        except Exception as e:
            logger.warning(f"뉴스 캐시 통계 조회 실패: {e}")
            return {"error": str(e)}


class HybridAnalysisCache(IAnalysisCache):
    """분석 도메인용 하이브리드 캐시 구현체"""

    def __init__(self, redis_client=None):
        self.cache = get_analysis_cache(redis_client)

    async def get_cached_result(self, content_hash: str) -> Optional[Dict[str, Any]]:
        """캐시된 분석 결과 조회"""
        try:
            cache_key = self.cache.generate_key("result", content_hash)
            result = await self.cache.get(cache_key)

            if result:
                logger.debug(f"분석 결과 캐시 히트: {content_hash[:8]}...")

            return result
        except Exception as e:
            logger.warning(f"분석 결과 캐시 조회 실패: {e}")
            return None

    async def cache_result(self, content_hash: str, analysis_result: Dict[str, Any], ttl: Optional[int] = None) -> None:
        """분석 결과 캐시 저장"""
        try:
            cache_key = self.cache.generate_key("result", content_hash)

            # 캐시용 데이터 정리
            cache_data = {
                "content_hash": content_hash,
                "success": analysis_result.get("success"),
                "request_id": analysis_result.get("request_id"),
                "sentiment": analysis_result.get("sentiment"),
                "category": analysis_result.get("category"),
                "keywords": analysis_result.get("keywords"),
                "summary": analysis_result.get("summary"),
                "objectivity": analysis_result.get("objectivity"),
                "bias": analysis_result.get("bias"),
                "analyzed_at": analysis_result.get("analyzed_at"),
                "processing_time": analysis_result.get("processing_time"),
                "model_used": analysis_result.get("model_used"),
                "model_provider": analysis_result.get("model_provider"),
                "cached_at": datetime.now().isoformat(),
                "success_rate": analysis_result.get("success_rate", 1.0),
                "partial_failures": analysis_result.get("partial_failures", [])
            }

            await self.cache.set(cache_key, cache_data, memory_ttl=ttl, redis_ttl=ttl)
            logger.debug(f"분석 결과 캐시 저장: {content_hash[:8]}...")

        except Exception as e:
            logger.warning(f"분석 결과 캐시 저장 실패: {e}")

    async def get_cached_batch_result(self, batch_hash: str) -> Optional[Dict[str, Any]]:
        """캐시된 배치 분석 결과 조회"""
        try:
            cache_key = self.cache.generate_key("batch", batch_hash)
            return await self.cache.get(cache_key)
        except Exception as e:
            logger.warning(f"배치 분석 결과 캐시 조회 실패: {e}")
            return None

    async def cache_batch_result(self, batch_hash: str, batch_result: Dict[str, Any], ttl: Optional[int] = None) -> None:
        """배치 분석 결과 캐시 저장"""
        try:
            cache_key = self.cache.generate_key("batch", batch_hash)

            # 캐시용 데이터 정리
            cache_data = {
                "batch_hash": batch_hash,
                "success": batch_result.get("success"),
                "batch_id": batch_result.get("batch_id"),
                "total_processed": batch_result.get("total_processed"),
                "successful_analyses": batch_result.get("successful_analyses"),
                "failed_analyses": batch_result.get("failed_analyses"),
                "started_at": batch_result.get("started_at"),
                "completed_at": batch_result.get("completed_at"),
                "total_processing_time": batch_result.get("total_processing_time"),
                "cached_at": datetime.now().isoformat()
            }

            await self.cache.set(cache_key, cache_data, memory_ttl=ttl, redis_ttl=ttl)
            logger.debug(f"배치 분석 결과 캐시 저장: {batch_hash[:8]}...")

        except Exception as e:
            logger.warning(f"배치 분석 결과 캐시 저장 실패: {e}")

    async def invalidate_result(self, content_hash: str) -> bool:
        """분석 결과 캐시 무효화"""
        try:
            cache_key = self.cache.generate_key("result", content_hash)
            return await self.cache.delete(cache_key)
        except Exception as e:
            logger.warning(f"분석 결과 캐시 무효화 실패: {e}")
            return False

    async def invalidate_batch_result(self, batch_hash: str) -> bool:
        """배치 분석 결과 캐시 무효화"""
        try:
            cache_key = self.cache.generate_key("batch", batch_hash)
            return await self.cache.delete(cache_key)
        except Exception as e:
            logger.warning(f"배치 분석 결과 캐시 무효화 실패: {e}")
            return False

    async def clear_all(self) -> None:
        """모든 캐시 삭제"""
        try:
            await self.cache.clear()
            logger.info("분석 캐시 전체 삭제 완료")
        except Exception as e:
            logger.error(f"분석 캐시 전체 삭제 실패: {e}")

    async def get_cache_stats(self) -> Dict[str, Any]:
        """캐시 통계"""
        try:
            return await self.cache.get_stats()
        except Exception as e:
            logger.warning(f"분석 캐시 통계 조회 실패: {e}")
            return {"error": str(e)}


class NoOpCache:
    """캐시 사용하지 않는 No-Op 구현체"""

    async def get_cached_article(self, url: str) -> Optional[Dict[str, Any]]:
        return None

    async def cache_article(self, article: Dict[str, Any], ttl: Optional[int] = None) -> None:
        pass

    async def get_cached_analysis(self, article_id: str) -> Optional[Dict[str, Any]]:
        return None

    async def cache_analysis(self, analysis_result: Dict[str, Any]) -> None:
        pass

    async def get_cached_result(self, content_hash: str) -> Optional[Dict[str, Any]]:
        return None

    async def cache_result(self, content_hash: str, analysis_result: Dict[str, Any], ttl: Optional[int] = None) -> None:
        pass

    async def get_cached_batch_result(self, batch_hash: str) -> Optional[Dict[str, Any]]:
        return None

    async def cache_batch_result(self, batch_hash: str, batch_result: Dict[str, Any], ttl: Optional[int] = None) -> None:
        pass

    async def invalidate_article(self, url: str) -> bool:
        return False

    async def invalidate_analysis(self, article_id: str) -> bool:
        return False

    async def invalidate_result(self, content_hash: str) -> bool:
        return False

    async def invalidate_batch_result(self, batch_hash: str) -> bool:
        return False

    async def clear_all(self) -> None:
        pass

    async def get_cache_stats(self) -> Dict[str, Any]:
        return {"type": "no-op", "enabled": False}