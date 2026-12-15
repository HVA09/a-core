# CORE-001 — Source-backed capability inventory

**Status:** Partial inventory; source review completed for the capability groups below.  
**Review date:** 2026-12-15  
**Reference repository:** `HVA09/ai-chat-app`, read-only  
**Reference commit:** `68bd6b9e380bb1d963650da29583b00c8ee0e2e6` (main)  
**A Core baseline:** main at `1566d9d059b84c08c52fe82a8922bb63cec8c35b`

This document records capabilities already implemented in the product-owned A chat repository so A Core does not recreate them. It is a static source and test-reference inventory, not a certification of runtime behavior: the referenced A chat tests were not executed as part of this review. No files in A chat or the unified governance repository were changed.

## Ownership and boundary

- **A chat owns** product-facing agent execution, tool definitions and dispatch, MCP connector configuration, file ingestion/RAG, personal memory, and project memory. These components depend on A chat's users, conversations, workspace/project ACLs, database, and product configuration.
- **A Core owns** the reusable model-gateway contracts and mock gateway foundations already integrated in this repository, plus future cross-product service contracts and security boundaries approved through its roadmap.
- **Do not move or duplicate** A chat product data, user/project ACL enforcement, conversation/session state, or memory stores into A Core as part of this inventory.
- **A chat remains read-only** for this work. Any future extraction requires a separately approved interface and migration plan; this inventory grants no permission to modify A chat.

## Inventory

| Capability | Existing implementation and evidence | Ownership | Current boundary / gap for A Core |
|---|---|---|---|
| Agent runtime | `ai-backend/app/services/agent_runtime.py`; tests: `ai-backend/tests/test_agent_runtime.py`, `ai-backend/tests/test_agent_jobs.py`. Reusable bounded turn runner, provider tool-call loop, lifecycle events, bounded history/results, and timeout handling. Defaults: 3 rounds, 4 tool calls per round, 8,000 result characters, 20 history messages, 30-second per-tool timeout. | A chat | Product runtime depends on A chat provider, SQLAlchemy models/session, current user and conversation. Not a standalone cross-product service. A Core's model gateway should remain transport/provider abstraction, not duplicate this agent orchestration. |
| Tool registry and built-in tools | `ai-backend/app/services/tools/registry.py`; tests: `ai-backend/tests/test_tool_registry.py`. Central metadata, discovery, dispatch, scoped registry, duplicate-name rejection, schema/argument validation, untrusted-output marking, and project ACL rechecks. Nine registered tools: calculator, python, web_search, analyze_data, create_project_archive, list_project_files, read_project_file, search_project_files, edit_project_file. | A chat | Agent exposure is controlled by a global `AGENT_ALLOWED_TOOLS_JSON` allowlist plus project-level checks in relevant handlers. A Core must not assume this is a per-agent/per-tenant grant system; any shared capability registry needs explicit owner, tenant, resource, action, approval, and audit semantics. |
| MCP connectors | `ai-backend/app/services/mcp_client.py`, `ai-backend/app/services/mcp_ssrf_transport.py`; tests: `ai-backend/tests/test_mcp_client.py`, `ai-backend/tests/test_mcp_ssrf_transport.py`. Configured remote discovery and tool invocation, server-specific tool allowlists, timeouts, guarded HTTP transport, DNS resolution validation, vetted-IP connection, peer verification, and rejection of non-public destinations / Unix sockets. | A chat | Disabled by default (`MCP_ENABLED=false`). Current Agent Runtime policy exposes MCP only to application admins; servers are globally configured. No per-user or per-workspace connector grants are established. A Core must not enable or proxy live MCP connections without a separately approved service identity and scoped-grant contract. |
| File ingestion and RAG | `ai-backend/app/routers/files.py`, `ai-backend/app/services/rag.py`, `ai-backend/app/services/embeddings.py`; tests: `ai-backend/tests/test_files.py`, `ai-backend/tests/test_rag.py`, `ai-backend/tests/test_rag_index_fingerprints.py`, `ai-backend/tests/test_file_reindex.py`, `ai-backend/tests/test_embedding_configuration.py`. File validation/storage, text extraction, chunking (1,400 characters with 200 overlap), embeddings, index fingerprints, retrieval, source citations, and workspace/project authorization scoping. Retrieval caps `top_k` at 12. | A chat | Indexing and retrieval are tied to A chat file records, users, conversations, workspaces, projects, and assistant-sharing rules. A Core must not create a parallel RAG or vector store until a product-owned integration contract and data-residency/ACL model exist. |
| Personal memory | `ai-backend/app/routers/memories.py`, user-memory model and migration; test: `ai-backend/tests/test_memories.py`. Authenticated CRUD scoped to the current user; list limit 50; foreign memory IDs are not disclosed. | A chat | Product-owned personal memory. No cross-product memory permission is implied. A Core should consume only explicitly shared, purpose-limited context under a future contract; it must not copy this store. |
| Project memory | `ai-backend/app/routers/project_memories.py`, project-memory model and migration; test: `ai-backend/tests/test_project_memories.py`. CRUD scoped to project membership; read access and edit/manage permissions are checked separately; memory is included only for the selected project in chat tests. | A chat | Project ACLs and project identity remain product-owned. A Core must not infer workspace/project membership from a caller-supplied identifier or reproduce this memory store. |

