# ADR-0002: Service Authentication and Delegated Authorization

- Status: Proposed — pending architecture and security review
- Date: 2026-12-04
- Scope: A Core service ingress and future product-to-A Core integrations
- Decision: Deferred. This ADR records the alternatives, mandatory controls, decision criteria, and verification plan; it does not select or authorize an implementation.
- Related: [Product Authentication and Delegated Grant Profile](../integration/AUTHENTICATION-AND-GRANT-PROFILE.md), [ADR-0001](../decisions/ADR-0001-technology-selection.md)

## 1. Context

A Core must establish two separate facts before executing a capability:

1. The network workload is an enrolled product service operating in an approved environment.
2. That authenticated workload presents a cryptographically verifiable, narrowly scoped authorization grant issued after the product's own authorization decision.

Transport authentication does not grant permission to access a capability or resource. A valid delegated grant does not authenticate the network caller. Both checks are mandatory and independently enforced.

The current TypeScript and Python proof-of-concepts are in-process mock implementations. They trust caller and grant objects supplied by the test harness. They do not implement network authentication, token signature verification, certificate validation, revocation, or replay storage.

## 2. Decision drivers

The eventual mechanism must:

- Bind a cryptographically verified workload identity to an enrolled `product_id` and `environment`.
- Prevent caller-controlled body fields and untrusted forwarding headers from establishing identity.
- Support short-lived credentials, rotation, emergency revocation, and fail-closed operation.
- Bind delegated authorization to the authenticated workload, A Core audience, product, environment, tenant/resource scope, capability, and contract version.
- Have clear operational ownership and observable failure modes without logging credentials or customer context.
- Be implementable and testable on the eventual deployment platform without assuming a specific cloud, identity provider, service mesh, or paid service.
- Preserve product ownership of end-user identity, tenant membership, projects, conversations, files, and product data.

## 3. Workload authentication alternatives

### Option A — OIDC-style workload identity token

A workload obtains a short-lived signed identity token from a trusted issuer. A Core validates the token before mapping its verified subject to an enrolled product service.

Required validation controls:

- Explicit issuer allowlist; exact issuer comparison.
- Exact A Core audience; reject missing, ambiguous, or additional unintended audiences.
- Exact subject-to-enrollment mapping; do not infer product identity from untrusted claims.
- Signature verification using trusted issuer keys obtained through a configured trust channel.
- Explicit algorithm allowlist; reject `none`, algorithm/key confusion, and unsupported algorithms.
- Validate `exp`, `nbf`, and applicable `iat` policy with a documented, bounded clock-skew allowance.
- Validate key identifiers and key use; reject unknown keys rather than falling back.
- Cache issuer keys only under bounded freshness rules; define behavior for issuer/JWKS outage and key rollover.
- Bind verified subject and issuer to an enrolled `product_id` and `environment`.

Advantages:
- Short-lived identity credentials can reduce long-term secret distribution.
- Claims provide explicit issuer, audience, and subject semantics.
- Can fit platforms that already provide workload identity federation.

Trade-offs and risks:
- Requires a trustworthy issuer and secure token acquisition path.
- JWKS discovery, caching, rollover, outage behavior, and issuer governance add operational dependencies.
- A stolen bearer token may be replayed until expiry unless sender-constrained or otherwise protected.
- Token validation must not accept arbitrary issuers or caller-selected key URLs.

### Option B — Mutual TLS (mTLS) workload identity

The calling workload presents a client certificate during TLS establishment. A Core validates the certificate chain and maps a verified certificate identity to an enrolled service.

Required validation controls:

- TLS is mandatory; reject plaintext and invalid TLS negotiation.
- Validate the client certificate chain against explicitly configured trust roots.
- Validate certificate validity, key usage, extended key usage, and applicable name constraints.
- Map a verified SAN identity (prefer a stable URI identity such as a governed SPIFFE ID where available) to an enrolled `product_id` and `environment`.
- Do not map identity from the certificate common name alone or from unverified proxy headers.
- Define CA trust-root rotation, overlapping trust windows, emergency certificate/CA revocation, and short certificate lifetimes where supported.
- Define whether revocation uses CRL, OCSP, short-lived certificates, an enrollment denylist, or a combination; specify fail-closed behavior when required revocation data is unavailable.
- Ensure TLS termination at a proxy preserves authenticated peer identity through a cryptographically trusted channel. A header is not proof unless the proxy boundary strips caller-supplied copies and securely injects verified identity.

