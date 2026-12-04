# ADR-0004: Security Controls Implementation Plan

- Status: Proposed — execution plan only; pending architecture, security, and maintainer review
- Date: 2026-12-04
- Scope: Future A Core service boundary, Model Gateway, provider adapters, and operational delivery
- Decision: Defer implementation. This plan decomposes ADR-0003 threats into traceable controls, test gates, owners, and rollout dependencies. It does not approve deployment, integration, provider access, paid infrastructure, or production use.
- Related: [ADR-0003 Threat Model](../security/THREAT-MODEL-AND-TRUST-BOUNDARIES.md), [ADR-0002 Service Authentication](../architecture/ADR-0002-SERVICE-AUTHENTICATION-AND-DELEGATED-AUTHORIZATION.md), [Authentication and Grant Profile](../integration/AUTHENTICATION-AND-GRANT-PROFILE.md), [Security Boundaries](./BOUNDARIES.md), [Contracts](../integration/CONTRACTS.md)

## 1. Purpose and status semantics

This plan is the implementation companion to ADR-0003. Each control has a stable ID, explicit threat traceability, accountable role, proposed code location, required verification, acceptance criteria, CI evidence requirement, and rollback/disablement strategy.

**Nothing in this document is implemented or certified by its inclusion.** The current TypeScript and Python PoCs remain in-process, mock-only implementations. Their tests do not prove network authentication, cryptographic grant verification, deployment isolation, provider egress controls, managed secret handling, durable replay protection, or production operations.

Status vocabulary:
- **Proposed:** defined here; not implemented.
- **In progress:** implementation exists on a named branch/commit but has not passed all gates.
- **Verified:** required tests passed against the actual enforcement boundary, with linked CI evidence and review.
- **Accepted exception:** a documented residual risk with a named risk owner, expiry/review date, and explicit approval. Silence is not acceptance.

## 2. Implementation principles

1. Implement controls at the enforcement boundary, not only in helper functions or test doubles.
2. Authenticate the workload before capability processing; authorize the capability before routing or provider invocation.
3. Revalidate security-relevant constraints at the final adapter boundary.
4. Keep product end-user identity, tenant membership, projects, conversations, files, and product data authoritative in the integrating product.
5. Fail closed when identity, grant, catalog, policy, trust, or required limits cannot be established.
6. Treat prompts, supplied context, retrieved content, model output, provider responses, and tool results as untrusted data.
7. No prompt/response persistence by default; telemetry is minimized metadata only.
8. Do not add a real provider, tool, external integration, production endpoint, credential, secret, or paid service under this plan without separate explicit approval.
9. Every implementation PR must identify the control IDs and threat IDs it addresses. Skipped tests are not passes.
10. A mock-only test is useful for contract behavior but cannot satisfy a network, cryptographic, isolation, or deployment-boundary acceptance gate.

## 3. Phases, dependencies, and release gates

The phases are dependency-aware work packages, not an unconditional calendar or permission to implement everything in sequence. Deployment topology and trust ownership must be known before controls that depend on ingress, proxies, key distribution, network policy, storage, or operator boundaries can be finalized.

