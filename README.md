# A Core

A Core is the shared AI capability layer for the A ecosystem.

## Scope

A Core provides reusable model access, model cataloguing, specialized agent capabilities, orchestration, shared integration contracts, and evaluation and safety controls.

Product applications remain authoritative for user identity, conversations, files, projects, permissions, and product-specific memory or retrieval. A Core must receive explicit, scoped authorization from each integrating product and must not become a second product runtime.

## Current implementation status

The repository contains mock-only Python and TypeScript Gateway foundations, a cross-runtime synthetic benchmark harness, architecture and security design baselines, and GitHub Actions CI/CodeQL workflows.

The runtime choice remains deferred. The existing shared-runner benchmark is explicitly non-decision-grade. Network authentication, cryptographic delegated-grant verification, real provider integrations, production deployment, and production data services are not implemented or authorized.

The current phase gates and sequencing are maintained in [the implementation roadmap](docs/roadmap/IMPLEMENTATION-ROADMAP.md) and [the technology evaluation plan](docs/decisions/TECHNOLOGY-EVALUATION-PLAN.md).

## Development principles

- Least privilege and explicit, resource-scoped authorization.
- Secure defaults; no secrets in source control.
- Provider-neutral interfaces where practical.
- Automated tests and quality checks for every change.
- Focused branches and pull requests; no overlapping workstreams.
- Product ownership boundaries are preserved: A Core changes do not include modifications to A chat or the governance repository.
- No paid services, live providers, or production infrastructure without explicit approval.

## Documentation

See the [implementation roadmap](docs/roadmap/IMPLEMENTATION-ROADMAP.md), [technology evaluation plan](docs/decisions/TECHNOLOGY-EVALUATION-PLAN.md), architecture decisions, integration contracts, and security design documents.
