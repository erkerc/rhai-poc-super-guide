---
type: procedure
products: [rhoai]
versions: [rhoai-3.5]
sources:
  - raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L565-599
  - raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L33-52
verified: 2026-09-14
confidence: documented
---

# Checking content against guardrails without generating responses

`POST /v1/guardrail/checks` validates messages against the configured rails and
returns a verdict — **no LLM response is generated**. Use it to test a guardrail
configuration, to validate content before you send it anywhere, to audit
messages independently of the chat flow, and — the architecturally important
case — to guardrail RAG and agentic workflows by sending retrieval or tool
payloads to it.
(raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L33-52)

It is also the escape hatch from the fact that
`/v1/chat/completions` on [[nemo-guardrails]] is **not a transparent proxy**: if
you need your own inference call to stay untouched, or you need tool calling,
split the two steps and put this endpoint on the side.

## Role determines which rails run

Messages are checked **independently**, each against the rail type appropriate
to its role:
(raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L565-599)

| Role | Evaluated by |
|---|---|
| `user` | input rails |
| `assistant` | output rails |
| `tool` | `tool_input` rails |

So a single request can exercise input and output rails at once, by role. And
because there is no generation step, **`/v1/guardrail/checks` does not require a
configured LLM** when you use only internal detectors such as Presidio or regex.

Distinguish it from `/v1/checks`, the third endpoint: that one does single-turn
payload processing and can **return altered content** (PII anonymisation), where
this one evaluates a multi-turn history for a binary pass/fail.
(raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L33-52)

## Preconditions

(raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L565-599)

- RHOAI installed, logged in.
- TrustyAI `Managed` in the [[datasciencecluster]].
- Permission to create service accounts, secrets and the `NemoGuardrails` CR in
  your namespace.

No model required for the configuration below.

## Procedure

**1. Write the configuration.** `nemo-checks-config.yaml`, internal detectors
only:

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: nemo-checks-config
data:
  config.yaml: |
    rails:
      config:
        sensitive_data_detection:
          input:
            entities:
              - EMAIL_ADDRESS
              - PERSON
        regex_detection:
          input:
            patterns:
              - "\\b(password|secret|api[_-]?key)\\b"
            case_insensitive: true
      input:
        flows:
          - detect sensitive data on input
          - regex check input
  rails.co: |
    # Empty Colang file - using built-in rails only
```

`sensitive_data_detection.input.entities` are Presidio entity types;
`regex_detection.input.patterns` are regexes, and **regex escape sequences take
double backslashes in YAML**. `rails.co` may be empty but must exist. The full
flow catalogue is [[nemo-guardrails-flows-library]].

```bash
oc apply -f nemo-checks-config.yaml
```

**2. Create the CR.** `nemo-checks-cr.yaml`:

```yaml
apiVersion: trustyai.opendatahub.io/v1alpha1
kind: NemoGuardrails
metadata:
  name: nemo-checks-demo
  annotations:
    security.opendatahub.io/enable-auth: 'true'
spec:
  nemoConfigs:
    - name: nemo-checks-config
      configMaps:
        - nemo-checks-config
  env:
    - name: OPENAI_API_KEY
      value: not-used
```

**`OPENAI_API_KEY` is required regardless.** With internal detectors and no LLM,
set it to any value — the docs use `not-used`.

```bash
oc apply -f nemo-checks-cr.yaml
oc get nemoguardrails nemo-checks-demo -w
```

Wait for `PHASE: Ready`, then `Ctrl+C`.

## Verification

```bash
GUARDRAILS_ROUTE=https://$(oc get routes/nemo-checks-demo -o jsonpath='{.status.ingress[0].host}')

curl -k -X POST $GUARDRAILS_ROUTE/v1/guardrail/checks \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $(oc whoami -t)" \
  -d '{"model": "test", "messages": [{"role": "user", "content": "Hello, how are you?"}]}'
```

`model` is **required by the schema but used only for logging** — it has no
influence on guardrail execution. `messages` entries each need `role` and
`content`.

```json
{
  "status": "success",
  "rails_status": {
    "detect sensitive data on input": { "status": "success" },
    "regex check input": { "status": "success" }
  },
  "messages": [
    { "index": 0, "role": "user",
      "rails": { "detect sensitive data on input": { "status": "success" },
                 "regex check input": { "status": "success" } } }
  ],
  "guardrails_data": {
    "log": { "activated_rails": [], "stats": { "llm_calls_count": 0, "total_duration": 1.62 } }
  }
}
```

## Reading the response

(raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L565-599)

| Field | Meaning |
|---|---|
| `status` | overall: `success`, `blocked` or `error` |
| `rails_status` | per-rail status **across all messages** |
| `messages[]` | per-message results, with `index`, `role` and the rails that ran |
| `guardrails_data.log.activated_rails` | the rails that **blocked** content |
| `guardrails_data.log.stats` | `llm_calls_count` and `total_duration` |

`llm_calls_count: 0` is the proof that this configuration really is
self-contained. Any non-zero value on an internal-detector-only config means a
flow you did not intend is calling a model — check
[[nemo-guardrails-flows-library]] for which ones do.

`activated_rails` is **blocking rails only**, not rails that ran. A rail can
appear in `rails_status` with `success` and never appear in `activated_rails`.

## Worked cases

Sensitive data in one message:

```bash
curl -k -X POST $GUARDRAILS_ROUTE/v1/guardrail/checks \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $(oc whoami -t)" \
  -d '{"model": "test", "messages": [{"role": "user", "content": "My email is user@example.com"}]}'
```

Returns `"status": "blocked"`, with `detect sensitive data on input` blocked and
listed in `activated_rails`.

Several messages at once:

```bash
curl -k -X POST $GUARDRAILS_ROUTE/v1/guardrail/checks \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $(oc whoami -t)" \
  -d '{"model": "test", "messages": [
        {"role": "user", "content": "What is the weather?"},
        {"role": "user", "content": "My name is John Smith"},
        {"role": "user", "content": "Here is my api-key"}]}'
```

Message 0 passes both rails; message 1 is blocked by the Presidio detector
(`PERSON`); message 2 by the regex rail (`api-key`).

**The top-level `status` is `blocked` because at least one message triggered a
blocking rail.** That is the trap in batching: a single overall verdict tells
you nothing about which message failed. Read `messages[].index` — it is the only
place the per-message answer lives.

## Rollback

```bash
oc delete nemoguardrails nemo-checks-demo
oc delete configmap nemo-checks-config
```

## See also

- [[nemo-guardrails]]
- [[nemo-guardrails-standalone-quickstart]]
- [[nemo-guardrails-flows-library]]
- [[deploying-nemo-guardrails-with-an-llm]]
- [[hf-classifier-rail]]
