---
type: component
products: [rhoai, ocp]
versions: [rhoai-3.5, ocp-4.19]
sources:
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L33-70
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L71-94
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L177-199
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L713-752
verified: 2026-08-30
confidence: documented
---

# Gen AI playground

Technology Preview in RHOAI 3.5.
(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L33-70)

An interactive chat environment inside the RHOAI dashboard for prototyping and
evaluating foundation models, custom models and MCP servers before any of it
goes into an application. Reached at **Gen AI studio → Playground**. A playground
instance is **scoped to one project** and shared by every user with access to
that project.
(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L33-70, raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L1212-1233)

## The Configure panel

Everything the playground does is one of five tabs:
(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L33-70)

| Tab | For |
|---|---|
| **Model** | model selection, temperature, streaming; optional ASR transcription model |
| **Prompt** | write, save and load system instructions — [[saving-playground-prompts-and-agents]] |
| **Knowledge** | upload files for RAG, or pick an external vector store — [[using-rag-in-the-playground]] |
| **MCP** | connect to MCP servers and authorize their tools |
| **Guardrails** | input/output safety filtering, if an admin enabled it — [[configuring-playground-guardrails]], backed by a [[nemo-guardrails]] CR |

The **Guardrails** tab only appears when the cluster-level flag is on, and the
**MCP** tab is empty until an administrator has configured MCP servers at the
cluster level. An empty MCP tab is a cluster configuration state, not a bug.
(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L1244-1342)

## What persists and what does not

Chat history is **lost** on browser refresh or session end. Three things survive,
by three different mechanisms:
(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L33-70)

- **Prompts** — stored in MLflow, project-scoped.
- **Agents** — the whole configuration (model, parameters, prompt reference, RAG
  sources, MCP connections) saved as a Kubernetes resource in the project
  namespace. Developer Preview.
- **Document embeddings** — in the auto-provisioned pgvector PVC, below.

Guardrail settings and credential values are in none of them.

## What creating a playground provisions

RHOAI stands up a pgvector-enabled PostgreSQL instance for RAG the moment you
create the playground. All of it is named with the prefix `genai-pgvector-` and
labelled `gen-ai.opendatahub.io/pgvector`.
(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L713-752)

| Kind | Name | Notes |
|---|---|---|
| Secret | `genai-pgvector-credentials` | auto-generated db name, user, password, host |
| ConfigMap | `genai-pgvector-init` | init scripts, incl. enabling the pgvector extension |
| PersistentVolumeClaim | `genai-pgvector-storage` | 5 GiB; embeddings survive pod restarts |
| Deployment | `genai-pgvector` | PostgreSQL 16, `registry.redhat.io/rhel9/postgresql-16` |
| Service | `genai-pgvector` | port 5432, namespace-local |
| NetworkPolicy | `genai-pgvector` | restricts access to the same namespace |

**These are managed by the Gen AI Studio service directly, not by an operator.**
Nothing reconciles them: delete or edit one by hand and the only recovery is to
delete and re-create the playground. The docs themselves advise confirming the
exact names against your environment before scripting against them.

Lifecycle: created with the playground; **preserved when you change the model**,
so you do not re-upload documents after reconfiguring; destroyed with the
playground, PVC included. An external PostgreSQL you supplied is untouched.

The auto-provisioned instance is explicitly for development and experimentation.
For anything shared or production-shaped, use
[[configuring-external-vector-stores-for-the-playground]].

## Upgrade hazard

A playground carried across an upgrade from a release that used the inline
Milvus vector store **enters a failed state**. There is no migration: delete the
playground, create a new one, re-upload the documents.
(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L530-574)

See [[rhoai-3.5-changes-from-3.4]].

## AI asset endpoints

The sibling page, **Gen AI studio → AI asset endpoints**, is the inventory the
playground draws from. It lists, scoped to the selected project:
(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L177-199)

- **Models** — models deployed in the namespace that were marked *Add as AI asset
  endpoint* at deploy time; custom endpoints from other namespaces or external
  providers; and MaaS models via [[models-as-a-service]].
- **MCP Server** — every MCP server configured cluster-wide in a config map.

A model deployed without the *Add as AI asset endpoint* checkbox does not appear
in the playground. That is the usual reason a running model is missing from the
selector.

## Cluster prerequisites

(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L71-94)

- OCP 4.19 or later, RHOAI installed.
- `spec.dashboardConfig.genAiStudio: true` on `OdhDashboardConfig`.
- The OGX Operator `managementState: Managed` in the [[datasciencecluster]] —
  see [[ogx-server]].
- Users in `rhods-users` / `rhods-admins` if RHOAI groups are in use.
- MCP servers configured cluster-side, for the MCP tab.

## See also

- [[configuring-a-genai-playground]]
- [[nemo-guardrails]]
- [[playground-model-requirements]]
- [[troubleshooting-the-genai-playground]]
- [[ogx-server]]
- [[mcp-in-rhoai-overview]]
