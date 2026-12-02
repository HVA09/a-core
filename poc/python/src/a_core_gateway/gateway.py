from __future__ import annotations

import asyncio

from .catalog import StaticModelCatalog
from .contracts import GatewayError, Provider, Request, Response
from .policy import authorize, validate_request


class ModelGateway:
    def __init__(
        self,
        provider: Provider,
        catalog: StaticModelCatalog,
        *,
        max_concurrency: int = 4,
        max_timeout_ms: int = 10_000,
        max_retries: int = 1,
    ) -> None:
        if max_concurrency < 1 or max_timeout_ms < 1 or max_retries < 0:
            raise GatewayError("INVALID_REQUEST", "Gateway limits are invalid")
        self._provider = provider
        self._catalog = catalog
        self._semaphore = asyncio.Semaphore(max_concurrency)
        self._max_timeout_ms = max_timeout_ms
        self._max_retries = max_retries

    async def invoke(self, request: Request) -> Response:
        validate_request(request)
        authorize(request)
        entry = self._catalog.resolve(request.model)
        if entry is None or not entry.enabled or entry.provider_id != self._provider.provider_id:
            raise GatewayError("POLICY_DENIED", "Model is unavailable for the configured provider")

        timeout_ms = min(request.timeout_ms, self._max_timeout_ms)
        retries = min(request.max_retries, self._max_retries)
        try:
            async with asyncio.timeout(timeout_ms / 1000):
                async with self._semaphore:
                    for attempt in range(retries + 1):
                        try:
                            output = await self._provider.generate(request.model, request.prompt)
                            if not isinstance(output, str):
                                raise GatewayError("PROVIDER_UNAVAILABLE", "Provider returned an invalid response")
                            return Response(
                                request_id=request.request_id,
                                model=request.model,
                                output=output,
                                input_characters=len(request.prompt),
                                output_characters=len(output),
                            )
                        except GatewayError as error:
                            if not error.retryable or attempt >= retries:
                                raise
                            await asyncio.sleep(min(0.02 * (2**attempt), 0.5))
        except TimeoutError as error:
            raise GatewayError("TIMEOUT", "Gateway deadline exceeded") from error
        except asyncio.CancelledError:
            raise
        except GatewayError:
            raise
        except Exception as error:
            raise GatewayError("PROVIDER_UNAVAILABLE", "Provider request failed") from error
        raise GatewayError("PROVIDER_UNAVAILABLE", "Provider request failed")
