---
type: component
products: [rhoai]
versions: [rhoai-3.5]
sources:
  - raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L33-52
  - raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L90-104
  - raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L231-289
  - raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L290-378
verified: 2026-09-14
confidence: documented
---

# NeMo Guardrails

`trustyai.opendatahub.io/v1alpha1`, `kind: NemoGuardrails`. A guardrail service
deployed by the **TrustyAI operator** through its own CRD, underpinned by the
open-source NVIDIA NeMo Guardrails project. It sits in front of a served model
and applies *rails* — sensitive-data detection, content filtering and custom
validation — to input, output and retrieved content.
(raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L33-52)

As of 3.5 it is **included in RHOAI and needs no external NVIDIA
subscription**. That is stated explicitly in the docs, and it is the first
question customers ask.
(raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L33-52)

Creating one CR gets you a Deployment, a Service and a Route, all named after
`metadata.name`.
(raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L231-289)

## What it depends on

- **The TrustyAI component set to `Managed`** in the
  [[datasciencecluster]]. Nothing reconciles the CR otherwise.
  (raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L90-104)
- **A served model**, for every rail that calls an LLM — see
  ServingRuntime and InferenceService (KServe CRDs) and [[enabling-model-serving-platform]]. Rails
  that use only internal detectors need no model at all; see
  [[nemo-guardrails-flows-library]].
- **One or more `ConfigMap`s** carrying `config.yaml`, and optionally
  `rails.co`, `prompts.yml` and `actions.py`. The CR itself contains no rail
  logic — it only mounts config.
  (raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L123-144)
- Optionally the [[mcp-gateway]] and an [[mcpgatewayextension]], for tool-call
  enforcement — see [[configuring-nemo-guardrails-for-mcp-gateway]].

## The three API endpoints

(raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L33-52)

| Endpoint | Generates a response? | Use for |
|---|---|---|
| `/v1/chat/completions` | yes | input rails → LLM generation → output rails, in one call |
| `/v1/guardrail/checks` | no | validate a multi-turn message history for a binary pass/fail; also where you send RAG chunk and tool payloads |
| `/v1/checks` | no | single-turn payload processing that can **return altered content** — masking or redacting PII — rather than only blocking |

The distinction between the last two is the one people get wrong:
`/v1/guardrail/checks` evaluates histories and answers pass/fail;
`/v1/checks` transforms a single payload. See
[[checking-content-against-guardrails]].

### `/v1/chat/completions` is not a transparent proxy

The docs say so in a Note, and it is the single most important operational
fact on this page: depending on configuration, NeMo Guardrails **might modify,
drop or overwrite user request parameters and the model response payload**. If
you need transparent request/response handling, or advanced inference features
such as tool calling, split the work — call your model's inference endpoint
directly and call the guardrails check endpoint separately.
(raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L123-144)

## Custom resource reference

(raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L231-289)

```yaml
apiVersion: trustyai.opendatahub.io/v1alpha1
kind: NemoGuardrails
metadata:
  name: <name>
  annotations:
    security.opendatahub.io/enable-auth: 'true'
spec:
  nemoConfigs:
    - name: <config_name>
      configMaps:
        - <configmap_name>
      default: <boolean>
  replicas: <integer>
  env:
    - name: <env_var_name>
      value: <env_var_value>
    - name: <env_var_from_secret>
      valueFrom:
        secretKeyRef:
          name: <secret_name>
          key: <secret_key>
  template:
    pod:
      mcpGateway:
        name: <gateway_name>
        namespace: <gateway_namespace>
  caBundleConfig:
    configMapName: <ca_bundle_configmap>
```

| Field | Type | Notes |
|---|---|---|
| `metadata.name` | String | Names the Deployment, Service **and** Route. |
| `metadata.annotations.security.opendatahub.io/enable-auth` | String | `'true'` requires authentication on the Route. Quote it — it is a string. |
| `spec.nemoConfigs` | List | Configurations to load. Each may reference several `ConfigMap`s. |
| `spec.nemoConfigs[].name` | String | Creates the directory `/app/config/<name>` in the container. Alphanumerics, dashes and underscores only. |
| `spec.nemoConfigs[].configMaps` | List | **All files from all of these `ConfigMap`s mount into that one directory.** |
| `spec.nemoConfigs[].default` | Boolean | Marks the default config. If none is marked, the **first** entry wins. |
| `spec.replicas` | Integer | Default `1`, minimum `1`. |
| `spec.env[]` | List | Container environment. `value` for non-sensitive, `valueFrom.secretKeyRef` for credentials. |
| `spec.template.pod.mcpGateway.name` | String | Optional. Name of the Kubernetes `Gateway` that the target `MCPGatewayExtension` names in `targetRef.name`. Omit for auto-discovery. Pattern `^([a-z0-9]([-a-z0-9.]*[a-z0-9])?)?$`. |
| `spec.template.pod.mcpGateway.namespace` | String | Optional. Namespace of the `MCPGatewayExtension`. Same pattern. |
| `spec.template.pod.affinity` / `.tolerations` / `.nodeSelector` | Object / List / Map | Optional pod scheduling. |
| `spec.caBundleConfig.configMapName` | String | `ConfigMap` holding a custom CA bundle, for a model endpoint served with a private CA. See [[how-rhoai-handles-certificates]]. |