| Phase | Scope | Entry dependencies | Exit gate |
|---|---|---|---|
| **0 — Design, topology, and ownership** | Confirm data classification, deployment/ingress topology, TLS termination and proxy trust, product enrollment ownership, provider boundary, operational roles, threat model, capability inventory, and emergency authority. No runtime changes. | ADR-0003 review; product and platform stakeholders identified. | Approved deployment diagram and trust-boundary map; named control owners; documented data classes, residual risks, and decisions required before implementation. |
| **1 — Contract validation and resource bounds** | Strict request/response schemas, content-type/body/decompression limits, prompt/input/output limits, deadline ceilings, bounded concurrency/queues, rate and budget admission, retry ceilings. | Phase 0 has defined transport/body parsing boundary and resource ownership. Existing in-process validation may be hardened independently, but does not substitute for ingress enforcement. | Boundary tests prove malformed/oversized requests are rejected before expensive work; load tests prove bounded resource use and safe cancellation. |
| **2 — Cryptographic service authentication and delegated grants** | Workload identity verification, enrollment mapping, signed grant verification, issuer/audience/subject/scope/time validation, key lifecycle, revocation and fail-closed behavior. | Phase 0 has selected and approved the deployment topology and trust owner. **ADR-0002 must be Accepted** before selecting an authentication mechanism or implementing cryptographic verification. | Actual ingress tests prove valid identity + matching grant succeeds and spoofed, expired, revoked, mismatched, or unverifiable identity/grant fails before capability execution. |
| **3 — Isolation, request context, replay, and idempotency** | Immutable request-scoped context, tenant/product partitioning, response binding, cancellation isolation, replay/idempotency semantics and storage where required. | Phase 0 defines tenant/resource semantics and storage topology; Phase 2 supplies authenticated caller and verified grant. Replay persistence is not required for every read/compute operation, but any one-time or side-effecting capability is blocked until atomic semantics are approved and tested. | Adversarial concurrency and duplicate-request tests prove no cross-request leakage and documented replay behavior. |
| **4 — Provider adapter, egress, secrets, and output validation** | Server-side model/provider catalog, destination allowlists, egress controls, adapter isolation, server-held scoped credentials, provider response size/schema/encoding validation, safe fallback policy, capability restrictions. | Phase 0 defines network and provider trust boundaries; Phase 1 limits are enforced; Phase 2 authorization gates are verified before any real provider can be considered. Provider-specific due diligence and explicit provider approval are separate prerequisites. | Adapter-boundary tests prove only approved destinations and minimum authorized context are sent; malformed/hostile/oversized responses are rejected; no credential or grant crosses to product/provider payloads. |
| **5 — Telemetry, audit, supply chain, and operations** | Metadata-only telemetry, redaction, public error normalization, audit controls, operator access, policy/config change review, CI provenance, dependency/action pinning, incident response, backup/recovery, rollback and emergency disablement. | Phase 0 names operator and security owners; applicable runtime controls from Phases 1–4 exist before their operational evidence is accepted. Supply-chain baseline can be improved earlier without implying runtime readiness. | Security and operational evidence is access-controlled and non-sensitive; negative fault-injection, recovery, rollback, and emergency-disablement exercises pass. |

### Cross-phase sequencing constraints

- Phase 0 is a prerequisite for any real network boundary, identity mechanism, provider egress, secrets platform, persistent replay store, or production operations design.
- Phase 1 schema and bounded-execution work can proceed in the existing mock PoCs where it is clearly isolated, but passing those tests is not proof of ingress protection.
- Phase 2 is blocked until ADR-0002 is Accepted. Do not choose OIDC, mTLS, grant serialization, key service, or paid identity infrastructure by implication.
- Phase 3 depends on verified caller/grant context for tenant and product partitioning. A local in-memory test is not proof of distributed isolation.
- Phase 4 must not connect a real provider until authorization, data handling, region, egress, credentials, provider terms, and explicit approval are complete.
- Phase 5 supply-chain work can proceed independently; runtime audit, incident response, and recovery gates depend on the actual deployment topology.
- Any phase may be paused if a new threat, topology change, unresolved ownership, or failed gate invalidates its assumptions.

## 4. Threat-to-control implementation register

Owner roles below are accountable functions, not assigned individuals. Exact source paths are deliberately **TBD** until the runtime, transport, storage, and deployment topology are selected. The proposed locations are architectural seams, not claims that those modules currently exist.

