from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Protocol


MAX_SAFE_INTEGER = 9_007_199_254_740_991
MAX_TIMER_DELAY_MS = 2_147_483_647


GatewayErrorCode = Literal[
    "INVALID_REQUEST",
    "POLICY_DENIED",
    "TIMEOUT",
    "CANCELLED",
    "PROVIDER_UNAVAILABLE",
    "CONCURRENCY_LIMIT",
]

GATEWAY_ERROR_CODES = frozenset({
    "INVALID_REQUEST",
    "POLICY_DENIED",
    "TIMEOUT",
    "CANCELLED",
    "PROVIDER_UNAVAILABLE",
    "CONCURRENCY_LIMIT",
})


class GatewayError(Exception):
    def __init__(
        self,
        code: GatewayErrorCode,
        message: str,
        retryable: bool = False,
    ) -> None:
        if code not in GATEWAY_ERROR_CODES:
            raise ValueError("Gateway error code is not part of the public contract")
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
    # Unix epoch milliseconds, matching the TypeScript expiresAt contract.
    expires_at: float


@dataclass(frozen=True)
class RequestInput:
    prompt: str


@dataclass(frozen=True)
class RequestConstraints:
    timeout_ms: int = 1000
    max_retries: int = 0


@dataclass(frozen=True)
class Request:
    version: str
    request_id: str
    caller: Caller
    capability: str
    grant: Grant
    model: str
    input: RequestInput
    constraints: RequestConstraints | None = None


@dataclass(frozen=True)
class Usage:
    input_characters: int
    output_characters: int


@dataclass(frozen=True)
class Response:
    request_id: str
    model: str
    output: str
    usage: Usage


class Provider(Protocol):
    @property
    def provider_id(self) -> str: ...

    async def generate(self, model: str, prompt: str) -> str: ...
