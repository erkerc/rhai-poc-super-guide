# External models

## What you build {#arch kicker="Overview" icon="ICO_STD_ARCHITECT" nav="What you build" num="–"}

Your users get one address and one key for every model, also for models that run somewhere else. The MaaS gateway checks the key and the token limit, then replaces the user's key with the provider's key. Users never see the provider's key.

<!-- diagram: diagram.yaml -->

Routing to external models is generally available in 3.6. These parts are Technology Preview: managing them in the dashboard, passing requests through without translation, and external models for a second tenant.

| Provider | API format | In 3.6.0 |
| --- | --- | --- |
| Any OpenAI-compatible endpoint | `openai-chat` | **We tested this one**, with GLM 5.3 Flash on another MaaS gateway |
| OpenAI, for example GPT-6 Luna | `openai-chat` | File below |
| OpenAI, Responses API | `openai-responses` | **Refused in our test**, although it is documented. See troubleshooting |
| Google Gemini with an AI Studio key, for example Gemini Hydrogen | `openai-chat` | Google offers an OpenAI-compatible address. File below |
| Anthropic | `messages` | Documented. File below |
| Azure OpenAI | `openai-chat` | Documented |
| Google Vertex AI with OAuth2, AWS Bedrock with SigV4 | – | **Broken.** 3.6.0 accepts only API keys. If you need these sign-in types, stay on 3.5 |

## Turn on translation {#prereqs step kicker="Prepare" icon="ICO_COMP_OPERATOR" nav="Turn on translation" num="01"}

You need the MaaS gateway from [module 01](../maas-guide/maas-poc-runbook.html). The gateway needs direct access to the provider on port 443; the API has no proxy setting.

On a new 3.6 installation, API translation is off. Requests to an external model fail until you turn it on:

```bash
oc -n models-as-a-service patch maastenantconfig default-tenant --type=merge \
  -p '{"spec":{"apiTranslation":{"enabled":true}}}'
oc -n models-as-a-service wait maastenantconfig/default-tenant --for=condition=Ready --timeout=5m
```

