from __future__ import annotations

import asyncio
import gc
import time
import unittest

from a_core_gateway import (
    Caller,
    GatewayError,
    Grant,
    ModelEntry,
    ModelGateway,
    MockProvider,
    Request,
    RequestConstraints,
    RequestInput,
    StaticModelCatalog,
)


MODEL = "mock-small"


def make_request(**overrides) -> Request:
    values = {
        "version": "2026-12-01",
        "request_id": "python-test-1",
        "caller": Caller("a-chat-api", "a-chat"),
        "capability": "model.invoke",
        "grant": Grant("a-chat-api", ("model.invoke",), (MODEL,), int((time.time() + 60) * 1000)),
        "model": MODEL,
        "input": RequestInput("hello"),
        "constraints": RequestConstraints(timeout_ms=500, max_retries=0),
    }
    values.update(overrides)
    return Request(**values)


def make_gateway(provider=None, entries=None, **limits) -> ModelGateway:
    provider = provider or MockProvider()
    entries = entries if entries is not None else [ModelEntry(MODEL, provider.provider_id)]
    return ModelGateway(provider, StaticModelCatalog(entries), **limits)


class GatewayTests(unittest.IsolatedAsyncioTestCase):
    async def test_rejects_unsupported_request_contract_version(self):
        with self.assertRaises(GatewayError) as caught:
            await make_gateway().invoke(make_request(version="2099-01-01"))
        self.assertEqual(caught.exception.code, "INVALID_REQUEST")

    async def test_successful_mock_invocation(self):
        response = await make_gateway().invoke(make_request())
        self.assertEqual(response.version, "2026-12-01")
        self.assertEqual(response.output, "mock:5")
        self.assertEqual(response.usage.input_characters, 5)

    async def test_rejects_gateway_limits_outside_javascript_safe_range(self):
        for key in ("max_concurrency", "max_timeout_ms", "max_retries", "retry_delay_ms"):
            with self.subTest(key=key):
                with self.assertRaises(GatewayError):
                    make_gateway(**{key: 9_007_199_254_740_992})

    async def test_rejects_gateway_timeout_above_javascript_timer_limit(self):
        with self.assertRaises(GatewayError):
            make_gateway(max_timeout_ms=2_147_483_648)

    async def test_rejects_request_constraints_outside_javascript_safe_range(self):
        for constraints in (
            RequestConstraints(timeout_ms=9_007_199_254_740_992),
            RequestConstraints(max_retries=9_007_199_254_740_992),
        ):
            with self.subTest(constraints=constraints):
                with self.assertRaises(GatewayError) as caught:
                    await make_gateway().invoke(make_request(constraints=constraints))
                self.assertEqual(caught.exception.code, "INVALID_REQUEST")

    async def test_rejects_invalid_gateway_limit_types(self):
        invalid_limits = (
            {"max_concurrency": True},
            {"max_concurrency": 1.5},
            {"max_timeout_ms": False},
            {"max_retries": True},
        )
        for limits in invalid_limits:
            with self.subTest(limits=limits):
                with self.assertRaises(GatewayError):
                    make_gateway(**limits)

    async def test_accepts_integral_float_gateway_limits_like_javascript(self):
        gateway = make_gateway(
            max_concurrency=2.0,
            max_timeout_ms=1000.0,
            max_retries=1.0,
            retry_delay_ms=0.0,
        )
        response = await gateway.invoke(make_request(
            constraints=RequestConstraints(timeout_ms=500.0, max_retries=1.0)
        ))
        self.assertEqual(response.output, "mock:5")

    async def test_denies_missing_capability(self):
        grant = Grant("a-chat-api", (), (MODEL,), int((time.time() + 60) * 1000))
        with self.assertRaisesRegex(GatewayError, "does not authorize"):
            await make_gateway().invoke(make_request(grant=grant))

    async def test_denies_expired_grant(self):
        grant = Grant("a-chat-api", ("model.invoke",), (MODEL,), int((time.time() - 1) * 1000))
        with self.assertRaises(GatewayError) as caught:
            await make_gateway().invoke(make_request(grant=grant))
        self.assertEqual(caught.exception.code, "POLICY_DENIED")

    async def test_denies_malformed_grant_fields_without_raising_type_errors(self):
        malformed_grants = [
            Grant("a-chat-api", "model.invoke", (MODEL,), int((time.time() + 60) * 1000)),
            Grant("a-chat-api", ("model.invoke",), MODEL, int((time.time() + 60) * 1000)),
            Grant("a-chat-api", ("model.invoke",), (MODEL,), "never"),
            Grant(123, ("model.invoke",), (MODEL,), int((time.time() + 60) * 1000)),
        ]
        for grant in malformed_grants:
            with self.subTest(grant=grant):
                with self.assertRaises(GatewayError) as caught:
                    await make_gateway().invoke(make_request(grant=grant))
                self.assertEqual(caught.exception.code, "POLICY_DENIED")

    async def test_denies_boolean_and_non_finite_grant_expiry(self):
        for expiry in (True, float("nan"), float("inf"), float("-inf"), 1.5, 9_007_199_254_740_992, -1):
            grant = Grant("a-chat-api", ("model.invoke",), (MODEL,), expiry)
            with self.subTest(expiry=expiry):
                with self.assertRaises(GatewayError) as caught:
                    await make_gateway().invoke(make_request(grant=grant))
                self.assertEqual(caught.exception.code, "POLICY_DENIED")

    async def test_rejects_malformed_caller_and_request_identifiers(self):
        malformed = [
            make_request(request_id=7),
            make_request(caller=Caller(123, "a-chat")),
            make_request(caller=Caller("a-chat-api", None)),
            make_request(constraints=RequestConstraints(timeout_ms=True)),
            make_request(constraints=RequestConstraints(max_retries=True)),
        ]
        for request in malformed:
            with self.subTest(request=request):
                with self.assertRaises(GatewayError) as caught:
                    await make_gateway().invoke(request)
                self.assertEqual(caught.exception.code, "INVALID_REQUEST")

    async def test_denies_unknown_model(self):
        model = "unknown"
        grant = Grant("a-chat-api", ("model.invoke",), (model,), int((time.time() + 60) * 1000))
        with self.assertRaises(GatewayError) as caught:
            await make_gateway().invoke(make_request(model=model, grant=grant))
        self.assertEqual(caught.exception.code, "POLICY_DENIED")

    async def test_denies_disabled_model(self):
        entries = [ModelEntry(MODEL, "mock", enabled=False)]
        with self.assertRaises(GatewayError) as caught:
            await make_gateway(entries=entries).invoke(make_request())
        self.assertEqual(caught.exception.code, "POLICY_DENIED")

    async def test_denies_provider_mapping_mismatch(self):
        entries = [ModelEntry(MODEL, "different-provider")]
        with self.assertRaises(GatewayError) as caught:
            await make_gateway(entries=entries).invoke(make_request())
        self.assertEqual(caught.exception.code, "POLICY_DENIED")

    async def test_rejects_malformed_request(self):
        with self.assertRaises(GatewayError) as caught:
            await make_gateway().invoke(make_request(input=RequestInput(42)))
        self.assertEqual(caught.exception.code, "INVALID_REQUEST")

    async def test_enforces_gateway_deadline(self):
        gateway = make_gateway(provider=MockProvider(latency_ms=80))
        with self.assertRaises(GatewayError) as caught:
            await gateway.invoke(make_request(constraints=RequestConstraints(timeout_ms=5)))
        self.assertEqual(caught.exception.code, "TIMEOUT")

    async def test_provider_timeout_exception_is_not_gateway_deadline(self):
        class ProviderTimeout:
            provider_id = "provider-timeout"

            async def generate(self, model, prompt):
                raise TimeoutError("provider-side timeout")

        gateway = make_gateway(
            provider=ProviderTimeout(),
            entries=[ModelEntry(MODEL, "provider-timeout")],
        )
        with self.assertRaises(GatewayError) as caught:
            await gateway.invoke(make_request())
        self.assertEqual(caught.exception.code, "PROVIDER_UNAVAILABLE")

    async def test_retries_only_retryable_provider_errors(self):
        class FlakyProvider:
            provider_id = "flaky"

            def __init__(self):
                self.calls = 0

            async def generate(self, model, prompt):
                self.calls += 1
                if self.calls == 1:
                    raise GatewayError("PROVIDER_UNAVAILABLE", "temporary", retryable=True)
                return "recovered"

        provider = FlakyProvider()
        gateway = make_gateway(
            provider=provider,
            entries=[ModelEntry(MODEL, "flaky")],
            max_retries=1,
        )
        response = await gateway.invoke(make_request(constraints=RequestConstraints(max_retries=1)))
        self.assertEqual(response.output, "recovered")
        self.assertEqual(provider.calls, 2)

    async def test_rejects_invalid_retry_delay_configuration(self):
        for value in (True, 1.5, -1):
            with self.subTest(value=value):
                with self.assertRaises(GatewayError):
                    make_gateway(retry_delay_ms=value)

    async def test_caps_large_retry_backoff_to_gateway_deadline(self):
        class RetryableProvider:
            provider_id = "large-retry-delay"

            def __init__(self):
                self.calls = 0

            async def generate(self, model, prompt):
                self.calls += 1
                if self.calls == 1:
                    raise GatewayError("PROVIDER_UNAVAILABLE", "temporary", retryable=True)
                return "unexpected retry"

        provider = RetryableProvider()
        gateway = make_gateway(
            provider=provider,
            entries=[ModelEntry(MODEL, provider.provider_id)],
            max_retries=1,
            retry_delay_ms=9_007_199_254_740_991,
        )
        with self.assertRaises(GatewayError) as caught:
            await gateway.invoke(make_request(
                constraints=RequestConstraints(timeout_ms=25, max_retries=1)
            ))
        self.assertEqual(caught.exception.code, "TIMEOUT")
        self.assertEqual(provider.calls, 1)

    async def test_request_defaults_to_zero_retries_even_when_gateway_ceiling_is_higher(self):
        class RetryableProvider:
            provider_id = "default-retry-count"

            def __init__(self):
                self.calls = 0

            async def generate(self, model, prompt):
                self.calls += 1
                raise GatewayError("PROVIDER_UNAVAILABLE", "transient", retryable=True)

        provider = RetryableProvider()
        gateway = make_gateway(
            provider=provider,
            entries=[ModelEntry(MODEL, "default-retry-count")],
            max_retries=2,
            retry_delay_ms=0,
        )
        with self.assertRaises(GatewayError):
            await gateway.invoke(make_request())
        self.assertEqual(provider.calls, 1)

    async def test_does_not_retry_non_retryable_provider_errors(self):
        class PermanentFailureProvider:
            provider_id = "permanent-failure"

            def __init__(self):
                self.calls = 0

            async def generate(self, model, prompt):
                self.calls += 1
                raise GatewayError("PROVIDER_UNAVAILABLE", "permanent", retryable=False)

        provider = PermanentFailureProvider()
        gateway = make_gateway(
            provider=provider,
            entries=[ModelEntry(MODEL, "permanent-failure")],
            max_retries=3,
            retry_delay_ms=0,
        )
        with self.assertRaises(GatewayError):
            await gateway.invoke(make_request(constraints=RequestConstraints(max_retries=3)))
        self.assertEqual(provider.calls, 1)

    async def test_enforces_concurrency_limit(self):
        class CountingProvider:
            provider_id = "counting"

            def __init__(self):
                self.active = 0
                self.peak = 0

            async def generate(self, model, prompt):
                self.active += 1
                self.peak = max(self.peak, self.active)
                try:
                    await asyncio.sleep(0.015)
                    return "ok"
                finally:
                    self.active -= 1

        provider = CountingProvider()
        gateway = make_gateway(
            provider=provider,
            entries=[ModelEntry(MODEL, "counting")],
            max_concurrency=2,
        )
        await asyncio.gather(*[
            gateway.invoke(make_request(request_id=f"parallel-{index}"))
            for index in range(6)
        ])
        self.assertEqual(provider.peak, 2)

    async def test_caller_cancellation_propagates(self):
        gateway = make_gateway(provider=MockProvider(latency_ms=100))
        task = asyncio.create_task(gateway.invoke(make_request()))
        await asyncio.sleep(0.005)
        task.cancel()
        with self.assertRaises(GatewayError) as caught:
            await task
        self.assertEqual(caught.exception.code, "CANCELLED")

    async def test_emits_redacted_metadata_telemetry_on_success(self):
        events = []

        class Sink:
            def record(self, event):
                events.append(event)

        gateway = make_gateway(
            provider=MockProvider(0, "safe-output"),
            telemetry=Sink(),
        )
        await gateway.invoke(make_request(input=RequestInput("private prompt marker")))
        self.assertEqual(len(events), 1)
        event = events[0]
        self.assertEqual(event.event, "gateway.invocation.completed")
        self.assertEqual(event.outcome, "success")
        self.assertEqual(event.input_characters, 21)
        self.assertEqual(event.output_characters, len("safe-output:21"))
        self.assertFalse(hasattr(event, "prompt"))
        self.assertFalse(hasattr(event, "grant"))
        self.assertNotIn("private prompt marker", repr(event))

    async def test_caller_cancellation_emits_normalized_telemetry(self):
        events = []

        class Sink:
            def record(self, event):
                events.append(event)

        gateway = make_gateway(
            provider=MockProvider(latency_ms=100),
            telemetry=Sink(),
        )
        task = asyncio.create_task(gateway.invoke(make_request()))
        await asyncio.sleep(0.005)
        task.cancel()
        with self.assertRaises(GatewayError) as caught:
            await task
        self.assertEqual(caught.exception.code, "CANCELLED")
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].outcome, "failure")
        self.assertEqual(events[0].error_code, "CANCELLED")

    async def test_telemetry_sink_failure_does_not_fail_invocation(self):
        class BrokenSink:
            def record(self, event):
                raise RuntimeError("telemetry backend secret")

        gateway = make_gateway(provider=MockProvider(0, "ok"), telemetry=BrokenSink())
        response = await gateway.invoke(make_request())
        self.assertEqual(response.output, "ok:5")

    async def test_failure_telemetry_uses_normalized_code_not_raw_provider_error(self):
        events = []

        class Sink:
            def record(self, event):
                events.append(event)

        class FailingProvider:
            provider_id = "failing-provider"

            async def generate(self, model, prompt):
                raise GatewayError("PROVIDER_UNAVAILABLE", "secret-bearing provider detail")

        gateway = make_gateway(
            provider=FailingProvider(),
            entries=[ModelEntry(MODEL, "failing-provider")],
            telemetry=Sink(),
        )
        with self.assertRaises(GatewayError):
            await gateway.invoke(make_request())
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].outcome, "failure")
        self.assertEqual(events[0].error_code, "PROVIDER_UNAVAILABLE")
        self.assertNotIn("secret-bearing", repr(events[0]))

    async def test_cancels_multiple_queued_requests_under_concurrent_load(self):
        both_started = asyncio.Event()
        release_active = asyncio.Event()

        class BlockingProvider:
            provider_id = "cancellation-load"

            def __init__(self):
                self.calls = 0
                self.active = 0

            async def generate(self, model, prompt):
                self.calls += 1
                self.active += 1
                if self.active == 2:
                    both_started.set()
                try:
                    await release_active.wait()
                    return "ok"
                finally:
                    self.active -= 1

        provider = BlockingProvider()
        gateway = make_gateway(
            provider=provider,
            entries=[ModelEntry(MODEL, "cancellation-load")],
            max_concurrency=2,
        )
        first = asyncio.create_task(gateway.invoke(make_request(request_id="load-first")))
        second = asyncio.create_task(gateway.invoke(make_request(request_id="load-second")))
        await asyncio.wait_for(both_started.wait(), timeout=1)

        cancelled = [
            asyncio.create_task(gateway.invoke(make_request(request_id=f"load-cancel-{index}")))
            for index in range(3)
        ]
        survivor = asyncio.create_task(gateway.invoke(make_request(request_id="load-survivor")))
        await asyncio.sleep(0)
        for task in cancelled:
            task.cancel()

        results = await asyncio.gather(*cancelled, return_exceptions=True)
        self.assertTrue(all(isinstance(result, GatewayError) and result.code == "CANCELLED" for result in results))
        release_active.set()
        await asyncio.gather(first, second, survivor)
        self.assertEqual(provider.calls, 3)
        self.assertEqual(provider.active, 0)


    async def test_non_cooperative_provider_retains_slot_after_deadline(self):
        started = asyncio.Event()
        release = asyncio.Event()

        class NonCooperativeProvider:
            provider_id = "non-cooperative-timeout"

            def __init__(self):
                self.calls = 0

            async def generate(self, model, prompt):
                self.calls += 1
                if self.calls == 1:
                    started.set()
                    try:
                        await release.wait()
                    except asyncio.CancelledError:
                        await release.wait()
                return "ok"

        provider = NonCooperativeProvider()
        gateway = make_gateway(
            provider=provider,
            entries=[ModelEntry(MODEL, provider.provider_id)],
            max_concurrency=1,
        )
        with self.assertRaises(GatewayError) as caught:
            await gateway.invoke(make_request(
                constraints=RequestConstraints(timeout_ms=15, max_retries=0)
            ))
        self.assertEqual(caught.exception.code, "TIMEOUT")
        await started.wait()

        queued = asyncio.create_task(gateway.invoke(make_request(
            request_id="after-non-cooperative-timeout",
            constraints=RequestConstraints(timeout_ms=500, max_retries=0),
        )))
        await asyncio.sleep(0.02)
        self.assertEqual(provider.calls, 1, "queued work must not bypass active provider work")
        release.set()
        response = await queued
        self.assertEqual(response.output, "ok")
        self.assertEqual(provider.calls, 2)

    async def test_late_provider_exception_is_retrieved_after_gateway_timeout(self):
        started = asyncio.Event()
        release = asyncio.Event()
        loop = asyncio.get_running_loop()
        loop_errors = []
        previous_handler = loop.get_exception_handler()
        loop.set_exception_handler(lambda _loop, context: loop_errors.append(context))

        class LateFailingProvider:
            provider_id = "late-failure-after-timeout"

            def __init__(self):
                self.calls = 0

            async def generate(self, model, prompt):
                self.calls += 1
                if self.calls == 1:
                    started.set()
                    try:
                        await release.wait()
                    except asyncio.CancelledError:
                        await release.wait()
                    raise RuntimeError("late provider failure")
                return "recovered"

        provider = LateFailingProvider()
        gateway = make_gateway(
            provider=provider,
            entries=[ModelEntry(MODEL, provider.provider_id)],
            max_concurrency=1,
        )
        try:
            with self.assertRaises(GatewayError) as caught:
                await gateway.invoke(make_request(
                    request_id="late-provider-failure",
                    constraints=RequestConstraints(timeout_ms=15, max_retries=0),
                ))
            self.assertEqual(caught.exception.code, "TIMEOUT")
            await started.wait()

            queued = asyncio.create_task(gateway.invoke(make_request(
                request_id="after-late-provider-failure",
                constraints=RequestConstraints(timeout_ms=500, max_retries=0),
            )))
            await asyncio.sleep(0.02)
            self.assertEqual(provider.calls, 1, "late provider work must retain its slot")
            release.set()
            response = await queued
            self.assertEqual(response.output, "recovered")
            self.assertEqual(provider.calls, 2)

            await asyncio.sleep(0)
            gc.collect()
            await asyncio.sleep(0)
            self.assertFalse(any(
                "Task exception was never retrieved" in context.get("message", "")
                for context in loop_errors
            ))
        finally:
            release.set()
            loop.set_exception_handler(previous_handler)


    async def test_caller_cancellation_is_typed_and_retains_slot_until_provider_settles(self):
        started = asyncio.Event()
        release = asyncio.Event()

        class NonCooperativeProvider:
            provider_id = "non-cooperative-cancel"

            def __init__(self):
                self.calls = 0

            async def generate(self, model, prompt):
                self.calls += 1
                if self.calls == 1:
                    started.set()
                    try:
                        await release.wait()
                    except asyncio.CancelledError:
                        await release.wait()
                return "ok"

        provider = NonCooperativeProvider()
        gateway = make_gateway(
            provider=provider,
            entries=[ModelEntry(MODEL, provider.provider_id)],
            max_concurrency=1,
        )
        active = asyncio.create_task(gateway.invoke(make_request()))
        await started.wait()
        active.cancel()
        with self.assertRaises(GatewayError) as caught:
            await active
        self.assertEqual(caught.exception.code, "CANCELLED")

        queued = asyncio.create_task(gateway.invoke(make_request(
            request_id="after-non-cooperative-cancel",
            constraints=RequestConstraints(timeout_ms=500, max_retries=0),
        )))
        await asyncio.sleep(0.02)
        self.assertEqual(provider.calls, 1, "cancelled provider work must retain its slot")
        release.set()
        response = await queued
        self.assertEqual(response.output, "ok")
        self.assertEqual(provider.calls, 2)


class CatalogTests(unittest.TestCase):
    def test_rejects_duplicate_model_ids(self):
        with self.assertRaises(GatewayError):
            StaticModelCatalog([
                ModelEntry("duplicate", "mock"),
                ModelEntry("duplicate", "mock"),
            ])

    def test_rejects_malformed_entries(self):
        with self.assertRaises(GatewayError):
            StaticModelCatalog([ModelEntry(" ", "mock")])

    def test_rejects_malformed_entry_field_types(self):
        malformed = (
            ModelEntry(42, "mock"),
            ModelEntry("model", None),
            ModelEntry("model", "mock", 1),
            None,
        )
        for entry in malformed:
            with self.subTest(entry=entry):
                with self.assertRaises(GatewayError):
                    StaticModelCatalog([entry])


if __name__ == "__main__":
    unittest.main()
