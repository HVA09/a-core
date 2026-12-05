from __future__ import annotations

import asyncio
import time
import unittest

from a_core_gateway import (
    Caller,
    GatewayError,
    Grant,
    ModelEntry,
    ModelGateway,
    Request,
    RequestConstraints,
    RequestInput,
    StaticModelCatalog,
)


def make_request(request_id: str, prompt: str, timeout_ms: int = 500, retries: int = 0) -> Request:
    model = "parity-model"
    return Request(
        version="2026-12-01",
        request_id=request_id,
        caller=Caller("a-core-parity-test", "a-core"),
        capability="model.invoke",
        grant=Grant(
            "a-core-parity-test",
            ("model.invoke",),
            (model,),
            int((time.time() + 60) * 1000),
        ),
        model=model,
        input=RequestInput(prompt),
        constraints=RequestConstraints(timeout_ms=timeout_ms, max_retries=retries),
    )


class GatewayParityRegressionTests(unittest.IsolatedAsyncioTestCase):
    async def test_concurrent_requests_keep_prompt_and_response_isolated(self):
        class EchoProvider:
            provider_id = "parity-echo"

            async def generate(self, model, prompt):
                await asyncio.sleep(0)
                return prompt

        provider = EchoProvider()
        gateway = ModelGateway(
            provider,
            StaticModelCatalog([ModelEntry("parity-model", provider.provider_id)]),
            max_concurrency=4,
        )
        prompts = [f"isolated-prompt-{index}" for index in range(12)]
        responses = await asyncio.gather(*[
            gateway.invoke(make_request(f"parity-{index}", prompt))
            for index, prompt in enumerate(prompts)
        ])

        self.assertEqual([response.output for response in responses], prompts)
        self.assertEqual([response.request_id for response in responses], [
            f"parity-{index}" for index in range(len(prompts))
        ])
        self.assertEqual([response.usage.input_characters for response in responses], [
            len(prompt) for prompt in prompts
        ])

    async def test_gateway_deadline_does_not_retry_timed_out_provider_attempt(self):
        class SlowProvider:
            provider_id = "parity-slow"

            def __init__(self):
                self.calls = 0

            async def generate(self, model, prompt):
                self.calls += 1
                await asyncio.sleep(0.1)
                return "too-late"

        provider = SlowProvider()
        gateway = ModelGateway(
            provider,
            StaticModelCatalog([ModelEntry("parity-model", provider.provider_id)]),
            max_retries=3,
            retry_delay_ms=0,
        )
        with self.assertRaises(GatewayError) as caught:
            await gateway.invoke(make_request("deadline-no-retry", "slow", timeout_ms=10, retries=3))

        self.assertEqual(caught.exception.code, "TIMEOUT")
        self.assertEqual(provider.calls, 1)

    async def test_provider_timeout_error_is_not_retried_as_gateway_deadline(self):
        class TimeoutProvider:
            provider_id = "parity-provider-timeout"

            def __init__(self):
                self.calls = 0

            async def generate(self, model, prompt):
                self.calls += 1
                raise TimeoutError("provider timeout")

        provider = TimeoutProvider()
        gateway = ModelGateway(
            provider,
            StaticModelCatalog([ModelEntry("parity-model", provider.provider_id)]),
            max_retries=3,
            retry_delay_ms=0,
        )
        with self.assertRaises(GatewayError) as caught:
            await gateway.invoke(make_request("provider-timeout-no-retry", "timeout", retries=3))

        self.assertEqual(caught.exception.code, "PROVIDER_UNAVAILABLE")
        self.assertEqual(provider.calls, 1)


if __name__ == "__main__":
    unittest.main()