| Authentication and sessions | `ai-backend/app/auth/routes.py`, `ai-backend/app/dependencies.py`; test reference: `ai-backend/tests/test_auth_cookie_security.py`. JWT access/refresh flows, HttpOnly cookie delivery, hashed session identifiers, persisted session records, token-version checks, expiry/revocation checks, and refresh-token rotation. | A chat | Product authentication and session state remain A chat-owned. A Core still lacks its own authenticated service ingress and delegated service identity; do not accept product cookies/JWTs as a substitute for a service-to-service grant. |
| Provider/model selection | `ai-backend/app/services/ai_providers/factory.py`, `ai-backend/app/services/ai_service.py`, `ai-backend/app/config.py`; test reference: `ai-backend/tests/test_ai_providers.py`. Provider factory supports OpenAI-compatible (including configured DeepSeek/Gemini endpoints) and Anthropic adapters, configured model allowlisting, retry classification, optional configured fallback, and streaming timeouts. | A chat | Product provider configuration and credentials remain A chat-owned. A Core has a separate mock Model Gateway abstraction; no live provider credential or production provider routing is authorized by this inventory. |
| Workspace/project authorization | `ai-backend/app/services/workspace_rbac.py`, `ai-backend/app/services/project_access.py`; test reference: `ai-backend/tests/test_workspace_rbac_permissions.py`. Workspace permission vocabulary, legacy-role compatibility, custom RBAC roles, permission delegation checks, and layered project owner/workspace/project-member roles. | A chat | A chat remains the ACL authority for its workspace/project IDs. A Core must consume a verifiable scoped grant from a trusted service boundary rather than reimplementing or bypassing product ACLs. |
| Storage lifecycle and cleanup | `ai-backend/app/routers/files.py`, `ai-backend/app/services/storage_cleanup_outbox.py`, `ai-backend/app/tasks.py`; test references: `ai-backend/tests/test_files.py`, `ai-backend/tests/test_storage_cleanup_outbox.py`. Upload validation, storage abstraction, read leases, transactional cleanup outbox, retries, expired-lease recovery, idempotent deletion, and dead-letter handling. | A chat | Storage paths, object keys, file ownership, retention and cleanup scheduling are product-owned. A Core must not create another file store or assume a product file identifier grants access. |
| Audit and telemetry | `ai-backend/app/audit.py`, `ai-backend/app/models/audit_log.py`; test reference: `ai-backend/tests/test_audit.py`. Transaction-aware audit records with corresponding logger emission; deferred audit events are emitted only after the transaction commits. Agent/provider paths also emit product analytics. | A chat | No shared A Core audit schema, cross-service correlation contract, or production telemetry export is approved yet. Future contracts must define event ownership, redaction, retention, and failure semantics. |

