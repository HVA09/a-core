# ADR-0001: Technology Selection Process

- Status: Proposed
- Date: 2026-12-01
- Decision owner: A Core maintainers

## Context

A Core is an early-stage shared AI capability layer. The repository has no production workload, deployment constraints, or measured performance profile yet. Selecting a framework, language, model provider, database, or hosting platform now would create avoidable lock-in and operational commitments.

## Decision

Defer final technology selection until a short, evidence-based evaluation is completed. Keep the architecture and contracts independent of implementation details wherever practical.

Evaluate candidate technologies against:

1. Security posture and maturity of ecosystem.
2. Team capability and maintainability.
3. Provider and deployment portability.
4. Async I/O, streaming, concurrency, and background-work requirements.
5. Testing, observability, and debugging support.
6. Supply-chain health and release cadence.
7. Operational complexity and total cost.
8. Data residency and contractual requirements.
9. Compatibility with the product integration boundary.
10. Performance measured against representative workloads.

## Candidate implementation profiles

- TypeScript/Node.js: evaluate for API-first orchestration, SDKs, and ecosystem integration.
- Python: evaluate for model/agent ecosystem, evaluation tooling, and data-science workflows.
- Polyglot: consider only if measured requirements justify the additional deployment, testing, and operational complexity.

These are candidates, not approvals.

## Required proof of concept

Before selecting the stack, implement a small, non-production spike that demonstrates:
- Provider adapter interface and one mock provider.
- Request validation and normalized errors.
- Deadline, cancellation, retry, and concurrency behavior.
- Structured logging and trace propagation.
- Contract tests and a minimal evaluation harness.
- Local development and CI reproducibility.

## Consequences

- No runtime language or framework is committed by this ADR.
- CodeQL language coverage is provisional and must track the eventual source tree.
- No paid provider, managed database, or hosting resource may be provisioned without a separate explicit approval.
- Revisit this ADR after the proof of concept and workload requirements are documented.