Advantages:
- Authentication is bound to the TLS connection and can reduce bearer-token replay exposure.
- Certificate identity can be mapped directly to workload enrollment.
- Can fit environments with an established service mesh or certificate authority.

Trade-offs and risks:
- Certificate issuance, renewal, trust-root rotation, and revocation require operational maturity.
- TLS termination and proxy topology can weaken identity guarantees if peer identity is not securely propagated.
- Client certificate lifecycle and debugging can add deployment complexity.

### Option C — Layered or sender-constrained deployment

A deployment may combine mTLS transport identity with an OIDC-style workload token, or use a sender-constrained token, if the threat model justifies the additional complexity.

This is not the default assumption. A second mechanism must add a documented security property and must not create ambiguous identity precedence. If both mechanisms are present, define which verified identity is authoritative and require them to map to the same enrollment; mismatch must fail closed.

## 4. Comparison and selection criteria

No option is selected by this ADR. The architecture review must score each viable option against the actual deployment topology and operational capabilities.

| Criterion | OIDC-style workload token | mTLS workload identity |
|---|---|---|
| Identity binding | Issuer + audience + subject claims | Certificate chain + verified SAN identity |
| Credential lifetime | Short-lived token policy | Certificate validity/renewal policy |
| Key/trust rotation | Issuer JWKS or pinned trust configuration | CA roots, intermediates, and leaf certificates |
| Emergency revocation | Issuer/key denylist or token introspection/revocation mechanism | CRL/OCSP, enrollment denylist, short lifetime, or combined policy |
| Replay exposure | Bearer replay risk unless sender-constrained | Bound to authenticated TLS peer/connection |
| Proxy sensitivity | Token forwarding and issuer trust boundaries | TLS termination and verified peer-identity propagation |
| Operational dependency | Issuer availability and key distribution | CA issuance, renewal, and revocation operations |
| Platform fit | Depends on available workload token issuance | Depends on certificate and TLS lifecycle support |

The review must document:
- Actual workload platform and trust boundary topology.
- Whether a trusted issuer or managed workload CA already exists.
- How workloads obtain credentials without static secrets.
- Key/certificate rotation and emergency revocation ownership and tested recovery objectives.
- Proxy, ingress, service-mesh, and TLS termination behavior.
- Token/certificate lifetime, clock synchronization, outage, and incident-response requirements.
- Operational complexity, portability, and total cost; no paid service is presumed or approved.

## 5. Delegated grant format and validation

The product-issued grant is a separate authorization artifact. Its encoding remains open: a signed JWS/JWT or an equivalent signed envelope may be selected after evaluating library support, canonicalization, algorithm policy, claim semantics, and interoperability. The workload-identity issuer and the product grant issuer are distinct trust relationships: configure separate issuer allowlists and trusted key sets, and never treat a workload identity credential as delegated authorization or a grant as workload authentication.

Regardless of encoding, the grant verifier must enforce:

- A configured issuer allowlist and exact A Core audience.
- Signature verification against trusted issuer keys, with explicit algorithm allowlisting and key-use validation.
- A binding between grant subject and the already authenticated workload identity.
- Explicit `product_id`, `environment`, tenant scope, capability set, and capability-required resource scope.
- Contract/policy version and bounded `iat`, `nbf`, and `exp` semantics.
- Require a unique grant identifier (`jti`) for every grant. Persistent/atomic replay state is required when the capability's replay policy requires it; the identifier alone does not provide exactly-once execution.
- Constraints for model allowlists, data region, input/output limits, deadline, rate, concurrency, and budget where applicable.
- Rejection of unknown critical claims, malformed encodings, duplicate/ambiguous claim representations, and unsupported contract versions.
- No algorithm negotiation controlled by the token and no remote key URL supplied by the token.
- No privilege expansion: the grant is an upper bound; A Core policy may narrow or deny it, never broaden it.

A Core must not treat user IDs, role names, tenant IDs, project IDs, resource URLs, or caller-supplied JSON fields as authorization proof.

## 6. Replay, idempotency, and revocation

- Define replay behavior per capability before enabling it.
- A correlation or request idempotency key is not an authorization credential and does not prove exactly-once execution.
- Any one-time or side-effecting capability requires an atomic replay/idempotency mechanism with documented key scope, retention, collision behavior, and concurrent duplicate semantics.
- Read/compute-only operations may use short grant lifetimes and explicit idempotency semantics, but this must be justified per capability.
- Define emergency disablement for products, environments, workloads, issuers, signing keys, and capabilities.
- If immediate grant revocation is required, specify an online revocation mechanism and its availability/fail-closed behavior. Expiry alone is not immediate revocation.
- Trust-store, issuer, CA, or revocation-service failure must never cause anonymous or permissive fallback.