## Security and trust-boundary observations

1. **Identity is product-local.** Agent execution receives A chat's current user, conversation, and database session. A Core's service ingress and cryptographically verifiable delegated grants remain separate, unimplemented gates.
2. **Tool permission is not equivalent to identity.** A global tool allowlist limits available names, and handlers re-check project permissions for selected project operations. This does not establish per-agent, per-run, or cross-product delegated authorization.
3. **MCP has meaningful network hardening but a narrow access policy.** The guarded transport rejects unsafe DNS answers and verifies the connected peer; MCP remains disabled by default and application-admin-only. Do not treat the SSRF transport as authorization to connect to arbitrary services.
4. **RAG and memory are tenant-scoped product data.** User/workspace/project boundaries are enforced inside A chat. Any future A Core access must preserve the product as ACL authority and avoid broadening scope.
5. **Tool outputs may be untrusted.** The registry/runtime mark and wrap untrusted tool output and block follow-up tool use in relevant cases. A Core contracts should preserve provenance/trust metadata rather than flattening tool output into trusted instructions.

## Gaps and decisions still open

- No approved authenticated A Core service-ingress protocol or cryptographically verified, scoped delegated grant has been implemented.
- No cross-product service identity, key lifecycle, grant revocation/replay policy, or tenant/resource/action authorization contract is active.
- No approved per-agent capability policy, human approval mode, or shared audit/telemetry contract exists for specialist agents.
- MCP is not a general user/workspace connector platform; its present application-admin-only restriction must remain intact.
- Provider credentials, live provider integrations, production deployment, database/vector-store ownership, and final runtime selection remain deferred.
- The existing cross-runtime benchmark is explicitly non-decision-grade; it must not be used to choose TypeScript or Python.

| Deployment/runtime configuration | `render.yaml`, `ai-backend/Dockerfile`. The checked-in Render blueprint describes a free web backend, free static frontend, free non-persistent Redis/Key Value, external Supabase PostgreSQL and S3-compatible object storage supplied through secrets; backend image is a pinned Python 3.12 base and runs as a non-root app user. | A chat | This is repository configuration evidence, not independent proof of current live deployment or health. Render/Supabase/S3 choices are not A Core architecture decisions and must not be copied or provisioned under this task. No deployment or paid resource was created. |
| Agent jobs and scheduled execution | `ai-backend/app/routers/agent_jobs.py`, `ai-backend/app/routers/scheduled_tasks.py`, `ai-backend/app/tasks.py`; test references in the A chat test suite include `test_agent_jobs.py`, `test_scheduled_tasks.py`, `test_scheduled_task_runs.py`, and `test_scheduled_task_retry.py`. | A chat | Job state, checkpoints, pause/resume/cancel, scheduler, task ownership, and worker-side authorization are product responsibilities. Do not create a second scheduler/job store in A Core without an explicit shared contract and owner approval. |
| Developer API and external product interfaces | Governance inventory points to A chat API keys, API versioning, webhooks, OAuth/connectors, and Python/JavaScript SDKs; current source search identifies `ai-backend/app/routers/api_keys.py`, `ai-backend/app/routers/oauth.py`, and `ai-backend/app/routers/webhooks.py`. | A chat | Preserve product-owned public API contracts and versioning. A Core may define an internal model contract but must not replace product APIs or assume external API compatibility without consumer/provider contract tests. |

## Reconciliation with the active governance register

The following status is read-only reconciliation against `HVA09-unified-ecosystem-governance/docs/TASK_REGISTER.md` and its active three-workstream scope. The governance repository was not modified.

