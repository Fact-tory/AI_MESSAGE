#!/usr/bin/env python3
"""
메인 크롤링 워커 - SOLID 원칙 완전 적용 버전 (기존 main_worker.py 대체)
Main Crawling Worker - Fully SOLID Principles Applied (Replaces main_worker.py)

SOLID 원칙 적용:
- Single Responsibility: 각 클래스가 하나의 책임만 담당
- Open/Closed: 확장에는 열려있고 수정에는 닫혀있음
- Liskov Substitution: 인터페이스 구현체들이 상호 교체 가능
- Interface Segregation: 필요한 기능만 노출하는 인터페이스
- Dependency Inversion: 구체적인 클래스가 아닌 인터페이스에 의존
"""

import asyncio
import logging
import sys
from pathlib import Path
from typing import Dict, Any, Optional, List
from datetime import datetime

# 프로젝트 루트를 Python 경로에 추가
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from shared.config import get_app_config, EnvironmentConfig
from shared.interfaces.crawler_factory_interface import (
    IMessageTracker,
    IMessageQueueService,
    ICrawlingRequestProcessor,
)
from application.services.crawler_factory import CrawlerFactory
from application.services.message_tracker import RedisMessageTracker, NoOpMessageTracker
from application.services.crawling_request_processor import CrawlingRequestProcessor
from infrastructure.messaging.rabbitmq_service import (
    get_global_rabbitmq_service,
    cleanup_global_rabbitmq_service,
)
from infrastructure.messaging.redis_service import (
    get_global_redis_client,
    cleanup_global_redis_client,
)
from shared.errors import (
    ErrorCode,
    SystemException,
    create_system_exception,
    handle_error,
)

# 로깅 설정
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class RabbitMQMessageQueueService(IMessageQueueService):
    """RabbitMQ 기반 메시지 큐 서비스 구현 - SRP 원칙 적용"""

    def __init__(self, rabbitmq_service, message_queue_config):
        self.rabbitmq_service = rabbitmq_service
        self.message_queue_config = message_queue_config

    async def send_message(
        self, exchange_name: str, routing_key: str, message: Dict[str, Any]
    ) -> bool:
        """메시지 전송"""
        try:
            success = await self.rabbitmq_service.send_message(
                exchange_name=exchange_name, routing_key=routing_key, message=message
            )

            if success:
                logger.debug(
                    f"메시지 전송 성공 - Exchange: {exchange_name}, RoutingKey: {routing_key}"
                )
            else:
                logger.error(
                    f"메시지 전송 실패 - Exchange: {exchange_name}, RoutingKey: {routing_key}"
                )

            return success

        except Exception as e:
            error_result = handle_error(
                create_system_exception(
                    ErrorCode.MESSAGE_SEND_ERROR,
                    f"메시지 전송 중 오류 발생",
                    {"exchange_name": exchange_name, "routing_key": routing_key},
                    e,
                ),
                {
                    "service_name": "RabbitMQMessageQueueService",
                    "operation": "send_message",
                },
            )
            logger.error(f"메시지 전송 중 오류: {error_result['message']}")
            return False

    async def receive_message(self, queue_name: str) -> Optional[Dict[str, Any]]:
        """메시지 수신"""
        try:
            message_data = await self.rabbitmq_service.receive_message(queue_name)

            if message_data:
                logger.debug(f"메시지 수신 성공 - Queue: {queue_name}")
            else:
                logger.debug(f"큐가 비어있음 - Queue: {queue_name}")

            return message_data

        except Exception as e:
            error_result = handle_error(
                create_system_exception(
                    ErrorCode.MESSAGE_RECEIVE_ERROR,
                    f"메시지 수신 중 오류 발생",
                    {"queue_name": queue_name},
                    e,
                ),
                {
                    "service_name": "RabbitMQMessageQueueService",
                    "operation": "receive_message",
                },
            )
            logger.error(
                f"메시지 수신 중 오류 - Queue: {queue_name}, Error: {error_result['message']}"
            )
            return None


