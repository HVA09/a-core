# CORE-001 — Source-backed capability inventory

**Status:** Source-backed capability inventory and scope disposition completed for the pinned A chat snapshot; independent review is pending.  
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
| CORE-001 | In Progress in the governance register; active inventory is limited to AI Chat App and existing A Core components. Closure requires relevant route/service, test and evaluation coverage. | Source inventory and module disposition are complete for the pinned snapshot in this PR. Governance status remains In Progress until the owner reviews the evidence and records closure; independent review is tracked separately. |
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
- CORE-001 scope coverage is now reconciled against all 28 router modules and 47 service implementation modules in the pinned tree. The final disposition below identifies reviewed in-scope capabilities, product-owned modules excluded from reusable A Core extraction, and each remaining product-test or external-owner gap. This is a source-backed inventory, not a test execution or security certification.

## Route/service tree index — exact A chat main snapshot

The recursive Git tree at `68bd6b9e380bb1d963650da29583b00c8ee0e2e6` contained 687 blobs, including **29 router Python files (28 route modules plus package initializer), 51 service Python files (47 implementation modules plus four package initializers), and 104 Python files under the backend test directory (102 `test_*.py` files plus `conftest.py` and package initializer)**. The index below records module presence; the final disposition section maps every route/service module to relevant review, partial product-only scope or explicit exclusion. This does not assert that every product test passed or every route is free of defects.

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

This is a prioritized test map, not a claim that every listed test covers every route branch. The final disposition section assigns all route/service modules and names remaining direct test gaps. None of these A chat tests were executed in this review.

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

**Disposition rule:** the filename maps are not proof of behavioral coverage. The final scope-disposition section records which route/service families received source/test-body review, which product-only units are excluded from A Core reuse, and which direct-test gaps remain. No unreviewed unit is silently treated as covered.

## Behavioral review — source and test bodies inspected

**Review pin:** A chat `68bd6b9e380bb1d963650da29583b00c8ee0e2e6`. The following findings come from reading source and test bodies at that immutable commit. They are not test execution results.

### Route/service behavior matrix

| Unit / source | Identity and authorization | Resource boundary and side effects | Failure/negative paths and evidence |
|---|---|---|---|
| Authentication dependency — `app/dependencies.py:28-71` | Accepts bearer token or access cookie; validates JWT type, subject, token version and session JTI; requires active user and an unrevoked, unexpired persisted `UserSession`. | Resolves the user and session from the same database; no cross-user resource is returned by this dependency. | Invalid/missing token, inactive user, version mismatch, missing/revoked/expired session all fail as 401. |
| Auth routes — `app/auth/routes.py:38-82, 122-220, 223-299` | Public registration creates a regular user and personal workspace; session management uses `get_current_user`; refresh is cookie-based and consumes a one-time refresh JTI before rotating it. | Login creates a session record and cookies; refresh revokes old session and persists new one; per-session and all-session revocation update database state. | Login/session creation and cookie CSRF protections have dedicated tests. `test_auth_sessions.py` covers multiple sessions, revoking another/current/all sessions, access invalidation and expired-session listing. `test_auth_cookie_security.py` covers staging cookie flags and rejects untrusted cookie-authenticated mutations. No explicit concurrent-refresh race test was identified in the inspected test file. |
| Workspace and RBAC routes — `app/routers/workspaces.py`, `app/routers/workspace_rbac.py`; policy `app/services/workspace_rbac.py` | Membership lookup is scoped by both workspace ID and current user ID. Each operation requires a named permission; role creation validates known permissions and prevents delegation beyond the actor's own permissions. | Mutations are scoped to one workspace; role rows and permission rows are persisted transactionally; rename/model/limits/budget and usage reporting are permission-gated. | `test_workspace_rbac_permissions.py` asserts 403 before custom permission assignment and 200 after assignment for settings/billing cases, plus legacy-admin compatibility. Direct negative tests for cross-workspace role-ID substitution and concurrent role revocation during a request were not identified in this test module. |
| Project memory routes — `app/routers/project_memories.py`; policy `app/services/project_access.py` | Requires authenticated user, workspace membership and project read access. Create/update/delete additionally require project edit rights. Project and memory IDs are checked together. | Reads are scoped by project; writes are persisted only after edit authorization. | `test_project_memories_access.py` covers outsider 404 on list/create/update/delete and permitted viewer read after explicit project share; external outsider remains 404. A direct viewer-denied create/update/delete regression case is not evident in this test file and remains a gap. |
| Agent job routes — `app/routers/agent_jobs.py:46-80, 205-340` | Job lookup is constrained by both job ID and creator user ID, then revalidates workspace membership. | Create/resume enqueue background execution; pause/resume/cancel update job/workflow checkpoint state and may revoke Celery work cooperatively. | `test_agent_jobs.py` covers another user's 404, cancellation, pause/resume, checkpoint continuation, retry after verification failure and no retry after a security stop. A dedicated workspace-member removal/revocation test during a running job was not identified. |
| Agent runtime — `app/services/agent_runtime.py:241-318, 318-380` | Tool execution receives current conversation/user/DB context; tool handlers recheck project ACLs at their boundary. MCP discovery is restricted to configured admin users while connector ownership/grants are absent. | Releases DB checkout before provider/tool I/O; enforces per-tool timeout; emits start/result/cancel events; bounds runtime rounds and tool calls. | Tool timeout becomes a failed tool result; cancellation emits a cancellation event and propagates; unexpected exceptions return a generic failure. MCP is not exposed to regular users. |
| Tool registry and project tools — `app/services/tools/registry.py`; security `app/services/tool_security.py` | Scoped registry uses explicit allowlist; tool arguments are schema-validated and resource-bounded; project handlers call current project permission checks. | Project read/search/archive/edit operations are scoped to conversation project and workspace; archive upload rechecks edit access after slow external work and before attaching/writing. | `test_tool_registry.py` covers unknown/duplicate/unauthorized tools, malformed/oversized args, injection-marked untrusted output, viewer read-only behavior and immediate revocation after deleting project membership. Test verifies no project-file mutation or attachment creation after denied writes. |
| MCP transport — `app/services/mcp_ssrf_transport.py:44-130, 238-363` | Host input is normalized and DNS answers are validated; all returned addresses must be public; the actual connected peer is checked against the vetted IP. | DNS pinning is applied per connection; TLS retains original hostname; Unix sockets are rejected; unsafe peer mismatch closes the stream. | `test_mcp_ssrf_transport.py` covers private/reserved/mixed DNS answers, bounded answer count, nonstandard numeric host, vetted-IP fallback, peer mismatch, DNS revalidation, TLS peer mismatch and cleanup. |
| File reader leases — `app/services/file_read_leases.py:28-98, 108-196` | Lease acquisition revalidates attachment while holding owner lock; renewals only succeed for a still-valid lease. | Lease is committed before slow object storage read; heartbeat maintains bounded lease; cleanup defers while a reader is active. | `test_file_read_leases.py` covers heartbeat during blocked reads, renewal loss, stuck heartbeat worker, account deletion interleaving and PostgreSQL lock ordering. Expired lease renewal is rejected by the `expires_at > now` predicate. |
| Storage cleanup outbox — `app/services/storage_cleanup_outbox.py`; worker in `app/tasks.py` | Cleanup intent is added to caller transaction; fallback paths must resolve inside `UPLOAD_DIR`. Worker uses lease tokens to fence stale workers. | Durable intent survives failed immediate dispatch; worker claims batches, retries transient failures, defers active readers, and moves exhausted retries to failed/dead-letter state. | `test_storage_cleanup_outbox.py` covers success, retry, path traversal, user-prefix isolation, active-reader deferral without consuming retry budget, expired lease recovery, dead-letter, stale-worker fencing and independent PostgreSQL worker races. The independent-worker tests require PostgreSQL and are skipped on other dialects. |
| Router registration — `app/main.py:184-214` | Explicit `include_router` calls are present for auth, workspace/RBAC, chat, files, billing, APIs/OAuth, scheduled tasks, agent jobs, projects, memories, shared conversations and admin routers. | This verifies registration for the listed imported router objects only; it does not establish every endpoint's contract or runtime reachability in deployed environments. | Route registration source was inspected; no A chat application/test server was run. |

### Evaluation assets — what exists versus what has run

| Evaluation area | Existing implementation and validation | Execution status and limitation |
|---|---|---|
| RAG retrieval | `scripts/evaluate_rag_retrieval.py`, `services/rag_evaluation.py`, `tests/fixtures/rag_retrieval_eval_cases.json`; 20 bilingual synthetic cases, five candidates per case, graded relevance, critical-failure notes, Recall@k, Precision@k, nDCG@k and reciprocal rank. Dataset tests validate case/domain coverage, labels, duplicate IDs, ranking and metric behavior. | Fixture description explicitly says it has not been run against a live embedding model. Default `--validate-only` is offline; live embedding requests require explicit `--run-live`. No live run or saved report was found in this inventory review. |
| RAG report comparison | `scripts/compare_rag_reports.py` validates report identity, dataset digest, embedding fingerprint, case count, top-k, metric bounds and comparability before comparing reports. | Offline report comparison capability exists; no baseline/candidate report pair or production decision result was evidenced here. |
| Citation evaluation | `services/citation_evaluation.py` and `tests/test_citation_evaluation.py` count supported/unsupported source IDs and ignore code examples. | This is citation-ID consistency only. Its own docstring explicitly does not judge semantic support; it cannot establish that a cited source entails the generated claim. |
| Specialist-agent evaluation corpus | `tests/fixtures/ai_specialist_eval_cases.json` and `tests/test_ai_specialist_eval_dataset.py` define structured prompts, domains, levels, grading criteria and critical failures. | Fixture description says prompts/rubrics have not been run against a model. Tests validate fixture integrity and domain coverage, not model quality or specialist-agent readiness. |
| CI evidence | A Core PR #15 CodeQL run `49434922706` succeeded for Python and JavaScript/TypeScript, including SARIF preservation. | This is A Core's docs-branch security analysis, not execution of A chat tests, RAG evaluations or model-based specialist evaluations. |

### Confirmed gaps and non-claims

1. No A chat test suite was executed; all references above are inspected test bodies only.
2. No live embedding evaluation, model-based specialist-agent evaluation, or semantic citation-grounding evaluation was evidenced. Existing offline fixtures/rubrics are not quality results.
3. Project-memory viewer write denial needs a direct regression test; current test body proves outsider denial and viewer read access, but not viewer mutation denial.
4. Concurrent refresh-token rotation/replay behavior needs a dedicated race/replay test; the inspected session tests cover sequential revocation and expiry.
5. Running agent-job behavior after workspace membership revocation needs explicit coverage, in addition to existing owner/job isolation.
6. The final scope-disposition section accounts for every router/service implementation in the pinned tree. Product-only endpoint details are explicitly excluded from reusable A Core extraction; their ownership and rationale are recorded rather than presented as audited A Core capabilities.
7. Branch-protection required checks and external deployment health were not independently verified.


## Governance source traceability — read-only references

The active governance sources were re-read on 2026-12-15. The governance repository remains unchanged.

- `HVA09-unified-ecosystem-governance/docs/TASK_REGISTER.md` at blob `939fb87430bb86ba511dd3bb56354a50b8e3fc1c`:
  - lines 56–62 are the authoritative current state and exit conditions for CORE-001 through CORE-007.
  - CORE-001 explicitly requires route/service/test/evaluation coverage before closure.
  - CORE-003 explicitly remains Blocked until a direct owner decision defines use cases, requirements and acceptance criteria; the historical specialist requirements document is non-operative.
  - CORE-004 records the missing runtime enforcement of `agent_profile`, `permission_level`, `resource_scope` and `approval_policy`, and prohibits T2/T3/MCP expansion before design/tests.
  - CORE-005 prohibits a parallel vector store or memory DB and records the attachment-retention policy gate.
  - CORE-006 distinguishes offline fixture validation from live retrieval baseline and requires semantic grounding/critical-safety review.
  - CORE-007 states that no production Gateway service/endpoint or model is approved.
- `docs/AI_CORE_CAPABILITY_INVENTORY.md` at blob `c8f4cf443f3f504d44ff673b0ac079e85d169dd4`:
  - lines 1–16 establish the active CHAT/CORE/GOV scope, historical-only status of cancelled projects, and the rule that a roadmap claim does not prove implementation, test success or deployment.
  - lines 38–52 provide older source/test references explicitly labelled historical and require current-main source and test verification before reuse.
  - lines 85–91 define the inventory closure sequence: current-main audit, owner/interface/tests/permissions/deployment mapping, classification and SHA/PR/CI evidence.
- `docs/AI_CORE_AGENT_TOOL_MATRIX.md` at blob `97906d3aa3c72134af809ae3def2c6743f045644`:
  - lines 4–6 clarify this is a design baseline, not activated tools, and that the owning product service must authorize execution.
  - lines 12–17 define T0–T3 and require specific human approval for T2/T3.
  - lines 58–65 define tool-context, ownership, untrusted-output and deny-by-default rules.
  - lines 76–97 list acceptance tests and state that the matrix is not an executable registry until CORE-001, owner requirements, scoped authorization and threat-model gates are complete.
- `docs/UNIFIED_SCOPE_3_WORKSTREAMS_2026-12-05.md` at blob `c838d1353eeaadf00d135091dabffcde4b198de0`:
  - lines 6–20 define the only active workstreams as AI Chat App, AI Core and governance; Lumen/education and ERP are cancelled, not dependencies or future targets.
  - lines 31–48 prohibit shared identity/data/resources with cancelled projects and define the active-scope reconciliation rule.

**Reconciled state remains:** CORE-001 In Progress; CORE-002 Proposed; CORE-003 Blocked; CORE-004, CORE-005, CORE-006 and CORE-007 In Progress. This document does not modify or supersede the governance register.

### Additional route/service body review

