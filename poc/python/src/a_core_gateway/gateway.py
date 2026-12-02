from __future__ import annotations

import asyncio
import time

from .catalog import StaticModelCatalog
from .contracts import (
    GatewayError,
    Provider,
    Request,
    RequestConstraints,
    Response,
    Usage,
)
from .policy import authorize, validate_request
from .telemetry import GatewayTelemetry, GatewayTelemetryEvent


class ModelGateway:
    def __init__(
        self,
        provider: Provider,
        catalog: StaticModelCatalog,
        *,
        telemetry: GatewayTelemetry | None = None,
        max_concurrency: int = 4,
        max_timeout_ms: int = 10_000,
        max_retries: int = 1,
        retry_delay_ms: int = 20,
    ) -> None:
        if (
            not isinstance(max_concurrency, int)
            or isinstance(max_concurrency, bool)
            or max_concurrency < 1
            or not isinstance(max_timeout_ms, int)
            or isinstance(max_timeout_ms, bool)
            or max_timeout_ms < 1
            or not isinstance(max_retries, int)
            or isinstance(max_retries, bool)
            or max_retries < 0
            or not isinstance(retry_delay_ms, int)
            or isinstance(retry_delay_ms, bool)
            or retry_delay_ms < 0
        ):
            raise GatewayError("INVALID_REQUEST", "Gateway limits are invalid")
        self._provider = provider
        self._catalog = catalog
        self._telemetry = telemetry
        self._semaphore = asyncio.Semaphore(max_concurrency)
        self._max_timeout_ms = max_timeout_ms
        self._max_retries = max_retries
        self._retry_delay_ms = retry_delay_ms

    async def invoke(self, request: Request) -> Response:
        validate_request(request)
        authorize(request)
        entry = self._catalog.resolve(request.model)
        if entry is None or not entry.enabled or entry.provider_id != self._provider.provider_id:
            raise GatewayError("POLICY_DENIED", "Model is unavailable for the configured provider")

        constraints = request.constraints or RequestConstraints()
        prompt = request.input.prompt
        started_at = time.perf_counter()
        timeout_ms = min(constraints.timeout_ms, self._max_timeout_ms)
        retries = min(constraints.max_retries, self._max_retries)
        attempts = 0
        output_characters = 0
        outcome = "failure"
        error_code: str | None = None
        try:
            async with asyncio.timeout(timeout_ms / 1000):
                async with self._semaphore:
                    for attempt in range(retries + 1):
                        attempts += 1
                        try:
                            output = await self._provider.generate(request.model, prompt)
                            if not isinstance(output, str):
                                raise GatewayError("PROVIDER_UNAVAILABLE", "Provider returned an invalid response")
                            output_characters = len(output)
                            outcome = "success"
                            return Response(
                                request_id=request.request_id,
                                model=request.model,
                                output=output,
                                usage=Usage(
                                    input_characters=len(prompt),
                                    output_characters=output_characters,
                                ),
                            )
                        except GatewayError as error:
                            if not error.retryable or attempt >= retries:
                                raise
                            await asyncio.sleep((self._retry_delay_ms / 1000) * (2**attempt))
        except TimeoutError as error:
            error_code = "TIMEOUT"
            raise GatewayError("TIMEOUT", "Gateway deadline exceeded") from error
        except asyncio.CancelledError:
            error_code = "CANCELLED"
            raise
        except GatewayError as error:
            error_code = error.code
            raise
        except Exception as error:
            error_code = "PROVIDER_UNAVAILABLE"
            raise GatewayError("PROVIDER_UNAVAILABLE", "Provider request failed") from error
        finally:
            self._record_telemetry(
                GatewayTelemetryEvent(
                    event="gateway.invocation.completed",
                    request_id=request.request_id,
                    caller_service_id=request.caller.service_id,
                    product_id=request.caller.product_id,
                    model=request.model,
                    provider_id=self._provider.provider_id,
                    outcome=outcome,
                    duration_ms=max(0.0, (time.perf_counter() - started_at) * 1000),
                    attempts=attempts,
                    input_characters=len(prompt),
                    output_characters=output_characters,
                    error_code=error_code,
                )
            )

    def _record_telemetry(self, event: GatewayTelemetryEvent) -> None:
        if self._telemetry is None:
            return
        try:
            self._telemetry.record(event)
        except Exception:
            # Telemetry failures must never change invocation behavior.
            pass
