"""
설정 모델
Configuration Models
"""

from typing import Optional, Literal


class ModelConfig(dict):
    """모델 설정"""

    provider: Literal["openai", "anthropic", "huggingface", "local"]
    model_name: str
    api_key: Optional[str]

    # 모델 파라미터
    temperature: float
    max_tokens: int
    top_p: float

    # 제한 설정
    rate_limit: Optional[int]
    timeout: int