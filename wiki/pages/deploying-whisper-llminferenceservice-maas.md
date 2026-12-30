---
type: procedure
products: [rhoai, odh, rhcl]
versions: [rhoai-3.5, rhaiis-3.5]
sources:
  - raw/kserve/config/crd/full/llmisvc/serving.kserve.io_llminferenceservices.yaml.md#L34757-36069
  - raw/kserve/docs/samples/llmisvc/single-node-gpu/llm-inference-service-qwen2-7b-gpu-no-scheduler.yaml.md#L14-49
  - raw/vllm/docs/serving/online_serving/speech_to_text.md#L14-226
  - raw/vllm/docs/models/supported_models.md#L746
  - raw/rhai-inference/3.5/36-early-access-release-notes.md#L166-168
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L152-169
  - raw/maas/docs/content/configuration-and-management/model-setup.md#L65-154
  - raw/maas/docs/content/configuration-and-management/model-listing-flow.md#L31-47
  - raw/maas/docs/content/user-guide/inference.md#L24-40
  - raw/maas/docs/content/architecture-internals/reconciliation-flow.md#L99-170
  - raw/maas/source-snapshots/c1429115358285ec5f775bd21b4b6ff487e0e524/deployment/base/payload-processing/manager/envoy-filter.yaml.md#L210-315
  - raw/ipp/source-snapshots/91dc39e8900b150b053ab41765cf1a1be89a6b4c/pkg/plugins/model-provider-resolver/plugin.go.md#L176-219
  - raw/kuadrant-operator/doc/reference/tokenratelimitpolicy.md#L153-184
  - rhokp:https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.5/html-single/deploy_models_using_distributed_inference_with_llm-d/index#controlled-deployment-api-reference_distributed-inference (fetched 2026-12-09)
  - rhokp:https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.5/html-single/experimenting_with_models_in_the_gen_ai_playground/index#how-multimodal-input-extends-model-evaluation_rhoai-user (fetched 2026-12-09)
  - observed: live RHOAI 3.5.2 cluster (demo-route-10.apps.example.com, namespace demo-llm, NVIDIA L40S, vllm 0.24.0+rhaiv.15), 2026-12-09
verified: 2026-12-09
confidence: tested
---

# Deploying `openai/whisper-large-v3` as an LLMInferenceService behind MaaS with a custom HTTPRoute

