---
type: concept
products: [rhoai]
versions: [rhoai-3.5]
sources:
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L95-170
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L365-408
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L1244-1342
verified: 2026-08-30
confidence: documented
---

# Playground model and runtime requirements

A model that serves inference fine can still fail silently in the playground.
RAG, MCP tool calling and multimodal input each need something the deployment
must opt into, and when it is missing there is usually **no clear error** — the
model just does not search, or does not call the tool.
(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L95-170)

Two independent mechanisms are at work: **runtime arguments** (what the model
server can do) and **capability annotations** (what the dashboard will offer).

## Tool calling — runtime arguments

MCP tools and RAG's `knowledge_search` are both tool calls, so both depend on
vLLM tool calling being switched on in the ServingRuntime. Use the latest vLLM
version shipped with RHOAI. The arguments, non-exhaustive:

```
--enable-auto-tool-choice
--tool-call-parser=<parser>
--chat-template=/opt/app-root/template/<template_file>.jinja
```

The parser and template are **per model family** — Llama, Mistral, Qwen and so
on each want different ones; vLLM's tool-calling documentation carries the
matrix.

**Use the absolute path `/opt/app-root/template/`.** A relative path such as
`examples/` causes model deployment to fail outright. That one at least fails
loudly.

Worked example the docs give for `Qwen/Qwen3-14B-AWQ`, on the vLLM NVIDIA GPU
ServingRuntime for KServe with an A10G (24 GB):

```
--dtype=auto
--max-model-len=32768
--enable-auto-tool-choice
--tool-call-parser=hermes
--reasoning-parser=qwen3
--gpu-memory-utilization=0.90
```

See [[customizing-model-serving-runtime-parameters]] for where these go.

## Capabilities — the annotation

The playground reads `opendatahub.io/model-capabilities` from the
`InferenceService` or `LLMInferenceService`. It is a JSON array of strings, and
it is what decides whether the upload controls appear at all:
(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L365-408)

```yaml
metadata:
  annotations:
    opendatahub.io/model-capabilities: '["vision"]'
```

| Value | Enables |
|---|---|
| `vision` | image upload controls |
| `audio-transcription` | audio upload; makes the model selectable as the transcription model |

Missing annotation means text-only, controls hidden, no warning.

**The model catalog's task type does not set this.** A model listed as
`image-text-to-text` in the catalog still needs the annotation applied
separately to the deployed resource. This trips people up constantly: the
catalog says the model is multimodal, the playground disagrees, and both are
telling the truth about different objects.

For a custom endpoint created through the UI, the capability picker in the
creation dialog sets this instead — see
[[configuring-playground-custom-endpoints]].

## ASR is a second deployment

Audio transcription is not a capability of the chat model. It needs a separate
Automatic Speech Recognition model (Whisper, for example) deployed as its own
`InferenceService` and annotated:

```bash
oc annotate inferenceservice <asr_model_name> \
  opendatahub.io/model-capabilities='["audio-transcription"]' \
  -n <project_namespace>
```

The audio is transcribed first, then the resulting text is sent to the
conversation model. A workspace runs one conversation model and one ASR model
side by side, and the ASR model must be registered as an AI asset endpoint to be
visible.

**MaaS models cannot be ASR endpoints.** Only namespace-deployed or
custom-endpoint models. See [[models-as-a-service]].

## Vision runtime arguments

Distinct from the annotation — the annotation makes the button appear, these
make the inference work. Vision models typically need:

```
--trust-remote-code
--limit-mm-per-prompt
```

An image that uploads successfully and then returns an error or an empty
response is usually this, or a model that simply is not vision-capable.
(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L1244-1342)

Example vision configuration from the docs: vLLM ServingRuntime for KServe,
A10G, `--dtype=auto --max-model-len=8192 --gpu-memory-utilization=0.90`.

## Reasoning tags

The playground separates `<think>` content from response content automatically.
If a model keeps emitting raw `<tool_call>` or reasoning tags, the reasoning
parser is missing or unavailable in that vLLM version; `/no_think` in the prompt
suppresses reasoning at the inference server as a workaround.
(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L1244-1342)

## Checklist

Before blaming the playground:

```bash
oc get inferenceservice <name> -n <ns> \
  -o jsonpath='{.metadata.annotations.opendatahub\.io/model-capabilities}{"\n"}'
oc get servingruntime <name> -n <ns> -o yaml | grep -A20 'args:'
```

Expected: the capability array you intended, and `--enable-auto-tool-choice`
present with a parser and an absolute-path chat template.

## See also

- [[gen-ai-playground]]
- [[troubleshooting-the-genai-playground]]
- [[customizing-model-serving-runtime-parameters]]
- [[using-multimodal-input-in-the-playground]]
- [[accelerator-serving-runtimes]]