| Task | Recorded governance state | Consequence for this inventory |
|---|---|---|
| CORE-001 | In Progress; active inventory is limited to AI Chat App and existing A Core components. Closure requires coverage of each relevant route/service, tests, and evaluations. | This document is an incremental source-backed supplement, not a completion claim. Continue the route/service audit and test/evaluation mapping before marking Done. |
| CORE-002 | Proposed; depends on CORE-001 and privacy/cost/hardware requirements. | No runtime or open-weight model selection now. |
| CORE-003 | Blocked pending an explicit owner decision defining specialist-agent use cases and acceptance criteria. The specialized-agent requirements document is historical/non-operative. | Do not infer specialist roles, add agents, or derive requirements/tests from the historical design document. |
| CORE-004 | In Progress; the governance tool matrix maps nine existing built-in tools, but execution enforcement for `agent_profile`, `permission_level`, `resource_scope`, and `approval_policy` is missing. | Treat the matrix as policy design, not implemented enforcement. No T2/T3 actions or MCP expansion. |
| CORE-005 | In Progress; existing product RAG and personal/project memory are documented. | Reuse product-owned RAG/memory boundaries; no parallel vector store or memory database. File retention policy remains a separate product-owner gate. |
| CORE-006 | In Progress; requires reproducible agent/RAG/citation evaluation and fresh evidence. | The A Core cross-runtime synthetic benchmark is not a substitute for specialist-agent/RAG/citation evaluation and remains non-decision-grade. |
| CORE-007 | In Progress; Gateway design exists, but no production service/endpoint or selected model is approved. | Keep current A Core gateway foundations mock-only and contract-focused; do not expose a live provider service. |

**Scope guard:** the active ecosystem contains only AI Chat App, A Core, and governance/coordination. Lumen and ERP references in older inventories are historical/cancelled and must not be included in capability reuse, dependency planning, or future work.

## Validation record

- Source paths and test paths were checked against A chat main at the exact reference commit above.
- This is a documentation-only A Core change. No A chat test suite was run; test names above are evidence of existing test coverage locations, not claims that those tests passed in this session.
- No A chat or governance repository files, workflows, settings, credentials, or branches were modified.
- Before this inventory is treated as complete, extend it to cover the remaining CORE-001 domains (provider/model catalog, auth/session boundaries, project/workspace ACL and sharing, storage lifecycle, observability/audit, and deployment/runtime assumptions) and record their source/test evidence.

## Route/service tree index — exact A chat main snapshot

The recursive Git tree at `68bd6b9e380bb1d963650da29583b00c8ee0e2e6` contained 687 blobs, including **29 router Python files (28 route modules plus package initializer), 51 service Python files (47 implementation modules plus four package initializers), and 104 Python files under the backend test directory (102 `test_*.py` files plus `conftest.py` and package initializer)**. The index below records source-module presence; it does not assert that every route/service has been behaviorally accepted. CORE-001 remains open until the modules are mapped to owners, authorization boundaries, relevant tests/evaluations, and current status.

### Router files (29)

- `ai-backend/app/routers/__init__.py`
- `ai-backend/app/routers/admin.py`
- `ai-backend/app/routers/agent_jobs.py`
- `ai-backend/app/routers/api_keys.py`
- `ai-backend/app/routers/assistant_workspace_shares.py`
- `ai-backend/app/routers/assistants.py`
- `ai-backend/app/routers/billing.py`
- `ai-backend/app/routers/chat.py`
- `ai-backend/app/routers/conversations.py`
- `ai-backend/app/routers/files.py`
- `ai-backend/app/routers/folders.py`
- `ai-backend/app/routers/memories.py`
- `ai-backend/app/routers/notifications.py`
- `ai-backend/app/routers/oauth.py`
- `ai-backend/app/routers/project_files.py`
- `ai-backend/app/routers/project_memories.py`
- `ai-backend/app/routers/projects.py`
- `ai-backend/app/routers/public_assistants.py`
- `ai-backend/app/routers/saved_prompts.py`
- `ai-backend/app/routers/scheduled_tasks.py`
- `ai-backend/app/routers/shared_conversations.py`
- `ai-backend/app/routers/tags.py`
- `ai-backend/app/routers/users.py`
- `ai-backend/app/routers/webhooks.py`
- `ai-backend/app/routers/workspace_conversation_comments.py`
- `ai-backend/app/routers/workspace_conversation_shares.py`
- `ai-backend/app/routers/workspace_members.py`
- `ai-backend/app/routers/workspace_rbac.py`
- `ai-backend/app/routers/workspaces.py`