`openai/whisper-large-v3` (`WhisperForConditionalGeneration`) is an encoder-decoder Automatic Speech Recognition (ASR) model (`supports_transcription_only=True` in vLLM). It does **not** serve `/v1/chat/completions` or `/v1/completions`; instead, vLLM exposes OpenAI-compatible audio endpoints (`POST /v1/audio/transcriptions`, `POST /v1/audio/translations`, `GET /v1/realtime` WebSocket) alongside `GET /v1/models` and `GET /health`. (raw/vllm/docs/serving/online_serving/speech_to_text.md#L16-205, raw/vllm/docs/models/supported_models.md#L746)

This procedure deploys Whisper on RHOAI 3.5 as an `LLMInferenceService`, customizes the KServe-managed `HTTPRoute` inline via `spec.router.route.http.spec` to expose its audio methods and `/v1/models` discovery endpoint through `maas-default-gateway`, and publishes it through [[models-as-a-service]] (`MaaSModelRef`, `MaaSAuthPolicy`, `MaaSSubscription`).

> **Live verification (`confidence: tested`, 2026-12-09, RHOAI 3.5.2 on `demo-route-10.apps.example.com`, namespace `demo-llm`, NVIDIA L40S):** Deployed and verified end-to-end. Key live findings that override upstream assumptions:
> 1. **Default RHAII 3.5.2 CUDA image (`vllm 0.24.0+rhaiv.15`) natively includes `vllm[audio]`** — `WhisperForConditionalGeneration` loads cleanly (2.88 GiB VRAM) and registers `POST /v1/audio/transcriptions`, `POST /v1/audio/translations`, and `GET /v1/models` with no custom image override.
> 2. **`EnvoyFilter/disable-ipp-*` is mandatory (not optional) when `payload-processing` is installed.** Without it, `ipp-pre` / `ipp` intercepts `multipart/form-data` boundaries (`--...`) **before** Kuadrant auth and fails every audio POST with `400 inference error: BadRequest - failed to parse request body: invalid character '-' in numeric literal`. Disabling `ipp-pre` and `ipp` per-route via `ExtProcPerRoute` restores `401` on unauthenticated calls and `200 OK` on authenticated `/v1/audio/transcriptions`, `/v1/audio/translations`, and `X-Gateway-Model-Name`-routed `/v1/audio/transcriptions`.
> 3. **`MaaSSubscription.spec.modelRefs[].unlimited` is not declared in the RHOAI 3.5.2 CRD schema** (rejected with `.spec.modelRefs[0].unlimited: field not declared in schema`). Use a high `tokenRateLimits` entry (e.g., `10000000` / `1m`) on RHOAI 3.5.2 instead.
> 4. **Use `/<ns>/<name>/v1/audio/...` or `/v1/audio/...` + `X-Gateway-Model-Name` (not bare `/publishers/...` path).** Calling `/publishers/<ns>/models/<model>/v1/audio/transcriptions` without `X-Gateway-Model-Name` returned `403 subscription ... does not include model publishers/<ns>` because `maas-gateway-auth` parses the first two path segments when the routing header is absent.
> 5. **RHOAI 3.5.2 UI editability metadata:** To make the `LLMInferenceService` editable in the OpenShift AI Dashboard, include labels `opendatahub.io/dashboard: "true"` and `opendatahub.io/genai-asset: "true"`, annotations `openshift.io/display-name`, `openshift.io/description`, `opendatahub.io/connections` (pointing to a hidden `uri-v1` Secret with `URI: hf://openai/whisper-large-v3`), `opendatahub.io/hardware-profile-name`, `opendatahub.io/hardware-profile-namespace`, `opendatahub.io/hardware-profile-resource-version`, `opendatahub.io/model-type: generative`, `opendatahub.io/model-capabilities: '["audio-transcription"]'`, `opendatahub.io/topology-type: workload-single-node`, `serving.kserve.io/stop: "false"`, and `ownerReferences` pointing to the `LLMInferenceService` on both the connection Secret and `MaaSModelRef`.
> 6. **Supported alternative without any `EnvoyFilter` — `Gateway/openshift-ai-inference` (`confidence: tested`, 2026-12-09):** Pointing `spec.router.gateway.refs` and `spec.router.route.http.spec.parentRefs` at `openshift-ai-inference` (`openshift-ingress`) instead of `maas-default-gateway` avoids `payload-processing` (`ipp-pre`/`ipp`) entirely — **no `EnvoyFilter` is required**. Verified `401` unauthenticated (`openshift-ai-inference-authn` Kubernetes `TokenReview` + `SubjectAccessReview`) and `200 OK` on `/demo-llm/whisper-large-v3/v1/models`, `/demo-llm/whisper-large-v3/v1/audio/transcriptions`, `/demo-llm/whisper-large-v3/v1/audio/translations`, and `/publishers/demo-llm/models/openai/whisper-large-v3/v1/audio/transcriptions` via `https://demo-route-13.apps.example.com` (backed by an edge `Route` to `Service/openshift-ai-inference-openshift-default:http`). Trade-off: uses OpenShift/ServiceAccount bearer tokens instead of MaaS API keys/subscriptions, and makes the model eligible as a native namespace-deployed ASR endpoint in the Gen AI Playground.

## Why this differs from a standard chat LLM on MaaS

1. **Omit `spec.router.scheduler` (no llm-d EPP / `InferencePool`).** The [[llm-d-endpoint-picker]] routes JSON LLM completion/chat payloads using prompt prefix hashing and KV-cache metrics. Whisper receives `multipart/form-data` binary audio uploads, so omit `spec.router.scheduler` and route straight to KServe's workload Service (`<llmisvc-name>-kserve-workload-svc`, port `8000`). (raw/kserve/docs/samples/llmisvc/single-node-gpu/llm-inference-service-qwen2-7b-gpu-no-scheduler.yaml.md#L25-27, raw/kserve/docs/samples/llmisvc/agentic-tool-calling/README.md#L123)
2. **Use path-based routing, not body-based routing.** MaaS body-based routing (`POST /v1/chat/completions`) relies on the Inference Payload Processor (IPP) reading a JSON `model` field and matching `/v1/chat/completions`, `/v1/embeddings`, `/v1/messages`, or `/v1/responses`. Audio uploads use `multipart/form-data` on `/v1/audio/*`, so clients must call the path-based per-model URL (`https://maas.<cluster-domain>/<namespace>/<name>/v1/audio/transcriptions`). (raw/maas/docs/content/user-guide/inference.md#L24-40, raw/ipp/source-snapshots/91dc39e8900b150b053ab41765cf1a1be89a6b4c/pkg/plugins/model-provider-resolver/plugin.go.md#L349-363)
3. **Expose `/v1/models` on the custom `HTTPRoute`.** `maas-api` validates model access during `GET /maas-api/v1/models` by probing `<endpoint>/v1/models` with the caller's `Authorization` header and excludes models that do not return `2xx` or `405`. (raw/maas/docs/content/configuration-and-management/model-listing-flow.md#L39)
4. **CRD CEL rule for `ReplacePrefixMatch`.** When using `URLRewrite` with `type: ReplacePrefixMatch` inside `spec.router.route.http.spec.rules`, the KServe CRD enforces `size(self.matches) == 1 && self.matches[0].path.type == 'PathPrefix'` per rule. Keep each path in its own rule entry, and always specify `port: 8000` on every `Service` `backendRef`. (raw/kserve/config/crd/full/llmisvc/serving.kserve.io_llminferenceservices.yaml.md#L8808-8809, #L36063-36069)
5. **Use `unlimited: true` in `MaaSSubscription` (or add a `RateLimitPolicy`).** [[kuadrant-tokenratelimitpolicy]] extracts token counts from JSON pointers such as `/usage/total_tokens`; Whisper audio endpoints return `{"text": "..."}` (or duration usage / plain text) without `usage.total_tokens`. Set `unlimited: true` on the Whisper `modelRef` in [[maassubscription]] so `gateway-default-deny` allows requests while [[maasauthpolicy]] enforces API-key auth, and optionally attach a request-count [[kuadrant-ratelimitpolicy]] to the `HTTPRoute`. (raw/kuadrant-operator/doc/reference/tokenratelimitpolicy.md#L176-184, raw/vllm/docs/serving/online_serving/speech_to_text.md#L86-136)
6. **Gen AI Playground caveat.** As of RHOAI 3.5, MaaS models are **not** supported as ASR endpoints in the Gen AI Playground (`raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L169`). Exposing Whisper through MaaS serves API/SDK/curl consumers (or a Playground Custom Endpoint).

## Preconditions

- RHOAI 3.5 with MaaS enabled and `maas-default-gateway` `Programmed=True` in `openshift-ingress` — see [[enabling-maas-on-rhoai]] and [[maas-gateway-patterns]].
- At least one GPU node (`nvidia.com/gpu: "1"`, 16+ GiB RAM recommended for `openai/whisper-large-v3` ~3 GB FP16 weights + audio buffers).
- A vLLM serving image that includes `vllm[audio]` dependencies (`librosa`, `soundfile`, etc.); verify whether the cluster's default RHOAI vLLM image ships audio extras before omitting `image:`. (raw/vllm/docs/serving/online_serving/speech_to_text.md#L21-23)

## Procedure

### 1. Label the model namespace for MaaS gateway attachment

```bash
export MODEL_NS=llm
oc create namespace "${MODEL_NS}" --dry-run=client -o yaml | oc apply -f -
oc label namespace "${MODEL_NS}" maas.opendatahub.io/gateway-access=true --overwrite
```

Without `maas.opendatahub.io/gateway-access=true`, `maas-default-gateway` rejects the `HTTPRoute` and requests return `404` even when every CR looks healthy. ([[maas-gateway-patterns]])

### 2. Deploy `openai/whisper-large-v3` as an `LLMInferenceService` with an inline custom `HTTPRoute`

`spec.router.route.http.spec` overrides KServe's default `HTTPRouteSpec` while keeping KServe ownership of `<name>-kserve-route` so `maas-controller` discovers it automatically. Check `oc api-resources | grep llminferenceservices` if your cluster defaults to `serving.kserve.io/v1alpha1` instead of `v1alpha2`.

```yaml
apiVersion: serving.kserve.io/v1alpha2
kind: LLMInferenceService
metadata:
  name: whisper-large-v3
  namespace: llm
  annotations:
    opendatahub.io/model-capabilities: '["audio-transcription"]'
spec:
  replicas: 1
  model:
    uri: hf://openai/whisper-large-v3
    name: openai/whisper-large-v3
  router:
    # Omit router.scheduler so audio multipart uploads bypass llm-d EPP
    gateway:
      refs:
        - name: maas-default-gateway
          namespace: openshift-ingress
    route:
      http:
        spec:
          parentRefs:
            - group: gateway.networking.k8s.io
              kind: Gateway
              name: maas-default-gateway
              namespace: openshift-ingress
          rules:
            # Rule 0: OpenAI Audio Transcriptions API
            - matches:
                - path:
                    type: PathPrefix
                    value: /llm/whisper-large-v3/v1/audio/transcriptions
                  method: POST
              filters:
                - type: URLRewrite
                  urlRewrite:
                    path:
                      type: ReplacePrefixMatch
                      replacePrefixMatch: /v1/audio/transcriptions
              timeouts:
                request: 300s
                backendRequest: 300s
              backendRefs:
                - group: ""
                  kind: Service
                  name: whisper-large-v3-kserve-workload-svc
                  port: 8000
                  weight: 1
            # Rule 1: OpenAI Audio Translations API (supported by whisper-large-v3)
            - matches:
                - path:
                    type: PathPrefix
                    value: /llm/whisper-large-v3/v1/audio/translations
                  method: POST
              filters:
                - type: URLRewrite
                  urlRewrite:
                    path:
                      type: ReplacePrefixMatch
                      replacePrefixMatch: /v1/audio/translations
              timeouts:
                request: 300s
                backendRequest: 300s
              backendRefs:
                - group: ""
                  kind: Service
                  name: whisper-large-v3-kserve-workload-svc
                  port: 8000
                  weight: 1
            # Rule 2: Model discovery (required by MaaS GET /maas-api/v1/models probe)
            - matches:
                - path:
                    type: PathPrefix
                    value: /llm/whisper-large-v3/v1/models
                  method: GET
              filters:
                - type: URLRewrite
                  urlRewrite:
                    path:
                      type: ReplacePrefixMatch
                      replacePrefixMatch: /v1/models
              backendRefs:
                - group: ""
                  kind: Service
                  name: whisper-large-v3-kserve-workload-svc
                  port: 8000
                  weight: 1
            # Rule 3 (optional): WebSocket Realtime API (/v1/realtime)
            - matches:
                - path:
                    type: PathPrefix
                    value: /llm/whisper-large-v3/v1/realtime
              filters:
                - type: URLRewrite
                  urlRewrite:
                    path:
                      type: ReplacePrefixMatch
                      replacePrefixMatch: /v1/realtime
              backendRefs:
                - group: ""
                  kind: Service
                  name: whisper-large-v3-kserve-workload-svc
                  port: 8000
                  weight: 1
  template:
    containers:
      - name: main
        # Omit image to use the RHOAI default vLLM image if it ships vllm[audio];
        # otherwise point to a vLLM image with `vllm[audio]` installed.
        env:
          - name: VLLM_MAX_AUDIO_CLIP_FILESIZE_MB
            value: "50"
          # Uncomment only on vLLM 0.25 / RHAII 3.6-ea.2 (not needed on RHAII 3.5.0):
          # - name: VLLM_USE_V2_MODEL_RUNNER
          #   value: "0"
        resources:
          limits:
            cpu: "4"
            memory: 16Gi
            nvidia.com/gpu: "1"
          requests:
            cpu: "2"
            memory: 8Gi
            nvidia.com/gpu: "1"
```

> **Alternative (Bring-Your-Own `HTTPRoute`):** Instead of `spec.router.route.http.spec`, you can create a standalone `HTTPRoute` in namespace `llm` and reference it via `spec.router.route.http.refs: [{name: whisper-large-v3-route}]`. Inline `spec` is preferred for MaaS because KServe still owns `<name>-kserve-route` and manages its lifecycle automatically. Note that `route.http.refs` is incompatible with controlled-deployment traffic splitting (`spec.router.route.group`/`weight`). (rhokp: Deploy models using Distributed Inference with llm-d 3.5, Table 6.8)

### 3. Register with MaaS (`MaaSModelRef`, `MaaSAuthPolicy`, `MaaSSubscription`)

Create the [[maasmodelref]] in the **same namespace** (`llm`) and the [[maasauthpolicy]] + [[maassubscription]] in the **tenant namespace** (`models-as-a-service` for the default tenant):

```yaml
apiVersion: maas.opendatahub.io/v1alpha1
kind: MaaSModelRef
metadata:
  name: whisper-large-v3
  namespace: llm
  annotations:
    openshift.io/display-name: "Whisper Large v3"
    openshift.io/description: "OpenAI Whisper Large v3 speech-to-text and audio translation"
    opendatahub.io/genai-use-case: "audio-transcription"
    opendatahub.io/model-capabilities: '["audio-transcription"]'
spec:
  modelRef:
    kind: LLMInferenceService
    name: whisper-large-v3
---
apiVersion: maas.opendatahub.io/v1alpha1
kind: MaaSAuthPolicy
metadata:
  name: whisper-large-v3-access
  namespace: models-as-a-service
spec:
  modelRefs:
    - name: whisper-large-v3
      namespace: llm
  subjects:
    groups:
      - name: system:authenticated
---
apiVersion: maas.opendatahub.io/v1alpha1
kind: MaaSSubscription
metadata:
  name: whisper-large-v3-subscription
  namespace: models-as-a-service
spec:
  owner:
    groups:
      - name: system:authenticated
  modelRefs:
    - name: whisper-large-v3
      namespace: llm
      unlimited: true
  priority: 10
```

### 4. (If needed) Bypass `payload-processing` `ext_proc` on Whisper multipart audio routes

On MaaS clusters where `EnvoyFilter/payload-processing` runs `envoy.filters.http.ext_proc.ipp` (`failure_mode_allow: false`, `FULL_DUPLEX_STREAMED`) across `maas-default-gateway`, binary `multipart/form-data` uploads may be rejected by IPP's JSON body processor. If transcription calls fail at Envoy before reaching vLLM, apply a route-scoped `EnvoyFilter` disabling `ipp-pre` and `ipp` on the Whisper route rules — the same pattern MaaS itself uses for `maas-api-route` (`<namespace>.<httproute-name>.<rule-index>`). (raw/maas/source-snapshots/c1429115358285ec5f775bd21b4b6ff487e0e524/deployment/base/payload-processing/manager/envoy-filter.yaml.md#L210-230)

First confirm the exact generated `HTTPRoute` name (`oc get httproute -n llm`), then apply (adjusting `<httproute-name>` if different from `whisper-large-v3-kserve-route`):

```yaml
apiVersion: networking.istio.io/v1alpha3
kind: EnvoyFilter
metadata:
  name: disable-ipp-whisper-large-v3
  namespace: openshift-ingress
spec:
  priority: 20
  workloadSelector:
    labels:
      gateway.networking.k8s.io/gateway-name: maas-default-gateway
  configPatches:
    - applyTo: HTTP_ROUTE
      match:
        context: GATEWAY
        routeConfiguration:
          vhost:
            route:
              name: "llm.whisper-large-v3-kserve-route.0"
      patch:
        operation: MERGE
        value:
          typed_per_filter_config:
            envoy.filters.http.ext_proc.ipp-pre:
              "@type": type.googleapis.com/envoy.extensions.filters.http.ext_proc.v3.ExtProcPerRoute
              disabled: true
            envoy.filters.http.ext_proc.ipp:
              "@type": type.googleapis.com/envoy.extensions.filters.http.ext_proc.v3.ExtProcPerRoute
              disabled: true
    - applyTo: HTTP_ROUTE
      match:
        context: GATEWAY
        routeConfiguration:
          vhost:
            route:
              name: "llm.whisper-large-v3-kserve-route.1"
      patch:
        operation: MERGE
        value:
          typed_per_filter_config:
            envoy.filters.http.ext_proc.ipp-pre:
              "@type": type.googleapis.com/envoy.extensions.filters.http.ext_proc.v3.ExtProcPerRoute
              disabled: true
            envoy.filters.http.ext_proc.ipp:
              "@type": type.googleapis.com/envoy.extensions.filters.http.ext_proc.v3.ExtProcPerRoute
              disabled: true
```

Kuadrant `AuthPolicy` remains fully enforced on those routes; only IPP JSON payload inspection is bypassed.

### 5. (Optional) Add request-count rate limiting

Because `TokenRateLimitPolicy` does not meter audio durations without `/usage/total_tokens`, attach a Kuadrant [[kuadrant-ratelimitpolicy]] targeting `whisper-large-v3-kserve-route` in namespace `llm` if you want per-user request-rate governance (for example, 10 transcriptions per minute per authenticated user):

```yaml
apiVersion: kuadrant.io/v1
kind: RateLimitPolicy
metadata:
  name: whisper-large-v3-request-limit
  namespace: llm
spec:
  targetRef:
    group: gateway.networking.k8s.io
    kind: HTTPRoute
    name: whisper-large-v3-kserve-route
  limits:
    audio-per-user:
      when:
        - predicate: request.path.contains("/v1/audio/")
      rates:
        - limit: 10
          window: 1m
      counters:
        - expression: auth.identity.userid
```

## Verification

```bash
# 1. Confirm LLMInferenceService, HTTPRoute, and MaaSModelRef are Ready
oc get llminferenceservice,httproute,maasmodelref -n llm
oc get maasmodelref whisper-large-v3 -n llm \
  -o jsonpath='phase={.status.phase} endpoint={.status.endpoint} route={.status.httpRouteName}{"\n"}'

# 2. Mint a MaaS API key bound to the subscription
CLUSTER_DOMAIN=$(oc get ingresses.config.openshift.io cluster -o jsonpath='{.spec.domain}')
MAAS_URL="https://maas.${CLUSTER_DOMAIN}"
API_KEY=$(curl -sS -H "Authorization: Bearer $(oc whoami -t)" \
  -H 'Content-Type: application/json' -X POST \
  -d '{"name":"whisper-test","expiresIn":"1h","subscription":"whisper-large-v3-subscription"}' \
  "${MAAS_URL}/maas-api/v1/api-keys" | jq -r .key)

# 3. Verify discovery lists Whisper (confirms /v1/models rule + MaaSAuthPolicy)
curl -sS -H "Authorization: Bearer ${API_KEY}" "${MAAS_URL}/maas-api/v1/models" | jq '.data[] | select(.id | contains("whisper"))'

# 4. Verify unauthenticated request is denied (expect 401)
curl -sS -o /dev/null -w '%{http_code}\n' \
  -X POST "${MAAS_URL}/llm/whisper-large-v3/v1/audio/transcriptions" \
  -F "file=@sample.wav" -F "model=openai/whisper-large-v3"

# 5. Transcribe audio via MaaS (expect 200 + JSON text)
curl -sS -X POST "${MAAS_URL}/llm/whisper-large-v3/v1/audio/transcriptions" \
  -H "Authorization: Bearer ${API_KEY}" \
  -F "file=@sample.wav" \
  -F "model=openai/whisper-large-v3" \
  -F "response_format=verbose_json" | jq

# 6. Translate non-English audio to English (expect 200 + JSON text)
curl -sS -X POST "${MAAS_URL}/llm/whisper-large-v3/v1/audio/translations" \
  -H "Authorization: Bearer ${API_KEY}" \
  -F "file=@sample_non_en.mp3" \
  -F "model=openai/whisper-large-v3" | jq
```

## Rollback

```bash
oc delete maassubscription whisper-large-v3-subscription -n models-as-a-service
oc delete maasauthpolicy whisper-large-v3-access -n models-as-a-service
oc delete maasmodelref whisper-large-v3 -n llm
oc delete llminferenceservice whisper-large-v3 -n llm
oc delete envoyfilter disable-ipp-whisper-large-v3 -n openshift-ingress --ignore-not-found
oc delete ratelimitpolicy whisper-large-v3-request-limit -n llm --ignore-not-found
```

## Related

- [[models-as-a-service]] — MaaS governance overview and CR inventory.
- [[maasmodelref]], [[maasauthpolicy]], [[maassubscription]] — full schema references for the MaaS publication CRs.
- [[maas-gateway-patterns]] — `maas-default-gateway` setup and the mandatory `maas.opendatahub.io/gateway-access=true` namespace label.
- [[kuadrant-ratelimitpolicy]] and [[kuadrant-tokenratelimitpolicy]] — request-count vs token-count rate limiting.
- [[triaging-a-maas-request-failure]], [[maas-http-500-errors]], [[maas-api-401-and-crashloop-errors]] — debugging 401/403/404/429/500 failures through MaaS.
- [[using-multimodal-input-in-the-playground]] — Gen AI Playground ASR limitation (MaaS models not supported as Playground ASR endpoints).
- Customer-shareable HTML guide: `deliverables/whisper-llminferenceservice-auth-guide.html` (Red Hat branded standalone guide covering the clean `openshift-ai-inference` `LLMInferenceService` manifest and 3-step Kuadrant/RBAC authentication setup).
