# A Core Implementation Roadmap

This roadmap is gated and reflects the repository state as of 2026-12-15. A later phase starts only when its exit criteria are met. Historical plan snapshots must not override the current status recorded here and in [TECHNOLOGY-EVALUATION-PLAN.md](../decisions/TECHNOLOGY-EVALUATION-PLAN.md).

## Phase 0 — Repository and architecture baseline

**Status: Partially complete**

- [x] Repository and default branch established.
- [x] Architecture, product ownership boundaries, security principles, and integration contracts documented.
- [x] GitHub Actions CI and CodeQL workflows established.
- [x] Mock-only development path available without provider credentials or paid services.
- [ ] Verify branch protection and required-review settings.
- [ ] Verify least-privilege Actions permissions and repository security settings, including private vulnerability reporting.

Exit: repository controls are verified and the architecture baseline is accepted. Do not mark complete based only on the existence of workflows or security-policy files.

## Phase 1 — Requirements and technology proof

**Status: In progress; runtime decision deferred**

- [x] Initial language-neutral Gateway contracts and error conventions documented.
- [x] Mock-only TypeScript and Python Gateway foundations integrated into `main`.
- [x] Cross-runtime synthetic benchmark protocol and coordinator integrated.
- [x] Complete the A Core source-backed inventory of active product capabilities, ownership, test evidence, and gaps for the pinned A chat snapshot (PR #15 merged; this does not close the governance CORE-001 row).
- [ ] Establish representative workload and operational requirements from approved use cases.
- [ ] Obtain decision-grade comparative measurements under controlled, comparable conditions.
- [ ] Record an approved runtime decision in a superseding ADR.

Exit: approved runtime choice backed by requirements, security acceptance, repeatable measurements, and an ADR. Current shared-runner synthetic benchmark results are explicitly non-decision-grade and do not satisfy this gate.

CORE-001 inventory boundary (2026-12-20): PR #15 merged at `2c3a779cb58ea4bf045f3e22b22c07283e07b20c` and completes the A Core source-inventory/scope-disposition deliverable for the pinned A chat source snapshot. It does not close the governance task-register row: the register remains In Progress, A chat-owned product/test gaps and live evaluation evidence remain open, and no A chat tests or live/model evaluations were executed by A Core. A chat and the governance repository remain read-only. CORE-002 remains Proposed/deferred; do not select a model or runtime until CORE-001 is closed through its owner-controlled process, representative workload and operational requirements are approved, and decision-grade comparative measurements exist.

## Phase 2 — Gateway foundation

**Status: Mock foundation implemented; production security gates remain open**

- [x] Mock provider abstraction and model/capability validation implemented.
- [x] Mock-grant validation and fail-closed negative cases covered by tests.
- [x] Bounded concurrency, deadlines/cancellation, retry controls, and regression coverage implemented in the mock foundation.
- [x] TypeScript and Python CI acceptance paths established.
- [ ] Define and implement authenticated service ingress.
- [ ] Implement cryptographic verification of scoped delegated grants, including expiry, revocation, and replay protection.
- [ ] Complete production-grade telemetry/redaction and operational acceptance.
- [ ] Complete independent security review of the production-facing trust boundary.

Exit: the mock-backed contract suite and security/reliability tests pass, and separately approved service-authentication controls are implemented and reviewed. Passing mock tests alone does not satisfy production readiness.

## Phase 3 — Specialist capabilities

**Status: Deferred pending owner-approved requirements**

- [ ] Complete CORE-003 requirements and acceptance criteria through an explicit owner decision.
- [ ] Define per-specialist input/output contracts and server-enforced tool allowlists.
- [ ] Bind every capability to an owner, resource scope, trust classification, and approval mode.
- [ ] Add evaluation datasets, negative authorization tests, prompt-injection tests, and safety regression suites.
- [ ] Implement one specialist at a time only after its gates are approved.

Exit: each specialist meets its approved capability, authorization, evaluation, and safety criteria. No specialist or T2/T3 external action is authorized by this roadmap alone.

## Phase 4 — Product integration

**Status: Not started**

- [ ] Publish a versioned service API/SDK contract after runtime and authentication decisions.
- [ ] Obtain explicit product-owner approval for a non-production integration scope.
- [ ] Integrate through a non-production environment with explicit service identity and scoped grants.
- [ ] Test authorization failure, tenant isolation, revocation, timeout, provider outage, cancellation, and usage accounting.
- [ ] Document operational ownership and incident response.

Exit: product integration passes security and operational acceptance. Product-owned identity, conversations, files, projects, permissions, and product-specific memory/retrieval remain owned by the product. A Core work must not modify A chat.

## Phase 5 — Production readiness

**Status: Not started; requires separate explicit approval**

- [ ] Threat model and independent security review.
- [ ] Load, resilience, capacity, and cost tests on an approved environment.
- [ ] Privacy, retention, residency, and provider-contractual review.
- [ ] Deployment, monitoring, incident response, and rollback runbooks.
- [ ] Explicit approval for production infrastructure, provider usage, and spend.

Exit: production approval from the project owner and operational owner. No paid resource, provider credential, or production deployment is authorized by this roadmap.

## Current sequencing rules

1. Finish CORE-001 before deciding CORE-002 or starting specialist implementation.
2. Keep one active PR per independent workstream; avoid overlapping branches and dependency changes.
3. Rebase or merge main into active branches before final review and resolve conflicts immediately.
4. Verify PR monitor/bot instructions, issue comments, review submissions, and inline threads against the actual diff and tests.
5. Run the complete relevant test suite and CodeQL on the exact proposed head.
6. Merge only after all acceptance gates pass and the project owner explicitly approves that specific merge.

## Explicit exclusions

This roadmap does not authorize changes to A chat, the unified governance repository, paid/production infrastructure, live provider calls, or expansion of external tool permissions.