### Service files (51)

- `ai-backend/app/services/__init__.py`
- `ai-backend/app/services/ai_providers/__init__.py`
- `ai-backend/app/services/payment_providers/__init__.py`
- `ai-backend/app/services/tools/__init__.py`
- `ai-backend/app/services/agent_runtime.py`
- `ai-backend/app/services/ai_agent.py`
- `ai-backend/app/services/ai_cost.py`
- `ai-backend/app/services/ai_providers/anthropic_provider.py`
- `ai-backend/app/services/ai_providers/base.py`
- `ai-backend/app/services/ai_providers/factory.py`
- `ai-backend/app/services/ai_providers/gemini_provider.py`
- `ai-backend/app/services/ai_providers/instructions.py`
- `ai-backend/app/services/ai_providers/openai_provider.py`
- `ai-backend/app/services/ai_service.py`
- `ai-backend/app/services/api_versioning.py`
- `ai-backend/app/services/citation_evaluation.py`
- `ai-backend/app/services/email_service.py`
- `ai-backend/app/services/embeddings.py`
- `ai-backend/app/services/file_read_leases.py`
- `ai-backend/app/services/file_text_extractor.py`
- `ai-backend/app/services/image_rag.py`
- `ai-backend/app/services/mcp_client.py`
- `ai-backend/app/services/mcp_ssrf_transport.py`
- `ai-backend/app/services/oauth_service.py`
- `ai-backend/app/services/payment_providers/base.py`
- `ai-backend/app/services/payment_providers/factory.py`
- `ai-backend/app/services/payment_providers/paypal_provider.py`
- `ai-backend/app/services/payment_providers/stripe_provider.py`
- `ai-backend/app/services/posthog_analytics.py`
- `ai-backend/app/services/project_access.py`
- `ai-backend/app/services/project_archive.py`
- `ai-backend/app/services/project_file_retention.py`
- `ai-backend/app/services/project_preview_artifact_registry.py`
- `ai-backend/app/services/project_preview_artifacts.py`
- `ai-backend/app/services/project_preview_builder.py`
- `ai-backend/app/services/prompt_context.py`
- `ai-backend/app/services/rag.py`
- `ai-backend/app/services/rag_evaluation.py`
- `ai-backend/app/services/storage.py`
- `ai-backend/app/services/storage_cleanup_outbox.py`
- `ai-backend/app/services/storage_profiles.py`
- `ai-backend/app/services/tool_security.py`
- `ai-backend/app/services/tools/calculator.py`
- `ai-backend/app/services/tools/code_execution.py`
- `ai-backend/app/services/tools/data_analysis.py`
- `ai-backend/app/services/tools/registry.py`
- `ai-backend/app/services/tools/web_search.py`
- `ai-backend/app/services/upload_cleanup_intents.py`
- `ai-backend/app/services/upload_leases.py`
- `ai-backend/app/services/webhook_service.py`
- `ai-backend/app/services/workspace_rbac.py`

### Test/evaluation modules to map

The 104 Python files are present under `ai-backend/tests/`; 102 are `test_*.py` files, plus `conftest.py` and `__init__.py`. The AI Core-relevant groups already identified in this review include:

