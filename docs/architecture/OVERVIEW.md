# A Core Architecture Overview

## Mission

A Core is the shared AI capability layer for products in the A ecosystem. It exposes reusable, provider-neutral capabilities through stable contracts.

## Responsibilities

- Model Gateway: provider adapters, normalized request/response handling, timeouts, retries, and usage metadata.
- Model Catalog: capability and constraint metadata for approved models; no assumption that a model is universally best.
- Specialized Agents: bounded domain capabilities (software engineering, Linux and systems, networking, cloud/DevOps, and defensive cybersecurity).
- Orchestration: routing and coordination across approved capabilities, with explicit budgets and bounded execution.
- Contracts and SDK: versioned interfaces for product integrations.
- Evaluation and Safety: regression evaluations, policy enforcement hooks, audit-friendly decision metadata, and release gates.

## Explicit non-responsibilities

A Core is not a replacement for a product's chat runtime, tool registry, MCP client, project builder, retrieval pipeline, user memory, or authorization system. It does not own product users, conversations, files, projects, memberships, or permissions.

## Logical request path

1. A product authenticates its caller and authorizes the requested operation.
2. The product sends A Core a scoped service-to-service request with an explicit capability grant and correlation identifier.
3. A Core validates the integration credential, request schema, capability scope, limits, and policy constraints.
4. Routing selects an eligible model or specialized agent using capability metadata and operational constraints.
5. The gateway invokes the provider through an isolated adapter with timeouts and bounded retries.
6. A Core returns a normalized result, usage metadata, and correlation identifier.
7. The product remains responsible for presenting the result and enforcing its own data and access lifecycle.

## Design constraints

- Provider-neutral interfaces; provider-specific behavior stays behind adapters.
- No implicit access to product data. Context must be explicitly supplied and scoped.
- No cross-product context sharing by default.
- Bounded execution: deadlines, token/output limits, concurrency controls, and budgets.
- Safe failure: do not silently broaden permissions or switch to an unapproved provider.
- Observability without logging secrets or unnecessary user content.
- Version contracts independently from implementation internals.

## Deployment decision

No hosting platform, database, queue, or paid provider is selected by this document. Those choices require a documented evaluation of workload, security, operational burden, data residency, portability, and cost.
