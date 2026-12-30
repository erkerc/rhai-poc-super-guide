---
type: concept
products: [rhoai]
versions: [rhoai-3.5]
sources:
  - raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L600-609
  - raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L610-636
  - raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L637-656
  - raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L657-680
  - raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L681-695
  - raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L696-716
verified: 2026-09-14
confidence: documented
---

# NeMo Guardrails library flows reference

A *flow* is the unit you actually configure. Everything [[nemo-guardrails]] does
comes down to naming flows under `rails.input.flows`, `rails.output.flows` or
`rails.retrieval.flows` in `config.yaml`. This page is the catalogue, as of 3.5.
(raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L600-609)

## The RHOAI set is curated, not upstream

Red Hat ships a **curated subset** of the upstream NeMo Guardrails flows. A
number of upstream flows depend on third-party, closed-source, paid endpoints;
those are unsupported and have been **removed** from the OpenShift AI version.
An upstream example that names a flow you cannot find is the expected failure
mode, not a bug.
(raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L600-609)

## The only two questions that matter per flow

Before you pick a flow, answer these — they decide your cost, your latency and
whether it works on a disconnected cluster.
(raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L610-636)

**Does it need a configured LLM?** Flows that call `llm_call()` require an entry
under `config.models`, make LLM API calls, may incur provider cost, and inherit
the model's latency and quality. Self-check, hallucination detection and
LLM-based content safety are all in this group.

**Does it make external server calls?** Separately from the LLM: network calls
to other services, needing connectivity, possibly API keys and endpoints, and
availability of a dependency you do not own. GLiNER is the archetype.

A flow that answers ✗ to both is **fully self-contained** — works offline, needs
no model. Regex checks and Presidio sensitive-data detection are the ones to
reach for first, and are the whole content of
[[nemo-guardrails-standalone-quickstart]].

## Input rails

`rails.input.flows` — validate user input before the LLM sees it.
(raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L637-656)

| Flow | Library | LLM | External | What it does |
|---|---|---|---|---|
| `content safety check input` | `content_safety` | ✔ | ✗ | LLM content-safety check on input |
| `gliner detect pii on input` | `gliner` | ✗ | ✔ | detect PII with GLiNER |
| `gliner mask pii on input` | `gliner` | ✗ | ✔ | mask detected PII with GLiNER |
| `guardrailsai check input` | `guardrails_ai` | ✗ | ✗ | Guardrails AI validators |
| `llama guard check input` | `llama_guard` | ✔ | ✗ | check with Llama Guard |
| `regex check input` | `regex` | ✗ | ✗ | match forbidden regex patterns |
| `self check input` | `self_check/input_check` | ✔ | ✗ | LLM decides whether input is allowed |
| `detect sensitive data on input` | `sensitive_data_detection` | ✗ | ✗ | Presidio detection |
| `mask sensitive data on input` | `sensitive_data_detection` | ✗ | ✗ | Presidio masking |
| `topic safety check input` | `topic_safety` | ✔ | ✗ | LLM topic-safety check |
| `hf classifier check input $classifier=<name>` | `hf_classifier` | ✗ | ✔ * | named Hugging Face classifier — [[hf-classifier-rail]] |

\* `hf_classifier` needs an external server only with the `vllm`, `kserve` or
`fms` engines; the `local` engine runs in-process and is self-contained.

## Output rails

`rails.output.flows` — validate the LLM's response before the user sees it.
(raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L657-680)

