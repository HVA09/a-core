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

- Versioned request shape and normalized response.
- Fail-closed caller grant checks for subject binding, finite expiry, capability, and model allowlist.
- Mock provider adapter boundary.
- Bounded deadline, caller cancellation, retry ceiling, and queued cancellation-safe concurrency admission.
- Stable gateway error codes.
- Request-input isolation under concurrent invocation.
- Contract-oriented tests using Node's built-in test runner.

## Security boundary

The PoC receives a caller identity and grant as input; it does **not** authenticate network callers or validate cryptographic grant signatures. A production integration must accept caller identity only from a trusted authenticated service boundary and verify signed, scoped, short-lived grants. This PoC is not an authorization service and must not be exposed as a network endpoint.

## Known PoC limitations

- No HTTP server, provider SDK, database, prompt persistence, telemetry exporter, or deployment configuration is included.
- Retry classification is represented by typed mock errors only.
- No real latency or throughput benchmark is claimed. Benchmarking requires a pinned environment, representative workloads, and repeated runs.
- No production security review or independent penetration test has been performed.

## Latest CI validation

The GitHub Actions run associated with the expanded concurrency and cancellation test suite completed successfully:
- Run: [46694037481](https://github.com/HVA09/a-core/actions/runs/46694037481)
- Commit: `6bf794a08f1b201514319d4af23d6c5167dac617`
- Result: build and test job succeeded.

The suite currently contains 15 tests. CI results apply only to the exact commit shown above; later changes require a new successful run.

## Acceptance and production gate

Run `npm test`; all tests must pass. Do not interpret this mock-only spike as production readiness or as approval of a provider, hosting platform, or database. Production use additionally requires authenticated service identity, cryptographically verified scoped grants, operational telemetry with redaction, load/latency benchmarks, provider failure tests, and a security review.
