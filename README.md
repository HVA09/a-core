# A Core

A Core is the shared AI capability layer for the A ecosystem.

## Scope

A Core provides reusable model access, model cataloguing, specialized agent capabilities, orchestration, shared integration contracts, and evaluation and safety controls.

Product applications remain authoritative for user identity, conversations, files, projects, permissions, and product-specific memory or retrieval. A Core must receive explicit, scoped authorization from each integrating product and must not become a second product runtime.

## Initial status

This repository is being established. Architecture, security boundaries, integration contracts, and implementation choices will be documented and reviewed before managed infrastructure or paid services are provisioned.

## Development principles

- Least privilege and explicit authorization.
- Secure defaults; no secrets in source control.
- Provider-neutral interfaces where practical.
- Automated tests and quality checks from the beginning.
- Changes through focused branches and pull requests.

## Documentation

Architecture and implementation documentation will be added as the baseline is established.
