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
- Explicit caller grant checks for subject, expiry, capability, and model allowlist.
- Mock provider adapter boundary.
- Bounded deadline, caller cancellation, retry policy, and concurrency admission.
- Stable gateway error codes.
- Contract-oriented tests using Node's built-in test runner.

## Important security boundary

The PoC receives a caller identity and grant as input; it does **not** authenticate network callers or validate cryptographic grant signatures. A production integration must accept caller identity only from a trusted authenticated service boundary and verify signed, scoped, short-lived grants. This PoC is not an authorization service and must not be exposed as a network endpoint.

## Known PoC limitations

- The semaphore uses short polling while waiting; replace with a queued, cancellation-safe limiter before production.
- No HTTP server, provider SDK, database, prompt persistence, telemetry exporter, or deployment configuration is included.
- Retry classification is represented by typed mock errors only.
- No real latency benchmark is claimed. Benchmarking requires a pinned environment and repeated runs.

## Acceptance

Run `npm test`; all tests must pass. Do not interpret this mock-only spike as production readiness or as approval of a provider, hosting platform, or database.
