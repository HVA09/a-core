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
    MAX_TIMER_DELAY_MS,
    normalize_safe_integer,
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
        normalized_concurrency = normalize_safe_integer(max_concurrency, 1)
        normalized_timeout = normalize_safe_integer(max_timeout_ms, 1, MAX_TIMER_DELAY_MS)
        normalized_retries = normalize_safe_integer(max_retries, 0)
        normalized_retry_delay = normalize_safe_integer(retry_delay_ms, 0)
        if any(value is None for value in (
            normalized_concurrency,
            normalized_timeout,
            normalized_retries,
            normalized_retry_delay,
        )):
            raise GatewayError("INVALID_REQUEST", "Gateway limits are invalid")
        self._provider = provider
        self._catalog = catalog
        self._telemetry = telemetry
        self._semaphore = asyncio.Semaphore(normalized_concurrency)
        self._max_timeout_ms = normalized_timeout
        self._max_retries = normalized_retries
        self._retry_delay_ms = normalized_retry_delay

    async def invoke(self, request: Request) -> Response:
        validate_request(request)
        authorize(request)
        entry = self._catalog.resolve(request.model)
        if entry is None or not entry.enabled or entry.provider_id != self._provider.provider_id:
            raise GatewayError("POLICY_DENIED", "Model is unavailable for the configured provider")

        raw_constraints = request.constraints or RequestConstraints()
        constraints = RequestConstraints(
            timeout_ms=normalize_safe_integer(raw_constraints.timeout_ms, 1),
            max_retries=normalize_safe_integer(raw_constraints.max_retries, 0),
        )
        prompt = request.input.prompt
        started_at = time.perf_counter()
        loop = asyncio.get_running_loop()
        timeout_ms = min(constraints.timeout_ms, self._max_timeout_ms)
        deadline = loop.time() + timeout_ms / 1000
        retries = min(constraints.max_retries, self._max_retries)
        attempts = 0
        output_characters = 0
        outcome = "failure"
        error_code: str | None = None
        slot_acquired = False
        slot_released = False
        provider_task: asyncio.Task[str] | None = None

        def release_slot() -> None:
            nonlocal slot_released
            if slot_acquired and not slot_released:
                slot_released = True
                self._semaphore.release()

        def on_provider_task_done(task: asyncio.Task[str]) -> None:
            release_slot()
            # A provider may suppress cancellation and fail after the gateway
            # has already returned TIMEOUT/CANCELLED. Retrieve that late
            # exception so asyncio does not report an unhandled task failure.
            if not task.cancelled():
                try:
                    task.exception()
                except asyncio.CancelledError:
                    pass

        try:
            remaining = deadline - loop.time()
            if remaining <= 0:
                raise TimeoutError
            await asyncio.wait_for(self._semaphore.acquire(), timeout=remaining)
            slot_acquired = True

            for attempt in range(retries + 1):
                attempts += 1
                remaining = deadline - loop.time()
                if remaining <= 0:
                    raise TimeoutError

                provider_task = asyncio.create_task(self._provider.generate(request.model, prompt))
                done, _ = await asyncio.wait({provider_task}, timeout=remaining)
                if not done:
                    raise TimeoutError

                try:
                    output = provider_task.result()
                except asyncio.CancelledError as error:
                    provider_task = None
                    raise GatewayError(
                        "PROVIDER_UNAVAILABLE", "Provider operation was cancelled"
                    ) from error
                except TimeoutError as error:
                    provider_task = None
                    raise GatewayError(
                        "PROVIDER_UNAVAILABLE", "Provider request failed"
                    ) from error
                except GatewayError as error:
                    provider_task = None
                    if not error.retryable or attempt >= retries:
                        raise
                    remaining = deadline - loop.time()
                    if remaining <= 0:
                        raise TimeoutError from error
                    backoff_ms = min(
                        self._retry_delay_ms * (2 ** min(attempt, 31)),
                        self._max_timeout_ms,
                    )
                    delay = backoff_ms / 1000
                    await asyncio.wait_for(asyncio.sleep(delay), timeout=remaining)
                    continue
                provider_task = None

                if not isinstance(output, str):
                    raise GatewayError("PROVIDER_UNAVAILABLE", "Provider returned an invalid response")
                output_characters = len(output)
                outcome = "success"
                return Response(
                    request_id=request.request_id,
                    version=request.version,
                    model=request.model,
                    output=output,
                    usage=Usage(
                        input_characters=len(prompt),
                        output_characters=output_characters,
                    ),
                )

        except TimeoutError as error:
            error_code = "TIMEOUT"
            raise GatewayError("TIMEOUT", "Gateway deadline exceeded") from error
        except asyncio.CancelledError as error:
            error_code = "CANCELLED"
            raise GatewayError("CANCELLED", "Caller cancelled the request") from error
        except GatewayError as error:
            error_code = error.code
            raise
        except Exception as error:
            error_code = "PROVIDER_UNAVAILABLE"
            raise GatewayError("PROVIDER_UNAVAILABLE", "Provider request failed") from error
        finally:
            if provider_task is not None:
                if not provider_task.done():
                    provider_task.cancel()
                # Also observe tasks that settle at the deadline boundary: they may
                # already be done before this cleanup branch checks their state.
                provider_task.add_done_callback(on_provider_task_done)
            else:
                release_slot()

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
