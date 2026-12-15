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

## Validation record

- Source paths and test paths were checked against A chat main at the exact reference commit above.
- This is a documentation-only A Core change. No A chat test suite was run; test names above are evidence of existing test coverage locations, not claims that those tests passed in this session.
- No A chat or governance repository files, workflows, settings, credentials, or branches were modified.
- Before this inventory is treated as complete, extend it to cover the remaining CORE-001 domains (provider/model catalog, auth/session boundaries, project/workspace ACL and sharing, storage lifecycle, observability/audit, and deployment/runtime assumptions) and record their source/test evidence.
