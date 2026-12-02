from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


class GatewayError(Exception):
    def __init__(self, code: str, message: str, retryable: bool = False) -> None:
        super().__init__(message)
        self.code = code
        self.retryable = retryable


@dataclass(frozen=True)
class Caller:
    service_id: str
    product_id: str


@dataclass(frozen=True)
class Grant:
    subject: str
    capabilities: tuple[str, ...]
    allowed_models: tuple[str, ...]
    expires_at: float


@dataclass(frozen=True)
class Request:
    version: str
    request_id: str
    caller: Caller
    capability: str
    grant: Grant
    model: str
    prompt: str
    timeout_ms: int = 1000
    max_retries: int = 0


@dataclass(frozen=True)
class Response:
    request_id: str
    model: str
    output: str
    input_characters: int
    output_characters: int


class Provider(Protocol):
    @property
    def provider_id(self) -> str: ...

    async def generate(self, model: str, prompt: str) -> str: ...
