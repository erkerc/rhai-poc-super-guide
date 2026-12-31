---
type: error
products: [rhoai]
versions: [rhoai-3.5, rhoai-3.6]
sources:
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L1244-1342
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L95-170
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L530-574
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L894-935
  - raw/rhoai/3.5/release-notes.md#L1553-1558
verified: 2026-12-31
confidence: documented
---

# Troubleshooting the gen AI playground

Keyed by what you see. Most of these are deployment-side configuration
surfacing as playground behaviour with no error text — see
[[playground-model-requirements]] for the underlying mechanisms.

## The model thinks indefinitely

**Symptom.** A thinking indicator after sending, and no response ever arrives.

**Cause.** Usually the query or accumulated context exceeds the model's
configured maximum context length.
(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L1244-1342)

**Diagnose.** Applications menu → **OpenShift Console** → your project
namespace, then the logs of two pods:

```bash
oc logs -n <project_namespace> lsd-genai-playground-<pod_id>
oc logs -n <project_namespace> <model_name>-predictor-<pod_id>
```

Look for context-length limit errors or OOM.

**Fix.** Shorten the conversation (**New Chat**) or raise `--max-model-len` on
the runtime — [[customizing-model-serving-runtime-parameters]].

## The model answers from training data, ignoring RAG

**Symptom.** Documents uploaded, model answers as if they do not exist.

**Cause.** The model is not invoking its search tool.

**Fix.** In the **Prompt** tab, force it:

- "You MUST use the `file_search` tool to obtain updated information."
- "Always search the knowledge base before answering questions about company
  policies."

The RAG chapter names the tool `knowledge_search` and the troubleshooting
chapter names it `file_search`. Both appear in RHOAI 3.5 documentation; try the
other name if one has no effect.
(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L530-574)

If neither works, the model probably cannot call tools at all — next entry.

This is a tracked known issue, not only a prompting matter: the default system
prompt does not reliably trigger knowledge-search tool calling for some models
(reported against `Qwen/Qwen3-14B-AWQ`), so retrieval is skipped and the answer
comes back confidently wrong rather than empty. Editing the system prompt is
the documented workaround.
(RHOAIENG-57427, raw/rhoai/3.5/release-notes.md#L1553-1558)

If the vector store itself is the problem — an external pgvector that was never
enabled, or auto-provisioned `genai-pgvector-*` resources that were edited or
deleted — that is [[ogx-server-runtime-errors]], not a prompting issue.

## The MCP tab is empty or missing

**Symptom.** No **MCP** tab in the settings panel, or an empty one.

**Cause.** MCP servers are configured at the **cluster** level by an
administrator, not per project. Nothing configured means nothing to show.

**Fix.** Ask the administrator to configure the required MCP servers. This is a
cluster-side task, not something a project user can resolve.

Note the raw RHOAI 3.5 playground guide does not contain the *Configuring Model
Context Protocol servers* section it repeatedly links to, nor its Chapter 14 —
the ConfigMap format the dashboard reads is not captured in `raw/`. Recorded as
a documentation gap. On 3.5.4 and 3.6.0, the dashboard read one JSON object per data key in `redhat-ods-applications/gen-ai-aa-mcp-servers`. The tested list is at the end of `guide/manifests/07-mcp-server.yaml`.

## Stateless MCP server (e.g., RHOKP) fails Playground status check with `HTTP 405`

**Symptom.** Server appears in the Playground **MCP** tab (from
`redhat-ods-applications/gen-ai-aa-mcp-servers`), but connecting/checking
status hangs ~20 seconds and fails.

**Diagnose.** Check `gen-ai-ui` logs in `redhat-ods-applications`:

```text
Failed to create MCP session for status check
error="failed to connect to MCP server: standalone SSE request failed (session ID: ): connection failed after 5 attempts: Get \"https://<host>/mcp\": HTTP 405: Method Not Allowed"
```

**Cause (tested 2026-12-28 against [[red-hat-offline-knowledge-portal]]).**
`gen-ai-ui`'s Go Streamable HTTP MCP client sends `POST /mcp` (`initialize` →
`200`), then unconditionally attempts a standalone SSE `GET /mcp`. Stateless
Streamable HTTP servers such as RHOKP (`mimcp`, `allow: POST`) return `405
Method Not Allowed` to `GET /mcp` and `DELETE /mcp`. Earlier `gen-ai-ui` builds
ignored the `405` and proceeded straight to `POST /mcp` (`tools/list` → `200`),
but the upgraded `gen-ai-ui` Go MCP SDK treats `405` on standalone `GET /mcp`
as fatal, retries 5 times, and aborts without calling `tools/list`. Neither
switching to plain HTTP nor setting `"transport": "sse"` works around it
(RHOKP does not implement `GET /mcp` or legacy `GET /sse`). (Also note: use
`"transport": "streamable-http"` rather than `"http"` in
`gen-ai-aa-mcp-servers` to avoid the invalid-transport fallback warning.)

**Workaround.** Place a lightweight reverse proxy in front of the stateless MCP
server that forwards `POST /mcp` unchanged, holds `GET /mcp` open with `200`
`Content-Type: text/event-stream`, and answers `DELETE /mcp` with `204` — or
register the server behind the RHCL [[mcp-gateway]], which handles standalone
SSE connections on the gateway side.