- Agent/runtime/jobs: `test_agent.py`, `test_agent_runtime.py`, `test_agent_jobs.py`.
- Provider/model/streaming: `test_ai_providers.py`, `test_ai_failover.py`, `test_provider_analytics.py`, `test_stream_cancellation.py`, `test_vision.py`.
- Tools/security: `test_tool_registry.py`, `test_tools.py`, `test_code_execution.py`, `test_python_tool.py`, `test_data_analysis.py`, `test_web_search.py`.
- MCP: `test_mcp_client.py`, `test_mcp_ssrf_transport.py`.
- RAG/citations/embeddings: `test_rag.py`, `test_rag_index_fingerprints.py`, `test_image_rag.py`, `test_embedding_configuration.py`, `test_citation_evaluation.py`, `test_rag_eval_dataset.py`, `test_compare_rag_reports.py`.
- Memory/files/storage: `test_memories.py`, `test_project_memories.py`, `test_project_memories_access.py`, `test_files.py`, `test_file_text_extractor.py`, `test_file_reindex.py`, `test_file_read_leases.py`, `test_storage.py`, `test_storage_cleanup_outbox.py`, `test_storage_profiles.py`, `test_storage_s3.py`, `test_upload_cleanup_intents.py`, `test_upload_leases.py`.
- Identity/workspace/project ACL: `test_auth.py`, `test_auth_sessions.py`, `test_auth_cookie_security.py`, `test_workspace_rbac_permissions.py`, `test_workspace_members.py`, `test_workspaces.py`, `test_projects.py`, `test_project_files.py`, `test_assistant_workspace_shares.py`, `test_assistant_workspace_shares_access.py`.
- Audit/observability: `test_audit.py`, `test_workspace_audit.py`, `test_observability.py`, `test_posthog_analytics.py`, `test_latency_analytics.py`.

This is a prioritized test map, not a claim that the remaining test modules are irrelevant. The next CORE-001 pass must map the remaining router/service modules and any relevant unlisted tests/evaluation scripts before closure. None of these A chat tests were executed in this review.

### Router-to-test traceability pass

The following is a first-pass filename-level map based on the exact tree snapshot. It is not a statement that tests were executed or that every route branch is covered. Where multiple related tests exist, the map lists the most directly relevant modules; route-level coverage and negative cases still require a test-by-test review.

| Router | Test references located in the same snapshot |
|---|---|
| `admin.py` | `test_admin.py` |
| `agent_jobs.py` | `test_agent_jobs.py`, `test_agent_runtime.py` |
| `api_keys.py` | `test_api_keys.py` |
| `assistant_workspace_shares.py` | `test_assistant_workspace_shares.py`, `test_assistant_workspace_shares_access.py` |
| `assistants.py` | `test_assistants.py` |
| `billing.py` | `test_billing.py` |
| `chat.py` | `test_chat.py`, `test_chat_request.py`, `test_chat_model_compare.py`, `test_chat_web_search.py`, `test_stream_cancellation.py`, `test_stream_db_session.py`, `test_chat_stream_pool_acceptance.py` |
| `conversations.py` | `test_conversations.py`, `test_shared_conversations.py`, `test_conversation_sharing.py` |
| `files.py` | `test_files.py`, `test_file_text_extractor.py`, `test_file_reindex.py`, `test_file_read_leases.py`, `test_upload_leases.py`, `test_upload_cleanup_intents.py` |
| `folders.py` | `test_folders.py` |
| `memories.py` | `test_memories.py` |
| `notifications.py` | `test_notifications.py` |
| `oauth.py` | `test_oauth.py` |
| `project_files.py` | `test_project_files.py`, `test_project_archive.py`, `test_project_collaboration.py` |
| `project_memories.py` | `test_project_memories.py`, `test_project_memories_access.py` |
| `projects.py` | `test_projects.py`, `test_project_collaboration.py`, `test_project_archive.py`, `test_project_preview_build_route.py`, `test_project_preview_artifacts.py` |
| `public_assistants.py` | `test_public_assistants.py` |
| `saved_prompts.py` | `test_saved_prompts.py` |
| `scheduled_tasks.py` | `test_scheduled_tasks.py`, `test_scheduled_task_runs.py`, `test_scheduled_task_retry.py`, `test_scheduled_task_timezone.py` |
| `shared_conversations.py` | `test_shared_conversations.py`, `test_shared_conversation_bounds.py`, `test_conversation_sharing.py` |
| `tags.py` | `test_tags.py` |
| `users.py` | `test_profile.py`, `test_auth.py`, `test_auth_sessions.py`, `test_account_security.py` |
| `webhooks.py` | `test_webhooks.py` |
| `workspace_conversation_comments.py` | `test_workspace_conversation_comments.py` |
| `workspace_conversation_shares.py` | `test_workspace_conversation_sharing.py` |
| `workspace_members.py` | `test_workspace_members.py`, `test_workspace_rbac_permissions.py` |
| `workspace_rbac.py` | `test_workspace_rbac_permissions.py`, `test_workspace_usage.py`, `test_workspace_audit.py` |
| `workspaces.py` | `test_workspaces.py`, `test_workspace_usage.py`, `test_workspace_ai_daily_limit.py`, `test_workspace_default_model.py`, `test_workspace_audit.py` |