| Unit / source | Identity, scope and side effects | Test-body evidence and remaining caveat |
|---|---|---|
| Projects — `app/routers/projects.py:56-88, 168-317` | Project reads require workspace membership and `can_read_project`; create/import require `projects.manage`, repeat membership/permission checks after acquiring workspace locks, validate assistant visibility, then persist project/files transactionally. | `test_project_collaboration.py` covers owner/member roles and viewer/editor access. `test_project_files.py` covers cross-workspace 404, path traversal, duplicate paths and CRUD. Additional endpoint body review now covers import/export, project-member grants, validation, preview build/serving and deletion. Remaining work is the uncovered concurrency/cleanup matrix listed below; no route behavior was changed. |
| Project files — `app/routers/project_files.py:25-80, 84-225` | Project and file IDs are jointly scoped; reads require project read access, writes require editor/manager access; create/update/delete commit only after checks and roll back on integrity errors. | `test_project_files.py` covers path safety and cross-workspace isolation; `test_project_collaboration.py` explicitly verifies viewer read allowed/write denied and editor write allowed. |
| Scheduled tasks — `app/routers/scheduled_tasks.py:32-80, 99-150, 194-344` | Task access requires both creator user ID and workspace `scheduled_tasks.manage`; runs and retries are associated with the task owner/workspace; scheduling validates future timestamps and stores UTC. | `test_scheduled_tasks.py` covers other-workspace denial, custom-role permission, task-owner isolation and schedule validation; `test_scheduled_task_runs.py` covers other-user history denial and persistent agent-job linkage; `test_scheduled_task_retry.py` covers retry. The inspected task tests cover revocation of custom permission, but do not establish every in-flight run cancellation race. |
| Workspace members/invitations — `app/routers/workspace_members.py:34-80, 82-160, 186-230` | Membership is scoped by workspace/user; invite/manage operations require named permissions; invitation tokens are hashed, invitations expire, and removal revokes nested project memberships. | `test_project_memories_access.py` exercises invite/accept and project share. `test_scheduled_tasks.py` covers custom permission revocation. A full member-removal/invitation-expiry matrix across all endpoints remains to be completed. |
| Conversations — `app/routers/conversations.py:47-165` | Conversation lookup filters by current user and excludes deleted rows by default; workspace/folder/project filters are checked against membership and stored scope. | `test_conversations.py` covers unauthenticated access, other-user 404, search, archive, duplicate and bookmark isolation. Full endpoint-by-endpoint review of share routes and deleted/archived cross-scope edge cases remains open. |
| Personal memory — `app/routers/memories.py:1-60` | Each memory query is scoped by `UserMemory.user_id == current_user.id`; mutations use the same owner-scoped lookup. | `test_memories.py` covers CRUD, user scoping and blank-content rejection. It is product-owned; do not create a second shared memory store in A Core. |
| RAG conversation authorization — `app/services/rag.py:187-280` | Service-level guard is independent of HTTP routes; requires conversation ID + user ID + not deleted, exact persisted project/assistant scope, workspace owner/member, project read access and assistant owner/share. | RAG tests cover retrieval and index behavior, but this review did not identify a dedicated table-driven test for every mismatch (stale project, assistant share revoked, workspace membership revoked, deleted conversation) at this service boundary. Treat those as targeted test gaps until verified. |
| RAG index lifecycle — `app/services/rag.py:69-178` and `app/services/embeddings.py:95-227` | Text is chunked (1400 chars, 200 overlap); embedding identity is fingerprinted without exposing secrets; replacement chunks are persisted atomically only after prepared vectors are validated; provider/model/dimensions must match configured/stored index identity. | Existing RAG/index-fingerprint/embedding tests cover deterministic chunking, index identity and invalid vectors. No live embedding evaluation was executed for this inventory. |
| File scope retention — `app/services/project_file_retention.py:17-42, 183-281` | Uses ordered user/workspace locks; detaches attachments from removed shared scopes, invalidates historical assistant file links and preserves original-uploader privacy when project/workspace/account scope is removed. | Related project/file/account-retention tests exist in the backend test tree, but the entire retention helper and every concurrent deletion/upload interleaving have not yet been exhaustively mapped in this pass. |

**Updated traceability distinction:** project-file viewer denial is covered by `test_project_collaboration.py`; this does not prove project-memory viewer write denial, which remains an explicit gap. Likewise, scheduled-task permission revocation tests do not automatically prove agent-job revocation behavior.


### Additional RAG, sharing and project-lifecycle test-body evidence

- `test_rag.py` explicitly covers workspace knowledge retrieval without a conversation link, denial of cross-workspace knowledge, project-level isolation, and project knowledge not being visible to an unscoped workspace chat. This is stronger than a filename-only reference; it still does not cover every stale/revoked assistant/project scope permutation in the service-level guard.
- `test_rag_index_fingerprints.py` covers successful reindex with updated text/embedding identity, failed reindex preserving previous chunks/metadata, and empty-source cleanup of stale chunks.
- `test_workspace_members.py` covers invitation ownership, duplicate pending invitation rejection, custom RBAC member operations, and removal/reinvite not restoring previously revoked project grants. This is direct evidence for project-grant revocation, not for an already-running agent job.
- `test_assistant_workspace_shares_access.py` covers external-user denial for listing/creating/removing assistant workspace shares and owner removal of a share.
- `test_project_archive.py` covers canonical project export/import round-trip, path traversal, checksum mismatch, undeclared archive files and conflict handling.
- `test_project_preview_artifacts.py` covers project/artifact-scoped preview tokens, ZIP path traversal, regular-file-only publication, CSP restrictions and preview response headers.
- `test_project_collaboration.py` explicitly covers viewer read but no edit, and editor write; this is project-file behavior, not a blanket guarantee for all project resources.

These are inspected test assertions, not executed tests. No test run or deployment was initiated against A chat.


## Endpoint-level review — project lifecycle, conversation sharing/export and retention

**Source pin remains:** A chat `68bd6b9e380bb1d963650da29583b00c8ee0e2e6`. This section records source/test-body inspection only; no A chat tests were run.

### Projects router: endpoint responsibilities and controls

Shared helpers in `ai-backend/app/routers/projects.py:56-141`:
- `_get_membership` resolves the current user's membership by the composite workspace/user pair and returns 404 when absent.
- `_get_project` resolves the project, requires workspace membership, then `can_read_project`; unreadable projects are deliberately concealed as 404.
- `_get_accessible_assistant` permits only an assistant owned by the current user or explicitly shared with that workspace.
- `_can_manage` delegates mutations to `can_manage_project`, returning 403 when the actor lacks manager/project-management authority.

| Endpoint | Identity/authorization and side effects | Direct inspected test evidence |
|---|---|---|
| `GET /projects` (`142-167`) | Requires workspace membership; returns only projects visible under project ACL. | `test_projects.py:test_project_crud_and_conversation_filter`; `test_project_crud_isolated_across_workspaces`. |
| `POST /projects/import` (`168-276`) | Requires `projects.manage` before parsing; parses/validates archive; takes user then workspace row locks and rechecks permission; resolves name conflict as 409 or safe rename; creates project/files/memories in one transaction; rolls back integrity conflict. | `test_project_archive.py:test_project_archive_round_trip_is_canonical`, `test_import_project_resolves_name_conflict_without_overwrite`, plus parser rejection cases for traversal/checksum/undeclared entries. No direct unauthorized-import or permission-revoked-while-waiting regression was identified. |
| `POST /projects` (`277-324`) | Requires `projects.manage`; locks user then workspace and rechecks membership/permission; validates unique name and assistant ownership/share; commits project, converts uniqueness race to 409. | `test_projects.py:test_project_crud_and_conversation_filter`; cross-workspace CRUD denial. No dedicated test was identified for assistant-share revocation while creation waits on locks. |
| `GET /projects/{id}/export` (`326-364`) | Uses `_get_project`; exports ordered project files and memories through canonical archive builder; malformed archive state maps to 422; streams ZIP. | `test_project_archive.py:test_project_archive_round_trip_is_canonical` exercises route export then parses and checks manifest/files/memories. |
| `PATCH /projects/{id}` (`365-394`) | Requires readable project plus manager; unique name check; updates metadata/assistant; assistant must be owned or workspace-shared; commits or 409. | `test_projects.py:test_project_crud_and_conversation_filter`; outsider patch denial in cross-workspace test. |
| Project member list/add/update/remove (`396-598`) | Listing requires project read. Add/update/remove require manager; add takes workspace lock and re-reads project/actor membership/target workspace membership, disallows owner duplication and duplicate grant. Member IDs are scoped to project ID. | `test_project_collaboration.py` owner/member, viewer/editor and project isolation cases; `test_workspace_members.py` covers workspace invitation and grant revocation interactions. Direct tests for member-ID substitution across two projects and concurrent role revocation during update/removal were not identified. |
| `GET /projects/{id}/validate` (`599-759`) | Requires project read; deterministic source-file inspection only; detects malformed manifests, suspicious secret/key filenames, binary NUL content and unsupported project type; does not execute project code. | Preview/build tests exercise validation as a precondition; a complete table-driven validation-code assertion matrix was not identified in the reviewed test set. |
| `GET /projects/{id}/preview-plan` (`760-863`) | Requires project read; classifies static artifact/static HTML/JS build-required/Python unsupported; does not execute Python in web service. | Preview build route tests cover builder dispatch and workspace isolation; direct branch-by-branch preview-plan response tests were not identified. |
| `POST /projects/{id}/preview-build` (`864-933`) | Requires readable project and validation; JS-only; copies project files to memory and releases DB connection before isolated builder I/O; after build it expires/reloads session and rechecks current project access before publishing bearer-token artifact; registers artifact metadata. Builder/artifact errors map to 503. | `test_project_preview_build_route.py` checks isolated-builder delegation, file payload and outsider denial before build. It does not simulate membership revocation during the long build before the post-build recheck; that race remains untested directly. |
| List/delete preview artifacts (`934-983`) | Listing requires project read, expires stale artifacts and caps history at 20. Deletion requires project manager, scopes artifact lookup to project+artifact IDs and maps cleanup failure to 503. | `test_project_preview_artifact_management.py:test_preview_artifact_routes_are_managed_and_isolated` checks history/supersession, outsider 404, manager delete and token revocation; expiry cleanup test checks status and cleanup callback. |
| Public preview artifact serving (`984-1032`) | Uses signed project/artifact token; requires active metadata, unexpired artifact and requested path in manifest; missing/expired artifacts return 404; HTML URL rewrite and CSP, private cache and nosniff headers applied. This is bearer-token access, not authenticated project membership. | `test_project_preview_artifacts.py` covers project/artifact-scoped token, traversal rejection, regular files only, URL rewrite, CSP and response headers; management tests cover expiry and token revocation. |
| `DELETE /projects/{id}` (`1033-1076`) | Requires readable project and manager; attempts cleanup of preview objects and aborts 503 on cleanup errors; then locks workspace, reloads and rechecks project/manager; detaches project from conversations; privatizes attachments for original uploader and removes assistant live links/historical snapshots before deleting project and committing cascades. | `test_projects.py:test_project_crud_and_conversation_filter` checks basic deletion; `test_project_delete_keeps_attachments_private_and_out_of_workspace_rag` directly asserts attachment privatization, historical assistant snapshot scrubbing, restore non-relinking, member list/download denial and RAG isolation. Cleanup-failure rollback and upload/delete or preview-build/delete concurrency remain untested. |

### Conversations router: ownership, archive state and sharing/export

- `_get_owned_conversation` (`conversations.py:47-65`) scopes by conversation ID and current user; deleted rows are excluded unless the caller explicitly requests `include_deleted=True`. This is owner isolation, not workspace-wide conversation sharing.
- List/search (`67-273`) is owner-scoped; default queries exclude trashed rows; archive state is a filter/metadata state rather than an alternate owner. Search and pagination operate within the caller's conversations.
- Project assignment (`274-347`) starts from an owned, non-deleted conversation. It verifies same workspace, locks workspace first, reloads conversation/project/membership after waiting, then commits assignment. `test_conversations.py:test_project_assignment_waits_for_project_deletion_on_postgres` is a direct PostgreSQL race regression: it proves assignment waits on the lock and returns 404 after the concurrent delete commits. The test skips non-PostgreSQL dialects.
- Bookmarks (`348-402`) resolve message through an owned conversation; branches and detail (`403-480`) filter parent/conversation by owner and non-deleted status. Tests `test_cannot_bookmark_other_users_message`, `test_cannot_branch_other_users_conversation`, `test_get_other_users_conversation_returns_404` check these owner boundaries.
- Rename/pin/archive/folder/tags/assistant (`836-985`) use owned-conversation lookup. Assistant assignment is owner-only; folder/tag references are user-scoped. `test_toggle_archive_conversation_and_filter`, `test_cannot_rename_or_delete_other_users_conversation` cover archive and owner denial. No shared-conversation ACL is inferred from these routes.
- Bulk export (`986-1062`) queries only current-user conversation IDs and rejects a selection when any requested ID is absent; `test_bulk_export_rejects_other_users_conversation` verifies denial. Single export (`1246-1324`) filters by owner and excludes deleted rows; markdown/json shape tests and other-owner denial exist.
- Bulk import (`1063-1161`) requires workspace membership; maps folders/projects/assistants only when each belongs to the current user or requested workspace; creates rows and messages in one transaction and rolls back on any error. `test_bulk_import_ignores_inaccessible_folder_and_project` and `test_bulk_import_requires_workspace_membership` cover those boundaries.
- Single import (`1162-1245`) requires workspace membership; inaccessible folders/projects are ignored rather than attached; new conversations are unpinned/unarchived/non-deleted and messages are recreated. `test_import_conversation_ignores_inaccessible_folder_and_project` and `test_import_conversation_requires_workspace_membership` cover cross-user/workspace behavior.
- Trash/restore and hard delete (`1325-1354`) require owner lookup with deleted rows explicitly allowed; trash toggles `deleted_at`, normal detail/list excludes trashed content, hard delete removes the row. `test_trash_and_restore_conversation`, `test_cannot_trash_other_users_conversation`, `test_delete_conversation` and `test_cannot_rename_or_delete_other_users_conversation` assert these behaviors.

**Conversation-sharing boundary:** dedicated workspace conversation sharing/comment routes live in separate routers and are reviewed in the later endpoint/test-body section, with direct tests in `test_workspace_conversation_sharing.py` and `test_workspace_conversation_comments.py`. Existing owner-only conversation routes must not be mistaken for workspace sharing authorization.

### Attachment retention and concurrency

- `services/project_file_retention.py:17-40` defines deterministic lock order: user row first where applicable, then sorted workspace rows.
- `42-181` discovers assistant-version snapshots that reference target attachment IDs (PostgreSQL JSONB query or bounded Python scan), locks affected assistants, rescans snapshots after lock acquisition to include concurrent version writers, locks matching snapshots in ID order, removes the file IDs from historical JSON snapshots, deletes live `AssistantFileLink` rows, then clears workspace/project scope on attachments. This preserves original uploader ownership while severing shared-scope references.
- `183-211` rechecks project existence after workspace lock, inventories project attachments and calls the privatization routine.
- `213-281` locks the deleting user, inventories owned workspaces and owned projects in other workspaces, locks all affected workspace IDs in sorted order, detaches audit workspace references, inventories attachments across owned project/workspace scopes and privatizes them.
- `test_conversations.py:test_project_assignment_waits_for_project_deletion_on_postgres` directly covers conversation/project assignment versus project deletion lock order.
- `users.py:420-460` verifies the delete-account contract: password confirmation; user-row lock; retention helper in the same transaction; user-prefix cleanup intent and audit insertion before the user cascade; commit before best-effort outbox dispatch. The exception path rolls the transaction back. The helper is called inside the transaction, but that alone does not prove its SQL effects.
- `test_profile.py:test_delete_account_finishes_db_retention_before_storage` verifies only orchestration order with the retention helper monkeypatched; it does **not** execute the helper's SQL or prove file/assistant snapshot privatization.
- `test_files.py:test_account_delete_holds_user_lock_until_audit_commit_on_postgres` uses independent PostgreSQL sessions and a synchronization barrier to prove a competing user-row lock remains blocked until the deletion/audit transaction commits; after commit the user is absent and the audit row survives with its user reference nulled.
- `files.py:upload_file` captures the scalar uploader ID, releases the DB connection during upload/storage I/O, then reacquires the user lock before finalization; it rechecks account quotas and, for workspace/project uploads, locks the workspace and revalidates membership/project existence before inserting the attachment. Text-bearing attachments are committed before embedding I/O and the user lock is reacquired before later index/audit persistence. Unfinalized objects receive a durable cleanup intent before storage deletion; committed attachments are left to account/project retention.
- `test_files.py:test_personal_upload_indexing_cannot_outlive_account_deletion` is a PostgreSQL race regression for a **personal** upload: it pauses indexing after attachment commit, lets account deletion and prefix cleanup finish, then resumes indexing and asserts the upload fails with 404 and no storage object or resurrected attachment/chunks remain. It does not exercise a project/workspace-scoped upload racing project deletion or the retention helper's snapshot SQL.
- `test_file_read_leases.py:test_committed_account_deletion_preserves_reader_lease_until_prefix_cleanup` proves an active read-lease row survives the account cascade and prefix cleanup is deferred; the companion PostgreSQL interleaving test verifies account deletion waits for an in-flight attachment/lease acquisition to commit.
- `test_upload_cleanup_intents.py` directly covers idempotent durable intent creation, refusing cleanup while a committed attachment owns the object key, monotonic attempt counts/terminal completion, and SAVEPOINT isolation when intent insertion fails. These tests cover the cleanup-intent service, not retention privatization.
- `test_files.py:test_delete_file_commits_outbox_intent_without_storage_io` covers file-delete outbox ordering, not project/account retention.
- **Correction after expanded test-body search:** direct route/helper behavior tests do exist. `test_projects.py:test_project_delete_keeps_attachments_private_and_out_of_workspace_rag` drives project deletion and asserts the original uploader retains the attachment, workspace/project scope is cleared, live assistant links and historical `knowledge_file_ids` are removed, restoring the old assistant version does not relink the file, workspace members cannot list/download it, and workspace RAG returns no chunk. `test_projects.py:test_account_delete_keeps_other_members_project_uploads_private` exercises account deletion and asserts another member's project upload remains with its uploader, is detached from workspace/project scope, assistant links/snapshot references are cleared, and audit history survives with workspace scope nulled. `test_projects.py:test_account_retention_locks_workspaces_containing_owned_projects` calls the helper directly and verifies user-before-workspace lock order plus detachment of an upload in another owner's workspace. These tests cover important retention SQL effects; the earlier blanket statement that no direct retention-effect tests existed was too broad and is corrected here.
- Remaining gaps are narrower: no direct project/workspace-scoped upload-versus-project-deletion race test was found; the PostgreSQL assistant tests cover targeted snapshot locking, concurrent snapshot creation, and restore-after-retention, but not every snapshot mutation/restore interleaving or every PostgreSQL/SQLite JSONB/fallback branch; and not all failure/rollback permutations are covered. Keep these gaps scoped precisely.

