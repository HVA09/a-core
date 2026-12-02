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


## 10. Progress snapshot — 2026-12-02 (not a decision)

Two mock-only parity spikes now exist on separate Draft pull requests:

- TypeScript: PR #2 — https://github.com/HVA09/a-core/pull/2
- Python: PR #3 — https://github.com/HVA09/a-core/pull/3

Both candidates implement the same seven functional evaluation scenarios: authorized invocation, capability denial, expired grant, unknown model, disabled model, provider mapping mismatch, and malformed request. Both report 7/7 passing in their latest successful CI evaluation runs.

| Evidence | TypeScript | Python |
|---|---:|---:|
| Unit/acceptance tests | 27 passed | 16 passed |
| Evaluation vectors | 7/7 passed | 7/7 passed |
| Synthetic benchmark smoke | 40/40 requests | 40/40 requests |
| Benchmark concurrency | 4 | 4 |
| Simulated provider delay | 1 ms | 1 ms |
| One-run throughput | 3,024 req/s | 3,212 req/s |
| One-run p50 latency | 6.40 ms | 6.13 ms |
| One-run p95 latency | 10.81 ms | 11.65 ms |
| One-run p99 latency | 11.90 ms | 11.66 ms |
| Memory | RSS delta reported | Not measured |

The one-run figures above are smoke-test observations from separate hosted CI executions. They are not a statistically valid performance comparison: runner noise, process startup, runtime warm-up, and measurement differences can dominate these small workloads. The apparent throughput difference must not be interpreted as a Python or TypeScript advantage. Python memory is intentionally not measured by its current standard-library harness.

The TypeScript spike currently has a broader acceptance suite; test counts alone do not indicate runtime superiority. Python grant validation was hardened to reject malformed subjects, capability/model collections, non-numeric or non-finite expiries, malformed caller identifiers, and boolean timeout/retry values without leaking raw type errors. Both spikes remain incomplete for production gates: neither has authenticated service ingress, cryptographically verified grants, streaming, production telemetry export, real-provider behavior, or an independent security review.

### Next evidence required

1. Run at least 10 repeated benchmark trials per runtime on the same pinned runner image, with warm-up and identical concurrency/request profiles; report median and dispersion, not only one run.
2. Add equivalent memory/CPU measurement using the same external profiler for both runtimes.
3. Continue parity work for provider-failure classification, cancellation-under-load, and telemetry redaction. Python now has explicit malformed-grant and caller-contract tests (16 unit tests total); add matching malformed-array cases to TypeScript where useful.
4. Run dependency/security review and verify static analysis against actual source files.
5. Reassess maintainability, packaging, startup, and operational complexity before writing a superseding ADR.

**Current decision: deferred.** TypeScript remains the initial API-facing hypothesis, not an approved choice. Python parity evidence is now available, but neither candidate is approved for production and no provider, database, or hosting platform is selected.


### Benchmark protocol

A repeatable runtime benchmark procedure is documented in [BENCHMARK-PROTOCOL.md](../evaluation/BENCHMARK-PROTOCOL.md). It requires equivalent workloads, a pinned comparable runner, warm-up, at least 10 measured runs per runtime/profile, shared CPU/memory profiling, and median plus dispersion reporting. The existing one-run smoke measurements remain non-decision-grade.

### CI evidence links

- TypeScript tests, evaluation, and benchmark: https://github.com/HVA09/a-core/actions/runs/46866166087
- Python tests, evaluation, and benchmark before malformed-grant hardening: https://github.com/HVA09/a-core/actions/runs/46866169507
- Python tests, evaluation, and benchmark after malformed-grant hardening (16 unit tests, 7/7 evaluation vectors): https://github.com/HVA09/a-core/actions/runs/46868447697
- CodeQL attempts on both languages scanned source files but failed while uploading SARIF because GitHub Code Scanning is not enabled for this private repository. TypeScript: https://github.com/HVA09/a-core/actions/runs/46866166016; Python: https://github.com/HVA09/a-core/actions/runs/46866169356. A newer Python CodeQL run is in progress: https://github.com/HVA09/a-core/actions/runs/46868447800. No clean CodeQL result or absence of findings is claimed.
