# Contributing to A Core

## Scope first

Changes in this repository must serve A Core's shared capability-layer responsibilities. Do not move product-owned identity, authorization, conversations, files, projects, product runtime, or product-specific retrieval into A Core.

## Workflow

1. Open or identify an issue describing the problem and intended scope.
2. Create a focused branch from `main`.
3. Include tests and documentation for behavioral changes.
4. Run relevant checks locally.
5. Open a pull request; do not merge without review.
6. Document security, compatibility, operational, and cost implications.

## Engineering expectations

- Prefer small, composable modules and explicit interfaces.
- Validate all external input and model-generated structured output.
- Fail closed on authorization and policy errors.
- Avoid logging prompts, secrets, or unnecessary personal data.
- Pin or constrain dependencies and explain new runtime dependencies.
- Never commit credentials, local environment files, generated artifacts, or private data.

## Architecture changes

Changes to provider strategy, persistence, tool execution, data retention, agent autonomy, or deployment topology require an architecture decision record (ADR) and security review before implementation.
