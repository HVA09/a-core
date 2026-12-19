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


## 10. Historical progress snapshot — 2026-12-02 (superseded; not a decision)

> Historical record only. The PR states and branch positions below describe the repository on 2026-12-02 and are not current status. PR #2 was later closed as superseded; PR #3 was later merged. The current implementation status is recorded in Section 13.

At the time of this snapshot, two mock-only parity spikes existed on separate Draft pull requests:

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
- These CodeQL runs were historical attempts and are superseded by the successful latest-head runs recorded in Section 11.


## 11. Historical evidence snapshot — 2026-12-04 (superseded; not a decision)

> Historical record only. The PR states, heads, and CI status below are as of 2026-12-04 and must not be read as current repository status. PR #2 was later closed as superseded; PR #3 was later merged. See Section 13 for current implementation status.

At the time of this snapshot, the two mock-only candidate spikes were separate open Draft pull requests. Neither was approved for production.

- Previous TypeScript snapshot (superseded): `ccefb385a9761f6d966f2e48c6cbf186d2704404`.
- Python parity candidate: [PR #3](https://github.com/HVA09/a-core/pull/3), head `51754593fd3401b561bc517fc158ccdbce1565fe`.

### Latest automated verification

| Evidence | TypeScript | Python |
|---|---:|---:|
| Unit tests | 38 passed | 53 passed |
| Evaluation vectors | 7/7 passed | 7/7 passed |
| Benchmark smoke | 40/40 requests; zero errors | 40/40 requests; zero errors |
| CodeQL | Python + JavaScript/TypeScript analyses succeeded | Python analysis succeeded; JavaScript/TypeScript correctly skipped |

- TypeScript CI on head `ccefb385`: https://github.com/HVA09/a-core/actions/runs/47329165343
- TypeScript CodeQL on head `ccefb385`: https://github.com/HVA09/a-core/actions/runs/47329165356
- Python CI on head `51754593`: https://github.com/HVA09/a-core/actions/runs/47298404454
- Python CodeQL on head `51754593`: https://github.com/HVA09/a-core/actions/runs/47298404488

These results establish successful completion of the listed CI and static-analysis jobs on the referenced heads. They do not establish absence of all security defects or production readiness.

### Runtime benchmark evidence

The coordinated benchmark completed all 9 workload profiles. It collected 180 measured process runs and 54 warm-up runs (234 raw trials total), with zero benchmark errors. The benchmark artifact is retained for 30 days.

- Full benchmark run: https://github.com/HVA09/a-core/actions/runs/47104959408
- Smoke/coordinator validation: https://github.com/HVA09/a-core/actions/runs/47104689277
- TypeScript source revision: `d8660a4`; Python source revision: `3f511f0`.
- Environment: GitHub-hosted shared runner, Intel Xeon 6975P-C, 2 logical cores, approximately 8.15 GB total memory; Node.js 22.16.0 and Python 3.12.10.
- Workload: prompt sizes 128, 2,048, and 16,384 characters; concurrency 1, 4, and 16; 3 warm-ups and 10 measured runs per runtime/profile; 1,000 requests per run; synthetic provider delay 2 ms; randomized runtime order; shared external CPU/RSS measurement.
- Results are reported as medians with interquartile ranges. Across prompt sizes, TypeScript throughput was 2.6–4.7% lower at concurrency 1, 1.4–5.1% higher at concurrency 4, and 14.7–15.5% higher at concurrency 16. Corresponding p95 latency was 2.9–5.2% higher, 0.5–4.3% lower, and 10.9–11.9% lower. Measured process peak RSS was approximately 63 MB for Node.js and 25.6 MB for Python.

**Interpretation constraint:** the benchmark explicitly reports `decisionGrade: false`. A shared hosted runner is not a dedicated, pinned, isolated performance environment. These measurements are useful directional evidence only; they do not justify selecting TypeScript or Python. Process RSS includes runtime startup, and no real-provider/model quality, production capacity, or production cost was measured.

### Remaining evidence and acceptance gates

1. Repeat the runtime comparison on a dedicated, pinned runner before making a language decision.
2. Complete dependency and supply-chain review, including package provenance and vulnerability disposition.
3. Before provider integration, add authenticated service ingress and cryptographically verifiable scoped grants; the current PoCs validate mock grant objects and are not an authentication system.
4. Add streaming only after the first product integration establishes its contract and cancellation requirements.
5. Complete an independent threat model/security review, production telemetry review, and privacy/retention/provider contractual review.
6. Define representative production workload targets and cost assumptions before evaluating hosting or provider options.

**Current decision remains deferred.** No runtime, framework, model provider, database, or hosting platform is approved. The TypeScript API-facing hypothesis remains provisional; Python remains a parity candidate. No production resources or paid services are authorized by this evaluation.


## 12. Historical parity and CI snapshot — 2026-12-04 (superseded; not a decision)

> Historical record only. The PR states, branch positions, and workflow statuses below are frozen as of 2026-12-04. PR #2 was later closed as superseded; PR #3 was later merged. The workflow statuses below are not current checks. See Section 13 for the current implementation status.

At the time of this snapshot, the two candidate implementations were separate open Draft pull requests. Neither was production-ready or approved for runtime selection.

- TypeScript candidate: [PR #2](https://github.com/HVA09/a-core/pull/2), latest head `d1c376d294315346157e60014ba28cbe7762d529`; 91 commits ahead of `main`, 0 behind.
- Python candidate: [PR #3](https://github.com/HVA09/a-core/pull/3), head `c553d8180edb8ed7805d6ae793f40427a84e148d`; 88 commits ahead of `main`, 0 behind.

### Current CI evidence

- TypeScript Gateway CI [run 47352741203](https://github.com/HVA09/a-core/actions/runs/47352741203): success on head `ba679e7`; npm dependency audit, build/tests, evaluation, and benchmark smoke all passed. The suite includes the regression test for cancellation of multiple queued requests under concurrent load. The current run on the latest docs-only head is still in progress.
- TypeScript + Python CodeQL [run 47351571680](https://github.com/HVA09/a-core/actions/runs/47351571680): both applicable analyses completed successfully on the preceding TypeScript source head. CodeQL [run 47352800501](https://github.com/HVA09/a-core/actions/runs/47352800501) for the latest docs-only head is in progress.
- Python Gateway CI [run 47344919987](https://github.com/HVA09/a-core/actions/runs/47344919987): success on PR #3 head `c553d818`; unit tests, evaluation harness, and benchmark smoke steps all passed.
- Python CodeQL [run 47344920354](https://github.com/HVA09/a-core/actions/runs/47344920354): Python analysis succeeded; JavaScript/TypeScript analysis was correctly skipped because PR #3 contains no JS/TS source.
- The Python workflow on PR #2 was aligned with the corrected PR #3 workflow: source detection now runs as a step, Python version and runner are pinned, and absent Python sources are skipped cleanly. Its latest PR validation [run 47352800425](https://github.com/HVA09/a-core/actions/runs/47352800425) succeeded with no Python sources to test on the TypeScript branch. A prior push run on the TypeScript branch ended with zero jobs (`47351561451`); it was not a Python test failure. The workflow-only refresh is not a change to either gateway implementation.

These are commit-specific CI and static-analysis results. They do not establish absence of all security defects or production readiness.

### Numeric contract parity

The Python implementation now uses one shared safe-integer normalizer for direct request validation, gateway configuration, and JSON wire decoding. It matches JavaScript `Number.isSafeInteger` for integral values represented as either integers or integral floating-point numbers (for example, `2.0`). Booleans, fractional values, non-finite values, and values outside the JavaScript safe-integer range remain rejected. Regression coverage exercises both gateway configuration/request constraints and request/response wire usage fields.

### Decision and scope remain unchanged

The shared-hosted-runner benchmark remains provisional and non-decision-grade. Repeat it on a dedicated, pinned runner before selecting a runtime. Real-provider behavior, model quality, production capacity/cost, authenticated service ingress, cryptographically verified grants, streaming, and independent security review remain open acceptance gates. No runtime, provider, database, or hosting platform is approved. No changes to A chat or the governance repository are included.


## 13. Current implementation status — 2026-12-15 (status snapshot, not a runtime decision)

This section supersedes the historical PR-state statements in Sections 10–12. Those sections remain immutable historical evidence and must not be read as current repository status.

### 13.1 Integrated repository work

The following A Core pull requests are merged into `main`:

- PR #1 — initial architecture, contracts, security boundaries, and CI baseline.
- PR #3 — mock Python Gateway foundation.
- PR #4 — `actions/setup-python` workflow maintenance.
- PR #7 — TypeScript Gateway foundation.
- PR #8 — cross-runtime benchmark protocol and coordinator.
- PR #9 — proposed security, integration, and technology-evaluation documentation.
- PR #10 — `actions/setup-node` workflow maintenance.
- PR #6 — `actions/checkout` workflow maintenance.
- PR #11 — Node.js type-definition dependency update.
- PR #12 — TypeScript 7 compatibility and compiler configuration.

PR #2 was closed without merging after its implementation was superseded by focused PRs #7, #8, and #9. PR #5 was closed without merging after its dependency update was superseded. These closures did not delete the source branches or authorize merging obsolete work.

As of this snapshot, the repository has no open pull requests. The default branch is `main`, and the repository is public. The post-merge CodeQL run for PR #12's merge commit `cfeb81a34efa949eae899c1789940a3065a89559` completed successfully for both Python and JavaScript/TypeScript analyses (workflow run [49188082019](https://github.com/HVA09/a-core/actions/runs/49188082019)). The workflow's SARIF-preservation steps succeeded; this status statement does not claim that the downloaded SARIF payloads were independently inspected.

### 13.2 Implemented mock-only capabilities

- Python and TypeScript mock Gateway foundations are present in the repository.
- The TypeScript Gateway includes request validation, model/capability checks, scoped mock-grant handling, provider abstraction, bounded concurrency, cancellation/deadline behavior, and acceptance tests.
- The benchmark coordinator and cross-runtime comparison tooling are present. The workflow supports smoke validation and controlled full synthetic runs.
- TypeScript 7.0.2 is configured with the Node16 module/module-resolution pair; the Node type definitions are updated.
- GitHub Actions workflows use the current pinned action versions recorded in their merged maintenance PRs.

These are local/mock and CI capabilities. They do not establish an authenticated service boundary or production-grade authorization.

### 13.3 Decisions and controls still deferred

The following remain unimplemented or unapproved:

- Authenticated network ingress and cryptographically verified delegated grants.
- Production key/certificate lifecycle, revocation, replay protection, and trusted service identity.
- Real provider credentials, live model calls, and provider-specific data-handling agreements.
- Production telemetry export, deployment infrastructure, capacity planning, and cost validation.
- Final language/runtime, model provider, database, vector store, or hosting selection.
- Autonomous external tool execution or cross-product memory.

The cross-runtime full benchmark used a shared GitHub-hosted runner and synthetic provider behavior. Its report explicitly sets `decisionGrade: false`. The observed workload-dependent TypeScript degradation at the largest prompt profile and high concurrency remains an optimization/investigation item, not evidence for selecting Python or TypeScript. Do not use these measurements to claim production capacity or cost.

### 13.4 Current gates

1. Complete CORE-001's source-backed capability inventory against the current product-owned implementation, recording source paths, tests, ownership, trust boundaries, and known gaps. A Core may read A chat as a reference only; no A chat changes are in scope.
2. Keep CORE-002 deferred until CORE-001 establishes representative requirements and the benchmark evidence is decision-grade.
3. Keep specialist-agent implementation and tool-registry enforcement deferred until their owner-approved requirements, per-agent allowlists, resource scopes, approval modes, and negative tests exist.
4. Treat the security and integration documents merged through PR #9 as proposed design baselines, not implementation authorization.
5. Require exact-head tests, CodeQL, review of monitor/bot instructions and review threads, and explicit owner approval before merging any future PR.

No production integration, paid resource, provider credential, or product-side change is authorized by this status snapshot.

## 14. Current status after CORE-001 inventory merge — 2026-12-20

This section supersedes the repository-state and gate statements in Section 13 where they conflict. It records the A Core repository state only; it does not amend the governance task register or any product repository.

### 14.1 CORE-001 inventory deliverable

- PR [#15](https://github.com/HVA09/a-core/pull/15) is merged into `main` using squash merge at `2c3a779cb58ea4bf045f3e22b22c07283e07b20c`.
- The PR changed only `docs/inventory/CORE-001-CAPABILITY-INVENTORY.md` (1,008 additions, no deletions). The inventory assigns explicit dispositions to all 28 router modules and 47 service implementation modules in the pinned A chat source snapshot, maps inspected test evidence, and classifies remaining gaps as A chat product/test gaps, A Core evidence/implementation gates, or external owner/security decisions.
- The formal GitHub review was APPROVED on the exact PR head `3d8586736b97f6dae3297d7c2618ea26c35a922f`. Pre-merge CodeQL run [49606099328](https://github.com/HVA09/a-core/actions/runs/49606099328) succeeded for Python and JavaScript/TypeScript analysis and SARIF preservation; its SARIF payloads were not independently inspected, so no finding count is asserted.
- The post-merge CodeQL run [50548237526](https://github.com/HVA09/a-core/actions/runs/50548237526) was still in progress at the time this status was prepared; do not treat it as a pass until GitHub reports completion.
- This is completion of the A Core inventory artifact for the pinned snapshot, not proof that A chat tests passed, product gaps were fixed, external owner decisions were received, or governance CORE-001 is closed. No A chat tests or live/model evaluations were executed; A chat and governance remain read-only.

### 14.2 Governance dependency and CORE-002 disposition

- The current governance `docs/TASK_REGISTER.md` records CORE-001 as **In Progress** and CORE-002 as **Proposed**. CORE-001's register entry requires coverage of active A chat routes/services, tests, and evaluations before governance closure. A Core's PR #15 documents the source/test evidence and gaps but cannot close A chat-owned work or change the governance register.
- CORE-002 remains **deferred**. The task is to identify an open-weight model/runtime and resource requirements, but it depends on CORE-001 plus approved privacy, cost, and hardware requirements. The implementation roadmap also requires representative workloads and decision-grade comparative measurements.
- Existing full synthetic cross-runtime measurements used a shared GitHub-hosted runner and explicitly report `decisionGrade: false`; they are directional only and do not select TypeScript, Python, a model, or an operating profile.
- No model, runtime, provider, database, vector store, hosting platform, production integration, provider credential, paid resource, or deployment is approved by this status update.

### 14.3 Next admissible gate

Resume CORE-002 decision work only after the governance owner closes CORE-001 with evidence for the remaining product-owned tests/evaluations and approves representative workload, privacy, cost, and hardware requirements. Then run comparable, repeatable measurements under an approved environment and record the decision in a superseding ADR. Until then, preserve the existing mock-only Gateway foundations and do not expand runtime or provider scope.