## The model fails to call MCP tools

**Symptom.** The model tries to use a tool and fails, or emits raw `<tool_call>`
XML tags.

**Causes.** The model does not support tool calling; the vLLM runtime arguments
are missing or wrong; or the reasoning parser is unavailable in that vLLM
version.

**Fix.**

1. Check the model card on Hugging Face for tool-calling support.
2. In the deployment's **Custom Runtime Arguments**, confirm all three:
   `--enable-auto-tool-choice`, `--tool-call-parser`, `--chat-template`. The
   parser and template are per model family. Use the absolute path
   `/opt/app-root/template/` — a relative path fails deployment outright.
3. For persistent reasoning tags, add `/no_think` to the prompt as a vLLM
   model-level directive.

See [[playground-model-requirements]] and
[[customizing-model-serving-runtime-parameters]].

## Image uploads but the model errors or returns nothing

**Symptom.** Upload succeeds; analysis fails or comes back empty.

**Fix.**

1. Confirm the model card claims vision support.
2. Check runtime arguments — vision models typically need
   `--trust-remote-code` and `--limit-mm-per-prompt`.
3. Check the model serving pod logs.

Distinguish this from the upload control being **absent**, which is the missing
`opendatahub.io/model-capabilities` annotation and a different problem.

## Audio transcription fails

**Symptom.** Upload completes, an error alert instead of "Transcription
complete".

**Read the message:**

| Message | Means |
|---|---|
| "No speech detected" | the file is silence — try another recording |
| "Transcription timed out" | shorter file, or check ASR pod health |
| "Audio transcription failed" | model status, authentication, network |

Also confirm the ASR model is namespace-deployed or a custom endpoint — MaaS
models cannot serve as ASR endpoints. See
[[using-multimodal-input-in-the-playground]].

## Global prompts do not appear

**Symptom.** Administrator configured the global prompt registry namespace; no
global prompts in the browser.

**Cause.** The dashboard polls configuration every 30 seconds; changes take up
to 60 to propagate.

**Fix.** Wait 60 seconds, then:

```bash
oc get rolebindings -n <namespace> | grep mlflow-view
```

Missing means no MLflow server is running in the target namespace — the MLflow
Operator only creates RBAC bindings when an active server is present.

## Save fails with permission denied

**Symptom.** **Save** on a modified prompt returns "Permission denied".

**Cause.** Write access to the prompt's namespace was revoked after you loaded
it.

**Fix.** **Save As**, into your own project namespace. See
[[saving-playground-prompts-and-agents]].

## View trace button missing

**Symptom.** Tracing enabled, but no **View trace** on responses.
(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L894-935)

**Diagnose, in order.**

1. The `data-science-collector-collector` pod must be `Running` in the
   monitoring namespace.
2. The MLflow Operator component must be enabled with an instance running in
   the project namespace.
3. If the link opens and MLflow errors, trace data may not be stored yet.

See [[enabling-playground-tracing]] and [[enabling-observability-stack]].

## Playground failed after an upgrade

**Symptom.** A playground carried across an upgrade is in a failed state.

**Cause.** It used the inline Milvus vector store, replaced by pgvector.

**Fix.** No migration exists. Delete the playground, create a new one, re-upload
the documents. Vectors in inline Milvus are not migrated.
(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L530-574)

See [[rhoai-3.5-changes-from-3.4]].

## The model calls tools, then never answers (3.6)

**Symptom.** The first answers are fine. Later, a chat with tools shows the tool
calls and then waits.

**Cause.** The model repeats one word until the context is full. In our case it
was prefix caching together with a draft model:
[[prefix-caching-with-hybrid-models]].

**Diagnose.** The vLLM log shows one running request and a draft acceptance rate
of exactly `0.0%`.

## An MCP server is missing from the list (3.6)

**Symptom.** The ConfigMap `gen-ai-aa-mcp-servers` has the server, but the **MCP**
tab doesn't show it. The `gen-ai` container logs `standalone SSE request failed`
and `HTTP 405`.

**Cause.** The 3.6 Playground opens a `GET` stream on the MCP address. It leaves
out a server that answers 405, although the MCP specification allows that answer.

**Fix.** Answer `GET` with an open `text/event-stream`. `server.py` in
`guide/manifests/07-mcp-server.yaml` shows how.

## "Create your playground" appears, but one exists (3.6)

A direct link can open the page before it knows the project. Choose the project
again. Don't create a second playground.

## A model is missing from the playground selector

**Symptom.** The model is `Running` but not selectable.

**Cause.** It was deployed without the **Add as AI asset endpoint** checkbox.
(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L177-199)

**Fix.** Redeploy or edit the deployment so it is registered as an AI asset
endpoint, or create a custom endpoint pointing at it —
[[configuring-playground-custom-endpoints]].

## See also

- [[gen-ai-playground]]
- [[playground-model-requirements]]
- [[configuring-a-genai-playground]]
- [[troubleshooting-mcp-gateway-registration]]
- [[ogx-server-runtime-errors]]
- [[rhoai-dashboard-feature-missing]]
- A model deployment fails, never becomes Ready, or does not appear
