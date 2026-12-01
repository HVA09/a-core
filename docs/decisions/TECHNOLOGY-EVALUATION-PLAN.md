# Technology Evaluation Plan

- Status: Evaluation plan (not an implementation approval)
- Date: 2026-12-01
- Scope: A Core only
- Decision authority: A Core maintainers

## 1. Objective

Select the smallest maintainable implementation profile that satisfies A Core's shared model-gateway and specialized-agent requirements without duplicating product-owned runtime, identity, authorization, conversation, project, file, or memory systems.

This document defines the evidence required for a decision. It does not approve a production stack, provider, database, or hosting platform.

## 2. Non-negotiable architectural constraints

1. Product services remain authoritative for end-user identity, tenant membership, permissions, projects, conversations, files, and product-specific retrieval/memory.
2. A Core accepts authenticated service-to-service requests with explicit, scoped grants. It does not infer or manufacture product authorization.
3. Provider adapters do not make authorization decisions and do not persist prompts or responses by default.
4. Requests are tenant/product scoped. No cross-request or cross-tenant context reuse.
5. Provider, region, model, and data-handling restrictions are enforced before routing.
6. External tools and consequential actions remain disabled unless a narrowly scoped capability and approval policy explicitly permits them.
7. Local mock development must be possible without credentials, paid APIs, or cloud resources.

## 3. Candidate profiles

| Profile | Strengths to validate | Risks to validate | Best-fit hypothesis |
|---|---|---|---|
| TypeScript / Node.js | API contracts, async I/O, streaming, SDK ergonomics, integration with TypeScript product services | Agent/evaluation ecosystem coverage, CPU-bound workloads, library maturity for selected model workflows | API-first gateway and orchestration |
| Python | Model/agent ecosystem, evaluation and experimentation libraries, data workflows | Runtime/service packaging, concurrency model, type/contract discipline, operational consistency | Evaluation-heavy or model-workflow services |
| Polyglot | Potentially combines strengths of both ecosystems | Two runtimes, duplicated contracts, deployment and observability complexity, more failure modes | Only if measured requirements cannot be met cleanly by one runtime |

No candidate is selected by this table. A polyglot design carries a higher evidence burden because it adds operational complexity.

## 4. Evaluation workload

Use the same language-neutral contract and deterministic mock provider for all candidates. The spike must exercise:

- Valid request and response round-trip with schema/version validation.
- Missing, malformed, expired, and insufficient grants; all must fail closed.
- Unsupported model and capability rejection.
- Deadline propagation and client cancellation.
- Retry classification, bounded exponential backoff, and no retry for policy or validation failures.
- Per-provider concurrency limits and overload behavior.
- Normalized provider errors and stable public error codes.
- Correlation/request ID propagation through logs and traces.
- Redaction: prompts, secrets, grants, and sensitive payloads absent from logs.
- Streaming behavior if required by the first product integration.
- Reproducible local test and CI execution without external credentials.

## 5. Measurement protocol

Record results for each candidate using identical hardware, runtime limits, test data, and test cases.

| Dimension | Measurement |
|---|---|
| Correctness | Contract and acceptance test pass rate |
| Security | Negative authorization tests, secret-leak checks, dependency audit findings |
| Latency | p50, p95, and p99 for mock round-trips at defined concurrency |
| Throughput | Successful requests/second before error or saturation thresholds |
| Resource use | Peak and steady-state memory; CPU under load |
| Reliability | Cancellation correctness, retry count, timeout behavior, recovery after injected failures |
| Maintainability | Code size, complexity, type/schema duplication, developer setup steps |
| Operations | Build time, container size, startup time, CI duration, observability integration |
| Portability | Ease of swapping mock adapter for a second independently implemented adapter |
| Cost | Estimated runtime cost only after a real deployment profile exists; no paid resource is provisioned for this evaluation |

Publish raw test commands, environment details, and results with the decision record. Do not compare results collected under materially different conditions.

## 6. Provisional evaluation sequence

1. Define and freeze the language-neutral request, response, error, and adapter contracts.
2. Implement a mock-only spike in the leading candidate profile.
3. Run the complete acceptance suite and record operational measurements.
4. Implement a minimal parity spike in the second candidate only if the first candidate exposes a material gap or the evidence is inconclusive.
5. Evaluate a second mock adapter to test portability and adapter isolation.
6. Record trade-offs and a recommendation in a superseding ADR before production implementation.

A reasonable starting hypothesis is to evaluate TypeScript first for the API-facing gateway, given the API/contract-centric workload. This is a test-order recommendation only, not a language decision. Python should be evaluated if agent/evaluation requirements demonstrate a concrete advantage that outweighs the cost of an additional runtime.

## 7. Decision gates

A candidate is not acceptable unless:

- All contract and security acceptance tests pass.
- Authorization failures are fail-closed.
- Cancellation and deadlines are propagated.
- Retry and concurrency controls are bounded.
- Telemetry contains useful operational metadata without raw prompts or secrets.
- Local setup and CI are reproducible.
- Provider adapters remain isolated from policy and product authorization.
- The candidate does not require A Core to own product identity, user data, project ACLs, or chat/session state.

If no candidate passes, revise the contracts or scope rather than weakening security requirements.

## 8. Explicitly excluded from this evaluation

- Production provider credentials or paid model calls.
- Database, Redis, vector-store, or object-storage provisioning.
- Vercel, Render, or other production deployment resources.
- Product-side changes in A chat or any other product.
- Autonomous tool execution or cross-product memory.
- Merging the bootstrap pull request or changing it from Draft.

## 9. Required decision artifact

After the spike, update or supersede ADR-0001 with:

- Selected language/runtime and rationale.
- Contract and test evidence.
- Benchmark environment and results.
- Security and dependency review.
- Operational/deployment implications.
- Known limitations and revisit triggers.
- Explicitly deferred provider, database, and hosting decisions.