| Control | Threat | Phase | Accountable owner | Proposed code/config location | Required tests | Acceptance criteria | Required CI/evidence | Rollback / kill switch |
|---|---|---:|---|---|---|---|---|---|
| **SC-01 Workload identity boundary** | T-01 identity spoofing | 2 | Security Architect + Ingress Owner | `src/ingress/authentication/` (TBD) | Spoofed body/header/proxy identity; unauthenticated and unknown workload; trusted-proxy integration tests | Only cryptographically verified ingress identity maps to an enrolled product/environment; caller-controlled fields never establish identity | Ingress integration suite; proxy-boundary test report; security review | Disable affected enrollment/route; reject all unverified traffic (fail closed) |
| **SC-02 Credential lifecycle and replay** | T-02 stolen/replayed workload credential | 2 | Identity Operations Owner | `src/ingress/identity/`, trust configuration (TBD) | Expiry, sender binding where selected, rotation overlap, revocation, replay and clock-skew tests | Credential lifetime, rotation and revocation policy are enforced; replay behavior matches selected mechanism and documented risk | Cryptographic integration suite; rotation/revocation exercise evidence | Revoke workload/key/certificate; disable enrollment; no anonymous fallback |
| **SC-03 Delegated grant verifier** | T-03 forged/expired/substituted/overbroad grant | 2 | Authorization/Security Owner | `src/authorization/grants/` (TBD) | Invalid signature/issuer/audience/subject/time; claim confusion; cross-service/product/tenant/capability substitution; fuzz tests | Grant is cryptographically verified and bound to authenticated workload, audience, product, environment, capability, scope, and policy; policy may narrow but never broaden | Grant verifier integration + fuzz suites; reviewed test matrix | Disable affected issuer/capability; reject unverifiable grants |
| **SC-04 Request-context isolation** | T-04 cross-tenant/product leakage | 3 | Runtime Architecture Owner | `src/runtime/request-context/`, cache/queue partitioning (TBD) | Parallel adversarial tenant/product requests; cache/queue contamination; cancellation and reuse tests | No context, result, cache entry, queue item, or cancellation state crosses its authorized request/tenant/product boundary | Multi-tenant concurrency suite; isolation test evidence on target topology | Disable shared cache/queue feature; isolate or drain affected workers; reject cross-scope work |
| **SC-05 Capability and output authority boundary** | T-05 prompt injection to unauthorized action | 0, 4 | Capability Security Owner | `src/policy/capabilities/`, output handling (TBD) | Prompt-injection corpus; model output proposing tools/actions; unapproved capability attempts | Initial scope remains synchronous read/compute-only; model output cannot grant permissions or trigger tools/side effects | Adversarial evaluation suite; policy tests; capability inventory review | Disable affected capability; keep tool/action execution off |
| **SC-06 Destination and egress enforcement** | T-06 arbitrary URL/model/region/SSRF | 4 | Network Security + Gateway Owner | `src/catalog/`, `src/adapters/egress/`, deployment egress policy (TBD) | Arbitrary URL/host/IP/redirect/DNS rebinding attempts; model/region substitution; adapter bypass tests | Destination is selected only from trusted server-side catalog and enforced at network boundary; no caller-controlled URL or unapproved region | Adapter integration + egress policy tests; network-policy evidence | Disable provider route; block egress by default; revert catalog to reviewed version |
| **SC-07 Provider credential isolation** | T-07 credential leakage | 4, 5 | Secrets/Platform Owner | `src/adapters/credentials/`, secret configuration (TBD) | Canary-secret scans across request, response, prompt, logs, traces, artifacts; least-privilege credential tests | Credentials are server-held, scoped, rotatable, never forwarded to products/providers as request data, and absent from logs/artifacts | Secret scanning; adapter tests; rotation exercise | Revoke/rotate credential; disable provider adapter; purge exposed artifacts under incident procedure |
| **SC-08 Bounded parsing and schema validation** | T-08 malformed/oversized payload and parser abuse | 1 | API/Contract Owner | `src/ingress/validation/`, versioned schemas (TBD) | Body/decompression boundaries; duplicate/unknown fields; malformed encoding/content-type; parser fuzz/property tests | Limits enforced before expensive parsing/work; ambiguous or unknown security-relevant fields and unsupported versions fail closed | Schema/contract tests; fuzz job; boundary-size CI report | Lower configured limits or disable affected endpoint/version |
| **SC-09 Admission control and budgets** | T-09 resource exhaustion | 1 | Runtime Reliability Owner | `src/runtime/admission/`, budget policy (TBD) | Queue saturation, concurrency, deadline, output/token, rate, budget and cancellation load tests | All resource dimensions have finite enforced ceilings; queued cancellation and non-cooperative providers cannot cause unbounded resource release or retries | Load/stress tests; resource profile artifact; limit-boundary tests | Shed load; disable expensive capability; reduce concurrency/rate ceilings |
| **SC-10 Provider response and fallback safety** | T-10 outage/malicious response/parser compromise | 4 | Provider Adapter Owner | `src/adapters/response-validation/`, routing policy (TBD) | Oversized, malformed, hostile, invalid-encoding responses; timeout/provider error distinction; unapproved fallback attempts | Provider result is size/schema/encoding validated; errors normalized; fallback only to independently approved equivalent policy target | Adapter contract/integration tests; malformed-response corpus | Disable adapter/fallback; return safe unavailable error |
| **SC-11 Telemetry minimization and redaction** | T-11 sensitive context in telemetry/errors/dumps | 5 | Privacy + Observability Owner | `src/observability/`, logging policy (TBD) | Canary prompt/token/grant/secret capture; crash/error path capture; retention/access checks | Default telemetry is metadata-only; secrets and unnecessary prompt/context never enter logs, traces, metrics, errors, or artifacts | Log-capture tests; secret scanning; retention/access configuration evidence | Disable exporter/debug capture; revoke access; execute incident retention/purge procedure |
| **SC-12 Build and dependency integrity** | T-12 compromised dependency/action/artifact | 5 | DevSecOps Owner | `.github/workflows/`, lockfiles, build/release configuration | Lockfile reproducibility; pinned action/revision checks; workflow permission tests; dependency/code scans; artifact provenance verification | Least-privilege workflows, reviewed/pinned dependencies/actions, reproducible dependency installation, and traceable release artifacts | CI security jobs; dependency audit; CodeQL; provenance/release evidence | Stop release workflow; revoke compromised workflow credentials; roll back to verified artifact |
| **SC-13 Protected policy/catalog/trust changes** | T-13 unauthorized configuration expansion | 0, 5 | Security Governance Owner | Protected config paths, policy/catalog review workflow (TBD) | Unauthorized change attempt; required-review enforcement; config diff/drift; rollback tests | Security-sensitive policy/trust/catalog changes require protected review, attributable approval, versioning, and tested rollback | Branch protection/config evidence; policy tests; audit record | Revert to last approved version; freeze trust/config changes; disable affected capability |
| **SC-14 Fail-closed trust outage and revocation** | T-14 issuer/CA/revocation outage permissive fallback | 2, 5 | Identity Operations + Security Owner | `src/ingress/trust/`, trust freshness configuration (TBD) | Issuer/JWKS/CA/revocation unavailable, stale cache, unknown key, emergency disablement | No anonymous/permissive fallback; freshness and outage behavior follow an approved bounded policy; disabled identities remain denied | Fault-injection suite; revocation/disablement exercise | Deny affected traffic; disable issuer/enrollment; restore only verified trust configuration |
| **SC-15 Metadata privacy and error uniformity** | T-15 timing/error/usage metadata disclosure | 5 | Privacy + API Security Owner | `src/errors/public/`, telemetry projection (TBD) | Cross-tenant existence probing; error/timing differential review; metadata minimization tests | Public errors and usage metadata reveal no unnecessary tenant/resource existence or sensitive operations data | API privacy tests; security review; log/response capture | Normalize affected errors; suppress metadata field/endpoint |
| **SC-16 Immutable response/request binding** | T-16 response sent to wrong caller/request | 3 | Runtime Architecture Owner | `src/runtime/request-context/`, response envelope (TBD) | Concurrent interleaving; request ID collision; cancellation races; caller/request mismatch | Response, usage, errors, and telemetry remain bound to immutable authenticated request context | Concurrency/property tests; contract tests; target-runtime test evidence | Disable affected async/streaming path; drain workers; revert correlation implementation |
| **SC-17 Untrusted model output** | T-17 model output treated as policy/instructions | 0, 4 | AI Safety + Capability Owner | `src/safety/output-validation/`, policy boundary (TBD) | Adversarial output attempts to alter policy/grants/tool permissions; schema-invalid structured output | Model output is data only; it cannot alter authorization, routing trust, system policy, or tool permissions; structured output is validated | Adversarial evaluation; schema/policy tests; red-team report | Disable affected output mode/capability; return validated safe error |
| **SC-18 Provider data governance** | T-18 provider retention/training/region violation | 0, 4 | Data Protection + Provider Risk Owner | Provider catalog metadata and provider policy config (TBD) | Region allowlist; retention/training setting verification; data-class/provider compatibility; fail-closed missing metadata | Provider is enabled only after documented due diligence and verified terms/configuration for data class, retention, training, and region | Provider approval record; configuration evidence; region-policy tests | Disable provider for affected data class/region; route only to separately approved destination or fail closed |
| **SC-19 Privileged operator controls** | T-19 operator/admin compromise | 0, 5 | Platform Security Owner | Admin/IAM configuration, deployment approvals, audit pipeline (TBD) | Least-privilege review; strong-auth enforcement; separation-of-duties and emergency-access exercise; audit completeness | Privileged actions are strongly authenticated, least-privileged, attributable, reviewed, and auditable | IAM/access review; approval logs; incident exercise evidence | Suspend privileged access; revoke sessions/credentials; invoke emergency change freeze |
| **SC-20 Outage containment and retry amplification** | T-20 cascading retry/failover DoS | 1, 4 | Reliability + Provider Adapter Owner | `src/runtime/resilience/`, per-provider bulkheads (TBD) | Provider outage, retry storm, jitter distribution, circuit-breaker, load-shed and bulkhead tests | Retries are bounded and budgeted; circuit breaking/load shedding isolate provider failure; no unapproved failover or retry amplification | Resilience/fault-injection suite; load report; circuit-breaker evidence | Open circuit; disable affected provider/failover; shed load and return bounded unavailable errors |

