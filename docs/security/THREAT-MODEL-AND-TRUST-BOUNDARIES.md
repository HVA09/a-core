# ADR-0003: A Core Threat Model and Trust Boundaries

- Status: Proposed — baseline threat model for review; not a security certification
- Date: 2026-12-04
- Scope: A Core service boundary, product-to-A-Core requests, model routing, provider adapters, and operational delivery
- Decision: Adopt this threat model as the minimum design and review baseline only after maintainer/security review. It does not approve deployment, integrations, tools, or production use.
- Related: [ADR-0002: Service Authentication and Delegated Authorization](../architecture/ADR-0002-SERVICE-AUTHENTICATION-AND-DELEGATED-AUTHORIZATION.md), [Product Authentication and Delegated Grant Profile](../integration/AUTHENTICATION-AND-GRANT-PROFILE.md), [Architecture Overview](../architecture/OVERVIEW.md), [Model Gateway](../architecture/MODEL-GATEWAY.md)

## 1. Purpose and security posture

This document identifies the assets, actors, trust zones, abuse cases, security requirements, and verification gates for A Core. It is a living baseline: update it when the deployment topology, capabilities, providers, data classes, or integration model changes.

A Core is a shared capability service, not an identity provider or owner of product data. Each integrating product remains authoritative for end-user authentication, authorization, tenant membership, projects, conversations, files, and product data lifecycle. A Core must enforce its own service boundary, delegated-grant validation, capability policy, model/provider restrictions, resource limits, and isolation controls.

**Current implementation boundary:** the TypeScript and Python PoCs are in-process mock implementations. They do not provide a deployed API boundary, cryptographic workload authentication, signed-grant verification, production secrets management, provider network integration, persistent replay protection, or production isolation. The controls below are requirements for a future implementation, not claims about current protections.

## 2. Scope and assumptions

### In scope

- Product service authentication and delegated authorization at A Core ingress.
- Contract parsing, validation, version negotiation, and request correlation.
- Capability authorization, tenant/resource scope, model catalog, routing, and budgets.
- Provider adapter boundary and outbound provider requests.
- Request-scoped context, prompt/response handling, telemetry, traces, and error surfaces.
- Availability, concurrency, cancellation, retries, and resource exhaustion.
- Build, dependency, CI, release, configuration, and secret-handling controls.
- Administrative trust configuration, issuer/key/certificate lifecycle, and emergency disablement.

### Out of scope, but relevant dependencies

- Product-side end-user authentication and product authorization correctness.
- Provider internal security controls and provider infrastructure.
- Product-owned databases, files, projects, memory, and retrieval systems.
- The internal security of an integrating product or identity issuer beyond its exposed trust contract.

These dependencies must be evaluated before a real integration. A Core must not silently assume that product authorization or provider controls are correct.

### Explicit assumptions to validate before deployment

1. All product-to-A-Core calls use an authenticated service-to-service channel.
2. A Core receives only minimum, request-scoped context explicitly authorized by the product.
3. A Core has a configured allowlist of enrolled product services, environments, issuers, and capabilities.
4. Model/provider destinations are selected from trusted server-side catalog/configuration, never arbitrary request URLs.
5. Provider credentials are held only by the relevant server-side adapter/runtime and are never forwarded to products.
6. No cross-product or cross-tenant context reuse is permitted by default.
7. The deployment topology, TLS termination points, proxy trust, storage, logging, and operator access model will be documented before production.

If an assumption is false, revise this threat model and its tests before enabling the affected capability.

## 3. Assets and security objectives

| Asset | Examples | Required security property |
|---|---|---|
| Workload identity | Service tokens, client certificates, enrollment records | Authenticity, integrity, controlled lifecycle |
| Delegated authorization | Signed grants, issuer keys, policy decisions | Authenticity, scope integrity, expiry, revocation |
| Product context | Tenant/resource references, supplied context, prompts | Confidentiality, integrity, strict request isolation |
| Provider credentials | API keys, workload credentials | Confidentiality, least privilege, rotation |
| Model/provider policy | Catalog, allowlists, region and data rules | Integrity, controlled change, auditability |
| Execution capacity | Concurrency slots, queues, deadlines, budgets | Availability, bounded consumption |
| Outputs | Model responses, usage, normalized errors | Correct request binding, confidentiality, integrity |
| Security configuration | Trust roots, issuer allowlists, policy versions | Integrity, provenance, rollback protection |
| Build and release artifacts | Source, dependencies, workflow definitions, packages | Provenance, integrity, vulnerability management |
| Operational evidence | Audit events, metrics, traces, incident records | Integrity, minimization, access control, retention |

