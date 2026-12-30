---
type: procedure
products: [rhoai, ocp]
versions: [rhoai-3.5, ocp-4.19]
sources:
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L71-94
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L200-227
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L344-364
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L1153-1185
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L1186-1211
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L1212-1233
verified: 2026-08-30
confidence: documented
---

# Configuring a gen AI playground

Technology Preview. A playground is created per project and shared by everyone
with access to it. See [[gen-ai-playground]] for what it provisions.

## Cluster prerequisites (administrator)

(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L71-94)

- OpenShift 4.19 or later with RHOAI installed.
- `spec.dashboardConfig.genAiStudio: true` on `OdhDashboardConfig`.
- OGX Operator `managementState: Managed` in the [[datasciencecluster]] — see
  [[ogx-server]].
- Users in `rhods-users` / `rhods-admins` if RHOAI groups are used — see
  [[managing-rhoai-user-groups]].
- MCP servers configured cluster-side, if the MCP tab is wanted.

## User prerequisites

- Logged in to RHOAI, member of the right group.
- A project — [[creating-a-rhoai-project]].
- A connection added to the project.
- A model deployed, `Running`, and **added as an AI asset endpoint**. This is a
  checkbox at deploy time; a model deployed without it never appears in the
  playground. See [[enabling-model-serving-platform]].
- For tracing: the administrator has enabled the platform observability stack
  and the `genAiTracing` flag — [[enabling-playground-tracing]].

Check the model actually meets the requirements for what you intend to test —
[[playground-model-requirements]]. Tool calling and vision both need deployment
changes that cannot be made from the playground.

## Create

(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L200-227)

Either route works:

- **Gen AI studio → Playground**, select the project, **Create playground**.
- **Gen AI studio → AI asset endpoints**, select the project, **Models** tab,
  find the model, **Add to playground**.

Then:

1. Select the models for this instance. For each, set **Type** to **Inference**
   or **Embedding**. An embedding model is what RAG needs — select one now if
   you intend to use [[using-rag-in-the-playground]].
2. Optional: toggle **Enable tracing** in the dialog footer. Only visible when
   the observability stack and `genAiTracing` are configured. Tracing is
   per-session and opt-in.
3. **Create**, and wait for the interface to load.

### Verification

- Chat area plus a **Configure** panel on the left.
- **Model** tab shows the selected model; the chat header **Model** list names
  it.
- **Guardrails** tab present if an administrator enabled guardrails.
- With tracing on, inline performance metrics appear beneath each assistant
  response after the first message.

## Send a first prompt

(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L344-364)

1. **Gen AI studio → Playground**.
2. Pick the model from the chat header **Model** list.
3. Adjust temperature, streaming, system instructions. Temperature runs 0–2:
   near 0 deterministic and factual, ~0.7 a balanced default, near 1 more
   creative, above 1 typically incoherent.
   (raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L310-343)
4. Type a query and **Send**. The **Send** button becomes **Stop** while the
   model responds.
5. **New Chat** clears history and keeps the configuration.

## Compare two models

**Compare** in the configuration panel splits the view and copies your
configuration to both panels. It **clears the current chat history and cannot be
undone** — finish anything you care about first.
(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L344-364)

Multi-model comparison is Technology Preview. In compare mode, image upload
needs *every* compared model to have the vision capability or it is disabled for
all of them; document upload is always available; audio uses the primary model's
ASR settings. Remove a model with the **X** on its panel.

## Export as Python

The **View code** button produces a Python template reflecting the current
configuration — model, parameters, MCP tools, RAG files, and vision or audio
transcription code when those are in play.
(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L1153-1185)

**It is a template, not a runnable script.** It is a starting point for a
notebook or IDE, not something to paste and execute.

Configure everything you want captured *before* clicking it: the model and its
parameters, files or a vector store in **Knowledge**, authorized servers in
**MCP**, an uploaded image, an ASR model in **Model**. Then **View code** →
**Copy code**.

Verify the pasted template names the right model, MCP tools and RAG files.

## Update

(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L1186-1211)

Action menu (⋮) in the upper right → **Update configuration** → select or clear
models → **Update**.

The vector store and previously uploaded embeddings **survive** a configuration
update, including a model change. You do not re-upload documents after swapping
models.

Use this to re-register a model that was stopped and restarted.

## Delete

Action menu (⋮) → **Delete playground** → confirm.
(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L1212-1233)

This deletes the playground **for every user in the project**, and removes all
auto-provisioned pgvector resources including the persistent volume holding your
document embeddings. That data cannot be recovered.

Verification: models on the **AI asset endpoints** page show **Add to
playground** again instead of **Try in playground**.

## Failure

See [[troubleshooting-the-genai-playground]].

## See also

- [[gen-ai-playground]]
- [[playground-model-requirements]]
- [[using-rag-in-the-playground]]
- [[configuring-playground-custom-endpoints]]
- [[saving-playground-prompts-and-agents]]