### Updated direct gaps and limits

1. Project import permission denial and permission revocation while waiting for locks lack direct tests in the inspected suite.
2. Preview-build access revocation during builder I/O (the post-build authorization recheck) lacks a direct race regression test.
3. Preview-plan branches and the full project validation warning/error matrix lack direct table-driven route tests in the inspected set.
4. Project deletion's attachment privatization and historical assistant-link invalidation are directly covered by `test_projects.py:test_project_delete_keeps_attachments_private_and_out_of_workspace_rag`; account cascade privatization is directly covered by `test_account_delete_keeps_other_members_project_uploads_private`. Cleanup-failure rollback and preview-artifact cleanup race/failure permutations remain without direct route-level regression coverage.
5. Retention behavior is covered on project deletion and account deletion paths; direct PostgreSQL tests also cover assistant snapshot lock filtering, snapshot creation serialization and restore-after-retention. Project/workspace upload-versus-project-deletion and some less common snapshot mutation interleavings remain direct race-test gaps.
6. Project-member ID cross-project substitution and concurrent member role revocation need direct negative/concurrency cases.
7. Workspace conversation sharing/comment routers have completed body-level route-to-test review. Direct share tests cover owner/member access, unshare, duplicate, non-member denial and bounded metadata; remaining gaps are duplicate-share conflict, concurrent share/unshare, membership-revocation races and comment notification failure semantics.
8. No A chat tests, integration environment, provider calls, preview build service, storage service or deployment were executed during this inventory. All evidence is static source/test-body inspection.


## Shared-conversation routes and comments — endpoint/test body review

This section records the completed source/test-body inspection for these modules at the same pinned A chat commit.

### Workspace-scoped conversation sharing

Sources: "app/routers/workspace_conversation_shares.py:27-85, 86-209, 210-353"; both workspace-share and comment routers are explicitly registered in "app/main.py:180-214".

- Source projection (27-50) allowlists bounded IDs/filename/title/snippet/chunk only; explicitly excludes file IDs, storage keys, provider metadata and source URLs.
- Message projection (52-85) returns newest bounded message window, preserves chronological order in output, caps per-message and aggregate content, and marks truncation.
- Owner lookup (86-113) requires current user ID and non-deleted conversation; workspace membership lookup requires the exact workspace/user pair.
- Read/create/unshare (115-209): owner-only management of a conversation's workspace share; sharing requires the conversation be attached to a workspace and the owner still be a member; duplicate share returns 409; unshare deletes only the owned conversation's share.
- Workspace list/detail (210-353): requires current membership; lists only active shared conversations for that workspace, capped at 100; detail requires matching workspace+conversation share and non-deleted conversation; duplicate requires membership and a currently shared row, then creates a new owner-scoped copy without carrying folder/project/assistant/model associations.
- Test-body evidence: "test_workspace_conversation_sharing.py:test_owner_can_share_and_member_can_read_workspace_conversation" (member can read after share); "test_non_member_cannot_read_shared_workspace_conversation"; "test_owner_can_unshare_workspace_conversation"; "test_member_can_duplicate_shared_workspace_conversation" (copy omits original project/folder/assistant/model); "test_non_member_cannot_duplicate_shared_workspace_conversation"; "test_workspace_shared_detail_bounds_messages_and_source_metadata" (100-message and 100k aggregate bounds, source metadata redaction).

### Workspace conversation comments

Source: "app/routers/workspace_conversation_comments.py:24-250".

- _get_shared_conversation first requires workspace membership, then exact workspace share and non-deleted conversation; comment IDs are scoped to that conversation.
- List/create require current membership and active share. A message-targeted comment must point to a message in the same conversation; creation commits before notification fanout to other workspace members.
- Update/delete allow the comment author or workspace owner/admin; other members receive 403. The comment row must belong to the addressed conversation.
- Test-body evidence: "test_workspace_conversation_comments.py:test_member_can_list_and_create_comment" checks notification fanout; "test_comment_can_target_message_and_validate_scope" checks same-conversation message constraint and 404 for foreign/nonexistent message; "test_comment_author_can_update_and_delete"; "test_other_member_cannot_edit_comment_but_workspace_admin_can_delete"; "test_non_member_cannot_use_comments".

### Public token-based conversation shares

Source: "app/routers/shared_conversations.py:38-365".

- Management routes require the conversation owner; token is generated randomly and only SHA-256 hash is stored. Optional password is hashed; expiry can be set; owner can list/revoke shares.
- Public access hashes supplied token, rejects missing/oversized/unknown tokens and trashed conversations, returns 410 for expiry. Password-protected shares require the password endpoint and use per-token+IP rate limiting; in production, rate-limit backend unavailability fails closed with 503.
- Public serializer bounds message count, per-message/aggregate content, and projects source metadata to a safe allowlist; access counters update transactionally.
- Test-body evidence: "test_shared_conversations.py:test_list_and_revoke_conversation_shares", "test_other_user_cannot_list_or_revoke_shares", "test_expired_share_is_marked_expired_in_management_list", "test_trashed_conversation_share_is_not_accessible"; "test_shared_conversation_bounds.py:test_public_share_bounds_history_and_projects_source_metadata" and "test_public_share_caps_aggregate_and_per_message_content".
- Direct tests for password-protected access success/failure, rate-limit enforcement/fail-closed behavior and concurrent revoke-versus-read were not found in the inspected test modules; keep these as test gaps.

### Remaining share/comment-specific gaps

1. Workspace share create/unshare concurrency (duplicate simultaneous share creation, membership revocation while a request is in flight) has no dedicated race test identified.
2. Workspace comment create commits the comment before notification fanout; no explicit test was identified for notification failure after comment commit or partial fanout semantics.
3. Public share password-protected access and rate-limit boundary/fail-closed behavior lack direct tests in the inspected set.
4. Workspace share detail and public share source projection are bounded/redacted by separate code paths; their respective test cases exist, but no single test asserts parity across both projections.
5. Router registration is confirmed for both workspace sharing and comment routers in the pinned main.py; this is source registration evidence, not runtime deployment evidence.


## Additional API, webhook, OAuth, workspace-membership and assistant-share review

Source pin: A chat "68bd6b9e380bb1d963650da29583b00c8ee0e2e6". Source and test bodies inspected; no tests were executed.

### API keys and developer chat — "app/routers/api_keys.py:45-424"

- Key creation generates a high-entropy secret, stores only SHA-256 hash and visible prefix, and returns plaintext secret only in creation response. List/revoke/usage endpoints are filtered by current user and key ID. Revoke timestamps the key and emits best-effort webhook event.
- Developer chat resolves key hash, rejects missing/invalid/revoked/expired key and inactive user, periodically updates last-used timestamp, enforces per-key daily quota and account/workspace limits, releases DB connection before provider I/O, then persists user/assistant messages and usage log.
- Direct test-body evidence in "tests/test_api_keys.py": create/list/revoke and secret omission from list; API-key chat/provider dispatch and DB release order; rate-limit headers and 429 quota denial; invalid/revoked/expired keys; past-expiry creation validation; owner-scoped usage.
- Gaps: no direct concurrency test for simultaneous quota consumption or revoke while a provider request is in flight; no explicit API-key secret-rotation operation (revocation + replacement is the available lifecycle).

### Webhooks — "app/routers/webhooks.py:32-177" and delivery service

- Endpoint CRUD and delivery history are owner-scoped by endpoint ID + user ID. URL is validated before storage; generated secret is encrypted at rest and returned only at creation/rotation. Test endpoint queues a delivery only for active endpoints.
- Direct tests in "tests/test_webhooks.py": creation-only secret disclosure and rotation; owner isolation; test-delivery queue; HMAC-SHA256 signature; encrypted-secret round trip; private-address rejection; pinned DNS request, mixed public/private DNS rejection and malformed DNS rejection; outbox due/stale-send recovery and duplicate-send fencing.
- This demonstrates SSRF-aware webhook destination handling and signed delivery in test doubles. It does not prove a live third-party webhook endpoint was contacted during this review.
- Gaps: no direct end-to-end route test for delivery retries exhausting to terminal/dead-letter across all provider response classes; DNS rebinding and peer pinning are covered in unit-level tests, not a live network test.

### OAuth connections — "app/routers/oauth.py:28-164" and OAuth service

- Provider list exposes only configured providers. Start validates provider configuration before creating a state row. Callback requires authenticated current user, bounded state/code inputs and delegates PKCE/state validation to service. Connections list/refresh/delete are scoped to current user. OAuth credentials are encrypted at rest by service.
- Direct tests in "tests/test_oauth.py": missing provider credentials rejected; PKCE S256/state creation; encrypted secret round trip; mocked code exchange and identity persistence; state replay rejected; refresh token rotation; connection owner isolation; configured-provider filtering.
- Tests mock the provider HTTP client; they do not prove real provider registration, production redirect correctness or live OAuth integration.
- Gap: no explicit concurrent callback/state-consumption race test or provider refresh-token reuse/replay test was identified.

### Workspace membership/invitations — "app/routers/workspace_members.py:34-380"

- Member listing requires members.read. Invitation creation requires members.invite, constrains admin invitation to actors with members.manage, requires an existing target account, rejects self/duplicate/pending invitation, stores only token hash and sets seven-day expiry; email/notification side effects follow persistence.
- Invitation list/revoke requires manager permission; role changes scope member ID to workspace and cannot alter owner; removal takes workspace lock, revalidates manager and target, revokes project grants, then deletes membership. Acceptance checks token hash, accepted/revoked/expiry state and binds invitation to the invited user; it removes stale project grants before creating membership.
- Direct tests in "tests/test_workspace_members.py": invite/accept/role-change/remove; invitation bound to invited account; duplicate pending invitation; custom role member permissions; removed project grants do not return after reinvite.
- Gaps: no direct test was identified for invitation expiry/revocation acceptance (the route implements 410/404); invite email failure after invitation commit and notification failure semantics need explicit coverage; concurrent accept/revoke and member-removal races beyond grant creation need dedicated tests.

### Workspace RBAC — "app/routers/workspace_rbac.py:50-357"

- All operations resolve membership by workspace/user. Read catalog/roles requires workspace.read; create/update/delete/assign require rbac.manage. Permission names are validated, role grants cannot exceed actor's delegable permissions, role IDs are scoped to workspace, system roles cannot be changed/deleted, and assigned roles cannot be deleted. Role assignment rejects owner targets.
- Direct tests in "tests/test_workspace_rbac_permissions.py" cover deny-then-allow custom settings, rename, billing usage and CSV export, daily limits/monthly budget; "tests/test_workspace_members.py:test_enterprise_rbac_custom_role_controls_member_operations" covers scoped role assignment and privilege-escalation denial.
- Gaps: no complete endpoint matrix was identified for invalid permission names, system-role update/delete denial, deletion of assigned role, cross-workspace role-ID substitution, or concurrent permission revocation during a protected operation. Those paths are implemented checks but not all are independently proven by the cited tests.

### Workspace settings/usage/audit — "app/routers/workspaces.py:36-534"

- Workspace list is membership-scoped; creation locks the user row to serialize with account deletion and creates owner membership in the same transaction. Rename/model/limit/budget require workspace.settings; model must be in configured allowlist. Usage, CSV and audit-log reads are permission-gated (billing.manage or audit.read as applicable); queries are workspace-scoped.
- Direct tests in "tests/test_workspace_rbac_permissions.py" verify deny/allow for settings, budget/limit and usage/CSV permissions. "tests/test_workspaces.py" covers workspace lifecycle and isolation; "tests/test_workspace_audit.py" covers workspace audit access.
- Gap: no explicit concurrent workspace-create versus account-delete regression was identified; export/usage query bound and audit pagination edge cases need further inspection.

### Assistant workspace shares and public assistant links

- "app/routers/assistant_workspace_shares.py:20-213": list requires membership; create/delete require assistant owner, lock workspace then reload/lock assistant and revalidate membership/ownership; duplicate share returns 409; unshare requires owner and existing share. This shares an assistant reference, not ownership or edit rights.
- Tests "test_assistant_workspace_shares.py" cover list/share/unshare, shared assistant use, nonmember denial, non-owner unshare denial, and stale assistant deletion while waiting for workspace lock; "test_assistant_workspace_shares_access.py" covers external-user denial and owner unshare.
- "app/routers/public_assistants.py:22-112": public lookup requires enabled token; public response omits instructions/knowledge files; authenticated duplicate creates a private clone and first version, with a unique owner-scoped name.
- Tests "test_public_assistants.py" cover enable/read without instructions, token rotation invalidating old token, disable invalidating token, authenticated clone and unauthenticated clone denial.
- Gaps: no explicit concurrent share/unshare duplicate race test; no direct test was identified for public-token brute-force/rate limiting or clone behavior after concurrent token rotation.


## File-access and notification WebSocket authorization findings

These are source-level observations from the pinned A chat snapshot, not runtime exploit validation. A chat remains read-only; no A chat code or tests were changed or run.

### Potential project-attachment ACL inconsistency — requires owner/security triage

The project policy is explicitly layered on workspace membership: "app/services/project_access.py" defines "can_read_project" as project owner or effective project role (project member or workspace actor with projects.manage), and "can_edit_project" as owner/editor/manager.