class QueueListener:
    """큐 리스너 - 배치 처리 지원"""

    def __init__(
        self,
        queue_name: str,
        request_processor: ICrawlingRequestProcessor,
        message_queue_service: IMessageQueueService,
        message_queue_config,
        batch_size: int = 10,
        batch_timeout: float = 5.0
    ):
        self.queue_name = queue_name
        self.request_processor = request_processor
        self.message_queue_service = message_queue_service
        self.message_queue_config = message_queue_config
        self.batch_size = batch_size
        self.batch_timeout = batch_timeout

        # 배치 처리용 버퍼
        self.message_buffer: List[Dict[str, Any]] = []
        self.last_batch_time = datetime.now()

    async def start_listening(self) -> None:
        """큐 리스닝 시작 - 배치 처리 지원"""
        logger.info(f"'{self.queue_name}' 큐 리스닝 시작... (batch_size: {self.batch_size})")
        message_count = 0

        # 배치 타이머 태스크 시작
        batch_timer_task = asyncio.create_task(self._batch_timer())

        try:
            while True:
                try:
                    # 메시지 수신
                    request_message = await self.message_queue_service.receive_message(
                        self.queue_name
                    )

                    if request_message:
                        message_count += 1
                        logger.debug(f"메시지 #{message_count} 수신 from {self.queue_name}")

                        # 배치 버퍼에 추가
                        self.message_buffer.append(request_message)

                        # 배치 크기에 도달하면 즉시 처리
                        if len(self.message_buffer) >= self.batch_size:
                            await self._process_batch()

                    else:
                        # 큐가 비어있을 때는 잠시 대기
                        await asyncio.sleep(0.1)

                except asyncio.CancelledError:
                    logger.info(f"큐 리스너 중지됨 - Queue: {self.queue_name}")
                    break
                except Exception as e:
                    error_result = handle_error(
                        create_system_exception(
                            ErrorCode.MESSAGE_PROCESSING_ERROR,
                            f"큐 리스너 오류 발생",
                            {"queue_name": self.queue_name},
                            e,
                        ),
                        {"service_name": "QueueListener", "operation": "start_listening"},
                    )
                    logger.error(
                        f"큐 리스너 오류 - Queue: {self.queue_name}, Error: {error_result['message']}"
                    )
                    await asyncio.sleep(5)

        finally:
            # 종료 시 남은 메시지 처리
            if self.message_buffer:
                await self._process_batch()

            # 배치 타이머 종료
            batch_timer_task.cancel()
            try:
                await batch_timer_task
            except asyncio.CancelledError:
                pass

    async def _batch_timer(self) -> None:
        """배치 타이머 - 타임아웃 시 배치 처리"""
        while True:
            try:
                await asyncio.sleep(1.0)  # 1초마다 확인

                # 타임아웃 확인
                time_since_last_batch = (datetime.now() - self.last_batch_time).total_seconds()

                if self.message_buffer and time_since_last_batch >= self.batch_timeout:
                    logger.debug(f"배치 타이머 만료 - 버퍼 크기: {len(self.message_buffer)}")
                    await self._process_batch()

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.warning(f"배치 타이머 오류: {e}")
                await asyncio.sleep(1)

    async def _process_batch(self) -> None:
        """배치 처리"""
        if not self.message_buffer:
            return

        batch = self.message_buffer.copy()
        self.message_buffer.clear()
        self.last_batch_time = datetime.now()

        batch_size = len(batch)
        logger.info(f"배치 처리 시작 - Queue: {self.queue_name}, Size: {batch_size}")

        start_time = datetime.now()

        try:
            # 배치의 각 메시지를 병렬로 처리
            tasks = []
            for message in batch:
                task = asyncio.create_task(
                    self._process_single_message(message)
                )
                tasks.append(task)

            # 병렬 실행
            results = await asyncio.gather(*tasks, return_exceptions=True)

            # 결과 처리 및 응답 전송
            successful_responses = []
            failed_count = 0

            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    failed_count += 1
                    logger.error(f"배치 메시지 {i+1} 처리 실패: {result}")
                else:
                    successful_responses.append(result)

            # 성공한 응답들을 병렬로 전송
            if successful_responses:
                await asyncio.gather(
                    *[self._send_response(response) for response in successful_responses],
                    return_exceptions=True
                )

            processing_time = (datetime.now() - start_time).total_seconds()

            logger.info(
                f"배치 처리 완료 - Queue: {self.queue_name}, "
                f"Size: {batch_size}, Success: {len(successful_responses)}, "
                f"Failed: {failed_count}, Time: {processing_time:.2f}s"
            )

        except Exception as e:
            logger.error(f"배치 처리 중 오류 - Queue: {self.queue_name}, Error: {e}")

    async def _process_single_message(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """단일 메시지 처리"""
        try:
            return await self.request_processor.process_request(message, self.queue_name)
        except Exception as e:
            logger.error(f"메시지 처리 실패: {e}")
            # 기본 에러 응답 생성
            return {
                "success": False,
                "messageId": message.get("messageId", "unknown"),
                "requestType": message.get("requestType", "UNKNOWN"),
                "timestamp": datetime.now().isoformat(),
                "data": None,
                "error": str(e)
            }

    async def _send_response(self, response_data: Dict[str, Any]) -> None:
        """응답 전송 - SRP 원칙 적용"""
        try:
            # 라우팅 키 결정
            request_type = response_data.get("requestType", "UNKNOWN")
            if request_type == "URL_CRAWLING":
                routing_key = self.message_queue_config.url_result_routing_key
            else:
                routing_key = self.message_queue_config.result_routing_key

            # 응답 전송
            success = await self.message_queue_service.send_message(
                self.message_queue_config.crawling_exchange, routing_key, response_data
            )

            if success:
                logger.info(
                    f"응답 전송 성공 - MessageId: {response_data.get('messageId')}"
                )
            else:
                logger.error(
                    f"응답 전송 실패 - MessageId: {response_data.get('messageId')}"
                )

        except Exception as e:
            error_result = handle_error(
                create_system_exception(
                    ErrorCode.MESSAGE_SEND_ERROR,
                    f"응답 전송 중 오류 발생",
                    {"response_data": response_data},
                    e,
                ),
                {"service_name": "QueueListener", "operation": "_send_response"},
            )
            logger.error(f"응답 전송 중 오류: {error_result['message']}")


class ServiceInitializer:
    """서비스 초기화 담당 - SRP 원칙 적용"""

    def __init__(self, config: EnvironmentConfig):
        self.config = config
        self.rabbitmq_service = None
        self.redis_client = None
        self.message_tracker = None
        self.crawler_factory = None
        self.request_processor = None
        self.message_queue_service = None

    async def initialize_all_services(self) -> None:
        """모든 서비스를 초기화합니다 - SRP 원칙 적용"""
        logger.info("🚀 서비스 초기화 시작")

        # 인프라 서비스 초기화
        await self._initialize_infrastructure_services()

        # 비즈니스 서비스 초기화
        await self._initialize_business_services()

        logger.info("✅ 모든 서비스 초기화 완료")

    async def _initialize_infrastructure_services(self) -> None:
        """인프라 서비스들을 초기화합니다"""
        logger.info("인프라 서비스 초기화 중...")

        try:
            # RabbitMQ 서비스
            self.rabbitmq_service = await get_global_rabbitmq_service(
                self.config.message_queue.rabbitmq_url
            )

            # Redis 클라이언트 (선택적)
            try:
                self.redis_client = await get_global_redis_client(
                    self.config.cache.redis_url
                )
                logger.info("✅ Redis 연결 성공")
            except Exception as e:
                logger.warning(f"Redis 연결 실패, 추적 기능 비활성화: {e}")
                self.redis_client = None

            logger.info("✅ 인프라 서비스 초기화 완료")

        except Exception as e:
            error_result = handle_error(
                create_system_exception(
                    ErrorCode.SERVICE_INITIALIZATION_ERROR,
                    f"인프라 서비스 초기화 실패",
                    {"config": self.config},
                    e,
                ),
                {
                    "service_name": "ServiceInitializer",
                    "operation": "_initialize_infrastructure_services",
                },
            )
            logger.error(f"인프라 서비스 초기화 실패: {error_result['message']}")
            raise

    async def _initialize_business_services(self) -> None:
        """비즈니스 서비스들을 초기화합니다"""
        logger.info("비즈니스 서비스 초기화 중...")

        try:
            # 메시지 추적 서비스 (DIP 원칙 적용)
            if self.redis_client:
                self.message_tracker = RedisMessageTracker(self.redis_client)
            else:
                self.message_tracker = NoOpMessageTracker()

            # 크롤러 팩토리 (DIP 원칙 적용)
            self.crawler_factory = CrawlerFactory(self.config)

            # 크롤링 요청 처리 서비스 (DIP 원칙 적용)
            self.request_processor = CrawlingRequestProcessor(
                self.config, self.crawler_factory, self.message_tracker
            )

            # 메시지 큐 서비스 (DIP 원칙 적용)
            self.message_queue_service = RabbitMQMessageQueueService(
                self.rabbitmq_service, self.config.message_queue
            )

            logger.info("✅ 비즈니스 서비스 초기화 완료")

        except Exception as e:
            error_result = handle_error(
                create_system_exception(
                    ErrorCode.SERVICE_INITIALIZATION_ERROR,
                    f"비즈니스 서비스 초기화 실패",
                    {"config": self.config},
                    e,
                ),
                {
                    "service_name": "ServiceInitializer",
                    "operation": "_initialize_business_services",
                },
            )
            logger.error(f"비즈니스 서비스 초기화 실패: {error_result['message']}")
            raise

    async def cleanup_services(self) -> None:
        """모든 서비스를 정리합니다"""
        logger.info("\n🧹 서비스 정리 시작...")

        try:
            # Redis 클라이언트 정리
            if self.redis_client:
                await self.redis_client.close()

            # RabbitMQ 서비스 정리
            if self.rabbitmq_service:
                await self.rabbitmq_service.cleanup()

            logger.info("✅ 서비스 정리 완료")

        except Exception as e:
            error_result = handle_error(
                create_system_exception(
                    ErrorCode.SERVICE_CLEANUP_ERROR, f"서비스 정리 중 오류 발생", {}, e
                ),
                {"service_name": "ServiceInitializer", "operation": "cleanup_services"},
            )
            logger.error(f"서비스 정리 중 오류: {error_result['message']}")


class CrawlingWorker:
    """크롤링 워커 메인 클래스 - SRP 원칙 적용"""

    def __init__(self, config: Optional[EnvironmentConfig] = None):
        self.config = config or get_app_config()
        self.service_initializer = ServiceInitializer(self.config)
        self.active_listeners: list[asyncio.Task] = []

    async def start_worker(self) -> None:
        """워커를 시작합니다 - SRP 원칙 적용"""
        logger.info("🚀 크롤링 워커 시작")
        logger.info("=" * 70)

        try:
            # 서비스 초기화
            await self.service_initializer.initialize_all_services()

            # 모든 큐에 대해 리스너 시작
            await self._start_all_queue_listeners()

            logger.info("📞 메시지 대기 중... (Ctrl+C로 종료)")

            # 모든 태스크가 완료될 때까지 대기
            await asyncio.gather(*self.active_listeners)

        except KeyboardInterrupt:
            logger.info("\n🚫 워커 중지 요청됨")
        except Exception as e:
            error_result = handle_error(
                create_system_exception(
                    ErrorCode.SYSTEM_ERROR,
                    f"워커 실행 중 심각한 오류 발생",
                    {"config": self.config},
                    e,
                ),
                {"service_name": "CrawlingWorker", "operation": "start_worker"},
            )
            logger.error(f"\n❌ 심각한 오류: {error_result['message']}")
        finally:
            await self._cleanup_worker()

    async def _start_all_queue_listeners(self) -> None:
        """모든 큐에 대해 리스너를 시작합니다"""
        logger.info(
            f"모든 큐 리스너 시작 - Queues: {self.config.message_queue.request_queues}"
        )

        for queue_name in self.config.message_queue.request_queues:
            try:
                listener = QueueListener(
                    queue_name,
                    self.service_initializer.request_processor,
                    self.service_initializer.message_queue_service,
                    self.config.message_queue,
                )

                task = asyncio.create_task(listener.start_listening())
                self.active_listeners.append(task)
                logger.info(f"큐 리스너 시작됨 - Queue: {queue_name}")

            except Exception as e:
                error_result = handle_error(
                    create_system_exception(
                        ErrorCode.SERVICE_INITIALIZATION_ERROR,
                        f"큐 리스너 시작 실패",
                        {"queue_name": queue_name},
                        e,
                    ),
                    {
                        "service_name": "CrawlingWorker",
                        "operation": "_start_all_queue_listeners",
                    },
                )
                logger.error(
                    f"큐 리스너 시작 실패 - Queue: {queue_name}, Error: {error_result['message']}"
                )

    async def _cleanup_worker(self) -> None:
        """워커를 정리합니다"""
        logger.info("\n🧹 워커 정리 시작...")

        try:
            # 모든 리스너 태스크 취소
            for task in self.active_listeners:
                task.cancel()

            # 서비스 정리
            await self.service_initializer.cleanup_services()

            logger.info("✅ 워커 정리 완료")

        except Exception as e:
            error_result = handle_error(
                create_system_exception(
                    ErrorCode.SERVICE_CLEANUP_ERROR, f"워커 정리 중 오류 발생", {}, e
                ),
                {"service_name": "CrawlingWorker", "operation": "_cleanup_worker"},
            )
            logger.error(f"워커 정리 중 오류: {error_result['message']}")

        logger.info("🔚 워커 종료 완료")


async def main():
    """메인 함수 - SOLID 원칙 적용"""
    try:
        # 환경 설정 로드
        config = get_app_config()
        logger.info(f"환경 설정 로드 완료 - Environment: {config.environment}")

        # 워커 생성 및 시작 (DIP 원칙 적용)
        worker = CrawlingWorker(config)
        await worker.start_worker()

    except KeyboardInterrupt:
        logger.info("\n🚫 워커 중지 요청됨")
    except Exception as e:
        error_result = handle_error(
            create_system_exception(
                ErrorCode.SYSTEM_ERROR, f"메인 함수 실행 중 심각한 오류 발생", {}, e
            ),
            {"service_name": "main", "operation": "main"},
        )
        logger.error(f"\n❌ 심각한 오류: {error_result['message']}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("워커가 사용자에 의해 중지되었습니다.")
    except Exception as e:
        error_result = handle_error(
            create_system_exception(
                ErrorCode.SYSTEM_ERROR, f"워커 실행 중 오류 발생", {}, e
            ),
            {"service_name": "main", "operation": "__main__"},
        )
        logger.error(f"워커 실행 중 오류: {error_result['message']}", exc_info=True)
        sys.exit(1)