### Knobs that actually bite

Four of those fields cause most of the confusion:

- **One directory per `nemoConfigs` entry.** Every file from every `ConfigMap`
  listed under one entry lands in `/app/config/<name>`, flat. **Filenames must
  therefore be unique across those ConfigMaps** — two ConfigMaps each carrying
  a `config.yaml` will collide.
  (raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L231-289)
- **`default: true`, or the first entry wins.** With several configs and no
  default marked, the ordering of the list is your policy. Say it explicitly.
- **Configs are selected, never merged.** With multiple entries, a request
  chooses one with `guardrails.config_id` in the body:

  ```shell
  curl -k -X POST $GUARDRAILS_ROUTE/v1/chat/completions \
    -H "Content-Type: application/json" \
    -H "Authorization: Bearer $(oc whoami -t)" \
    -d '{"model": "<model_name>",
         "messages":[{"role":"user","content":"Hello"}],
         "guardrails": {"config_id": "lenient-filtering"}}'
  ```

  A `strict-filtering` and a `lenient-filtering` entry are alternatives, not
  layers.
- **`OPENAI_API_KEY` is required even when nothing uses it.** A config with
  only internal detectors and no LLM still needs the variable set —
  `value: not-used` is what the docs themselves do.
  (raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L565-599)

Changing `spec.nemoConfigs` redeploys the service automatically.
(raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L145-160)

## Status

`PHASE` reaching `Ready` is the deployment gate used by every procedure here:

```bash
oc get nemoguardrails <name> -w
```

```
NAME             PHASE   AGE
nemo-quickstart  Ready   2m
```

(raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L53-89)

Two further status blocks exist, and they report **only** on the MCP gateway
integration:
(raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L290-378)

| Field | Type | Meaning |
|---|---|---|
| `status.mcpGateway.mcpGatewayFound` | Boolean | An `MCPGatewayExtension` was found and its referenced `Gateway` exists. |
| `status.mcpGateway.mcpGatewayError` | String | Why discovery failed. Empty when found. |
| `status.bbrPlugin.bbrPluginFound` | Boolean | An `EnvoyFilter` containing `envoy.filters.http.ext_proc.bbr` was found in the gateway namespace. |
| `status.bbrPlugin.bbrPluginError` | String | Why detection failed. Empty when found. |

| `mcpGatewayFound` | `bbrPluginFound` | Meaning |
|---|---|---|
| `true` | `true` | Integration complete; the `mcp-sse-strip` `EnvoyFilter` is provisioned. |
| `true` | `false` | Gateway found, BBR `ext_proc` plugin missing — install it in the gateway namespace. |
| `false` | not reported | No `MCPGatewayExtension` resolved. BBR detection is not even attempted. |

Neither block says anything about whether your rails work. For that, exercise
the endpoints.

## Where it runs

In **your project namespace** — the same one as the model, the ConfigMaps, the
ServiceAccount and the token secret. It is not a singleton and not a
platform-namespace component; several `NemoGuardrails` CRs can coexist.
(raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L105-122)

## What depends on it

- The Gen AI playground's Guardrails tab, which creates a `NemoGuardrails` CR
  for you when the cluster flag is on — see
  [[configuring-playground-guardrails]] and [[gen-ai-playground]].
- MCP gateway tool-call enforcement, via the `mcpGateway` field.

## Related pages

- [[deploying-nemo-guardrails-with-an-llm]]
- [[nemo-guardrails-standalone-quickstart]]
- [[nemo-guardrails-flows-library]]
- [[hf-classifier-rail]]
- [[checking-content-against-guardrails]]
- [[configuring-nemo-guardrails-for-mcp-gateway]]
- [[configuring-nemo-guardrails-observability]]
- [[nemo-guardrail-configuration-patterns]]