However, the general attachment routes use a weaker helper:
- "app/routers/files.py:179-188" resolves a project then checks only workspace membership; it does not call "can_read_project" or "can_edit_project".
- "app/routers/files.py:208-228" resolves a workspace-scoped attachment by uploader ownership when personal, otherwise checks only workspace membership; it does not branch on attachment.project_id to enforce project membership.
- "app/routers/files.py:311-400, 490-590" permits upload with project_id after workspace-membership check and, after storage I/O, rechecks workspace membership/project existence under lock but not project read/edit role.
- "app/routers/files.py:691-785" lists project attachments using that workspace-only project helper; workspace-scoped listing can include project-linked attachments.
- "app/routers/files.py:861-891" downloads any workspace-scoped attachment after the same workspace-only access check.
- "app/routers/files.py:892-995" reindex is stricter: it calls "_require_file_reindex_permission" and rechecks live project editor/manager access after provider I/O.
- "app/routers/files.py:996-1062" image indexing checks the workspace-level attachment helper but does not call the stricter project reindex permission helper or revalidate the live project ACL after vision-provider I/O.

The existing "tests/test_files.py:test_project_file_requires_project_membership" creates an external user who is not a workspace member; its 404 proves workspace isolation, not denial to a workspace member lacking a project grant. "test_workspace_file_is_shared_with_members_but_personal_files_are_not" proves workspace-level files are intentionally shared with all workspace members, but it does not test project-linked files. "test_project_upload_revalidates_project_after_storage_io" covers project deletion during storage I/O, not project-member/role revocation. "test_project_file_cannot_attach_to_different_project_conversation" covers project mismatch, not the project ACL itself.

**Risk statement:** if project-linked attachments are intended to inherit the project's role-based access policy (as project files and project memories do), the general file upload/list/download/attach/image-index paths appear to permit a workspace member without a project grant to interact with those attachments. This is an authorization-contract inconsistency and a potential cross-project data exposure/write path; severity and intended semantics require the A chat owner/security reviewer to confirm. Do not treat it as a proven exploit without an authorized endpoint-level regression test.

**Required direct regression cases for the owning A chat team:**
1. Workspace member with no ProjectMember grant cannot upload to, list, download, attach, or image-index a private project attachment.
2. Project viewer can read only if policy allows, but cannot upload/reindex/image-index/delete if these are editor-only actions.
3. Project grant revocation during upload/vision/reindex provider I/O is rechecked before any link/index mutation.
4. A workspace member with projects.manage retains the intended manager access; an unrelated project in the same workspace remains isolated.
5. Test the same cases through both project_id and workspace_id list filters and through conversation attachment.

This finding is kept in the inventory only; no A chat modification was made.

### Notification WebSocket session-revocation consistency

"app/routers/notifications.py:65-100" checks the Origin against CORS allowlist, reads the HttpOnly access cookie (not URL token), decodes an access token and verifies active user, closes its short-lived DB session before entering the receive loop, then registers the socket. The ordinary HTTP dependency in "app/dependencies.py:28-71" additionally verifies token version and persisted UserSession JTI, including revocation/expiry. The WebSocket path does not visibly perform those same persisted-session/token-version checks and does not reauthenticate an already-open socket.

- Direct tests in "tests/test_notifications.py": invalid/missing token closes; DB session closes before the socket waits; realtime notification delivery is exercised.
- Direct tests not identified: disallowed Origin, expired/revoked persisted session, token-version change, or disconnect/rejection after the user is deactivated/revoked while a socket is already open.

**Risk statement:** HTTP and WebSocket authentication do not visibly share the same revocation contract. A revoked session's still-unexpired access JWT may be accepted by the WebSocket path until token expiry, and an established socket is not revalidated during its lifetime. Confirm expected behavior and add targeted tests in A chat; no code change was made here.

### Other file and resource route coverage

- "app/routers/project_files.py:25-225" checks project read access for list/detail and project edit access for create/update/delete; test bodies in "tests/test_project_files.py" cover CRUD, path traversal, duplicate path, cross-workspace denial and tool-level bounded diff/stale-content rejection.
- "app/routers/project_memories.py:21-152" checks project read for list and edit for create/update/delete; "tests/test_project_memories.py" covers CRUD/project scoping and chat-context isolation; "tests/test_project_memories_access.py" covers external outsider denial and viewer read. It does not directly assert viewer write denial.
- "app/routers/folders.py:17-262" distinguishes personal folders from workspace folders; workspace membership allows read/use, but only folder owner or workspace owner/admin may mutate shared folders. "tests/test_folders.py" covers CRUD, sort order, invalid color, duplicate names, owner isolation, workspace isolation and member read/manager-write denial.
- "app/routers/tags.py:15-107" and "app/routers/memories.py:14-81" use current-user owner filters for all CRUD. "tests/test_tags.py" and "tests/test_memories.py" cover CRUD and other-user denial; tags also cover conversation assignment/filtering.
- "app/routers/saved_prompts.py:16-171" uses owner-scoped CRUD and stores immutable versions on create/update/restore; "tests/test_saved_prompts.py" covers CRUD, case-insensitive duplicate name, user privacy, version listing and restore.
- "app/routers/notifications.py:19-63" scopes list/read/read-all by current user; "tests/test_notifications.py" covers owner denial and read state. The list limit has no explicit upper-bound validation in the inspected route; bounded pagination/limit validation remains a hardening/test gap.


## Chat execution, streaming, billing and administrative route review

Source pin: A chat "68bd6b9e380bb1d963650da29583b00c8ee0e2e6". Static source/test-body inspection only.

### Chat and model execution — "app/routers/chat.py:278-2473"

- Model selection is restricted to the user's effective allowed model list; workspace lookup is membership-scoped; project selection checks same workspace plus "can_read_project"; assistant selection requires owner or workspace share.
- Existing conversation reuse filters by conversation ID + current user + workspace and calls "_get_authorized_file_context_conversation" to reject deleted conversations, removed workspace membership, revoked project access and revoked assistant share.
- File context uses bounded recent history, source sanitization and RAG scope parameters. "_build_file_context" rechecks live conversation ACL before retrieval and after remote embedding/retrieval wait; it does not fall back to full extracted text after access revocation. Explicitly attached files are loaded from personal scope or matching workspace/project scope.
- User and project memory context are separately bounded; project memory loads only after "can_read_project". Assistant and project instructions are sanitized and explicitly lower priority than system/safety rules.
- Non-stream chat routes agent/calculator/Python/data-analysis/web-search/provider branches, applies account/workspace quota gates, records messages/usage, and releases the DB connection before provider/web-search waits where implemented.
- SSE route handles tool lifecycle events, prevents automatic full-agent retry after a tool has started, cancels the agent task on generator teardown, emits timeout/error events, closes provider iterator, checks client disconnect before persisting final output, and releases the DB connection before ordinary provider streaming.
- Vision route verifies owner conversation and live workspace/project/assistant ACL, checks again after image materialization and after remote vision provider returns, then rechecks the attachment link before persistence.
- Feedback/bookmark/delete/regenerate/edit routes are conversation-owner scoped. Regenerate/edit preserve the existing user turn, avoid partial-response persistence on idle timeout/disconnect and close the provider iterator.

Direct test-body evidence:
- "tests/test_chat.py:test_chat_rejects_disallowed_model", "test_chat_persists_selected_model", "test_chat_includes_saved_user_memory_in_ai_context", "test_chat_truncates_oversized_conversation_summary".
- File-context and untrusted-input cases: "test_chat_includes_attached_file_text_as_untrusted_context", "test_chat_attaches_requested_file_before_building_context", "test_chat_context_keeps_explicit_upload_when_rag_returns_other_file", "test_chat_context_reports_explicit_attachment_when_text_is_unavailable", "test_chat_rejects_file_belonging_to_another_user".
- Revocation before context/provider: "test_project_memory_is_not_loaded_when_access_is_denied", "test_agent_chat_rejects_project_conversation_after_project_access_revocation", "test_compare_rejects_revoked_workspace_membership_before_context_load", "test_vision_rejects_revoked_workspace_membership_before_image_lookup".
- Streaming and lifecycle: "test_regenerate_replaces_last_assistant_without_duplicate_user_message", "test_regenerate_idle_timeout_does_not_persist_partial_reply", "test_edit_stream_idle_timeout_does_not_persist_partial_reply", "test_stream_idle_timeout_does_not_persist_partial_reply", "test_stream_stops_and_does_not_persist_partial_response", "test_chat_stream_releases_single_postgres_pool_slot_during_blocked_provider_wait", "test_regenerate_releases_read_transaction_before_ai_stream", "test_edit_releases_read_transaction_before_ai_stream".
- Agent retry policy: "tests/test_agent.py:test_agent_stream_failure_marks_original_request_safe_to_resend" and "test_agent_stream_failure_after_tool_start_blocks_automatic_retry"; runtime tests cover tool timeouts, global allowlist, untrusted output, MCP gating and DB pool release.

Remaining chat-specific gaps:
1. Agent SSE task cancellation after client disconnect while a tool is already running has no direct route-level regression test identified; ordinary stream cancellation and agent retry policy are covered separately.
2. Revocation during the final provider generation window (after retrieval/context is authorized but before final non-vision chat reply persistence) is not directly tested; distinguish this from the explicit retrieval and vision rechecks that do exist.
3. The project-attachment ACL inconsistency documented above means chat's own project context checks do not repair direct file-router list/download/upload authorization.
4. Some SSE tool branches persist the user turn before the result event generator; failure/partial-persistence semantics differ by tool and need a single explicit contract/test matrix.
5. No A chat tests were run in this inventory.

### Billing and payment-provider routes

Source: "app/routers/billing.py:34-322"; providers "services/payment_providers/factory.py", "stripe_provider.py", "paypal_provider.py".

- Public plan list returns active plans; subscription/usage are current-user scoped.
- Checkout validates active plan and takes a PostgreSQL advisory transaction lock keyed by user ID to prevent duplicate concurrent checkout creation; provider checkout uses server-configured return/cancel URLs, not client-supplied redirect URLs.
- Cancellation releases the DB connection during provider call, then reloads/locks the exact subscription row by local ID/user/provider ID before changing local state.
- Webhook routes verify provider signature (Stripe locally, PayPal through remote verification), store a unique payload hash to deduplicate repeats, then apply supported event types and persist subscription state before email/WebSocket notifications.
- Stripe uses official signature construction; PayPal verifies via PayPal API and maps activated/updated/cancelled events. Provider factory only selects a configured Stripe or PayPal adapter.

Direct test-body evidence in "tests/test_billing.py": public plan list, user subscription/usage, checkout URL, unknown plan rejection, checkout-completed subscription creation, invalid signature rejection, cancellation, auth requirement and ignoring client-supplied redirect URLs. "tests/test_admin.py" includes subscription notification integration and plan entitlement administration.
Gaps: no explicit duplicate billing webhook replay test, concurrent checkout race test, cancellation-versus-replacement race test, or PayPal remote signature-verification integration test was identified. Provider tests are mocked; no live payment provider was contacted.

### Admin and cross-account operations

Source: "app/routers/admin.py:55-695".

- All admin endpoints depend on "require_admin". Analytics query windows for latency/providers/models/cost/feedback are clamped to 1–365 days; user/conversation/audit listing is paginated and capped at 100.
- Plan update validates positive limits and normalizes allowed models, clears public plan cache and audits the change.
- Admin user activation/deactivation increments token_version; deactivation revokes persisted sessions. Admin account deletion locks user, runs DB-side attachment retention, queues storage cleanup, records audit in same transaction and dispatches only after commit. Self-deletion through admin route is rejected.
- Admin conversation deletion and audit listing are privileged and paginated.
- Direct test-body evidence in "tests/test_admin.py": regular-user rejection, admin stats/users/plan/conversation/log access, self-delete denial, admin deletion retention ordering and rollback, analytics access, provider status, cost/pricing/unpriced reporting, plan entitlement update and token/session invalidation.
- Gap: daily analytics and CSV endpoints accept a days parameter without the same explicit 1–365 clamp present in other analytics routes; direct oversized/negative-days tests were not identified. Admin destructive operations have targeted tests but no concurrent admin-delete versus active stream/job test.


## Account profile, export, password and self-service deletion

Source: "app/routers/users.py:47-467".

- GET /me is authenticated and returns the current user profile.
- GET /me/export counts records and text characters before loading export data; rejects over-limit exports with 413; emits schema-versioned JSON containing the caller's own conversations/messages, workspaces, projects, assistants, prompts, memories, tags, API key metadata, file metadata and memberships. Password hashes and TOTP secrets are omitted. It is not a full binary-object export.
- Analytics consent is explicit, persisted and revocable. Profile patch applies only fields supplied by the caller.
- Password change verifies the current password, hashes the new password, increments token_version and revokes all active persisted sessions.
- Self-delete verifies password, locks user row to serialize against uploads, performs DB-side attachment privatization, persists storage cleanup outbox and audit with account cascade in one transaction, then dispatches cleanup after commit. The outbox has no user FK so it survives account deletion.
- Direct test-body evidence in "tests/test_profile.py": profile fields/partial update; analytics consent opt-in and revoke; wrong/current password; password change revokes access and refresh tokens and requires new login; self-delete password requirement, retention-before-outbox-before-dispatch order and account disappearance; export content/secret omission and record-limit rejection. "tests/test_account_security.py" covers brute-force lockout, email verification one-time token, password reset privacy and replay rejection.
- Gaps: `test_profile.py`'s ordering test monkeypatches the retention helper and verifies orchestration only; separate `test_projects.py` route tests exercise account-deletion privatization and assert retained other-member uploads, assistant snapshot cleanup and audit detachment. No direct self-delete rollback-on-outbox/commit-failure test or export text-character boundary test was identified. These remain distinct from the admin-delete rollback test.


## Lower-level archive, preview, storage lease, cleanup and prompt-sanitization services

### Project archive and preview services

- "services/project_archive.py:40-233": normalizes ZIP paths and rejects absolute/traversal/duplicate paths and symlink/non-regular entries; caps archive bytes, file count, per-file bytes, aggregate uncompressed bytes and memories; validates schema version, exact manifest-to-file set, UTF-8, content sizes and SHA-256 checksums. Export uses deterministic ordering and timestamps. Direct tests: "test_project_archive.py" round-trip, path traversal, checksum mismatch, undeclared files and name conflict.
- "services/project_preview_artifacts.py:48-241": signs HMAC preview tokens bound to project+artifact+expiry; validates ZIP path, symlink, duplicate path, file count/total size, entrypoint allowlist; publishes under project/artifact object prefix; URL rewriting keeps external URLs untouched; CSP helper limits preview execution/network. Tests: "test_project_preview_artifacts.py" project/artifact token scope, traversal, regular files, URL rewrite, CSP, headers, duplicate normalized paths.
- "services/project_preview_builder.py:32-137": validates submitted files and secret filenames, sends only allowlisted build request to configured builder, and fails closed when builder is unconfigured. Tests: "test_project_preview_builder.py" unconfigured, secret-file rejection and allowlisted request.
- "services/project_preview_artifact_registry.py:21-143": marks prior active artifacts superseded and commits new manifest/expiry; expiration commits DB state before best-effort object cleanup; explicit delete removes objects before deleting registry row. Tests in "test_project_preview_artifact_management.py" cover active history, supersession, expiry, token revocation, manager-only delete and cleanup callback.
- Gaps: partial object upload failure during artifact publication may leave orphaned objects; superseded-artifact cleanup errors are best-effort and not persisted as a retry outbox in this registry. In `projects.py:1032-1084`, project deletion enumerates and deletes preview objects **before** acquiring the workspace lock, then locks/rechecks the project and cascades metadata. Meanwhile `build_project_preview` performs builder I/O, rechecks access, publishes objects and registers metadata without taking that workspace lock. This creates an unverified project-delete/build interleaving in which a build could publish/register after deletion's cleanup enumeration and before project cascade, leaving orphaned objects. If deletion cleanup partially fails, the route returns 503 before the DB cascade, while already-deleted object paths may still be represented by active metadata. Existing `test_project_preview_artifact_management.py` tests supersession, manager-only deletion and expiry, but monkeypatches cleanup callbacks and does not cover storage failures or the delete/build race. No direct test was identified for partial publish failure, cleanup failure after supersession, project-delete cleanup partial failure, or concurrent two-build registration for one project.