## 7. Proxy and transport boundary requirements

- Require TLS on every network hop that carries credentials or delegated grants.
- Establish the exact component that terminates TLS and the component that performs authentication.
- Strip externally supplied identity-related forwarding headers at the trusted edge.
- If identity is propagated from a proxy, authenticate the proxy-to-A-Core hop and accept identity metadata only from that trusted proxy; define an unforgeable or integrity-protected propagation mechanism.
- Never trust `X-Forwarded-*`, `X-Authenticated-*`, arbitrary custom headers, or request-body identity fields merely because they are present.
- Prevent direct access to an internal service that assumes a proxy has already authenticated the caller.
- Redact authorization headers, tokens, certificates/private key material, grants, prompts, and sensitive request context from logs, traces, metrics, and public errors.

## 8. Required implementation test plan

Implementation approval requires automated positive, negative, boundary, concurrency, and operational tests. At minimum:

### Workload identity
1. Valid enrolled identity is accepted and mapped to the correct product and environment.
2. Missing, malformed, expired, not-yet-valid, revoked, or incorrectly signed token/certificate is rejected.
3. Unknown issuer, audience, subject, SAN, trust root, or enrollment is rejected.
4. Wrong product/environment binding and disabled enrollment are rejected.
5. Unsupported algorithms, algorithm confusion, key-use mismatch, unknown key IDs, and malformed key sets are rejected.
6. Key/JWKS/CA rotation succeeds during the documented overlap and rejects retired or compromised keys after revocation.
7. Clock skew boundaries and unavailable trust configuration follow explicit fail-closed rules.
8. A valid credential for one service cannot authenticate as another service.

### Delegated authorization
9. Valid grant bound to the authenticated service, capability, product, environment, and scope is accepted.
10. Invalid signature, issuer, audience, subject, expiry, not-before, policy version, or contract version is rejected.
11. Grant substitution across services, products, environments, tenants, and capabilities is rejected.
12. Resource, model, region, input/output, deadline, rate, concurrency, or budget escalation is rejected.
13. Unknown/malformed/duplicate claims and parser edge cases fail closed.
14. Grant replay and concurrent duplicate behavior match the documented capability policy.
15. Revoked grant/key/identity behavior matches the documented revocation objective.

### Proxy, isolation, and observability
16. Caller-supplied identity headers cannot override or forge authenticated identity.
17. Direct ingress that bypasses the trusted proxy is rejected where proxy authentication is part of the deployment model.
18. Cross-product and cross-tenant isolation holds under concurrent load.
19. Credentials, grants, prompts, and sensitive context are absent from logs, traces, metrics, and public errors.
20. Property-based/fuzz tests cover token parsing, claim validation, certificate identity mapping, malformed encodings, and boundary timestamps.

Tests must run against the actual chosen verifier and transport boundary, not only mocked helper functions. Add integration tests for rotation, revocation, proxy trust, and concurrent replay handling. Security tests must be deterministic and must not require production credentials.

## 9. Rollout and operational gates

Before any non-production integration:
- Approve this ADR after deployment topology and threat-model review.
- Implement authentication at the service boundary and cryptographic grant verification.
- Document trust enrollment, rotation, emergency revocation, incident ownership, and recovery procedures.
- Complete the required test plan and independent security review.
- Confirm secret-free CI and a safe non-production trust environment.
- Obtain explicit product-owner approval for the specific non-production integration.

Production use additionally requires separate approval, operational readiness, privacy/data-retention review, provider and regional policy review, monitoring, and incident-response validation. This ADR grants none of those approvals.

## 10. Open questions and decision record

The following remain unresolved and must be answered with evidence before changing this ADR to Accepted:

1. What is the actual A Core deployment and TLS termination topology?
2. Is there an existing, governed workload identity issuer or service CA?
3. Which identity mechanism provides the strongest supportable lifecycle and revocation guarantees in that topology?
4. Is bearer-token replay acceptable for the initial read/compute-only capabilities, or is sender-constraining required?
5. Which grant serialization/signature format has maintained, secure library support in the selected runtimes?
6. Does the initial integration require immediate grant revocation, and what is the required revocation objective?
7. Which capabilities require atomic replay storage, and what are their retention and concurrency semantics?

**Decision status: Deferred.** Do not implement a network authentication mechanism, add cryptographic dependencies, provision identity infrastructure, add secrets, or connect a real product/provider until the above questions are resolved and the relevant approvals are recorded.