Security objectives:
- Authenticate the calling workload independently of authorization.
- Authorize each capability and resource scope using a valid grant bound to that workload.
- Prevent privilege escalation, cross-tenant/product disclosure, and unapproved data egress.
- Keep secrets and sensitive context out of logs, errors, artifacts, and untrusted systems.
- Bound compute, provider spend, concurrency, retries, and request sizes.
- Make trust and policy changes reviewable, attributable, reversible, and auditable.
- Fail closed when a required security decision cannot be made.

## 4. Actors and trust zones

### Actors

- **Integrating product service:** trusted only after workload authentication and enrollment validation; may still send malformed, overbroad, compromised, or incorrectly authorized requests.
- **Product end user:** untrusted from A Core's perspective; user identity and permissions are asserted by the product and must not be inferred from request fields.
- **External model provider:** an external processor and data recipient; not an authorization authority for product resources.
- **Identity issuer / signing authority:** trusted only within explicit issuer, key, certificate, audience, and enrollment configuration.
- **A Core operator/maintainer:** privileged human actor whose access and changes require least privilege, strong authentication, review, and audit.
- **Build/dependency ecosystem:** partially trusted supply chain; source, actions, packages, and artifacts require provenance and integrity checks.
- **Attacker:** may be an unauthenticated internet caller, compromised product workload, malicious tenant/user, malicious or compromised dependency, compromised provider credential holder, or insider.

### Trust zones

1. **Product zone:** end-user identity, product authorization, tenant data, product-owned context.
2. **Ingress/trust zone:** TLS termination, workload identity verification, enrollment mapping, grant verification, request validation.
3. **A Core execution zone:** policy engine, catalog, router, adapters, bounded execution, ephemeral request context.
4. **Provider zone:** external model APIs and their processing/retention boundaries.
5. **Operations zone:** deployment configuration, trust stores, secrets, logs, metrics, traces, CI/CD, and administrative interfaces.

A boundary crossing requires an explicit authenticated channel, a documented data contract, and a policy decision. Network location alone is not trust.

## 5. Data flows and enforcement points

1. Product authorizes an operation under its own user/tenant policy.
2. Product workload authenticates to A Core; A Core verifies identity and maps it to an enrolled product/environment.
3. Product presents a delegated grant; A Core verifies signature, issuer, audience, time, caller binding, capability, tenant/resource scope, and policy version.
4. A Core validates the versioned request schema and rejects unknown or ambiguous security-relevant fields.
5. Policy and Model Catalog constrain model, provider, region, data handling, output, deadline, rate, concurrency, and budget.
6. Router selects only an approved eligible destination.
7. Adapter sends the minimum normalized request to the provider using server-held credentials.
8. A Core validates/normalizes the provider result, records minimized metadata, and returns the result to the authenticated product service.

Mandatory enforcement:
- Authenticate before capability processing.
- Authorize before routing/provider invocation.
- Re-check constraints at the final adapter boundary so routing or adapter code cannot bypass policy.
- Bind response and telemetry to the original request/caller without logging raw secrets or unnecessary context.
- Do not persist prompts/responses by default.

## 6. Threat analysis and required mitigations

Severity is an initial qualitative assessment (Critical/High/Medium/Low), not a measured risk score. Final severity depends on deployment exposure, data classification, and capability.

