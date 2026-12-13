# A Core Model Gateway — Mock-only PoC

This is an isolated, non-production TypeScript spike. It makes no network calls and uses no provider credentials.

## Run locally

Requirements: Node.js 20+ and npm.

```bash
cd poc/typescript
npm install
npm test
```

## Demonstrated behavior

- Versioned request/response contracts and normalized gateway errors.
- Fail-closed caller grant checks for subject binding, finite expiry, capability, and model allowlist.
- Mock provider adapter boundary.
- Mandatory authoritative model catalog; unknown, disabled, or provider-mismatched models fail closed.
- Bounded deadlines, caller cancellation, retry ceiling, and queued cancellation-safe concurrency admission.
- Request-input isolation under concurrent invocation.
- Optional metadata-only telemetry interface; prompts, completions, grants, credentials, and raw exception messages are excluded.
- Telemetry sink failures do not affect invocation outcomes.
- Node test-runner acceptance tests for policy, malformed contracts, cancellation, timeout, retries, concurrency, isolation, and telemetry redaction.

## Security boundary

The PoC receives a caller identity and grant as input; it does **not** authenticate network callers or validate cryptographic grant signatures. A production integration must accept caller identity only from a trusted authenticated service boundary and verify signed, scoped, short-lived grants. This PoC is not an authorization service and must not be exposed as a network endpoint.

## Known PoC limitations

- Telemetry is an in-process interface only; there is no exporter, durable queue, metrics backend, or trace propagation.
- No HTTP server, provider SDK, database, prompt persistence, or deployment configuration is included. The gateway requires an injected authoritative model catalog for every invocation; missing, unknown, disabled, or provider-mismatched entries fail closed.
- Retry classification is represented by typed mock errors only.
- No real-provider performance, model quality, cost, or production-capacity benchmark has been performed.
- No production security review or independent penetration test has been performed.

## Gateway evaluation harness

Run `npm run evaluate` to execute deterministic evaluation vectors for authorized invocation, capability denial, expired grants, unknown/disabled models, provider mapping mismatch, and malformed requests. The harness emits a JSON report with pass rate and observed latency. Provider cost is `null` because no real provider or pricing table is configured. This is a functional mock evaluation, not a model-quality evaluation or production performance claim.

## Latest validation

The foundation CI workflow runs the type-safe acceptance tests and mock evaluation harness. Benchmark workloads and cross-runtime coordination are intentionally deferred to a dependent follow-up change. Results are commit-specific. Consult the [PoC workflow runs](https://github.com/HVA09/a-core/actions/workflows/poc-typescript.yml) for the latest result on this branch.

## Acceptance and production gate

Run `npm test`; all tests must pass. Do not interpret this mock-only spike as production readiness or as approval of a provider, hosting platform, or database. Production use additionally requires authenticated service identity, cryptographically verified scoped grants, operational telemetry with redaction, provider failure tests, and a security review.

CodeQL source analysis is enabled for pull requests targeting the A Core bootstrap branch and main; check the PR's CodeQL results for actual findings.