### Upload leases and cleanup intents

- "services/upload_leases.py:17-202": upload lease stores owner token hash, status and generation; queue/claim/heartbeat/finalize are compare-and-swap transitions scoped to lease ID, user ID, generation and token hash. Recovery transition to cleanup_pending explicitly requires caller to prove worker stopped; lease helper itself does not delete objects.
- "services/upload_cleanup_intents.py:19-132": validates object key, serializes against user and attachment ownership, suppresses cleanup when a committed attachment owns the key, uses deterministic idempotency hash and SAVEPOINT to preserve caller transaction during unique-key races; attempts are monotonic and completed state terminal.
- Tests: "test_upload_leases.py" claim/heartbeat/fencing, CAS finalization, deleted-account rejection and nonpositive duration; "test_upload_cleanup_intents.py" durable/idempotent enqueue, committed-attachment protection, monotonic attempts/terminal completion and transaction preservation on insert failure.
- Gap: no direct multi-process PostgreSQL race test for upload lease owner handoff/heartbeat/finalize versus cleanup-intent enqueue was identified; the current tests establish state transitions and unit-level fencing.

### Storage identity and read leases

- "services/storage_profiles.py:16-79": normalizes credential-free HTTP(S) endpoint identity; rejects endpoint credentials/query/fragment/invalid port; persists deterministic provider/bucket/endpoint/region/root-path and environment credential reference, never secret values. Tests "test_storage_profiles.py" cover URL normalization/rejection, absence of secret values and concurrent profile creation.
- "services/file_read_leases.py:28-226": acquire locks uploader row before attachment row and only leases available files; renewal only extends unexpired lease and bounds TTL; heartbeat failure closes stream fail-closed; if heartbeat thread cannot stop, it leaves bounded lease to expire rather than releasing protection; materialization commits/releases DB before remote storage read. Tests "test_file_read_leases.py" cover blocked read heartbeat, failed renewal, stuck worker, account deletion ordering, PostgreSQL lock races and ASGI disconnect cleanup.
- "services/storage_cleanup_outbox.py" and worker in "app/tasks.py": cleanup intent commits with attachment/account mutation; worker claims fenced leases, defers active readers without consuming retry budget, retries transient errors, dead-letters exhausted attempts and fences stale workers. "test_storage_cleanup_outbox.py" covers these transitions, including independent PostgreSQL workers, commit failure after storage success, profile change fail-closed and metadata preservation after delete failure.
- Gaps: direct tests for reader lease acquisition/renewal against project-specific ACL revocation are not present; read leases protect deletion/storage consistency, not authorization by themselves.

### Prompt-context sanitizer and cost/version metadata

- "services/prompt_context.py:1-106": neutralizes app-owned source/memory/assistant/project/summary/tool/transcript markers and forged USER REQUEST delimiters using normalized matching while replacing only matched original spans; preserves unrelated prose/format controls. The docstring explicitly says this mitigates known delimiters, not every prompt injection and does not replace source/permission validation. Tests "test_prompt_context.py" cover exact markers, case, obfuscation, unrelated brackets, original-text immutability and transcript delimiters.
- "services/ai_cost.py:19-64": loads provider/model pricing and estimates costs; unknown provider/model pricing returns unavailable rather than guessing. Admin analytics tests cover configured price and unpriced request handling.
- "services/api_versioning.py:8-14": currently only returns static developer API version metadata. No direct test file or consumer/compatibility matrix was identified; do not claim a versioned public API contract exists solely from this helper.
- Remaining gaps: no direct test for prompt delimiter variants outside the current known marker grammar (the sanitizer explicitly does not claim complete prompt-injection defense); no version negotiation/deprecation compatibility tests; pricing fixture drift versus current provider pricing needs periodic validation.


## Assistant CRUD, versioning and knowledge-file routes

Source: "app/routers/assistants.py:34-558".

- Assistant list/get/update/delete and public settings are owner-scoped by assistant ID + current user. Create/update serialize version snapshots under sorted shared-workspace locks before assistant/snapshot/link changes.
- Create/update writes immutable AssistantVersion snapshots including knowledge file IDs and tool-policy snapshot; compare-current returns bounded unified diff; restore locks shared workspaces, assistant and snapshot, restores text/settings, and reattaches only still-owned personal files (no workspace/project attachment IDs).
- Public link enable/rotate/disable is owner-only; rotation replaces high-entropy token and disable clears token. Analytics owner-scoped and clamps days to 1–90.
- Knowledge files are strictly personal: _get_owned_personal_file requires current uploader and both workspace_id/project_id NULL; attach cap is 20; list/detach require assistant ownership.
- Direct test-body evidence in "tests/test_assistants.py": CRUD and private owner scope; case-insensitive duplicate name; chat applies instructions; version history/restore/compare and version privacy; usage analytics and owner denial; shared-workspace-first snapshot locking; PostgreSQL retention lock filtering, snapshot creation serialization, restore-after-retention revalidation, and historical-only file reference lock.
- Gaps: no explicit test for the 20-file limit, concurrent attach over limit, public-link brute-force/rate-limit, or deletion while a shared assistant conversation is actively generating. Personal-only knowledge-file restriction is source-enforced; tests should explicitly reject workspace/project files at the route boundary.

### Correction — retention test coverage found in assistant tests

A deeper pass through the remainder of "tests/test_assistants.py" found direct PostgreSQL retention tests that were not included in the earlier test-path search. This supersedes the earlier broad statement that no concurrent assistant-version snapshot write/restore test exists.

Direct tests present:
- "test_retention_locks_only_snapshots_referencing_target_files_on_postgres": direct call to _privatize_attachment_ids, proves unrelated snapshot rows are not locked and target snapshot file IDs/live links are scrubbed.
- "test_retention_serializes_with_assistant_snapshot_creation_on_postgres": proves snapshot creation waits for retention's assistant lock and the new snapshot does not restore removed file IDs.
- "test_restore_revalidates_snapshot_after_project_file_retention_on_postgres": invokes the actual restore route concurrently with retention; verifies scrubbed historical snapshot and restored version contain no file link.
- "test_retention_locks_assistant_with_only_historical_file_reference_on_postgres": proves assistant lock is taken even where only historical snapshot references the file and no live AssistantFileLink exists.

These tests are PostgreSQL-specific and skip on other dialects. They provide direct evidence for _privatize_attachment_ids and assistant snapshot create/restore serialization. In addition, `test_projects.py:test_project_delete_keeps_attachments_private_and_out_of_workspace_rag` exercises the project wrapper through the route and asserts attachment, RAG and historical-snapshot effects; `test_account_delete_keeps_other_members_project_uploads_private` exercises account-deletion privatization through the route; and `test_account_retention_locks_workspaces_containing_owned_projects` directly calls the account wrapper and checks user-before-workspace locking and cross-workspace attachment detachment. The route tests cover representative scenarios, not every wrapper branch, storage/DB failure permutation, or upload-versus-retention race.


## Persistent agent jobs, runtime boundaries and scheduled-task execution

Reference snapshot remains A chat commit "68bd6b9e380bb1d963650da29583b00c8ee0e2e6". The following are source/test-body findings only; no A chat tests were executed.

### Agent-job routes and worker

- "app/routers/agent_jobs.py:28-79": responses redact application-global MCP server/tool details for non-admin users; job lookup is scoped to both job owner and current workspace membership.
- "app/routers/agent_jobs.py:81-170": create validates workspace membership, persists conversation/message/job/workflow steps, then dispatches Celery. Queue absence/failure transitions the persisted job to failed and returns 503. Note that queue dispatch occurs after DB commit, so a crash between commit and enqueue can leave a queued record without a Celery message; no transactional outbox is used here.
- "app/routers/agent_jobs.py:172-203": list is scoped by current user plus active workspace membership; optional workspace filter is membership-checked and limit is clamped 1–100.
- "app/routers/agent_jobs.py:205-340": pause/cancel are cooperative DB flags; Celery revoke is best-effort with terminate=False. Resume only permits failed/cancelled/paused jobs, resumes first non-succeeded step and rejects after three attempts. Duplicate worker delivery is guarded by an atomic queued→running conditional update in "app/tasks.py:429-476".
- "app/tasks.py:58-98": worker rechecks active user and current workspace membership at runtime event boundaries; pause/cancel flags are also checked at those boundaries. "app/tasks.py:549-744" checks membership again before persisting results and clears result/source/token fields when access is revoked.
- "app/tasks.py:181-428": workflow executes ordered steps, checkpoints each attempt, carries only the last three successful step outputs into later context, caps attempts at three, retries failed/empty verification results within job retry budget, and does not retry a security-stop result.
- Direct test-body evidence in "tests/test_agent_jobs.py":
  - create returns 202 without inline execution; workflow-step persistence.
  - successful persistence; checkpoints and resume skips completed steps.
  - verification retry and non-retry of security stop.
  - pause queued/running, resume checkpoint, cancel paused.
  - legacy MCP snapshot redaction.
  - owner/workspace membership access denial after membership removal.
  - duplicate delivery does not reclaim running job.
  - "test_agent_job_stops_and_discards_output_when_membership_is_revoked_during_provider_wait" removes membership between provider events and asserts failed status, no result/source/token persistence and no usage log.
- Correction to the earlier gap register: "agent-job access after workspace membership revocation" is directly covered by the above endpoint and in-flight worker tests. It is not an open gap. No equivalent test was identified for deleting/deactivating the user or workspace mid-provider wait, or revoking membership during a long-running tool handler that does not emit an intermediate event.

### Agent runtime

- "app/services/agent_runtime.py:136-189": defaults are 3 model rounds, 4 tool calls per round, 8,000 chars per tool result, 20 history messages, 30-second tool timeout; all configured limits must be positive.
- "app/services/agent_runtime.py:204-240": truncates history, sanitizes user/history text, wraps untrusted tool output and preserves only actually executed tool-call IDs in assistant history.
- "app/services/agent_runtime.py:241-317": emits lifecycle events, releases DB pool connection before tool I/O, applies per-tool timeout, handles cancellation distinctly, and converts tool exceptions into generic failed ToolResult.
- "app/services/agent_runtime.py:318-579": regular users do not trigger application-global MCP discovery; only admins may discover MCP tools when enabled. Tool definitions are limited by the configured global allowlist. Untrusted tool results block subsequent tool follow-ups; model-authored pseudo-tool syntax is not treated as execution.
- Direct test-body evidence in "tests/test_agent_runtime.py": normal tool lifecycle, timeout, invalid limits, global allowlist filtering, untrusted-output wrapping/follow-up block, configuration version tracking, pseudo-tool text rejection, DB pool release around MCP/provider/tool waits, regular-user MCP discovery disabled, admin MCP discovery, truncation of over-budget tool calls and neutralization of forged untrusted-data delimiters.
- Remaining gap: the runtime still relies on global tool allowlisting and the current application-admin MCP gate; this is not per-agent/per-run delegated authorization. No runtime test proves enforcement of governance fields such as agent_profile, permission_level, resource_scope or approval_policy. This remains a CORE-004/security integration gate, not a reason to duplicate A chat's registry.

### Scheduled-task routes and worker

- "app/routers/scheduled_tasks.py:32-97": task lookup is owner-scoped and requires current workspace membership plus scheduled_tasks.manage; schedules must be in the future and weekly schedules require weekday.
- "app/routers/scheduled_tasks.py:99-193": list/create/update enforce permission; custom RBAC permission is checked dynamically, not cached in the route.
- "app/routers/scheduled_tasks.py:194-366": run history, manual run, failed-run retry and delete all pass through owner+permission check. Manual/retry execution writes a run record before queueing; Celery failure falls back to inline execution. Retry accepts failed runs only and creates a new run row.
- "app/tasks.py:808-1068": worker validates task, active user/workspace, membership and scheduled_tasks.manage before AI execution; revoked permission deactivates the schedule and records failure. Agent-mode schedule creates a persistent AgentJob and advances/deactivates the schedule before enqueue. Standard mode persists conversation/messages/usage and then attempts notification; notification failure is logged without changing the completed run.
- "app/tasks.py:1069-1115": due-run discovery is bounded to 50 tasks; each due slot is represented by (task_id, scheduled_for) and protected by the unique database constraint on those fields so duplicate workers cannot claim the same scheduled slot.
- "app/models/scheduled_task_run.py:14-31": unique (scheduled_task_id, scheduled_for) and indexes; manual/retry runs use nullable scheduled_for, so this uniqueness key does not deduplicate repeated manual/retry requests.
- Direct test-body evidence:
  - "tests/test_scheduled_tasks.py": CRUD/future validation, other-workspace denial, duplicate scheduled slot rejected by DB unique constraint, ordinary member denied scheduled_tasks.manage, custom-role manager can manage only their own tasks and permission revocation blocks subsequent route actions, worker deactivates a schedule and records failure when manage permission is revoked before execution.
  - "tests/test_scheduled_task_runs.py": manual run creates history/conversation; other user cannot run/read history; provider failure is recorded; scheduled Agent mode creates persistent AgentJob.
  - "tests/test_scheduled_task_retry.py": one failed run can be retried; no concurrent retry test.
  - "tests/test_scheduled_task_timezone.py": DST wall-clock preservation, weekly local time, invalid timezone rejection and UTC default.
- Gaps / questions:
  - The retry route has no visible lock or idempotency key on the original failed run; concurrent retry requests can each create a new run. No direct concurrent retry/replay test was identified. This is a source-level race hypothesis, not runtime-verified.
  - No test specifies whether revoking scheduled_tasks.manage after a scheduled AgentJob has already been enqueued must cancel that AgentJob. The scheduled-task worker checks the permission before creating the AgentJob; the AgentJob worker thereafter checks membership/active user, not this scheduled-task permission.
  - No actual multi-worker race test for due-slot claiming was identified; current evidence is the database uniqueness constraint and a single-process duplicate-slot test.
  - Manual/retry runs have nullable scheduled_for, so the due-slot uniqueness constraint does not provide idempotency for those API paths.
  - Queue dispatch is not transactionally coupled to run/job creation; the code records failure when enqueue throws, but a process crash after commit and before enqueue is not directly covered by an outbox/recovery test.




## Developer API keys, quotas and webhook delivery audit

Reference remains A chat commit `68bd6b9e380bb1d963650da29583b00c8ee0e2e6`. This is source/test-body inspection only; no A chat tests or live webhook destinations were contacted.

### API key lifecycle and developer chat

