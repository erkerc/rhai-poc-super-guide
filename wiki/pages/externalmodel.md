---
type: component
products: [rhoai, odh]
versions: []
sources:
  - observed: live RHOAI 3.5 cluster, openai provider, 2026-10-05
  - raw/maas/docs/content/reference/crds/external-model.md#L14-120
verified: 2026-10-05
confidence: documented
---

# ExternalModel (full schema reference)

Technology Preview. Defines a model hosted **outside** the cluster
(OpenAI, Anthropic, Azure OpenAI, Vertex, Bedrock) — provider details,
endpoint, and credential reference that used to be inlined directly in
[[maasmodelref]] before this CRD existed as its own object.
(raw/maas/docs/content/reference/crds/external-model.md#L14-16)

## ExternalModelSpec

| Field | Type | Required | Description |
|---|---|---|---|
| `provider` | string | Yes | One of `openai`, `anthropic`, `azure-openai`, `vertex`, `bedrock-openai`. Max 63 chars. |
| `endpoint` | string | Yes | FQDN only — no scheme/path, e.g. `api.openai.com`. Metadata for downstream consumers, max 253 chars. |
| `credentialRef` | CredentialReference | Yes | `Secret` with API credentials, **same namespace** as the `ExternalModel`. |
| `targetModel` | string | Yes | Upstream model name at the provider, e.g. `gpt-4o`. Max 253 chars. |

(raw/maas/docs/content/reference/crds/external-model.md#L20-26)

## Annotations control the Istio-level networking, not just metadata

| Annotation | Default | Description |
|---|---|---|
| `maas.opendatahub.io/tls` | `true` | TLS origination to the provider — Istio sidecar handshakes, a `DestinationRule` is created. Keep `true` whenever `credentialRef` is set, unless the path is trusted+isolated, to avoid sending the API key in cleartext. |
| `maas.opendatahub.io/port` | `443` | Overrides the endpoint port. Range 1–65535; out-of-range values are rejected at reconciliation. |

Setting `maas.opendatahub.io/tls: "false"` changes the `ServiceEntry`
protocol from HTTPS to HTTP, **deletes** any controller-managed
`DestinationRule` (manually-managed ones annotated
`opendatahub.io/managed: "false"` are preserved), and keeps the default
port unless overridden. This is explicitly for internal/non-TLS
endpoints (e.g. an internal vLLM instance) — the docs carry an explicit
cleartext-credential warning for this mode.
(raw/maas/docs/content/reference/crds/external-model.md#L44-53, #L92-95)

## Status

`phase`: `Pending`/`Ready`/`Failed`, plus `conditions`.
(raw/maas/docs/content/reference/crds/external-model.md#L32-36)

## Examples

Standard (TLS, credentialed):
```yaml
apiVersion: maas.opendatahub.io/v1alpha1
kind: ExternalModel
metadata: {name: gpt4, namespace: models}
spec:
  provider: openai
  endpoint: api.openai.com
  targetModel: gpt-4o
  credentialRef: {name: openai-credentials}
---
apiVersion: v1
kind: Secret
metadata: {name: openai-credentials, namespace: models}
type: Opaque
stringData: {api-key: "sk-..."}
---
apiVersion: maas.opendatahub.io/v1alpha1
kind: MaaSModelRef
metadata: {name: gpt4-model, namespace: models}
spec:
  modelRef: {kind: ExternalModel, name: gpt4}
```
(raw/maas/docs/content/reference/crds/external-model.md#L58-88)

Internal, non-TLS (cleartext credential warning applies):
```yaml
apiVersion: maas.opendatahub.io/v1alpha1
kind: ExternalModel
metadata:
  name: internal-vllm
  namespace: models
  annotations:
    maas.opendatahub.io/tls: "false"
    maas.opendatahub.io/port: "8000"
spec:
  provider: openai              # protocol compatibility, not the real hosting provider
  endpoint: vllm.internal.example.com
  targetModel: my-model
  credentialRef: {name: vllm-credentials}
```
(raw/maas/docs/content/reference/crds/external-model.md#L96-111)

## Why ExternalModel is a separate CRD from MaaSModelRef

One `ExternalModel` can be referenced by several `MaaSModelRef`s (reuse);
provider-specific config stays out of `MaaSModelRef` entirely (clean
separation); and adding a new external provider needs no `MaaSModelRef`
schema change (extensibility).
(raw/maas/docs/content/reference/crds/external-model.md#L116-120)

## Tested on a live cluster (confidence: tested, RHOAI 3.5, 2026-10-05)

- **This CRD is legacy on 3.5.** A `maas.opendatahub.io/v1alpha1 ExternalModel`
  is converted by the `ipp-legacy-migration` controller (in `payload-processing`)
  into a native `inference.opendatahub.io/v1alpha1` `ExternalProvider`
  (`spec.provider`, `spec.endpoint`, `spec.auth: {type: apikey, secretRef}`) plus
  an `ExternalModel` (`spec.externalProviderRefs[]: {ref.name, targetModel,
  apiFormat: openai-chat, path: /v1/chat/completions, weight}`), both with the same
  name, owned by the legacy object and labeled
  `app.kubernetes.io/managed-by=ipp-legacy-migration`. The legacy object's phase
  becomes `Migrated`. The 3.5 product docs
  (`raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md`) document only
  the native pair; the upstream CRD reference above documents only the legacy one.
- **Co-location.** [[maasmodelref]] resolves `spec.modelRef` only in its own
  namespace (error text: `ExternalModel X not found in namespace Y (checked
  inference.opendatahub.io and maas.opendatahub.io)`). The `Failed` we hit was a
  name typo, not a namespace problem: a `demo-llm` layout reached `Pending`, and a
  `models-as-a-service` layout reached a 200.
- **Credential Secret label.** Without `inference.llm-d.ai/ipp-managed=true` the
  ModelRef still reached `Ready`, and inference returned HTTP 500 `inference error:
  Internal - authType 'apikey' credentials not found` (IPP log:
  `apikey-injection … credentials not found in store`). After labeling, IPP logged
  `Secret added/updated in store` and the next request succeeded — no restart.
- **Native ExternalModel without its provider** logs `ExternalProvider "X" not
  found` / `not ready (phase: Pending)` and creates no route until the provider is
  `Ready`.
- **Body handling.** `max_tokens` reached OpenAI unchanged and a reasoning-class
  model rejected it (400 `unsupported_parameter`); `max_completion_tokens` worked.
- **Token accounting.** `usage.total_tokens` includes `reasoning_tokens`; that is
  what [[maassubscription]] limits count.

## RHOAI 3.5.4 Native `inference.opendatahub.io/v1alpha1` Schema & Multi-Provider API Passthrough (verified 2026-12-14)

Verified against live OpenShift `4.22.22` / RHOAI `3.5.4` CRDs (`externalproviders.inference.opendatahub.io`, `externalmodels.inference.opendatahub.io`) and official RHOAI 3.5 docs (`raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L1980-L2304`, https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.5/html-single/govern_llm_access_with_models-as-a-service/index#configure-routing-external-model-providers_maas-external-models):

- **`ExternalProvider` (`inference.opendatahub.io/v1alpha1`):** Required `spec.provider` (`openai`, `anthropic`, `azure`, `vertex`, `bedrock`), `spec.endpoint` (FQDN only, no scheme/path), `spec.auth` (`type`: `apikey | simple | sigv4 | oauth2`, `secretRef.name` in same namespace with `api-key` data key and label `inference.llm-d.ai/ipp-managed: "true"`), optional `spec.config` map (e.g., Vertex AI `project`, `location`, `anthropicVersion`). Auto-reconciles Istio `Service`, `ServiceEntry`, and `DestinationRule` (`SIMPLE` TLS).
- **`ExternalModel` (`inference.opendatahub.io/v1alpha1`):** Optional `spec.modelName` (defaults to `metadata.name`), required `spec.externalProviderRefs[]` (`ref.name`, `targetModel`, `apiFormat`, `path` supporting `{key}` config templates, optional `weight` `0–100`, optional per-ref `auth` / `config` overrides). Auto-creates `HTTPRoute`.
- **Multi-Provider API Passthrough (Technology Preview):**
  - `apiFormat: openai-chat` (`/v1/chat/completions`) — always translates; supports MaaS subscription token metering and NeMo Guardrails response inspection.
  - `apiFormat: messages` (`/v1/messages`) — **native passthrough** for Anthropic SDK & Claude Code (preserves prompt caching, extended thinking, beta flags, incremental streaming), while still auto-translating incoming `/v1/chat/completions` requests (streaming buffered). Having any `ExternalModel` with `apiFormat: messages` enables `x-api-key` gateway auth cluster-wide.
  - `apiFormat: openai-responses` (`/v1/responses`) — **native passthrough** for OpenAI Responses API & OpenAI Codex. **Observed 2026-12-31 on 3.6.0:** the model became `Failed` with `APIFormatUnsupported: provider "openai" with APIFormat "openai-responses" has no qualified route and credential profile`.
  - Vertex AI Claude (`provider: vertex`, `auth.type: oauth2`, `apiFormat: messages` or legacy `vertex-messages`) — gateway automatically injects `anthropic_version` into body and strips `anthropic-beta` / `anthropic-version` headers plus unsupported fields (`context_management`, `betas`, `mcp_servers`, `service_tier`, `container`, `stream_options`).
- **Single-URL Body-Based Routing:** Pre-auth `ext_proc` extracts `model` from the request body into `X-Gateway-Model-Name`, letting Claude Code (`ANTHROPIC_BASE_URL`) and OpenAI Codex (`OPENAI_BASE_URL`) switch models against one MaaS gateway URL.
- **Documented Limitations:** External models are supported on the **default tenant only**; MaaS subscription token rate limits apply only to `openai-chat` (`messages` / `openai-responses` rely on provider-level limits); NeMo Guardrails response guards inspect OpenAI `choices[]` only; payloads `>16 KB` require OpenShift Service Mesh `>= 3.3.1`.
- **Dashboard UI:** Setting `OdhDashboardConfig` `spec.dashboardConfig.externalModels: true` (Tech Preview) displays **AI hub → Models → Deployments → External models** with expandable provider details (`Provider URL`, `Path`, `Authentication`, `Credential secret`, `API format`, `Target model ID`, `Weight`).

## RHOAI 3.6 GA Google Gemini Patterns (documented 2026-12-21)

Verified against official RHOAI 3.6 docs (`https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/configure-route_inference_traffic_to_external_model_providers`, last modified `2026-11-19`):

- **Option A — Gemini Developer API (Google AI Studio, static API key):** `spec.provider: openai`, `spec.endpoint: generativelanguage.googleapis.com`, `spec.auth: {type: apikey, secretRef: {name: gemini-api-key}}`, `apiFormat: openai-chat`, `path: /v1beta/openai/chat/completions`, `targetModel: gemini-2.5-flash` (or `gemini-2.5-pro`). Avoids hourly OAuth2 token rotation and supports full MaaS token rate limiting.
- **Option B — Google Vertex AI (`vertex-openai`):** `spec.provider: vertex-openai`, `spec.endpoint: <region>-aiplatform.googleapis.com` (e.g., `us-central1-aiplatform.googleapis.com`), `apiFormat: openai-chat`, `path: /v1/projects/{project}/locations/{location}/endpoints/openapi/chat/completions`, `targetModel` **must** use `publisher/model` format (`google/gemini-2.5-flash`, `google/gemini-2.5-pro`). Because Vertex AI OAuth2 tokens expire hourly (and RHOAI 3.6.0 `ai-gateway-controller` accepts `auth.type: apikey`), refresh the Secret `api-key` via `gcloud auth print-access-token` on a schedule.

Procedures: `deliverables/maas-guide/exposing-models.html` (section 5) and `deliverables/rhoai-poc-super-guide/super-guide/guides/external-models-runbook.html` (Module `08`, paired with `deliverables/rhoai-poc-super-guide/gitops/submodules/08-external-models/`).

## Related

- [[azure-openai-maas-http-proxy]] — RHOAI 3.5 native Azure identifier and the forward-proxy integration boundary.

- [[maasmodelref]] — references this CRD via `spec.modelRef.kind: ExternalModel`.
- [[models-as-a-service]] — the governance layer this CRD is a part of.
- [[maas-external-oidc]] — a related but distinct external-identity concern (OIDC for *users calling MaaS*, not credentials for MaaS calling an *external provider*).
