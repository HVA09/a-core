# A Core Model Gateway — Python parity PoC

This is a standard-library-only, mock-only implementation intended to compare Python with the TypeScript gateway spike. It makes no network calls and uses no provider credentials.

## Run locally

Requirements: Python 3.11+.

From this directory:

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
python evaluation/run.py
```

## Demonstrated behavior

- Typed request, grant, caller, provider, and response contracts aligned with TypeScript: nested `input.prompt`, optional `constraints`, and nested `usage`.
- Fail-closed subject, capability, expiry, and model allowlist checks; grant expiry uses Unix epoch milliseconds in both implementations.
- Static model catalog with enabled-state and provider mapping enforcement.
- Async provider adapter boundary, bounded concurrency, deadline, cancellation propagation, and retry ceiling.
- Gateway timeout configuration is capped at Node.js's portable timer limit (2,147,483,647 ms); exponential retry backoff saturates at the configured gateway timeout.
- Provider-raised `TimeoutError` is normalized as `PROVIDER_UNAVAILABLE`, distinct from the gateway's own `TIMEOUT` deadline.
- Shared Gateway error-code contract aligned with TypeScript.
- Optional metadata-only telemetry parity with TypeScript: request/caller/model/provider identifiers, outcome, duration, attempts, character counts, and normalized error code only.
- Telemetry sink failures are isolated from invocation outcomes; prompts, completions, grants, credentials, and raw provider exception text are excluded.
- Seven shared evaluation scenarios matching the TypeScript PoC.
- Machine-readable JSON report with pass rate and observed p50/p95/max latency; cost is null because no provider pricing is configured.

## Security and scope

The PoC trusts caller and grant values supplied to the gateway; it does not authenticate network callers or verify cryptographic grant signatures. It is not an authorization service and must not be exposed as a network endpoint. Production use requires a trusted authenticated service boundary and verified, signed, scoped grants.

## Limitations

- Mock provider only; no HTTP listener, real provider SDK, credentials, database, deployment, or durable telemetry.
- Latency values are local mock observations, not real provider or production capacity claims.
- No model-quality or cost evaluation is performed.
- This parity spike is not production-ready and does not modify A chat or product-owned identity, permissions, conversations, files, projects, or memory.

CodeQL source analysis is enabled for pull requests targeting the A Core bootstrap branch and main; check the PR's CodeQL results for actual findings.

## Continuous integration

GitHub Actions runs the unit tests, seven evaluation scenarios, and benchmark smoke test on Python source changes. The workflow detects tracked Python source in a step and safely skips test execution when the source tree is not present.

## Cross-runtime contract alignment

The Python dataclasses use idiomatic snake_case internally. `a_core_gateway.wire` now provides strict JSON dictionary/string serialization and deserialization using the TypeScript camelCase contract: `requestId`, `caller.serviceId`, `grant.allowedModels`, `grant.expiresAt`, `input.prompt`, optional `constraints.timeoutMs/maxRetries`, and `usage.inputCharacters/outputCharacters`. Unknown/missing fields, invalid primitive types, booleans used as numbers, non-finite expiry values, and malformed JSON fail closed with `GatewayError(INVALID_REQUEST)`. The wire tests verify request/response round trips and exact field names.

Grant expiry uses Unix epoch milliseconds in both implementations. Caller cancellation is normalized to `GatewayError(CANCELLED)`. The gateway enforces deadlines independently of provider cooperation and retains its concurrency slot until a provider task that suppresses cancellation actually settles. Regression tests cover both non-cooperative deadline expiry and caller cancellation. Python requests provider cancellation through `asyncio.Task.cancel()` rather than a TypeScript `AbortSignal`; the provider adapter method signatures are therefore runtime-specific.

The CI suite now includes the gateway behavior and wire-contract tests, seven evaluation scenarios, and the benchmark smoke test. These checks validate the current mock-only PoC; they do not establish production readiness or decision-grade performance.