- `app/routers/api_keys.py:45-67, 82-157`: API keys use a high-entropy `ak_live_` secret, store a SHA-256 digest plus a short prefix, return the raw secret only in the creation response, and scope list/revoke/usage operations to the authenticated owner. Revocation stamps `revoked_at`; repeated revocation is idempotent.
- `api_keys.py:158-199`: API authentication resolves the hash and rejects missing, revoked, expired keys and inactive/missing users; it updates `last_used_at` at most every five minutes.
- `api_keys.py:241-345`: daily API-key quota obtains usage state and delegates admission to `check_daily_rate_limit`; production fails closed with 503 if the rate-limit service is unavailable, while non-production has a database-count fallback. The response returns limit/remaining/reset headers. The tests exercise configured limits and the route's handling of an atomic Redis denial, but the inspected test is a mocked helper result, not a multi-worker Redis integration test.
- `api_keys.py:352-424`: `POST /v1/chat` authenticates the key, applies API-key, account and workspace quota checks, resolves the conversation, builds history/context, releases the DB connection before provider I/O, then persists user/assistant messages and a UsageLog associated with the API key. The key is not visibly reloaded/rechecked after provider I/O.
- **In-flight revocation semantics:** if a key is revoked after `_get_api_key_auth` succeeds but while the provider request is in flight, this route can still persist the reply and usage record. Existing `tests/test_api_keys.py` covers rejection of a revoked key on a subsequent request, not revocation during an already-authorized request. This is a source-level behavior/contract question, not automatically a vulnerability: the owner must decide whether revocation is intended to block only new requests or also prevent completion/persistence of in-flight work.
- Direct test-body evidence: `tests/test_api_keys.py:18-87` covers create/list/revoke, secret omission and developer chat; `88-174` covers rate-limit headers, invalid/revoked key rejection and owner isolation; `175-252` covers daily limit and expiry; `254-333` covers owner-scoped usage and mocked atomic Redis denial; `334-361` covers version metadata and header.
- `app/services/api_versioning.py:1-14` currently exposes a static `v1` prefix/header and metadata stating stable status and major-version URL policy. `test_api_keys.py:334-361` verifies the metadata and response header; no deprecation, compatibility matrix, or consumer contract test was identified.

### Developer webhooks and delivery worker

- `app/routers/webhooks.py:32-176`: endpoint CRUD and delivery listing are owner-scoped. Secrets are returned at creation and on explicit rotation only; test delivery requires an active endpoint and persists queued delivery records.
- `app/services/webhook_service.py:39-190`: webhook secrets are encrypted with Fernet using a key derived from `JWT_SECRET_KEY`; URLs are restricted to HTTP(S), production requires HTTPS, credentials/local/internal hosts are rejected, and all DNS answers must be public. At delivery time the service resolves again and pins the HTTP connection to one vetted IP, preserving Host/SNI, with redirects and environment proxy use disabled in the sender. Payloads are bounded at 64 KiB and signed using HMAC-SHA256 over timestamp plus body.
- `webhook_service.py:192-269`: supported events are explicitly allowlisted; delivery rows are persisted before enqueue; enqueue failure leaves queued rows available to the recovery sweep. Retry policy is bounded to five attempts with scheduled backoff.
- `webhook_service.py:270-409`: sender locks the delivery row, checks due time and endpoint state, validates/pins the destination, marks the row sending, performs a bounded HTTP request while retaining the row lock, and commits delivered/retry/failed state. The recovery sweep uses row locking/skip-locked behavior to requeue due and stale sends.
- **Operational key-lifecycle note:** webhook secret encryption is coupled to `JWT_SECRET_KEY`. Rotating that signing secret without an explicit decrypt/re-encrypt migration or versioned encryption-key strategy would make existing webhook secrets unreadable. The inspected tests verify encrypt/decrypt round-trip but do not exercise key rotation/migration. This is an operational lifecycle requirement, not evidence of current data loss.
- Direct test-body evidence: `tests/test_webhooks.py:33-127` covers secret visibility, owner isolation and test-delivery queueing; `128-197` covers HMAC, secret round-trip, private-address rejection and API-key event enqueue; `198-344` covers signed delivery, DNS pinning, mixed-answer rejection, IP literals and malformed DNS; `345-450` covers outbox recovery of due/stale deliveries and duplicate-task suppression while sending.
- No live provider or webhook endpoint was contacted. No delivery credentials or external integrations were enabled.

### Remaining direct coverage questions

- No test was identified for API-key revocation while `/v1/chat` is awaiting provider I/O, so the intended in-flight completion/persistence contract remains open.
- The atomic rate-limit unit test mocks `check_daily_rate_limit`; a real multi-worker Redis concurrency test is not evidenced by this review.
- No test was identified for webhook encryption-key rotation, enqueue-process crash recovery beyond the persisted delivery sweep, or concurrent endpoint secret rotation while a delivery is sending. Keep these as explicit operational/concurrency gaps, not confirmed vulnerabilities.

## Conversation sharing, comments and assistant-workspace sharing audit

Reference remains A chat commit `68bd6b9e380bb1d963650da29583b00c8ee0e2e6`. This is endpoint/service and direct test-body inspection only; no A chat tests were executed.

### Public token-based conversation shares

- `app/routers/shared_conversations.py:46-162`: create/list/revoke operations are scoped to the conversation owner. Share tokens are generated with `secrets.token_urlsafe(32)`; only SHA-256 token hashes are persisted. Optional expiry and password hashes are stored; token input is bounded to 256 characters. Lookup rejects missing/deleted conversations and expired links.
- `shared_conversations.py:196-286`: public serialization bounds message count, per-message and aggregate content, and source count/snippet lengths; source metadata is projected to an allowlisted schema. URLs are retained only for HTTP(S); storage/file IDs and arbitrary metadata are omitted.
- `shared_conversations.py:287-365`: access count uses an atomic SQL increment. Password-protected access is rate-limited by token hash and client IP (5 attempts / 60 seconds); production fails closed if the limiter is unavailable. After successful access, share validity is reloaded before serialization.
- Direct test-body evidence: `tests/test_shared_conversations.py:16-92` covers owner list/revoke, foreign-user management denial and normal link lifecycle; `93-159` covers expiry display and deleted/trash conversation denial. `tests/test_shared_conversation_bounds.py:19-79` asserts 100-message history cap, truncation and source metadata allowlisting (no file ID, javascript URL or internal debug field); `80-122` asserts per-message and aggregate content caps.
- **Coverage gap:** these inspected test modules do not directly exercise password success/failure, rate-limit exhaustion/unavailable-limiter behavior, expiry at the public access endpoint, or revocation racing with an in-flight public read. Keep the route's source behavior distinct from test evidence; these cases remain unverified by the inspected direct tests.

### Workspace-shared conversations

- `app/routers/workspace_conversation_shares.py:27-113`: workspace-shared source metadata omits URLs, storage IDs and provider metadata; message history is bounded by count, per-message and aggregate text limits. Membership is checked against the requested workspace; conversation ownership helper requires current user and non-deleted conversation.
- `workspace_conversation_shares.py:115-209`: owner can inspect/share/unshare a conversation associated with the workspace. Sharing rejects non-workspace conversations, requires owner membership, and rejects an existing share with 409. These operations do not use the workspace lock pattern present in assistant sharing and project-member grant flows; concurrent duplicate share/unshare and membership removal were not directly tested.
- `workspace_conversation_shares.py:210-353`: workspace members can list up to 100 active shared conversations, read bounded detail and duplicate a shared conversation. Duplication copies message content/source metadata and summary into a new conversation owned by the requesting member, resets folder/project/assistant/parent linkage, and clears feedback/bookmark flags.
- Direct test-body evidence: `tests/test_workspace_conversation_comments.py:17-60` creates a workspace conversation share through the actual endpoint as setup, then adds a workspace member. It indirectly exercises the share-create path but does not assert the share response fields or conflict behavior. The same module's tests at 62-112 verify member list/create comments and notification fanout; 113-145 verify message targeting and reject a message ID from outside the conversation; 146-227 verify author update/delete and that another member cannot edit while workspace admin can delete; 228-239 verify non-member denial.
- **Correction after direct test-body inspection:** `tests/test_workspace_conversation_sharing.py` is a dedicated module. It directly covers owner share and owner get, member list/detail, non-member read denial, owner unshare, member duplicate, non-member duplicate denial, and bounded message/source metadata (`test_owner_can_share_and_member_can_read_workspace_conversation`, `test_non_member_cannot_read_shared_workspace_conversation`, `test_owner_can_unshare_workspace_conversation`, `test_member_can_duplicate_shared_workspace_conversation`, `test_non_member_cannot_duplicate_shared_workspace_conversation`, `test_workspace_shared_detail_bounds_messages_and_source_metadata`). The earlier statement that no dedicated test module existed was incorrect and is corrected. Remaining gaps are duplicate-share conflict assertions, concurrent share/unshare, and workspace membership revocation racing with read/duplicate.

### Workspace conversation comments

- `app/routers/workspace_conversation_comments.py:24-101`: every route requires current workspace membership and a currently shared, non-deleted conversation; comment IDs are scoped to that conversation. Serialization resolves author email and exposes only comment fields.
- `workspace_conversation_comments.py:102-199`: members list and create comments; optional message ID must belong to the same conversation. Comment is committed before notification fanout; notifications are created for other workspace members and queued for WebSocket delivery as background tasks.
- `workspace_conversation_comments.py:200-250`: author may edit/delete own comment; workspace owner/admin may edit/delete another member's comment; other members receive 403.
- **Failure semantics gap:** comment persistence commits before notification creation/fanout. Existing success-path test checks notifications, but no direct test was identified for partial notification creation failure or background WebSocket delivery failure. The product owner should decide whether notification delivery is best-effort (current apparent behavior) or requires a durable outbox/retry contract.

### Assistant-to-workspace sharing

- `app/routers/assistant_workspace_shares.py:20-79`: lookup is owner-scoped; membership is required for list operations. `_lock_owned_assistant` refreshes and locks the assistant row after workspace lock acquisition.
- `assistant_workspace_shares.py:80-212`: list returns up to 100 shared assistants and marks edit rights only for the owner. Share/unshare acquires workspace lock, rechecks membership and assistant ownership after lock, then creates/deletes the share row. Existing share conflicts return 409; missing unshare returns 404.
- Direct test-body evidence: `tests/test_assistant_workspace_shares.py:42-85` covers share/list/unshare and read-only member output; `86-121` covers use of a shared assistant in chat; `122-182` covers non-member denial and non-owner unshare denial; `183-259` coordinates assistant deletion while waiting for workspace lock and asserts both share and unshare reject stale assistant state. `tests/test_assistant_workspace_shares_access.py:9-54` covers external-user denial for list/share/unshare.
- This is stronger direct lifecycle/race coverage than the workspace-conversation share endpoints; do not generalize its locking guarantees to the latter.

### Remaining direct coverage questions

- Public share: password flow, limiter exhaustion/failure, and revoke-vs-read concurrency.
- Workspace conversation share: direct tests cover owner get/share/unshare, member list/detail/duplicate, non-member denials and bounded source metadata. Duplicate-share conflict, concurrent share/unshare and membership-revocation races remain untested.
- Comment notification fanout: persistence/failure semantics when notification creation or background delivery fails.
- Assistant share: the inspected tests cover stale assistant deletion after workspace-lock wait; they do not establish multi-worker DB-lock behavior across all supported database engines or membership revocation after the lock.

## Evaluation inventory — RAG, citations and specialist-agent quality

Reference remains A chat `68bd6b9e380bb1d963650da29583b00c8ee0e2e6`. This section separates implementation, fixtures, offline test assertions, and actual execution status. No A chat test suite or live/model evaluation was run during this A Core review.

### RAG retrieval benchmark — implementation and fixture

- `app/services/rag_evaluation.py:13-120`: deterministic cosine similarity rejects empty, dimension-mismatched, zero, non-finite and overflowed vectors; ranking rejects missing/duplicate document IDs and uses stable input-order tie breaking; metric calculation validates (k), unique ranked IDs and relevance grades 0/1/2, then calculates Recall@k, Precision@k, nDCG@k and reciprocal rank.
- `scripts/evaluate_rag_retrieval.py:42-138`: canonical dataset SHA-256 and schema/ID/label validation; offline summary reports case/document/domain/grade counts and explicitly states no live requests. The fixture is loaded locally.
- `evaluate_rag_retrieval.py:140-294`: validates the full dataset and top-k candidate-pool constraint before resolving provider identity or sending embedding requests; embeds document corpus in one service call and queries sequentially; emits dataset and embedding fingerprints, aggregate/by-domain metrics, per-case ranked documents and diagnostics for irrelevant top-1 and first relevant rank. This is embedding-ranking evaluation only, not final answer quality.
- `evaluate_rag_retrieval.py:295-354`: default and `--validate-only` modes are offline; live provider calls require explicit `--run-live`; output path is prevented from overwriting the fixture. Live execution can consume provider quota or incur cost and was not authorized or run in this review.
- Fixture `tests/fixtures/rag_retrieval_eval_cases.json`: 20 synthetic bilingual cases, 100 candidate documents across seven domains, with graded relevance and a critical-failure description per case. This is a small synthetic ranking corpus, not a representative user corpus.
- Direct test-body evidence in `tests/test_rag_eval_dataset.py`: fixture schema/IDs/labels/domain and Arabic coverage (46-110); vector validation/ranking/metrics (112-255); mocked deterministic evaluator behavior and fixture validation (256-398); invalid corpus/top-k rejected before provider calls and config checked before requests (399-462); default CLI no-provider behavior, explicit live opt-in and mutually exclusive modes (463-523); irrelevant top-1 diagnostics, stable dataset digest and fixture overwrite protection (524-594).
- No live embedding baseline exists in the inspected repository evidence. The fixture and mocked unit tests prove data/metric plumbing, not retrieval quality for a real embedding model or A chat users.

### RAG report comparison

- `scripts/compare_rag_reports.py:33-263`: validates report schema, finite/range-bounded metric values and metadata; classifies higher/lower-is-better metrics.
- `compare_rag_reports.py:292-361`: recalculates ranking metrics from each case's ordered document/relevance rows and rejects reports whose recorded metrics disagree with the rankings.
- `compare_rag_reports.py:362-579`: requires matching dataset digest, case count, top-k, domain/case identifiers, critical-failure guidance, candidate document IDs and relevance/title labels before comparison; reports macro, per-domain and per-case changes, including cases where an aggregate improvement hides a top-1 regression.
- Direct test-body evidence in `tests/test_compare_rag_reports.py:179-444`: improvement/regression classification; corpus/settings mismatch; malformed report and secret rejection; local CLI input/output behavior and overwrite protection; per-case regression visibility; inconsistent diagnostics/aggregates; missing case rows; substituted candidate documents; altered relevance labels; duplicate document IDs; cosine range/order consistency; and metric/top-k consistency.
- Comparison is deterministic over saved reports and does not call a provider. It is descriptive, not an automatic model-selection or deployment gate.

### Citation-ID consistency

- `app/services/citation_evaluation.py:16-60`: strips fenced and inline Markdown code examples before searching for app-style source IDs.
- `citation_evaluation.py:62-107`: counts `[S#]`, `[W#]`, `[D#]` references against available source IDs; reports unsupported IDs, citation precision and source coverage. It performs no model, network or database calls.
- Direct test-body evidence in `tests/test_citation_evaluation.py:8-112`: valid/unsupported IDs and repeated citations; no-citation vs unsupported-citation distinction; malformed/duplicate source metadata; empty answer; inline/fenced code exclusion; unclosed fenced-code handling.
- **Hard limitation:** ID consistency is not semantic entailment. No assertion proves that a cited source actually supports the adjacent claim, that the answer is factually correct, or that citation ranking is useful. No reference-answer semantic citation benchmark was identified.

### Specialist-agent evaluation rubric and fixture