## 5. Shared acceptance gates

A control is not **Verified** until all applicable gates below are satisfied:

- **G-01 Boundary correctness:** test the actual ingress, authorization, adapter, storage, or deployment boundary. Helper-only mocks are insufficient.
- **G-02 Negative coverage:** invalid, missing, stale, malformed, overbroad, revoked, and unavailable states are tested as applicable.
- **G-03 Concurrency and abuse:** exercise races, duplicates, cancellation, saturation, and adversarial inputs where applicable.
- **G-04 Data minimization:** capture logs, traces, metrics, responses, and CI artifacts to prove prohibited data is absent.
- **G-05 CI reproducibility:** tests run on pinned supported environments; record workflow URL, commit SHA, job, and artifact. A skipped job is not evidence of a pass.
- **G-06 Operational recovery:** demonstrate rollback, disablement, rotation, or incident response for controls with operational state.
- **G-07 Review and ownership:** security-sensitive changes receive focused review; residual risk has a named accepting owner and review date.

## 6. Traceability and coverage audit

The register defines exactly 20 controls, SC-01 through SC-20, with a one-to-one primary mapping to every threat in ADR-0003:

| Threat | Primary control | Coverage note |
|---|---|---|
| T-01 | SC-01 | Ingress identity spoofing and proxy trust |
| T-02 | SC-02 | Credential lifecycle, revocation, and replay |
| T-03 | SC-03 | Signed grant validation and scope binding |
| T-04 | SC-04 | Tenant/product request-state isolation |
| T-05 | SC-05 | Capability restrictions and action authority |
| T-06 | SC-06 | Catalog-bound routing and egress |
| T-07 | SC-07 | Provider credential isolation |
| T-08 | SC-08 | Bounded parsing and strict schema validation |
| T-09 | SC-09 | Admission control and resource budgets |
| T-10 | SC-10 | Provider response validation and fallback |
| T-11 | SC-11 | Telemetry minimization and redaction |
| T-12 | SC-12 | Supply-chain and build integrity |
| T-13 | SC-13 | Protected policy/configuration change |
| T-14 | SC-14 | Fail-closed trust outage/revocation |
| T-15 | SC-15 | Metadata privacy and error normalization |
| T-16 | SC-16 | Immutable request/response binding |
| T-17 | SC-17 | Untrusted model-output handling |
| T-18 | SC-18 | Provider data governance and region |
| T-19 | SC-19 | Privileged operator controls |
| T-20 | SC-20 | Circuit breaking and retry amplification |

