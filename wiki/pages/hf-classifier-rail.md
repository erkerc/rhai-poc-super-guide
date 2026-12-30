---
type: component
products: [rhoai]
versions: [rhoai-3.5]
sources:
  - raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L196-230
verified: 2026-09-14
confidence: documented
---

# The hf_classifier rail

`rails.config.hf_classifier` in a [[nemo-guardrails]] configuration. It runs
pre-trained **Hugging Face text classification models** as guardrails, rather
than asking an LLM to judge or matching a pattern. Supported model classes are
`AutoModelForSequenceClassification` and `AutoModelForTokenClassification`.
(raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L196-230)

It is the right tool when you already have a trained classifier for your
problem — prompt injection, toxicity, NER — and want a deterministic, cheap
verdict instead of the latency and variance of a self-check judge model.

Unlike every other rail family, `hf_classifier` is configured as **named
classifiers** that you then reference from flows. That indirection is what lets
one deployment run several different classifiers on different flows.

## Engines

Four backends, set per classifier with `engine:`. This is the field that decides
whether the rail is self-contained or has an external dependency.
(raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L196-230)

| Engine | Where inference happens |
|---|---|
| `local` | a Hugging Face Transformers pipeline, in-process in the NeMo Guardrails container |
| `vllm` | a vLLM classify endpoint, remote |
| `kserve` | a KServe v1 predict endpoint, remote — see ServingRuntime and InferenceService (KServe CRDs) |
| `fms` | an IBM FMS guardrails-detectors endpoint, remote |

`local` costs you memory and startup time in the guardrails pod but no network.
The three remote engines follow an identical configuration pattern — if you can
configure `kserve` you can configure `vllm` and `fms`.

## Configuration

```yaml
    rails:
      config:
        hf_classifier:
          named_entity_recognition:
            engine: local
            model: dslim/distilbert-NER
            task: token-classification
            threshold: 0.7
            blocked_labels:
              - "PER"
          prompt_injection_detection:
            engine: kserve
            model: protectai/deberta-v3-base-prompt-injection
            base_url: https://prompt-injection-predictor.example.com
            threshold: 0.5
            blocked_labels:
              - "1"
      input:
        flows:
          - hf classifier check input $classifier=named_entity_recognition
          - hf classifier check input $classifier=prompt_injection_detection
      output:
        flows:
          - hf classifier check output $classifier=prompt_injection_detection
```

Each key under `hf_classifier` is a **classifier name**, and the flow syntax
`hf classifier check <input|output|retrieval> $classifier=<name>` is how you
activate it. One classifier can be referenced from several flows, as
`prompt_injection_detection` is above.

### Common parameters

| Parameter | Required | Notes |
|---|---|---|
| `engine` | yes | `local`, `vllm`, `kserve` or `fms`. |
| `model` | yes | Hugging Face model ID or path. |
| `threshold` | no | Minimum confidence that triggers blocking, 0.0–1.0. Default `0.5`. |
| `blocked_labels` | no | Labels that block when the score exceeds `threshold`. |

`blocked_labels` values are the classifier's own label strings, whatever they
are — `"PER"` for a NER model, the bare `"1"` for a binary prompt-injection
model. Get them from the model card, not by guessing; a label that never matches
produces a rail that runs, passes everything, and looks installed.

### `local` engine only

| Parameter | Notes |
|---|---|
| `task` | `text-classification` or `token-classification`. Default `text-classification`. |
| `parameters` | keyword arguments forwarded to the Transformers pipeline constructor. |

A token-classification model left on the default `task` is a silent
misconfiguration.

### Remote engines only (`vllm`, `kserve`, `fms`)

| Parameter | Notes |
|---|---|
| `base_url` | **Required.** URL of the remote inference server. |
| `api_key_env_var` | Name of the env var holding the API key — set the var itself in `spec.env` on the CR. |
| `parameters.timeout` | Request timeout in seconds. Default `30.0`. |
| `parameters.verify_ssl` | Default `true`. |
| `parameters.ca_cert` | File path to a CA certificate for TLS verification. |
| `parameters.client_cert` / `parameters.client_key` | Mutual TLS. |

For an in-cluster endpoint with a private CA, `parameters.ca_cert` is the
per-classifier path; `spec.caBundleConfig.configMapName` on the CR is the
service-wide one. See [[how-rhoai-handles-certificates]].

## The Colang 2.x import

**If your configuration uses Colang 2.x you must add this to `rails.co`:**

```
import nemoguardrails.library.hf_classifier
```

Not required on the default Colang version. This is the documented gotcha for
this rail, and its absence presents as flows that simply never fire.
(raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L196-230)

## Behaviour on a block

Three documented behaviours, all of which change what you will see:
(raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L196-230)

- **Default**: the response is `I'm sorry, I cannot respond to that.` and the
  request is blocked.
- **With `enable_rails_exceptions`**: blocked input raises an
  `InputRailException` and blocked output raises an `OutputRailException`,
  instead of the default blocked message. If you are building a client that
  distinguishes "blocked" from "failed", this is the switch you want — and if
  you are not, it is a breaking change to your response contract.
- **On retrieval flows**: a block **clears all retrieved chunks** from the
  context, not merely the offending chunk.
- **With streaming**: output rails check the **accumulated response after the
  stream completes**, so the check is retrospective.

## Prerequisites

(raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L196-230)

- RHOAI installed, logged in.
- Permission to create ConfigMaps, secrets and the `NemoGuardrails` CR in the
  namespace.
- For `vllm`, `kserve` or `fms`: a reachable inference endpoint already serving
  the classifier model.

## Deploying and verifying

The CR is unchanged from the normal shape — see
[[deploying-nemo-guardrails-with-an-llm]] — pointing `nemoConfigs` at the
ConfigMap holding the classifier configuration, with `OPENAI_API_KEY` supplied
from `api-token-secret`. Wait for `PHASE: Ready`, then:

```bash
GUARDRAILS_ROUTE=https://$(oc get routes/nemo-hf-classifier -o jsonpath='{.status.ingress[0].host}')

curl -k -X POST $GUARDRAILS_ROUTE/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $(oc whoami -t)" \
  -d '{"model": "<model_name>", "messages":[{"role":"user","content":"What is the capital of France?"}]}'
```

Expected: a normal LLM response, because the input passes all classifiers. Then
send content the classifier should catch and expect the blocked message. Because
a misconfigured `blocked_labels` or `task` yields a rail that passes everything,
**the blocking test is the only one that proves anything here.**

## See also

- [[nemo-guardrails]]
- [[nemo-guardrails-flows-library]]
- [[deploying-nemo-guardrails-with-an-llm]]
- [[checking-content-against-guardrails]]
- [[nemo-guardrail-configuration-patterns]]