- `docs/AI_SPECIALIST_EVALUATION.md:1-125`: proposed evaluation rubric covers technical correctness, completeness, evidence, teaching quality, executable output, safety, tool-use honesty and cross-domain consistency. It defines 0–4 scoring and proposed acceptance thresholds, explicitly not current results or an approved release gate.
- `tests/fixtures/ai_specialist_eval_cases.json`: 37 structured prompts (five each for networking, Linux, programming, cybersecurity, cloud and teaching; seven cross-domain), with level, task type, criteria, critical failures and expected evidence. Fixture description explicitly says it has not been run against a model and contains no generated answer scores.
- `tests/test_ai_specialist_eval_dataset.py:1-70`: structural integrity checks for required fields, unique IDs, domain coverage, minimum per-domain counts and cross-domain cases. These assertions validate the fixture only; they do not execute an agent or score model responses.
- **Not implemented/evidenced:** no model-response runner, adjudicated reference answers, independent scoring records, baseline model report, inter-rater agreement, or repeatability/confidence analysis was identified in this snapshot. The 0–4 rubric and thresholds are proposed, not owner-approved acceptance criteria.

### Evaluation status matrix

| Evaluation asset | Exists in source | Direct offline test evidence | Live/model execution evidenced here | What it can establish |
|---|---|---|---|---|
| RAG retrieval corpus | 20 cases / 100 synthetic candidates | Dataset validation and fixture assertions | No | Corpus structure and labels only |
| RAG metric engine/runner | Cosine ranking, Recall/Precision/nDCG/MRR, diagnostics | Mocked embeddings and deterministic metric assertions | No | Metric plumbing, not real retrieval quality |
| RAG report comparator | Corpus-aware comparison and per-case regression checks | Comparator unit-test bodies | No | Correct comparison of saved reports |
| Citation ID checker | Source-ID syntax and consistency | Citation unit-test bodies | No | ID consistency only, not semantic support |
| Specialist-agent rubric | Seven domains and 37 prompt cases | Fixture structure/coverage assertions | No | Evaluation dataset integrity only |
| Specialist-agent quality scores | No execution/scoring pipeline evidenced | None | No | No model-quality conclusion is available |

## Blocked — external owner/security triage

The following cannot be resolved from A Core documentation or read-only source inspection. They remain blocked pending explicit decisions from the A chat product/security/operations owners. They are not confirmed vulnerabilities.

| Item | Evidence and current uncertainty | Specific owner decision / validation required |
|---|---|---|
| Project-linked general attachment ACL | `files.py` general attachment routes use workspace membership helpers while project policy separately models ProjectMember and `projects.manage`. Tests do not cover a basic workspace member without either project grant. | Confirm whether project attachments must enforce project-level read/edit roles; specify allowed roles for list, download, upload, attach/detach, image indexing and delete; then add direct role-matrix regression tests. |
| Notification WebSocket revocation | HTTP dependency checks token version and persisted JTI/session; WebSocket handshake visibly checks JWT/user active state and receive loop does not revalidate. Gateway/connection-manager behavior is unknown. | Define whether revoked/expired sessions must be rejected at handshake and actively disconnected after revocation; identify the authoritative session signal and add handshake plus mid-connection tests. |
| Preview publish vs ACL revocation | Build rechecks ACL after builder I/O, then performs storage publication and registry insertion without a further visible ACL check. | Decide whether a final ACL check is required after storage I/O and before registration/URL return; define cleanup of newly published objects if authorization is lost; add a coordinated race test. |
| Preview publish vs project deletion | Project deletion enumerates current preview objects before acquiring the workspace lock; a concurrent build may publish/register after enumeration. | Define a serialized project/preview lifecycle (shared lock or equivalent), orphan cleanup/recovery semantics and a concurrency test covering delete/build overlap. |
| API-key revocation during provider wait | `/v1/chat` checks key at request authentication but does not visibly recheck before persisting after provider I/O. | Decide whether revocation blocks only new requests or also prevents completion/persistence of already-authorized requests; test the chosen contract. |
| Webhook encryption-key rotation | Webhook secret encryption derives from `JWT_SECRET_KEY`; round-trip tests exist, but no migration/versioned key rotation test was identified. | Operations owner must define a versioned encryption-key lifecycle and rotation/re-encryption/recovery procedure before rotating the JWT signing secret. |

Other unclosed test gaps remain engineering work rather than externally decidable findings: real multi-worker Redis quota concurrency; concurrent OAuth callback/refresh regression tests (source has state row locking and refresh CAS); scheduled-task retry idempotency, enqueue crash recovery and multi-worker due-slot tests; project-retention/upload races; project-memory viewer write denial; RAG stale/revoked scope cases; and agent-job user/workspace deletion or non-cooperative long-tool revocation behavior. Keep each open until a direct test or explicit product contract closes it.

## Additional route and concurrency audit — project lifecycle, previews and OAuth

Reference remains A chat commit `68bd6b9e380bb1d963650da29583b00c8ee0e2e6`. Static source and test-body inspection only; no A chat tests were executed and no A chat changes were made.

### Project import/export and project-membership routes

- `app/routers/projects.py:73-87` resolves a project only after workspace membership and `can_read_project`; `list_projects` filters non-managers to project owners or explicit ProjectMember rows, while effective `projects.manage` actors can list all workspace projects.
- `projects.py:169-276` import requires `projects.manage` before archive parsing and repeats the permission check after acquiring the user-row and workspace-row locks. It creates the project, ProjectFile rows and ProjectMemory rows in one DB transaction; case-insensitive conflict handling either returns 409 or generates a renamed project. The export route `projects.py:327-365` uses `_get_project`, reads only that project's ProjectFile and ProjectMemory rows, and builds a deterministic ZIP response.
- `projects.py:442-524` project-member addition checks manager permission, locks the workspace, expires/reloads project and actor membership, rechecks manager permission, then verifies the target is still a workspace member before inserting the ProjectMember row. This serializes grant creation against workspace-member removal. Role update/removal at `projects.py:526-598` use project-scoped member IDs and manager authorization but do not take the same workspace lock; concurrent role-change/removal versus another project action was not directly tested.
- Direct test-body evidence: `tests/test_project_archive.py:25-169, 171-213` covers canonical export/import round trip, traversal, checksum mismatch, undeclared archive entries, and fail/rename name-conflict behavior. `tests/test_projects.py` covers project CRUD, cross-workspace denial, assistant ownership/share selection, project-specific chat instruction scoping, validation results and preview-plan branches. The tests inspected do not provide a multi-worker race test for simultaneous project import/name conflict or project-member role revocation during an in-flight operation.
- No import/export authorization bypass was established in this source pass. The import permission is rechecked after locks; export uses the project read gate. Keep the project-linked general FileAttachment inconsistency recorded separately because those routes use different access helpers.

### Preview build and artifact lifecycle — two unverified TOCTOU windows

- `app/routers/projects.py:865-933`: preview build checks project read access, validates the project, snapshots ProjectFile content, releases the DB connection, and calls the isolated builder. After builder completion it expires ORM state and rechecks live project access before publication. It then calls `publish_preview_artifact` (storage I/O) and `register_preview_artifact` without another live project/role check.
- `app/services/project_preview_artifacts.py:1-20, 72-130, 132-230`: artifact publication validates ZIP paths, rejects symlinks and unsafe entries, applies file/size limits, writes under a project/artifact object prefix, and issues a short-lived HMAC bearer token bound to project, artifact and expiry. The serving route `projects.py:988-1031` validates that token and active DB artifact/file manifest; it does not authenticate the original user. This is an intentional bearer-preview model, but it makes publication timing relevant to revocation.
- **Potential access-revocation race:** if the actor's project membership/role is revoked after the post-builder check but while object publication is in progress, the route can still register an active artifact and return its bearer URL. Existing direct tests in `tests/test_project_preview_build_route.py` cover normal isolated-builder delegation and an outsider denied before builder invocation; no test revokes project access during the publication phase. This is a source-level TOCTOU hypothesis, not a confirmed exploit or deployed-behavior claim. Owner review should decide whether a final live ACL check is required after storage publication and before DB registration, with cleanup of newly written objects if authorization was lost.
- **Potential project-deletion cleanup race:** `projects.py:1034-1076` enumerates and deletes current preview objects before acquiring the workspace lock and reloading the project. A concurrent preview build can pass its ACL recheck, publish/register a new artifact after that initial enumeration, and then have its registry row removed by project cascade while its newly written objects were not included in the earlier cleanup pass. No direct test coordinates preview publication with project deletion. This is a storage-orphan race hypothesis; it needs a serialized lifecycle contract and a concurrency regression test, not a claim of confirmed orphaned production data.
- `project_preview_artifact_registry.py:24-73` commits supersession/expiry state before best-effort cleanup; cleanup errors in supersession/expiry are not persisted to a retry outbox. Explicit artifact delete returns an error and retains the registry row if cleanup fails. Project deletion aborts before DB deletion if cleanup reports errors, but the enumeration/cleanup currently precedes its workspace lock.
- Direct test-body evidence: `tests/test_project_preview_build_route.py:20-80, 82-110` covers builder delegation and pre-builder workspace isolation. `tests/test_project_preview_artifact_management.py` covers supersession, history, bearer URL serving, outsider denial for management routes, explicit deletion/token revocation and expiry cleanup. It does not cover project-role revocation during publish, project deletion racing with build/register, partial publish failure, or cleanup failure after supersession. These remain explicit gaps.

### OAuth connector state and refresh concurrency

- `app/services/oauth_service.py:152-202`: begin flow creates a random state, stores only its SHA-256 hash, encrypts the PKCE verifier, binds provider and redirect URI, and sets a TTL.
- `oauth_service.py:276-367`: callback selects the user/provider/state row with `FOR UPDATE`, rejects used/expired state, marks it used and commits before external token exchange/userinfo I/O. This makes the authorization state one-time even if the remote exchange subsequently fails; the user must restart the flow rather than replay the same state.
- `oauth_service.py:368-480`: refresh snapshots the connection identity and encrypted access/refresh token pair, releases the DB connection before provider I/O, then performs a conditional update matching both original encrypted tokens. If another refresh/update wins, it reloads and returns the newer row instead of overwriting it with a stale provider response.
- `app/routers/oauth.py:28-48, 82-120, 139-154`: connection operations are scoped to current user; callback requires authenticated current user; refresh and delete resolve the connection by both ID and owner.
- Direct test-body evidence in `tests/test_oauth.py:70-162, 164-192, 194-246, 249-284`: PKCE/state creation, encrypted token storage, successful token/identity persistence, state replay rejection, refresh-token rotation, and connection owner isolation are covered. No concurrent callback or concurrent refresh test was identified. The source has row-lock/CAS protections, so the remaining item is concurrency regression coverage rather than an asserted missing implementation.
- No live OAuth provider was contacted; all provider interactions in the inspected tests are mocked. Credentials and provider activation remain product-owned and outside A Core.

### Additional exact-head review status

The above is source-backed static analysis only. The final disposition section now maps all modules to reviewed scope, explicit product-only exclusion, or a classified gap. The preview lifecycle races remain external owner/security decisions and A chat test gaps; they do not require A Core to modify A chat. Independent review remains pending and is tracked separately from inventory completeness.

## Security observations — exact route paths, preconditions and evidence limits

These are source-review observations against A chat snapshot "68bd6b9e380bb1d963650da29583b00c8ee0e2e6". They are not confirmed vulnerabilities: no A chat tests were run, no exploit was executed, and A chat remains read-only.

### Project-linked general file attachments — project ACL appears bypassable on several general file routes

Policy comparator:
- "app/services/project_access.py:35-82": project access is owner OR workspace member with "projects.manage" OR explicit ProjectMember role; editing requires owner, editor or manager. A basic workspace member without a ProjectMember row and without "projects.manage" has no project role.
- "app/routers/files.py:179-206": _get_accessible_project only loads the project and verifies workspace membership; it does not call can_read_project or can_edit_project.
- "app/routers/files.py:208-229": _get_accessible_file checks uploader ownership for personal files and workspace membership for every workspace-scoped file; it does not branch on file.project_id.
- "app/routers/files.py:311-341": POST /files/upload accepts project_id through _get_accessible_project; after initial check it validates workspace membership. A workspace member without project membership can reach project-scoped upload path.
- "app/routers/files.py:691-719": GET /files?project_id=... uses _get_accessible_project and returns project attachment rows without project-level read check.
- "app/routers/files.py:861-889": GET /files/{file_id} download uses _get_accessible_file, so workspace membership is the visible shared-file gate.
- "app/routers/files.py:786-860": attach/detach use _get_accessible_file, verify conversation ownership and workspace/project ID match, but do not visibly enforce project membership/role. An owner-created conversation in the same project is the relevant path.
- "app/routers/files.py:996-1062": POST /files/{file_id}/index-image uses _get_accessible_file and quota checks but does not call _require_file_reindex_permission; by contrast POST /files/{file_id}/reindex at lines 892-995 does enforce can_edit_project for project-linked files. This inconsistency deserves owner review because image indexing invokes a provider and writes RAG index data.
- "app/routers/files.py:280-309" and "1063-1164": deletion response permits uploader or workspace owner/admin; actual delete uses _get_accessible_file and that can_delete value, not project-level can_manage_project. The intended workspace-admin override versus project-manager policy needs product-owner clarification.
- Direct test-body evidence in "tests/test_files.py": test_upload_file_to_project_and_list exercises project owner; test_project_file_requires_project_membership proves an outsider with no workspace membership gets 404; test_project_file_cannot_attach_to_different_project_conversation proves project-ID mismatch is rejected for the same owner. None covers a basic workspace member who lacks project membership and lacks projects.manage. "tests/test_project_files.py" covers a separate project-file CRUD model, not FileAttachment's general upload/download route.
- Preconditions for the potential mismatch: target project belongs to a workspace; caller is a current member of that workspace; caller has no ProjectMember row and no projects.manage permission; caller knows/obtains a project ID or attachment ID. This precondition was not exercised in tests. The possible impact is project attachment listing/download or unauthorized upload/index/attach operations through general file routes.
- Not verified: actual deployed behavior, production data exposure, whether product policy intentionally allows all workspace members to read attachments, and whether workspace-admin deletion is an intended override. Do not label this a confirmed exploit.

### Notification WebSocket session revocation

- "app/dependencies.py:28-72": HTTP authentication validates access token type, token version against User.token_version, nonempty JTI, and a matching unrevoked/unexpired UserSession row.
- "app/routers/notifications.py:65-102": WebSocket validates Origin, reads HttpOnly access_token cookie, decodes an access token and user ID, then checks only that the User exists and is_active before connecting. The receive loop waits for client text and does not revalidate token version or persisted session state.
- Potential preconditions: a client establishes a socket with a valid access JWT, then its session is revoked/token_version incremented (for example password change or logout-all) while the socket remains connected; alternatively a still-unexpired JWT whose persisted session is revoked is presented at handshake. The route does not visibly consult UserSession or token_version.
- Direct tests in "tests/test_notifications.py": invalid token is rejected; database session closes before waiting; notification delivery is exercised. No session JTI revocation, token_version mismatch, expired/revoked session at handshake, or mid-connection revocation test was identified.
- Not verified: whether an external gateway closes sockets on session revocation, whether connection manager independently checks session state, or whether the app intentionally treats an established socket as valid until disconnect. No runtime test or exploit validation performed.

Both observations remain A chat owner/security triage items. No A chat or governance files were changed.

## Final CORE-001 scope disposition — all route and service modules

**Reference pin:** A chat `68bd6b9e380bb1d963650da29583b00c8ee0e2e6`.  
**Purpose:** close the inventory boundary, not certify every product endpoint or transfer product ownership to A Core. “Reviewed” below means source/test-body inspection; it never means the referenced A chat tests were executed.

