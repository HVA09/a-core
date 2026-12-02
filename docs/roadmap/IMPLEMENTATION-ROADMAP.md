# A Core Implementation Roadmap

This roadmap is gated. A later phase starts only when its exit criteria are met.

## Phase 0 — Repository and architecture baseline
- [x] Private repository created and verified.
- [x] Initial architecture, security boundaries, and integration principles documented.
- [x] Initial repository hygiene and CodeQL workflow added.
- [ ] Review and approve baseline pull request.
- [ ] Verify repository settings: branch protection, secret scanning, private vulnerability reporting, and least-privilege Actions permissions.

Exit: architecture boundaries accepted and repository controls verified.

## Phase 1 — Requirements and technology proof
- [ ] Define representative workloads and expected throughput/latency.
- [ ] Confirm data residency, retention, and provider constraints.
- [ ] Compare TypeScript, Python, and justified polyglot options.
- [ ] Build a mock-only Model Gateway proof of concept.
- [ ] Define API contract versioning and error taxonomy.
- [ ] Record technology decision in an ADR.

Exit: approved stack and measurable acceptance criteria; no paid infrastructure required.

## Phase 2 — Gateway foundation
- [ ] Implement request validation and normalized response/error schemas.
- [ ] Implement mock provider adapter and adapter contract tests.
- [ ] Implement model catalog metadata and allowlist.
- [ ] Implement deadlines, cancellation, retry limits, concurrency limits, and budget enforcement.
- [ ] Add redacted logs, metrics, and trace correlation.

Exit: mock-backed gateway passes contract, security, and reliability tests.

## Phase 3 — Specialist capabilities
- [ ] Implement one specialist at a time, starting with software engineering.
- [ ] Define specialist input/output schemas and bounded capability policies.
- [ ] Add evaluation datasets and safety regression suites.
- [ ] Add additional specialists only after the first is measured and stable.

Exit: each specialist meets its documented capability and safety gates.

## Phase 4 — Product integration
- [ ] Publish versioned API/SDK contract.
- [ ] Integrate through a non-production product environment with explicit service identity and grants.
- [ ] Test authorization failure, tenant isolation, timeout, provider outage, and usage accounting.
- [ ] Document operational ownership and incident response.

Exit: product integration passes security and operational acceptance. Product-owned data and authorization remain in the product.

## Phase 5 — Production readiness
- [ ] Threat model and security review.
- [ ] Load, resilience, and cost tests.
- [ ] Retention, privacy, and provider contractual review.
- [ ] Deployment and rollback runbooks.
- [ ] Explicit approval for production infrastructure and spend.

Exit: production approval from the project owner and operational owner.

## Explicit exclusions

This roadmap does not authorize changes to A chat, the unified governance repository, or any paid/production infrastructure.