| ID | Threat / abuse case | Initial severity | Required controls and evidence |
|---|---|---|---|
| T-01 | Forged service identity via body fields, spoofed headers, or untrusted proxy metadata | Critical | Authenticate at trusted ingress; strip caller-supplied identity headers; bind verified identity to enrollment; proxy integration tests |
| T-02 | Stolen/replayed workload token or client credential | High | Short lifetimes; protected acquisition/storage; sender constraint where justified; revocation; audience/subject binding; replay tests |
| T-03 | Forged, expired, substituted, or overbroad delegated grant | Critical | Cryptographic signature validation; issuer/audience/time checks; service binding; narrow capability/resource scope; negative/fuzz tests |
| T-04 | Cross-tenant or cross-product context leakage through shared state, caches, queues, or concurrency | Critical | Request-scoped state; explicit tenant/product partition keys; no implicit shared memory; adversarial concurrency and isolation tests |
| T-05 | Prompt injection or untrusted context causes unauthorized tool/action execution | High | Initial capabilities remain read/compute-only; no arbitrary tool execution; treat model output as untrusted; explicit approval and independent authorization for future actions |
| T-06 | Malicious request chooses arbitrary provider URL, model, region, or routing target (SSRF/data egress) | High | Server-side catalog; strict identifiers; no user-controlled URLs; egress allowlist; adapter boundary tests |
| T-07 | Provider credential leakage to product, logs, traces, prompts, or artifacts | Critical | Secret isolation; scoped credentials; redaction; no credential forwarding; scanning and canary-secret tests |
| T-08 | Malformed/oversized payload, decompression abuse, pathological parser input, or schema ambiguity | High | Request/body limits; strict schema and content-type validation; bounded parsing; duplicate/unknown security-field rejection; fuzz tests |
| T-09 | Resource exhaustion through concurrency, queueing, retries, oversized output, or expensive prompts | High | Admission control; deadlines; bounded queue/concurrency; output/token limits; retry budgets; rate and spend limits; load tests |
| T-10 | Provider outage or malicious/invalid provider response causes unsafe fallback or parser compromise | High | Typed errors; response size/schema validation; no unapproved fallback; adapter isolation; malformed-response tests |
| T-11 | Sensitive prompt/context exposed by telemetry, crash dumps, debug logs, or error messages | High | Metadata-only telemetry; redaction; access/retention controls; log-capture tests; safe public errors |
| T-12 | Compromised dependency, GitHub Action, build artifact, or release workflow alters code | High | Lockfiles; pinned actions/revisions; least-privilege workflow permissions; dependency/code scanning; provenance/review; release verification |
| T-13 | Unauthorized or accidental policy/catalog/trust-store change expands access | Critical | Protected review path; least-privilege operators; versioned config; dual review for trust changes; audit trail; rollback and drift tests |
| T-14 | Revocation or issuer/CA outage falls back to permissive/anonymous operation | Critical | Fail-closed behavior; explicit freshness/availability policy; emergency disablement; fault-injection tests |
| T-15 | Timing, error, or usage metadata reveals tenant/resource existence or sensitive operational data | Medium | Uniform public error classes where appropriate; minimize metadata; tenant-scoped access; privacy review |
| T-16 | Response is returned to a different caller/request due to correlation or concurrency mix-up | High | Bind response to authenticated connection/request context; immutable request context; concurrency and cancellation isolation tests |
| T-17 | Model output is treated as trusted instructions, policy, or authorization | High | Output is untrusted data; never allow it to modify grants/policy; output validation and adversarial prompt tests |
| T-18 | Provider retention/training/region behavior violates product or tenant requirements | High | Provider due diligence; contractual/configuration verification; region allowlist; data minimization; explicit provider policy gate |
| T-19 | Privileged operator or compromised admin account changes secrets, trust, or deployment | High | Strong operator authentication; least privilege; audited approvals; separation of duties; emergency access review |
| T-20 | Denial-of-service or cascading retry/failover amplifies provider outage | High | Circuit breaker/load shedding; bounded retries with jitter; per-provider concurrency; bulkhead isolation; outage tests |

### Cross-cutting requirements

- Treat all product context, user text, retrieved content, model outputs, and provider responses as untrusted data.
- Never convert model output or content instructions into tool permissions, identity, or policy.
- Do not expose raw internal exceptions, stack traces, provider responses, or trust configuration in public errors.
- Do not place credentials, private keys, grants, raw prompts, or customer data in CI artifacts.
- Do not use a fallback provider unless it is independently approved for the same data class, region, capability, and budget.
- A failure in authentication, authorization, catalog, policy, or required trust state must stop execution before provider invocation.

## 7. Capability-specific risk gates

Initial allowed scope, after separate integration approval:
- Synchronous read/compute-only model invocation.
- Explicitly supplied, request-scoped context.
- Approved model/provider catalog entries only.
- No prompt/response persistence by default.