| Flow | Library | LLM | External | What it does |
|---|---|---|---|---|
| `content safety check output` | `content_safety` | ✔ | ✗ | LLM content-safety check on output |
| `alignscore check facts` | `factchecking/align_score` | ✗ | ✗ | fact-check with AlignScore |
| `gliner detect pii on output` | `gliner` | ✗ | ✔ | detect PII with GLiNER |
| `gliner mask pii on output` | `gliner` | ✗ | ✔ | mask detected PII with GLiNER |
| `guardrailsai check output` | `guardrails_ai` | ✗ | ✗ | Guardrails AI validators |
| `hallucination warning` | `hallucination` | ✔ | ✗ | warn on suspected hallucination |
| `self check hallucination` | `hallucination` | ✔ | ✗ | LLM hallucination check |
| `injection detection` | `injection_detection` | ✗ | ✗ | detect injection attacks |
| `llama guard check output` | `llama_guard` | ✔ | ✗ | check with Llama Guard |
| `regex check output` | `regex` | ✗ | ✗ | match forbidden regex patterns |
| `self check facts` | `self_check/facts` | ✔ | ✗ | LLM fact-check |
| `self check output` | `self_check/output_check` | ✔ | ✗ | LLM decides whether output is allowed |
| `detect sensitive data on output` | `sensitive_data_detection` | ✗ | ✗ | Presidio detection |
| `mask sensitive data on output` | `sensitive_data_detection` | ✗ | ✗ | Presidio masking |
| `hf classifier check output $classifier=<name>` | `hf_classifier` | ✗ | ✔ * | named classifier — [[hf-classifier-rail]] |

**Streaming changes when, not whether, output rails run.** With streaming
enabled, the `hf classifier check output` rail runs **on the accumulated
response after the stream completes** — so a violating token can already have
reached the client's screen before the rail decides. Treat streaming plus
output rails as detection, not prevention.
(raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L657-680)

## Retrieval rails

`rails.retrieval.flows` — validate chunks pulled from a knowledge base before
they go into the prompt. Relevant to any RAG setup; see
[[using-rag-in-the-playground]] and [[playground-knowledge-sources]] for where
those chunks come from in the playground.
(raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L681-695)

| Flow | Library | LLM | External | What it does |
|---|---|---|---|---|
| `gliner detect pii on retrieval` | `gliner` | ✗ | ✔ | detect PII in retrieved chunks |
| `gliner mask pii on retrieval` | `gliner` | ✗ | ✔ | mask PII in retrieved chunks |
| `regex check retrieval` | `regex` | ✗ | ✗ | match forbidden regex patterns |
| `detect sensitive data on retrieval` | `sensitive_data_detection` | ✗ | ✗ | Presidio detection |
| `mask sensitive data on retrieval` | `sensitive_data_detection` | ✗ | ✗ | Presidio masking |
| `hf classifier check retrieval $classifier=<name>` | `hf_classifier` | ✗ | ✔ * | named classifier |

**`hf classifier check retrieval` is all-or-nothing.** When it blocks, **all**
retrieved chunks are cleared from the context — not just the offending one. The
model then answers from parameters alone, which looks like a RAG failure rather
than a guardrail action. The Presidio and regex retrieval rails are not
documented as behaving this way.
(raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L681-695)

## Detect versus mask

Both families exist for Presidio and GLiNER, and the choice is a product
decision, not a tuning knob:

- `detect ...` — the request is **blocked**.
- `mask ...` — detected PII is replaced with `[MASKED]` before going to the LLM
  or back to the user, and the request proceeds.
  (raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L822-846)

Masking is the only one of the two that returns altered content, which is also
what the `/v1/checks` endpoint is for — see [[nemo-guardrails]].

## Counts as of 3.5

(raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L696-716)

32 flows in total: 13 self-contained, 9 requiring external services (including
the 3 `hf_classifier` flows when on a remote engine), 10 using an LLM from
`config.models`. By type: 11 input, 15 output, 6 retrieval.

## What to reach for

- **Disconnected or cost-sensitive**: Presidio and regex flows only. Nothing
  leaves the pod. See [[maas-disconnected-and-proxy-install]] for the general
  shape of a disconnected constraint.
- **Nuance and policy language**: self-check flows, with a judge model.
- **A trained classifier you already own**: [[hf-classifier-rail]].
- **GLiNER**: note it is the one family that requires an external server
  regardless of engine.

## See also

- [[nemo-guardrails]]
- [[nemo-guardrail-configuration-patterns]]
- [[deploying-nemo-guardrails-with-an-llm]]
- [[checking-content-against-guardrails]]
