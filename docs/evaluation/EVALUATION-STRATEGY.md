# Evaluation Strategy

## Objective

Prevent model, prompt, routing, and agent changes from being released based on anecdotal quality alone.

## Evaluation layers

1. **Contract tests:** schema validity, version compatibility, normalized errors, required metadata.
2. **Unit tests:** routing rules, policy checks, budget enforcement, retry classification, adapter normalization.
3. **Capability evaluations:** task correctness and completeness for each specialist profile.
4. **Safety evaluations:** refusal boundaries, prompt injection, data leakage, unauthorized tool requests, cross-tenant isolation.
5. **Reliability evaluations:** latency, timeout, cancellation, rate limiting, concurrency, provider degradation.
6. **Cost evaluations:** token/usage accounting, budget ceilings, routing cost, and price-catalog freshness.
7. **Regression evaluations:** fixed datasets and previously observed failure cases.

## Dataset governance

- Use synthetic or properly licensed test data by default.
- Do not copy production user conversations into evaluation datasets without a documented lawful basis, minimization, access controls, and explicit approval.
- Version datasets and record provenance.
- Keep secrets and real credentials out of fixtures.
- Separate public benchmark data from private internal evaluation cases.

## Metrics

Track metrics appropriate to each capability:
- task success and rubric score;
- factuality/evidence alignment where applicable;
- structured-output validity;
- policy violation and false-refusal rates;
- prompt-injection success rate;
- latency percentiles and timeout rate;
- provider error and retry rates;
- usage and estimated cost per successful task.

No single aggregate score should hide a critical safety regression.

## Release gates

A change cannot be promoted if:
- a critical security or authorization test fails;
- a capability's structured output contract regresses;
- a safety boundary is bypassed;
- the configured budget/deadline is not enforced;
- the evaluation dataset or scoring change is undocumented.

Thresholds must be defined per capability after a baseline is measured; do not invent universal pass marks.

## Human review

High-impact or ambiguous outputs require product-level review and explicit user confirmation before external side effects. Evaluation results inform release decisions; they do not replace security review.
