# Product Authentication and Delegated Grant Profile

- Status: Proposed security profile for review; not an implementation approval
- Scope: A Core product-to-service integration only
- Applies to: Future contract v1 integrations
- Production status: Not implemented; the current PoCs trust caller/grant objects supplied in-process

## 1. Security objective

A Core must establish two independent facts for every request:

1. **Service authentication:** the network caller is an enrolled product service running in an approved environment.
2. **Delegated authorization:** that authenticated service is presenting a valid, narrowly scoped grant for the requested capability and data scope.

Neither fact may be inferred from caller fields, user IDs, tenant IDs, project IDs, or role names in the request body.

## 2. Trust boundaries and responsibilities

### Integrating product

- Authenticates the end user and authorizes the requested product operation.
- Authenticates its service workload to A Core using an approved workload identity.
- Issues or obtains a short-lived delegated grant only after product-side authorization succeeds.
- Supplies only the minimum request context required for the granted capability.
- Remains authoritative for end-user identity, tenant membership, projects, conversations, files, and product data lifecycle.

### A Core

- Authenticates the service at the transport/API boundary before processing the request.
- Maps the verified service identity to an enrolled product and environment.
- Verifies the delegated grant's signature, issuer, audience, time bounds, caller binding, capability, and resource scope.
- Enforces model, region, data-handling, rate, concurrency, deadline, and budget policy independently of the grant.
- Returns results only to the authenticated calling service.
- Does not create, update, or retrieve product-owned resources on its own authority.

### Model provider

- Receives only the minimum normalized provider request required for inference.
- Does not receive product service credentials or delegated grants.
- Is not an authorization authority for product resources.

## 3. Service authentication profile

The transport authentication mechanism remains deployment-dependent and must be selected in a separate ADR. Acceptable candidates for evaluation:

- Short-lived workload identity tokens with signature verification and strict issuer, audience, subject, and expiry validation.
- Mutual TLS with managed workload certificates and explicit service-identity mapping.

Whichever mechanism is selected, the implementation must:

- Require TLS in transit.
- Validate identity using trusted issuer/key or certificate configuration; never trust identity headers supplied by an untrusted proxy or caller.
- Bind the authenticated identity to an enrolled `product_id` and `environment`.
- Reject unknown, disabled, expired, or mismatched identities.
- Support key/certificate rotation and emergency revocation.
- Keep credentials out of source control, request logs, traces, and error responses.
- Fail closed if identity verification or trust configuration is unavailable.

Do not accept a product name, caller ID, environment, or user ID in the JSON body as proof of service identity.

## 4. Delegated grant profile

The product issues a signed, short-lived grant after its own authorization decision. The exact encoding (for example, a signed JWT/JWS or an equivalent verifiable envelope) is deferred to the authentication ADR.

The verified grant must bind at least:

| Claim | Requirement |
|---|---|
| `iss` | Enrolled product authorization issuer |
| `aud` | Exact A Core service audience |
| `sub` | Authenticated product service identity or enrolled workload subject |
| `product_id` | Product owning the authorization decision |
| `environment` | Approved environment; no implicit cross-environment use |
| `tenant_scope` | Explicit tenant boundary, opaque to A Core unless policy requires otherwise |
| `capabilities` | Exact named capability or minimal allowed set |
| `resource_scope` | Optional, explicit resource references required by that capability; never treated as proof by themselves |
| `constraints` | Maximum input/output, deadline, model/data-region restrictions, and budget ceilings where applicable |
| `iat`, `nbf`, `exp` | Issued-at, not-before, and short expiry timestamps |
| `jti` | Required unique identifier for every grant; persistent replay state is applied where the capability's replay policy requires it |
| `policy_version` | Product authorization policy version or decision reference |

