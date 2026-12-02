# Model Gateway Architecture

## Purpose

Provide a single, policy-controlled interface for invoking approved model providers while keeping provider-specific SDKs and behavior behind adapters.

## Core components

- **Gateway API:** validates versioned requests and returns normalized responses.
- **Policy layer:** checks caller identity, capability grants, model allowlists, data handling rules, and budgets.
- **Model catalog:** describes approved models and their capabilities, context limits, modalities, regions, and operational status.
- **Router:** selects an eligible model using task capability, policy, latency/cost constraints, and configured preference.
- **Provider adapters:** translate normalized requests to provider APIs and normalize responses/errors.
- **Usage accounting:** captures token/usage metadata and estimated cost when trustworthy pricing data exists.
- **Telemetry:** emits request IDs, latency, outcome, retry count, provider/model identifiers, and safe usage metadata.

## Request lifecycle

1. Authenticate the calling product service.
2. Validate contract version and request schema.
3. Authorize the named capability and context scope.
4. Apply model allowlist, region/data policy, and budget constraints.
5. Resolve model candidates from the catalog.
6. Route to an eligible adapter.
7. Execute with deadline, cancellation, bounded retry, and concurrency controls.
8. Normalize response and usage metadata.
9. Emit redacted telemetry and return the result to the caller.

## Provider adapter contract

An adapter should expose:
- capability discovery or a catalog mapping;
- request translation;
- response normalization;
- typed error mapping;
- timeout and cancellation support;
- health/availability metadata where supported.

Adapters must not independently decide authorization, bypass budgets, or persist prompts/responses.

## Routing policy

Routing must be deterministic under the same policy and catalog inputs, auditable, and testable. A fallback is allowed only to another explicitly approved candidate that satisfies the same data, capability, and budget constraints. Never silently downgrade security or move data to a disallowed region/provider.

## Reliability controls

- End-to-end deadlines; provider timeout must be shorter than the caller deadline.
- Retries only for classified transient failures and only when safe.
- Exponential backoff with jitter and a strict retry ceiling.
- Per-provider concurrency and rate limits.
- Circuit breaking or equivalent load shedding.
- Idempotency/correlation identifiers where supported.
- Explicit distinction between provider failure, policy denial, invalid request, and exhausted budget.

## Data and privacy defaults

- No prompt/response persistence by default.
- No request content in logs or traces by default.
- Redact secrets and sensitive values.
- Context is request-scoped and never shared across tenants/products.
- Provider retention and training settings must be reviewed before enabling a provider.

## Out of scope for the first implementation

- Autonomous tool execution.
- Cross-product memory.
- Provider-side fine-tuning workflows.
- Automatic provider failover without explicit policy.
- User-facing chat/session management.

## Initial acceptance criteria

- Mock adapter contract tests pass.
- Invalid grants and disallowed models fail closed.
- Deadlines and cancellation are propagated.
- Retry behavior is bounded and tested.
- Response/error schemas are versioned.
- Telemetry is useful without recording raw prompts or secrets.
