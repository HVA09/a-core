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


## Current mock-PoC wire baseline (not a released product API)

To avoid ambiguity between the future integration contract and the deliberately smaller TypeScript/Python PoCs, the current PoC envelope uses **`version`** as the version field on both request and response. Do not use `contract_version` in PoC fixtures or adapters. The current value is `2026-12-01`.

The current PoC request shape is:

- `version`: required supported contract version.
- `requestId`: required non-empty correlation identifier.
- `caller`: `serviceId` and `productId` (trusted only as in-process test inputs; not authenticated identity).
- `capability`: required capability name.
- `grant`: `subject`, `capabilities`, `allowedModels`, and `expiresAt` (Unix epoch milliseconds).
- `model`: catalog model identifier.
- `input.prompt`: string.
- `constraints`: optional `timeoutMs` and `maxRetries`; defaults are 1000 ms and zero retries when omitted.

The current PoC response shape is:

- `version`, `requestId`, `model`, `output`, and `usage.inputCharacters` / `usage.outputCharacters`.

The current PoC error-code set is `INVALID_REQUEST`, `POLICY_DENIED`, `TIMEOUT`, `CANCELLED`, `PROVIDER_UNAVAILABLE`, and `CONCURRENCY_LIMIT`.

This is a parity baseline for the two mock implementations, not the final external API schema. In particular:
- The future response envelope described above (`status`, `result`, structured error details, provider metadata, and warnings) is not yet implemented by either PoC.
- Python currently provides strict camelCase JSON encode/decode helpers; TypeScript currently exposes typed in-process request/response objects and does not yet provide an equivalent JSON codec.
- Provider adapter method signatures are runtime-specific (TypeScript receives an `AbortSignal`; Python uses an async coroutine and task cancellation). They are not wire-contract fields.
- Caller/grant objects are trusted in-process PoC inputs. Neither implementation currently verifies network workload identity or cryptographic grant signatures.

Any future external API or SDK release must promote a reviewed, versioned schema and shared language-neutral fixtures, then run both language implementations against the same positive, negative, and boundary fixtures before release.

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
