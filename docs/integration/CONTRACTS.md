# Product Integration Contract Principles

## Purpose

Define the boundary between A Core and integrating products without coupling A Core to any product's internal runtime.

## Request envelope

A future versioned API should carry, at minimum:

- `contract_version`: explicit major/minor contract version.
- `request_id`: unique identifier for idempotency/correlation.
- `caller`: registered product and environment identity, authenticated independently of body fields.
- `capability`: requested named capability.
- `grant`: scoped authorization evidence issued or approved by the integrating product.
- `input`: schema-validated task input and only the context required for this request.
- `constraints`: deadline, output/token limit, and budget ceiling where applicable.

The exact wire format, transport, authentication mechanism, and schemas remain implementation decisions and must be reviewed before release.

## Response envelope

A normalized response should include:

- `contract_version`
- `request_id`
- `status` and a stable machine-readable error code when unsuccessful
- `result` validated against the capability's output schema
- `usage` metadata where available
- `provider_metadata` limited to safe, non-secret operational identifiers
- `warnings` for degraded or constrained execution

Never expose provider credentials, internal prompts, hidden reasoning, or sensitive infrastructure details in responses.

## Authorization rules

- The product authorizes the end-user action before calling A Core.
- A Core validates the product service identity and the scope of the delegated capability.
- A Core does not treat user IDs, role names, project IDs, or resource URLs in the payload as authorization.
- Any requested tool or external side effect requires explicit named delegation and policy approval.
- A Core returns results to the authorized calling product; it does not directly mutate product-owned resources.

## Versioning and compatibility

- Breaking changes require a new major contract version.
- Additive optional fields may be introduced compatibly with documented defaults.
- Unknown critical fields and unsupported versions must fail closed.
- Maintain contract fixtures and compatibility tests for each supported version.

## Initial integration posture

Begin with a synchronous, read/compute-only capability boundary. Add streaming, asynchronous jobs, callbacks, or side-effecting tools only after threat modeling, operational design, and explicit product approval.