### Router disposition — all 28 route modules

| Router module | Disposition for CORE-001 | Evidence / remaining unreviewed endpoints and reason |
|---|---|---|
| `agent_jobs.py` | Reviewed, in scope | Job identity, workspace membership, checkpoints, pause/resume/cancel, worker authorization and revocation paths are documented above with direct test-body references. |
| `api_keys.py` | Reviewed, product boundary | Key lifecycle, owner scope, quotas, provider wait and persistence are documented above. In-flight revocation is an external product contract question. |
| `assistant_workspace_shares.py` | Reviewed, product boundary | Share/unshare locking, ownership, membership and race tests are documented above. |
| `conversations.py` | Reviewed, product-owned | Owner scope, trash/archive, import/export, project assignment locking and sharing separation are documented above. Conversation CRUD is not a reusable A Core service. |
| `files.py` | Reviewed, security-relevant product boundary | Upload, attachment access, leases, cleanup, retention and project-linked ACL discrepancy are documented above. File storage and ACL remain A chat-owned. |
| `memories.py` | Reviewed, product-owned | User-scoped CRUD and direct test mapping are documented above. No memory-store extraction is authorized. |
| `notifications.py` | Reviewed, security-relevant boundary | WebSocket origin/JWT/session behavior and missing revocation checks/tests are documented above; gateway/connection-manager semantics remain external. |
| `oauth.py` | Reviewed, product boundary | User ownership, callback state, refresh and token lifecycle are documented above; provider calls are mocked in tests and no live provider was contacted. |
| `project_files.py` | Reviewed, product-owned | Project/file scope and viewer/editor test evidence are documented above. |
| `project_memories.py` | Reviewed, product-owned | Project read versus edit policy and outsider tests are documented above; viewer write-denial is a known A chat test gap. |
| `projects.py` | Reviewed, security-relevant product boundary | Import/export, membership, validation, preview, delete, retention and preview lifecycle races are documented above. |
| `scheduled_tasks.py` | Reviewed, product-owned | Permission gates, run/retry, worker checks, uniqueness and missing concurrency/idempotency tests are documented above. |
| `shared_conversations.py` | Reviewed, product-owned | Token hashing, expiry, bounded public serialization, rate-limit source behavior and direct test gaps are documented above. |
| `webhooks.py` | Reviewed, product boundary | Owner-scoped CRUD, HMAC delivery, DNS pinning, retries/outbox and encryption-key lifecycle are documented above. |
| `workspace_conversation_comments.py` | Reviewed, product-owned | Membership/share checks, comment mutation rules and notification fanout failure semantics are documented above. |
| `workspace_conversation_shares.py` | Reviewed, product-owned | Source behavior and direct tests cover owner share/get/unshare, member list/detail/duplicate, non-member denial and bounded history/source metadata. Duplicate-share conflict and concurrent membership/share races remain open. |
| `assistants.py` | Partially reviewed; remaining product-only endpoints excluded | Assistant version locking, snapshot cleanup/restore interactions and file-link retention were reviewed where relevant. The full CRUD/analytics/public-link surface (`GET/POST/PATCH /assistants`, `GET/POST/rotate/DELETE /{id}/public`, `GET /{id}/analytics`, and the complete versions/files CRUD contract) is not a reusable cross-product capability. It remains A chat-owned UI/product configuration and is excluded from A Core extraction; no claim of a full endpoint security audit is made. |
| `chat.py` | Partially reviewed; ancillary product endpoints excluded | The AI inference, context assembly, file/RAG/memory/project context, agent/tool event and streaming paths are represented by the source/test map above. Ancillary conversation endpoints `POST /compare`, `GET /models`, message feedback/bookmark/delete, regenerate-stream and edit-stream are product-owned interaction semantics, not reusable A Core services; they are excluded from this inventory's implementation scope. Vision request behavior remains represented by provider/vision tests, not a separate full endpoint audit. |
| `users.py` | Partially reviewed; remaining identity/privacy endpoints excluded | Account deletion/retention and auth/session boundaries were reviewed. `GET /me`, `GET /me/export`, analytics-consent update, profile update and change-password are product identity/privacy workflows. They remain A chat-owned; no A Core identity or account-data store is proposed. |
| `workspace_members.py` | Boundary reviewed; detailed invitation/member CRUD excluded | Membership is a product ACL authority; invitation token hashing, acceptance, member removal and project-grant revocation are represented by the source/test evidence above. The complete failure/concurrency matrix for invitation email delivery, accept-versus-revoke and role-change/removal races is not established. These are A chat product gaps, not A Core-owned fixes. |
| `workspace_rbac.py` | Boundary reviewed; detailed role CRUD excluded | Permission vocabulary, delegation boundary and project access integration are documented. Detailed role create/update/delete/assignment route permutations and cross-workspace role-ID substitution are not fully proven by the inspected tests. A Core must consume a trusted scoped grant and must not reimplement this product ACL. |
| `workspaces.py` | Boundary reviewed; detailed workspace administration excluded | Membership and permission-gated settings/usage/audit surfaces are represented in the source/test map. Full route-by-route behavior for workspace create/rename/default model/daily limit/budget/usage CSV/audit export is not part of reusable A Core capability scope; workspace and quota ownership remain A chat product responsibilities. |
| `admin.py` | Explicitly excluded — product administration | Admin stats, daily/provider/model/cost/budget/feedback analytics, plan entitlement management, user/conversation administration and audit-log UI are product operations. Relevant admin gates and account-retention side effects are referenced elsewhere; this module is not a cross-product AI capability. |
| `billing.py` | Explicitly excluded — product billing | Plan/subscription/usage, checkout, cancellation and Stripe/PayPal webhook endpoints are payment and subscription operations. They remain A chat/operations-owned; no provider credentials, live checkout or webhook were used. |
| `folders.py` | Explicitly excluded — product organization | User/workspace conversation folder CRUD and ordering are UI organization metadata, not AI runtime, authorization grant, or reusable model-gateway capabilities. |
| `public_assistants.py` | Explicitly excluded — product sharing | Public assistant token lookup and duplication are product-level sharing/onboarding flows. They are not a shared A Core identity or execution interface. |
| `saved_prompts.py` | Explicitly excluded — product content management | User-owned prompt CRUD and version restore are product UI/content features. Prompt-context sanitization used by AI execution is reviewed separately in `prompt_context.py`. |
| `tags.py` | Explicitly excluded — product organization | User-owned conversation tag CRUD is organizational metadata and does not provide a reusable AI capability. |

`routers/__init__.py` is a package initializer, not an endpoint module. Route registration is separately evidenced at `app/main.py:184-214`.

### Service disposition — all 47 implementation modules

| Service module(s) | Disposition | Evidence / reason |
|---|---|---|
| `agent_runtime.py`, `ai_agent.py` | Reviewed, in scope | Runtime budgets, tool lifecycle, DB release before I/O, MCP gate, OpenAI-compatible provider constraint and agent entry point. Direct route/agent tests include `test_agent.py`, `test_agent_runtime.py`, `test_agent_jobs.py`. |
| `ai_providers/base.py`, `anthropic_provider.py`, `factory.py`, `gemini_provider.py`, `instructions.py`, `openai_provider.py`, `ai_service.py` | Reviewed, in scope as product-owned provider implementation | Provider contract, allowlisted model selection, adapters, system prompt placement, retry/fallback, streaming timeouts and cancellation are mapped to `test_ai_providers.py`, `test_ai_failover.py`, `test_stream_cancellation.py` and `test_vision.py`. Credentials and live provider configuration remain A chat-owned; A Core remains mock-only. |
| `api_versioning.py` | Reviewed, product API boundary | Static v1 metadata/header is covered by `test_api_keys.py`; no deprecation/consumer compatibility matrix was found. This public API contract remains A chat-owned. |
| `citation_evaluation.py`, `rag_evaluation.py`, `rag.py` | Reviewed, in scope as evaluation/retrieval evidence | Metric and report validation, source-ID consistency and retrieval authorization/metrics are documented above. No live embedding/model evaluation or semantic citation entailment benchmark was run. |
| `embeddings.py`, `image_rag.py` | Reviewed, product-owned capability boundary | Embedding identity, index replacement, image retrieval and scope are mapped to the RAG/index/vision tests. No parallel vector store is authorized. |
| `file_read_leases.py`, `file_text_extractor.py`, `storage.py`, `storage_cleanup_outbox.py`, `upload_cleanup_intents.py`, `upload_leases.py` | Reviewed, product-owned storage boundary | Read leases, bounded extraction, storage abstraction, transactional cleanup, retry/dead-letter, lease fencing and upload cleanup are mapped to their direct test modules. A Core must not create a second file store. |
| `mcp_client.py`, `mcp_ssrf_transport.py` | Reviewed, security boundary | Admin-only configured MCP, SSRF/DNS pinning and peer validation are mapped to `test_mcp_client.py` and `test_mcp_ssrf_transport.py`. No live MCP connection is authorized. |
| `oauth_service.py` | Reviewed, product identity boundary | Hashed one-time state, PKCE verifier encryption, callback locking and refresh compare-and-swap are documented above; concurrent callback/refresh tests remain a product test gap. |
| `project_access.py`, `workspace_rbac.py` | Reviewed, product ACL boundary | Project role resolution, owner/member/manager rules and workspace permission delegation are documented. A Core must consume rather than duplicate these decisions. |
| `project_file_retention.py` | Reviewed, product data-lifecycle boundary | Ordered locks, attachment privatization, assistant snapshot invalidation and route/test evidence are documented above. Remaining race cases are classified below. |
| `project_preview_artifact_registry.py`, `project_preview_artifacts.py`, `project_preview_builder.py` | Reviewed for boundary/risk; excluded from reusable A Core execution | ZIP validation, builder isolation, bearer-token artifact access, registry cleanup and project-delete/build TOCTOU observations are documented. Preview execution and storage are product-specific; the unverified races remain A chat owner/security decisions. |
| `project_archive.py` | Reviewed, product-only | Canonical ZIP export/import, path traversal/checksum/undeclared-entry validation and conflict handling are covered by `test_project_archive.py`. Project archive format is not an A Core runtime capability. |
| `prompt_context.py`, `tool_security.py` | Reviewed, in scope as security controls | Unicode/format-control obfuscation, app-owned context delimiter neutralization, tool schema limits and untrusted output handling are mapped to `test_prompt_context.py`, `test_tool_registry.py` and `test_agent_runtime.py`. Pattern matching is not a complete prompt-injection defense. |
| `services/tools/calculator.py`, `code_execution.py`, `data_analysis.py`, `registry.py`, `web_search.py` | Reviewed, product-owned tool capability boundary | Built-in tool registry, schemas, allowlist, bounded outputs and tool tests are documented. Tool execution remains A chat-owned and must not be duplicated or exposed from A Core without delegated authorization. |
| `webhook_service.py` | Reviewed, product integration boundary | URL validation, DNS pinning, HMAC, bounded retries and delivery outbox are documented; encryption-key rotation remains an operations-owner decision. |
| `ai_cost.py` | Reviewed at boundary level; excluded from A Core pricing ownership | Pricing is loaded from product configuration and unknown prices return no estimate rather than inventing a price. Admin cost/budget tests cover configured and unknown pricing. Pricing catalog, billing and budget authority remain product-owned. |
| `storage_profiles.py` | Reviewed at boundary level; excluded from A Core storage ownership | Immutable storage identity excludes URL credentials and stores a deterministic hash; `test_storage_profiles.py` covers safe endpoint parsing, secret omission and PostgreSQL concurrent convergence. A Core must not copy this product storage-profile registry. |
| `email_service.py` | Explicitly excluded — product notification delivery | Verification, password reset, welcome, subscription and workspace-invitation email templates/delivery are product workflows. No cross-product email service contract is approved. |
| `payment_providers/base.py`, `payment_providers/factory.py`, `payment_providers/paypal_provider.py`, `payment_providers/stripe_provider.py` | Explicitly excluded — product payment integration | Checkout, cancellation and payment-webhook verification belong to billing. `test_billing.py` exercises mocked checkout/webhook flows; no live payment provider or credential was used. |
| `posthog_analytics.py` | Explicitly excluded — product telemetry | Analytics consent and event capture are product telemetry/retention decisions. Existing observability/audit evidence is mapped separately; A Core has no approved shared telemetry export contract. |

The four package initializers (`services/__init__.py`, `services/ai_providers/__init__.py`, `services/payment_providers/__init__.py`, `services/tools/__init__.py`) contain package wiring only and are excluded as non-behavioral modules. Together, the table assigns every implementation module in the 47-module snapshot; no service is left silently unclassified.

### Remaining gaps classified by ownership

| Class | Remaining item | Why it remains open / owner |
|---|---|---|
| **A — documented A chat product/test gap** | Project/workspace-scoped upload racing project deletion; additional assistant snapshot mutation/fallback permutations; preview partial publish/cleanup failure and delete/build interleaving; concurrent OAuth callback/refresh; API-key in-flight revocation test; multi-worker Redis quota and scheduled-task retry/due-slot/enqueue crash tests; project-memory viewer write denial; stale/revoked RAG scope cases; non-cooperative agent-job revocation/deletion; public-share password/rate-limit/revoke-vs-read; workspace-share route/concurrency tests; comment notification partial failure; invitation accept/revoke/email partial failure; API-version compatibility; billing webhook replay/checkout concurrency; prompt-injection grammar boundary tests. | These are source/test-body gaps in the pinned A chat snapshot, not missing A Core implementation. A chat product/engineering owners own any fixes or new tests. The current inventory records them; it does not authorize modifying A chat. |
| **B — A Core evidence/implementation gate** | No authenticated service ingress or cryptographically verified scoped grant; no cross-product identity/key lifecycle/replay/revocation contract; no per-agent/per-run delegated authorization; no approved human-approval or shared audit contract; no live RAG/model/specialist quality scores or semantic citation entailment evaluation. | These are not implemented/approved A Core capabilities. They remain CORE-004/CORE-006 or owner-requirement gates. Do not claim they exist or substitute product JWTs, offline fixtures or the synthetic cross-runtime benchmark. |
| **C — blocked external owner/security decision** | Project-linked general attachment ACL; notification WebSocket session revocation semantics; preview lifecycle serialization (publish-vs-ACL and delete-vs-build); API-key in-flight revocation semantics; webhook encryption-key rotation/recovery. | A chat product/security/operations owners must answer the specific questions in the external triage table above. Evidence is source inspection only; none is labelled a confirmed vulnerability. Preview's two race windows are one owner decision area with two required concurrency cases. |

### CORE-001 completion and independent review

- All 28 router modules and all 47 service implementation modules in the pinned tree now have an explicit disposition: reviewed for relevant capability/security boundaries, partially reviewed with remaining product-only endpoints named, or excluded with an ownership/scope reason.
- All remaining gaps are classified as A (A chat product/test), B (A Core implementation/evidence gate), or C (external owner/security decision). No gap is closed merely because a neighboring test exists.
- This completes the **source inventory and scope-disposition work** for CORE-001 at the pinned snapshot. It does not mean A chat tests passed, product gaps were fixed, external owner decisions were received, or A Core production capabilities were enabled.
- Governance state is not changed by this PR. Independent review remains pending and must be recorded separately from this assistant-led self-review.
- A chat and governance remain read-only. This PR remains documentation-only, Draft, and unmerged pending the user's explicit authorization for any status transition or merge.

