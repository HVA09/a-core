# Security and Trust Boundaries

## Ownership boundary

The integrating product is the authority for end-user identity, authentication, authorization, tenant/workspace/project membership, conversations, files, and product-specific memory or retrieval. A Core must not infer or independently redefine these permissions.

## Trust model

- Treat every product request, supplied context item, tool result, and model output as untrusted input.
- Authenticate product-to-core traffic using an explicitly provisioned service identity.
- Authorize each operation against a narrowly scoped capability grant.
- Bind grants to the calling product, environment, allowed capabilities, and expiry where supported.
- Reject missing, expired, malformed, or over-broad grants. Never fall back to anonymous or privileged access.
- Do not accept a product-supplied user identifier as proof of user authorization.

## Data handling

- Process only context explicitly supplied for the current authorized request.
- Do not persist prompts, responses, or supplied documents by default.
- Any retention, caching, evaluation capture, or telemetry containing request data requires a documented purpose, retention period, access policy, and opt-in/configuration decision.
- Never use one product's data to answer another product's request.
- Redact credentials, tokens, and sensitive values from logs and traces.
- Secrets belong in managed secret storage or protected environment configuration, never in Git.

## Model and agent controls

- Treat model output as untrusted; validate structured output against schemas.
- Tool execution is disabled unless a product explicitly delegates a named capability and the relevant policy permits it.
- Do not expose arbitrary shell, filesystem, network, or code execution as a default agent capability.
- Enforce request deadlines, output/token limits, concurrency limits, and spend ceilings.
- Apply prompt-injection defenses to retrieved or user-supplied content; content cannot override system policy or authorization.
- Record policy decisions and correlation identifiers without recording unnecessary content.

## Operational controls

- Least-privilege CI and runtime identities.
- Dependency and static security scanning.
- Security review for new providers, tools, data retention, and external integrations.
- Incident response and key rotation procedures before production launch.
- No production deployment or paid infrastructure provisioning without explicit approval.

## Security issues

Until a private reporting process is configured, do not publish vulnerability details in public issues. Use the repository owner's private GitHub security reporting channel if enabled.