> [!CAUTION] Not together with gateway guardrails
> When an `AIGuardrail` is attached to the tenant or to any subscription in 3.6.0, every external model returns `401`. Switch the guardrails of [module 11](gateway-guardrails-runbook.html#external) off while you use external models, or check prompts in the application (module 04).

## Store the provider key {#key step kicker="Prepare" icon="ICO_STD_CHECKLIST" nav="Store the key" num="02"}

Type the key at the prompt. This way it isn't in your shell history or in a file. Set the name of the Secret first: `external-model-key`, `openai-api-key`, `gemini-api-key` or `anthropic-api-key`.

```bash
SECRET=external-model-key
printf 'Provider API key: '; read -rs EXTERNAL_KEY; echo
[ -n "$EXTERNAL_KEY" ] || echo "The key is empty. Run the line above again."
oc -n llm create secret generic "$SECRET" \
  --from-literal=api-key="$EXTERNAL_KEY" --dry-run=client -o yaml |
  oc label --local -f - inference.llm-d.ai/ipp-managed=true -o yaml |
  oc apply -f -
unset EXTERNAL_KEY
```

Check that the Secret isn't empty. This prints the length, not the key:

```bash
oc -n llm get secret "$SECRET" -o jsonpath='{.data.api-key}' | base64 -d | wc -c
```

The key must be under `api-key`, and the label is required. Without it, requests fail with `500` and `credentials not found`.

## Publish the model {#publish step kicker="Publish" icon="ICO_COMP_ORCHESTRATOR" nav="Publish the model" num="03"}

One file creates the provider, the model, the MaaS entry, the subscription and the access policy. Choose your provider.

<!-- tabs -->
#### Tab: Another endpoint

```bash
export POC_EXTERNAL_HOST=models.example.com       # host only: no https://, no /v1
export POC_EXTERNAL_MODEL=glm-5.3-flash           # the name that this endpoint expects
envsubst '$POC_EXTERNAL_HOST $POC_EXTERNAL_MODEL' \
  < manifests/external-models/openai-compatible.yaml.in | oc apply -f -
oc -n llm wait externalprovider/remote-maas externalmodel/glm-5-3-flash \
  --for=jsonpath='{.status.phase}'=Ready --timeout=3m
oc -n llm get maasmodelref glm-5-3-flash
```

```yaml title="openai-compatible.yaml.in" file="../../manifests/external-models/openai-compatible.yaml.in" fold
```

#### Tab: OpenAI GPT-6 Luna

You need the Secret `openai-api-key`.

```bash
oc apply -f manifests/external-models/openai.yaml
oc -n llm wait externalprovider/openai externalmodel/gpt-6-luna \
  --for=jsonpath='{.status.phase}'=Ready --timeout=3m
```

```yaml title="openai.yaml" file="../../manifests/external-models/openai.yaml" fold
```

#### Tab: Gemini Hydrogen

You need the Secret `gemini-api-key` with a key from Google AI Studio.

```bash
oc apply -f manifests/external-models/gemini.yaml
oc -n llm wait externalprovider/gemini externalmodel/google-gemini-4-hydrogen \
  --for=jsonpath='{.status.phase}'=Ready --timeout=3m
```

Hydrogen always thinks before it answers. Send `"reasoning_effort": "low"` for short answers.

```yaml title="gemini.yaml" file="../../manifests/external-models/gemini.yaml" fold
```

#### Tab: Anthropic

You need the Secret `anthropic-api-key`. This model passes `/v1/messages` through (Technology Preview).

```bash
export ANTHROPIC_MODEL=<model name>
envsubst '$ANTHROPIC_MODEL' < manifests/external-models/anthropic.yaml.in | oc apply -f -
```

```yaml title="anthropic.yaml.in" file="../../manifests/external-models/anthropic.yaml.in" fold
```

<!-- /tabs -->

`targetModel` is the name at the provider. `metadata.name` is the name that your users see. To use another model of the same provider, change both. The Playground opens with the first name in the alphabet. The model stays `Pending` until both a subscription and an access policy name it.

## Test it {#test step kicker="Use" icon="ICO_STD_AI_EXP" nav="Test it" num="04"}

Create a key for the subscription, call the model, and check that a request without a key is refused. Use the pair for your provider: `external-models-tier` and `glm-5-3-flash`, `external-openai` and `gpt-6-luna`, or `external-gemini` and `google-gemini-4-hydrogen`.

```bash
SUBSCRIPTION=external-models-tier MODEL=glm-5-3-flash
HOST=$(oc -n openshift-ingress get route maas-gateway-route -o jsonpath='{.spec.host}')
KEY=$(curl -fsS "https://$HOST/maas-api/v1/api-keys" \
  -H "Authorization: Bearer $(oc whoami -t)" -H "Content-Type: application/json" \
  -d "{\"name\":\"external-test\",\"subscription\":\"$SUBSCRIPTION\",\"expiresIn\":\"2h\"}" | jq -r .key)

curl -fsS "https://$HOST/v1/chat/completions" \
  -H "Authorization: Bearer $KEY" -H "Content-Type: application/json" \
  -d "{\"model\":\"$MODEL\",\"max_completion_tokens\":1000,
       \"messages\":[{\"role\":\"user\",\"content\":\"Say hello in five words.\"}]}" |
  jq '{model, answer: .choices[0].message.content, usage}'

curl -s -o /dev/null -w '%{http_code}\n' "https://$HOST/v1/chat/completions" \
  -H "Content-Type: application/json" -d "{\"model\":\"$MODEL\",\"messages\":[]}"
unset KEY
```

You get an answer and then `401`. In our test, GLM answered in 1.2 seconds, and tool calls worked. The same key can't call Qwen, because Qwen isn't in this subscription: that returns `403`.

These models think before they answer, and thinking uses tokens too. If the answer is empty, raise `max_completion_tokens`.

The model also appears in **Gen AI studio → AI asset endpoints** and in the Playground. Its status is under **AI hub → Models → Deployments → External models**.

![External model glm-5-3-flash with the status Ready](../../../wiki/assets/screenshots/rhoai-3.6/external-models.jpg "The external model in the dashboard.")

## Use it from coding tools {#tools step kicker="Use" icon="ICO_STD_DEVELOPER" nav="Coding tools" num="05"}

Tools need one address and a MaaS key. They choose the model with the `model` field.

```bash
# OpenAI SDK, OpenCode and other OpenAI-compatible tools
export OPENAI_BASE_URL="https://$HOST/v1"
export OPENAI_API_KEY="<MaaS key>"
```

> [!TP] Claude Code and Codex through the gateway
> Tools that use `/v1/messages` or `/v1/responses` need a model with the format `messages` or `openai-responses`. 3.6.0 refused `openai-responses` in our test. For Claude Code, set `ANTHROPIC_BASE_URL="https://$HOST"` and `ANTHROPIC_API_KEY` to the MaaS key. The gateway accepts the header `x-api-key` only while at least one external model uses the format `messages`. We didn't run this.

> [!WARNING] Token limits don't count for `/v1/messages` and `/v1/responses`
> In 3.6, MaaS counts tokens only for `/v1/chat/completions`. For the other two, set a spending limit at the provider.
>
> A request to `/v1/messages` without streaming also breaks the **Usage** dashboard with a Loki error. [How to fix the view](../maas-guide/maas-poc-runbook.html#usage-loki-error)

With an `openai-chat` model, `/v1/messages` returned `200` in our test, but in the OpenAI format, so an Anthropic client can't read it. `/v1/responses` returned `400`.

## Limits to plan for {#limits kicker="Reference" icon="ICO_STD_SCALES" nav="Limits" num="–"}

- **Shared key:** All users share the provider's key. If the provider's limit is reached, the model stops for everyone.
- **Data:** Prompts leave the cluster. Clear this with the owner of the data first. The gateway can't mask personal data in prompts to external models in 3.6.0.
- **Load:** Each gateway pod handles 8 requests at a time (module 01, troubleshooting). A slow provider keeps these places busy.
- **Streaming:** When the gateway translates between two formats, the answer arrives in one piece. With the same format on both sides, it streams.
- **Dashboard:** The documentation asks for `externalModels: true` in `OdhDashboardConfig`. The API of a new 3.6.0 installation refuses this key. The model works without it.

## Troubleshooting {#troubleshoot kicker="Reference" icon="ICO_STD_ALERT" nav="Troubleshooting" num="–"}

| What you see | Cause | What to do |
| --- | --- | --- |
| `500`, `credentials not found` | The Secret has no label, or the key isn't under `api-key` | Create it as in step 2 |
| `401` or `403` with a good key, for external models only | An `AIGuardrail` is attached | Switch it off: `python3 scripts/guardrail.py off all`. See [module 11](gateway-guardrails-runbook.html#external) |
| `401` for every external request on a new cluster | API translation is off | Step 1 |
| `401` from the provider | The provider's key is wrong or old | Replace the Secret |
| `MaaSModelRef` stays `Pending` | The subscription or the access policy is missing | Both must name the model |
| `ExternalModel` with `openai-responses` is `Failed`: `APIFormatUnsupported` | The gateway component of 3.6.0 has no route for this format | Use `openai-chat`. OGX offers the Responses API on top of it (module 04) |
| `503` for one provider only | The Secret is empty, or the provider can't be reached | Check the length of the key as in step 2 |
| `400`, `max_tokens` not supported | Newer OpenAI models want another field | Send `max_completion_tokens` |
| `ExternalProvider` with `oauth2` or `sigv4` is `Failed` | Known issue in 3.6.0 | Use an API key |
| Long streams stop after about 45 seconds | Known issue with older Connectivity Link versions | Use 1.5.1 or later |
| The old `ExternalModel` from `maas.opendatahub.io` doesn't work | That API is deprecated | Use `inference.opendatahub.io/v1alpha1` |

## Remove it {#cleanup kicker="Reference" icon="ICO_STD_CHECKLIST" nav="Remove it" num="–"}

This deletes the external model for all users.

```bash
envsubst '$POC_EXTERNAL_HOST $POC_EXTERNAL_MODEL' \
  < manifests/external-models/openai-compatible.yaml.in | oc delete -f -
oc -n llm delete secret external-model-key
```

## What was tested {#tested kicker="Reference" icon="ICO_STD_CHECKLIST" nav="What was tested" num="–"}

On December 30 and 31, 2026, we ran steps 1 to 4 with one OpenAI-compatible provider on OpenShift AI 3.6.0. The Secret and the resource names on our cluster differ slightly from this page. For GPT-6 Luna and Gemini Hydrogen, all objects became ready, but we had no key yet, so no request reached the providers. Not run: Anthropic, Azure and coding tools.

Sources: [Route traffic to external providers](https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/configure-route_inference_traffic_to_external_model_providers) · [API formats](https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/configure-maas_external_model_reference) · [Release notes](https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/whats_new-red_hat_openshift_ai_3_6_release_notes)
