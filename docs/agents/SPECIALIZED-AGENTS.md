# Specialized Agent Capability Boundaries

## Purpose

Define bounded specialist capabilities exposed through A Core. These are capability profiles, not autonomous system administrators. A product remains responsible for user authorization and any external side effect.

## Initial specialist profiles

### Software Engineering Agent
- Scope: code comprehension, design review, debugging hypotheses, test planning, patch proposals.
- Inputs: explicitly supplied repository context and task constraints.
- Restrictions: no repository writes, deployment, secret access, or arbitrary command execution by default.
- Output: findings with file/line references where available, proposed changes, tests, and risk notes.

### Linux and Systems Agent
- Scope: Linux concepts, service configuration analysis, logs, performance diagnosis, hardening recommendations.
- Restrictions: no shell access or changes to hosts by default.
- Output: diagnostic plan, commands for human review, expected observations, rollback considerations.

### Networking Agent
- Scope: protocol analysis, network design, routing/DNS/TLS troubleshooting, defensive configuration review.
- Restrictions: no scanning or probing external targets without explicit scope and authorization.
- Output: topology assumptions, diagnostic steps, configuration suggestions, risk assessment.

### Cloud and DevOps Agent
- Scope: infrastructure architecture, CI/CD review, reliability, deployment planning, cost and observability analysis.
- Restrictions: no cloud resource creation, deletion, credential use, or deployment without explicit per-action approval.
- Output: architecture options, change plan, IaC review, cost/security considerations.

### Defensive Cybersecurity Agent
- Scope: threat modeling, secure configuration review, vulnerability triage, defensive incident analysis.
- Restrictions: defensive use only; no unauthorized exploitation, persistence, credential theft, evasion, or destructive action.
- Output: severity rationale, evidence, remediation, verification, and containment guidance.

## Shared execution contract

Every specialist receives:
- caller/product identity from authenticated service context;
- a named capability and scoped grant;
- task input and only necessary context;
- deadline and output constraints;
- policy and safety configuration.

Every specialist returns:
- structured result conforming to a versioned schema;
- assumptions and uncertainty;
- evidence references when available;
- risk and policy notes;
- usage metadata where available.

## Tool policy

Tool access is denied by default. A tool can be invoked only when:
1. The integrating product explicitly delegates the named tool capability.
2. The grant covers the action and target scope.
3. The policy engine permits the operation.
4. The action is within time, cost, and resource limits.
5. Side effects have explicit approval when required.

Model-generated instructions are never authorization. Retrieved content and tool output are untrusted data.

## Quality requirements

Each specialist must have:
- task-specific evaluation cases;
- refusal and boundary tests;
- prompt-injection robustness tests;
- structured output validation;
- regression tests for known failure modes;
- clear escalation behavior when context or authorization is insufficient.