**Coverage result:** all T-01 through T-20 have a primary control, required tests, acceptance criteria, CI evidence expectations, and rollback/disablement strategy. This is design traceability only, not implementation coverage or verified risk reduction.

**Known gaps intentionally left open:**
- Concrete code paths, transport, deployment platform, ingress/proxy topology, secret store, trust issuer/CA, revocation service, persistent idempotency store, and network egress mechanism remain TBD.
- The exact workload authentication and grant format remain blocked on ADR-0002 acceptance.
- Provider-specific retention, training, residency, and contractual controls cannot be verified before a provider is selected and separately approved.
- Quantitative SLOs, rate/budget values, retention periods, recovery objectives, and risk thresholds require workload and data-class decisions.
- Named individual owners and independent reviewers must be assigned by maintainers; role labels here do not assign people.
- This plan does not claim that current mock PoC CI validates any of these future boundary controls.

## 7. Change control and implementation PR requirements

Every implementation PR must include:
1. Control IDs and threat IDs addressed.
2. Exact enforcement point and topology assumptions.
3. Positive, negative, boundary, concurrency, and fault-injection tests as applicable.
4. CI workflow/run URL, tested commit SHA, job result, and evidence artifact.
5. Security review outcome and any residual-risk owner/expiry.
6. Rollback or kill-switch procedure and proof it works.
7. Explicit statement of whether any external provider, integration, credential, paid resource, data retention, or production capability is introduced.

Do not combine unrelated security phases merely to reduce PR count. Keep one coherent active PR per security phase, update active branches from main before final review, resolve conflicts promptly, and merge only after all acceptance and review gates pass. Passing CI or clearing a Draft queue is not sufficient authorization.

## 8. Non-authorization statement

This ADR is a proposed plan. It does not authorize implementation of cryptographic authentication, real provider connections, tools, external integrations, paid infrastructure, production deployment, or changes to A chat. Any such step requires its own reviewed scope and explicit approval.