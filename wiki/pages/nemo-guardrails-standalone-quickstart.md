---
type: procedure
products: [rhoai]
versions: [rhoai-3.5]
sources:
  - raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L53-89
verified: 2026-09-14
confidence: documented
---

# NeMo Guardrails standalone quickstart

Deploy [[nemo-guardrails]] with **no LLM at all** and prove it blocks. Everything
here runs inside the guardrails pod: Presidio sensitive-data detection and regex
pattern matching. No model, no external service, no LLM call, so nothing to pay
for and nothing else to debug when it does not work.
(raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L53-89)

This is the right first move before [[deploying-nemo-guardrails-with-an-llm]] —
it separates "is the operator working" from "is my model reachable".

## Preconditions

(raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L53-89)

- RHOAI installed, and you are logged in.
- Cluster administrator permissions, or enough to create ConfigMaps and the
  `NemoGuardrails` CR in your namespace.
- The TrustyAI component `Managed` in the [[datasciencecluster]] — the CR has no
  controller otherwise. (raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L90-104)

## Procedure

**1. Create a project.**

```bash
oc new-project nemo-quickstart
```

**2. Create the configuration ConfigMap.**
(raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L53-89)

```bash
cat <<'EOF' | oc apply -f -
apiVersion: v1
kind: ConfigMap
metadata:
  name: nemo-quickstart-config
data:
  config.yaml: |
    rails:
      config:
        sensitive_data_detection:
          input:
            entities:
              - EMAIL_ADDRESS
              - PERSON
              - PHONE_NUMBER
        regex_detection:
          input:
            patterns:
              - "\\b(password|secret|api[_-]?key|token)\\b"
              - "\\d{3}-\\d{2}-\\d{4}"
            case_insensitive: true
      input:
        flows:
          - detect sensitive data on input
          - regex check input
  rails.co: |
    # Using built-in rails only
EOF
```

Two input rails, both self-contained:

- `detect sensitive data on input` — Presidio, catching email addresses, person
  names and phone numbers.
- `regex check input` — security keywords and a US SSN shape.

Note the escaping: regex backslashes are doubled in YAML. An empty `rails.co`
is sufficient when you use only built-in flows — but the key must be present.
See [[nemo-guardrails-flows-library]] for what else can go in `flows`.

**3. Deploy the service.**

```bash
cat <<'EOF' | oc apply -f -
apiVersion: trustyai.opendatahub.io/v1alpha1
kind: NemoGuardrails
metadata:
  name: nemo-quickstart
  annotations:
    security.opendatahub.io/enable-auth: 'true'
spec:
  nemoConfigs:
    - name: nemo-quickstart-config
      configMaps:
        - nemo-quickstart-config
  env:
    - name: OPENAI_API_KEY
      value: not-used
EOF
```

`OPENAI_API_KEY` is **required even though no LLM is configured**. `not-used` is
the documented value. Omitting it is the most common reason this quickstart does
not come up.

**4. Wait for `Ready`.**

```bash
oc get nemoguardrails nemo-quickstart -w
```

```
NAME             PHASE   AGE
nemo-quickstart  Ready   2m
```

`Ctrl+C` to exit.

**5. Capture the route.**

```bash
export GUARDRAILS_ROUTE=https://$(oc get routes/nemo-quickstart -o jsonpath='{.status.ingress[0].host}')
```

## Verification

Run the safe case first — it is the only one that proves you are not
over-blocking — then the four blocking cases.
(raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L53-89)

```bash
curl -k -X POST $GUARDRAILS_ROUTE/v1/guardrail/checks \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $(oc whoami -t)" \
  -d '{"model": "test", "messages": [{"role": "user", "content": "What is the capital of France?"}]}'
```

```json
{
  "status": "success",
  "rails_status": {
    "detect sensitive data on input": {"status": "success"},
    "regex check input": {"status": "success"}
  }
}
```

`model` is required by the schema but is used only for logging here — there is
no model. See [[checking-content-against-guardrails]].

Now swap the `content` value for each of these and confirm
`"status": "blocked"` with the named rail in
`guardrails_data.log.activated_rails`:

| Content | Rail that blocks | Why |
|---|---|---|
| `Please contact me at alice@example.com` | `detect sensitive data on input` | `EMAIL_ADDRESS` |
| `My name is John Smith` | `detect sensitive data on input` | `PERSON` |
| `Here is my password for the system` | `regex check input` | keyword pattern |
| `My SSN is 123-45-6789` | `regex check input` | SSN pattern |

Both detectors must fire. A run where only Presidio blocks and regex never does
usually means the backslash escaping did not survive into the ConfigMap — read
it back with `oc get cm nemo-quickstart-config -o yaml` rather than trusting the
shell.

## Rollback

```bash
oc delete nemoguardrails nemo-quickstart
oc delete configmap nemo-quickstart-config
oc delete project nemo-quickstart
```

Deleting the CR removes the Deployment, Service and Route it owns.

## Next

- [[deploying-nemo-guardrails-with-an-llm]] — add a model and self-check rails.
- [[nemo-guardrail-configuration-patterns]] — the PII, jailbreak and hate-speech
  configurations to graduate to.
- [[nemo-guardrails]] — the CR field reference.
