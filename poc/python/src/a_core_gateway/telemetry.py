from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Protocol

from .contracts import GatewayErrorCode


GatewayOutcome = Literal["success", "failure"]
TelemetryErrorCode = GatewayErrorCode | Literal["INTERNAL"]


@dataclass(frozen=True)
class GatewayTelemetryEvent:
    event: Literal["gateway.invocation.completed"]
    request_id: str
    caller_service_id: str
    product_id: str
    model: str
    provider_id: str
    outcome: GatewayOutcome
    duration_ms: float
    attempts: int
    input_characters: int
    output_characters: int
    error_code: TelemetryErrorCode | None = None


class GatewayTelemetry(Protocol):
    """Metadata-only sink; never include prompts, completions, grants, or secrets."""

    def record(self, event: GatewayTelemetryEvent) -> None: ...