The verifier must validate the signature against the separately configured grant-issuer allowlist and trusted key set, enforce an explicit algorithm allowlist, reject algorithm/key confusion, and support key rotation. Do not reuse workload-identity trust configuration implicitly. The grant must be bound to the already authenticated service identity; a valid grant presented by a different service must be rejected.

A grant is an upper bound, not an instruction to bypass A Core policy. A Core may narrow or deny the request but must never broaden the grant.

## 5. Request binding and replay protection

- The request's `request_id` is a correlation/idempotency key, not an authorization credential.
- Bind the verified grant to the authenticated service, contract version, requested capability, and applicable tenant/resource scope.
- A request that asks for a capability or scope not covered by the grant must fail closed.
- Define replay behavior per capability before enabling it. For the initial read/compute-only profile, use short grant lifetimes and request idempotency controls; any one-time or side-effecting capability requires an atomic replay store and explicit approval.
- Do not claim exactly-once execution from an idempotency key alone. Document retention, collision handling, and concurrent duplicate semantics.

## 6. Revocation and key lifecycle

- Use short-lived grants to bound exposure.
- Define issuer key rotation, overlap, and emergency key-revocation procedures.
- Define how disabled products, environments, capabilities, and compromised keys are rejected.
- If immediate grant revocation is required, select and threat-model an online revocation mechanism; expiry alone does not provide immediate revocation.
- Never silently fall back to an unverified key, anonymous caller, or permissive policy when trust services are unavailable.

## 7. Initial capability restrictions

The first product integration must be synchronous and read/compute-only.

The following remain disabled until separately threat-modeled and approved:

- Shell, filesystem, arbitrary network, and code execution.
- MCP or external tool invocation.
- Writes to product-owned resources.
- Cross-product or cross-tenant context reuse.
- Background jobs, callbacks, and delegated long-running execution.
- Prompt/response persistence or evaluation capture containing customer data.

## 8. Required negative and positive tests

A production authentication implementation is not acceptable until automated tests prove:

1. Valid enrolled service identity plus valid matching grant is accepted.
2. Missing, malformed, expired, not-yet-valid, or incorrectly signed grants are rejected.
3. Wrong issuer, audience, product, environment, subject, or signing key is rejected.
4. A valid grant presented by another authenticated service is rejected.
5. Missing, disabled, or untrusted service identity is rejected before capability execution.
6. Unknown signing algorithms, key confusion, and invalid key rotation states are rejected.
7. Capability, tenant, resource, model, region, and budget escalation attempts are rejected.
8. User IDs, role names, project IDs, or resource URLs in the body cannot independently authorize access.
9. Duplicate request/grant behavior matches documented idempotency and replay semantics under concurrency.
10. Revoked identities/keys and unavailable trust configuration fail closed.
11. Credentials, grants, prompts, and sensitive context are absent from logs, traces, metrics, and public errors.
12. Cross-tenant and cross-product isolation holds under concurrent requests.

Tests must include boundary timestamps, malformed encodings, key rotation, concurrent duplicate requests, and property/fuzz cases for token and claim parsing.

## 9. Open decisions before implementation

These are deliberately not selected by this profile:

- Workload identity mechanism: OIDC-style workload tokens vs mutual TLS.
- Grant serialization and signing format.
- Trusted issuer and key-distribution/rotation mechanism.
- Immediate revocation requirements and implementation.
- Idempotency/replay storage requirements and retention.
- Tenant/resource claim semantics for the first integrating product.
- Data residency, provider retention, and region enforcement sources.

Resolve these through a reviewed ADR and a non-production integration threat model. No provider, paid infrastructure, production endpoint, or product code change is authorized by this document.

## 10. Acceptance gate

The integration boundary is ready for a non-production product integration only when:

- The authentication and grant ADR is approved.
- Cryptographic verification is implemented at the service boundary, not mocked by caller-supplied objects.
- The complete test matrix above passes.
- Trust/key lifecycle, revocation, logging, incident response, and operational ownership are documented.
- A product owner explicitly approves the non-production integration.