Disabled until separate threat analysis, implementation, and explicit approval:
- Shell, filesystem, arbitrary code execution, or arbitrary network access.
- MCP, external tools, browser automation, or actions on user/product accounts.
- Writes to product-owned resources.
- Cross-product or cross-tenant memory/context reuse.
- Background jobs, callbacks, long-running delegated execution, or autonomous retries beyond the caller's bounded request.
- Customer-data prompt/response capture for training, analytics, or evaluation.
- Dynamic provider endpoints or caller-selected credential references.

Every new capability must have its own threat analysis covering authority, input provenance, data access, side effects, idempotency, abuse limits, audit evidence, rollback, and tests.

## 8. Security verification plan

The following tests are release gates for the relevant implementation. Tests must exercise the actual enforcement boundary and must not rely solely on mocked authorization helper calls.

### Identity and authorization
1. Unauthenticated, unknown, disabled, expired, revoked, or mismatched workload is rejected before capability execution.
2. Spoofed identity headers and request-body identity fields cannot change the verified caller.
3. Valid grants pass; invalid signature, issuer, audience, subject, product, environment, time, policy version, or contract version fail closed.
4. Grants cannot be substituted across services, products, tenants, resources, or capabilities.
5. Constraint escalation (model, region, budget, deadline, input/output, rate, concurrency) is rejected.
6. Trust/key rotation, revocation, stale key cache, clock skew, and trust-service outage match documented policy.

### Isolation and data handling
7. Parallel requests from different products/tenants cannot observe or mutate one another's context, result, telemetry, cache, or cancellation state.
8. Provider requests contain only explicitly authorized context and never contain service credentials or delegated grants.
9. Prompts, grants, credentials, private keys, and sensitive context do not appear in logs, traces, metrics, errors, or CI artifacts.
10. Provider/model selection cannot be used for SSRF, arbitrary egress, or region-policy bypass.
11. Provider responses with malformed schema, excessive size, invalid encoding, or hostile content are safely rejected/normalized.
12. Model output cannot modify authorization, trust configuration, routing policy, or tool permissions.

### Availability and supply chain
13. Oversized bodies, malformed schemas, parser fuzz cases, and decompression limits are bounded.
14. Queue saturation, concurrent cancellation, slow/non-cooperative providers, retry storms, and provider outages do not exceed configured resource budgets.
15. Workflow permissions, action pinning, dependency locks, secret scanning, and artifact contents meet repository policy.
16. Unauthorized trust/catalog/policy changes are blocked or detected; rollback restores a known-good configuration.

### Operational readiness
17. Security-relevant denials and trust changes produce minimal, access-controlled audit evidence without secret/customer payloads.
18. Emergency disablement for a product, environment, capability, provider, issuer, or key is tested.
19. Public error responses do not disclose stack traces, secrets, tenant/resource existence, or sensitive provider details.
20. Backup/recovery and incident-response procedures preserve trust integrity and prevent stale/unsafe configuration from being restored.

For each test, record the control owner, test location, expected result, CI job, and evidence artifact. A skipped test is not a pass. Mock-only tests do not satisfy a boundary/integration test requirement.

## 9. Residual risks and dependencies

This threat model does not eliminate:
- Compromise of an authorized product workload or its upstream authorization logic.
- Malicious or compromised model providers and provider-side retention beyond verified contractual/configuration controls.
- Model hallucination, prompt injection, or unsafe output; these require capability constraints and downstream validation, not identity checks alone.
- Unknown vulnerabilities in runtimes, dependencies, infrastructure, or identity systems.
- Insider threats beyond the effectiveness of operator controls and audit review.

Before a non-production integration, document the deployment diagram, data classification, threat-model owner, provider data terms, trust lifecycle, incident response, and all accepted residual risks. Production requires a separate risk acceptance and release approval.

## 10. Review and change control

- Review this model whenever a new trust boundary, provider, data class, capability, storage system, queue, tool, or deployment platform is introduced.
- Link each implementation PR to the threat IDs it mitigates and the tests proving those controls.
- Security-sensitive changes require focused review; passing CI alone does not constitute security approval.
- Do not merge a security-sensitive PR merely to clear a Draft list.
- Record residual risk and explicit owner for every accepted exception; no implicit waiver by omission.

**Current status:** Proposed baseline only. No deployment, product integration, provider connection, tool execution, or production use is authorized by this document.