### Service-to-test traceability — prioritized map

| Service family | Test references located |
|---|---|
| Agent runtime and provider loop | `test_agent_runtime.py`, `test_agent.py`, `test_agent_jobs.py` |
| Provider adapters, failover, stream and usage | `test_ai_providers.py`, `test_ai_failover.py`, `test_provider_analytics.py`, `test_stream_cancellation.py`, `test_vision.py` |
| Tool registry, schemas and built-ins | `test_tool_registry.py`, `test_tools.py`, `test_code_execution.py`, `test_python_tool.py`, `test_data_analysis.py`, `test_web_search.py` |
| MCP client and transport | `test_mcp_client.py`, `test_mcp_ssrf_transport.py` |
| RAG, embeddings, image retrieval and citations | `test_rag.py`, `test_rag_index_fingerprints.py`, `test_image_rag.py`, `test_embedding_configuration.py`, `test_rag_eval_dataset.py`, `test_compare_rag_reports.py`, `test_citation_evaluation.py` |
| Prompt context and source handling | `test_prompt_context.py`, `test_chat.py`, `test_rag.py` |
| Workspace/project access and RBAC | `test_workspace_rbac_permissions.py`, `test_project_files.py`, `test_project_memories_access.py`, `test_tool_registry.py` |
| Storage, leases, retention and cleanup | `test_storage.py`, `test_storage_s3.py`, `test_storage_profiles.py`, `test_storage_cleanup_outbox.py`, `test_file_read_leases.py`, `test_upload_leases.py`, `test_upload_cleanup_intents.py`, `test_file_reindex.py` |
| Preview, archive and project artifacts | `test_project_archive.py`, `test_project_preview_builder.py`, `test_project_preview_artifacts.py`, `test_project_preview_artifact_management.py` |
| OAuth, email, webhook and payment adapters | `test_oauth.py`, `test_email_service.py`, `test_webhooks.py`, `test_billing.py` |
| Audit, analytics and observability | `test_audit.py`, `test_workspace_audit.py`, `test_posthog_analytics.py`, `test_latency_analytics.py`, `test_observability.py` |

**Unresolved mapping work:** inspect each listed router/service implementation and test body to confirm route registration, authorization-before-side-effect ordering, negative cases, revocation/cancellation behavior, and any missing direct tests. In particular, the filename map does not establish dedicated coverage for every helper (for example API versioning, AI cost calculation, project-file retention, or every preview-artifact registry path). Record uncovered items as gaps rather than assuming adjacent tests cover them.
