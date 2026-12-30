---
type: component
products: [rhoai]
versions: [rhoai-3.5]
sources:
  - raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L1542-1571
  - raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L1718-1780
  - raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L1875-1985
  - raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L1986-2033
  - raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L2281-2296
verified: 2026-09-14
confidence: documented
---

# Guardrails Orchestrator (`GuardrailsOrchestrator` CR)

> **Deprecated as of RHOAI 3.5.** The docs label FMS Guardrails "legacy" and say it "will be
> deprecated in a future version of Red Hat OpenShift AI. Use NeMo Guardrails for
> guardrailing" (L1550). Chapter 2 is blunter: FMS Guardrails Orchestrator *is* deprecated in
> 3.5, NeMo Guardrails is the sole recommended framework, and FMS is planned for removal
> (L1371). For a new deployment use [[nemo-guardrails]]; for an existing one see
> [[migrating-from-fms-to-nemo-guardrails]] and [[fms-vs-nemo-guardrails-architecture]].

The TrustyAI Guardrails Orchestrator invokes detections on text-generation inputs and outputs
and performs standalone detections. It is the RHOAI packaging of IBM's open-source
*Foundation Model Stack (FMS) Guardrails Orchestrator*, deployed through a CRD managed by the
TrustyAI Operator (L1544-1548). It is Rust-based (Tokio) (L1562).

- **Kind / API group**: `GuardrailsOrchestrator`, `trustyai.opendatahub.io/v1alpha1`.
- **Namespace**: the model namespace — it is deployed alongside the model it guardrails, not
  in a central one (L1560).
- **Inference path**: User → Orchestrator → vLLM model (L1561).
- **Objects created by the CR**: a service account, deployment, service and route in your
  namespace (L1958, L2030).

## Depends on

- The TrustyAI component set to `Managed` in the [[datasciencecluster]] —
  [[installing-rhoai-components]].
- KServe in `RawDeployment` mode, with `spec.kserve.rawDeploymentServiceConfig` set to
  `Headed` in the DataScienceCluster (L1885-1886). This is a hard prerequisite for the
  detector serving runtime as well; see [[guardrails-detectors]].
- A deployed LLM for chat generation and/or text classification in the same namespace
  (L1887), served via ServingRuntime and InferenceService (KServe CRDs).
- Detector servers — [[guardrails-detectors]].

## Depended on by

- [[guardrails-gateway]] (runs as a sidecar of this pod).
- [[detecting-pii-with-guardrails]], [[detecting-hap-and-prompt-injection]].
- The OGX `trustyai_fms` external provider, which fronts the Orchestrator through the OGX
  API — see [[ogx-server]] and [[detecting-pii-with-guardrails]].

## The Orchestrator ConfigMap

The first thing you define; it is the registry of the model to guardrail and the detector
servers available (L1720). Referenced from `spec.orchestratorConfig`.

```yaml
kind: ConfigMap
apiVersion: v1
metadata:
  name: orchestrator-config
data:
  config.yaml: |
    chat_generation:
      service:
        hostname: <generation_hostname>
        port: <generation_service_port>
        api_token: <api_token_env_var>
        tls: <tls_config_1_name>
    detectors:
      <detector_server_1_name>:
        type: text_contents
        service:
          hostname: "127.0.0.1"
          port: 8080
        chunker_id: whole_doc_chunker
        default_threshold: 0.5
    tls:
      - <tls_config_1_name>:
          cert_path: /etc/tls/<path_1>/tls.crt
          key_path: /etc/tls/<path_1>/tls.key
          ca_path: /etc/tls/ca/service-ca.crt
    passthrough_headers:
      - "authorization"
      - "content-type"
```

Knobs that matter (L1770-1779):

- **`chat_generation`** — the generation model being guardrailed; takes a `service` block.
- **`service`** — the shape every external service uses: `hostname`, `port`, optional
  `api_token` (the *name of an environment variable*, not the token — e.g. `MODEL_TOKEN`
  means the Orchestrator reads `$MODEL_TOKEN` at runtime) and optional `tls` (the name of a
  TLS config defined below; if set, the Orchestrator talks HTTPS to that service).
- **`detectors`** — one entry per detector server, keyed by a name you invent and will
  reference later, so pick descriptive ones. Each needs `type` (only `text_contents` is
  supported in RHOAI as of 3.5), `service`, `chunker_id` (only `whole_doc_chunker` is
  supported as of 3.5) and `default_threshold`. **For the built-in detector the service
  config must always be `hostname: "127.0.0.1"`, `port: 8080`** — it is a sidecar, not a
  separate service. `default_threshold` sets detector sensitivity; recommended values vary by
  algorithm and `0.5` is the documented safe starting point.
- **`tls`** — named TLS configs with `cert_path`, `key_path`, `ca_path`. The OpenShift serving
  CA is mounted at `/etc/tls/ca/service-ca.crt` and the docs recommend using it as `ca_path`.
  Certificates get there via `spec.tlsSecrets`.
- **`passthrough_headers`** — which request headers reach the downstream services. If the
  Orchestrator must talk to authenticated services, `"authorization"` and `"content-type"`
  have to be in this list. This is the field that silently breaks auth when omitted.

## CR fields

```yaml
apiVersion: trustyai.opendatahub.io/v1alpha1
kind: GuardrailsOrchestrator
metadata:
  name: guardrails-orchestrator-sample
  annotations:
    security.opendatahub.io/enable-auth: "true"
spec:
  orchestratorConfig: <orchestrator_configmap>
  guardrailsGatewayConfig: <guardrails_gateway_configmap>
  customDetectorsConfig: <custom_detectors_config>
  autoConfig:
    - <auto_config_settings>
  enableBuiltInDetectors: True
  enableGuardrailsGateway: True
  logLevel: INFO
  tlsSecrets:
    - <tls_secret_1_to_mount>
  otelExporter:
    - <open_telemetry_config>
  env:
    - name: MODEL_TOKEN
      valueFrom:
        secretKeyRef:
          name: api-token-secret
          key: token
  replicas: 1
```

From the parameter tables at L1937-1956:

- `security.opendatahub.io/enable-auth` **annotation** (optional) — when `true`, the routes to
  the Orchestrator, the Guardrails Gateway *and* the built-in detectors all require
  `Authorization: Bearer $xyz`. It is all-or-nothing across the three.
- `orchestratorConfig` (optional) — the ConfigMap above. Can be omitted when using
  `autoConfig`.
- `guardrailsGatewayConfig` (optional) — the [[guardrails-gateway]] ConfigMap. Omit if you are
  not using the gateway or are using `autoConfig`.
- `customDetectorsConfig` (optional) — **development preview**.
- `autoConfig` (optional) — see below.
- `enableBuiltInDetectors` (optional) — injects the built-in detector sidecar (a lightweight
  HTTP server of guardrailing algorithms) into the Orchestrator pod. See
  [[guardrails-detectors]].
- `enableGuardrailsGateway` (optional) — enables the gateway sidecar, which enforces stricter
  access to the exposed endpoints and gives one `/v1/chat/completions` endpoint per configured
  detector pipeline.
- `disableOrchestrator` (optional) — drops the Orchestrator itself from the deployment, for
  standalone built-in-detector use cases such as fronting OGX. **If `disableOrchestrator` is
  `true`, `enableBuiltInDetectors` must also be `true`.**
- `otelExporter` (optional) — `otlpProtocol` (`grpc` default, or `http`), `otlpTracesEndpoint`
  (defaults `localhost:4317` for grpc, `localhost:4318` for http), `otlpMetricsEndpoint`,
  `enableTraces` (default false), `enableMetrics` (default false). Procedure:
  [[configuring-guardrails-otel-exporter]]. Note the CR *field* table calls the trace toggle
  `enableTraces` while the worked example at L2250 writes `enableTracing` — the docs
  contradict themselves; verify against the CRD on your cluster.
- `logLevel` (optional) — `Error`, `Warn`, `Info` (default), `Debug`, `Trace`.
- `tlsSecrets` (optional) — `Secret` names mounted at `/etc/tls/$SECRET_NAME`; each must carry
  `tls.crt` and `tls.key`. These are the paths you then reference from the ConfigMap `tls`
  section.
- `env` (optional) — environment variables injected into **every non-kube-rbac-proxy
  container**: orchestrator, gateway and built-in-detectors alike. This is how `api_token`
  environment-variable names get their values.
- `replicas` — number of Orchestrator pods.

## autoConfig

`autoConfig` lets the TrustyAI controller generate both the orchestrator and gateway
ConfigMaps from what is already in the namespace: it discovers labelled detector services,
handles TLS (discovering, mounting and using credentials for any HTTPS detector or generation
service) and configures the Orchestrator to forward the necessary auth token headers
(L1988). Two fields (L1941, L2022):

- `inferenceServiceToGuardrail` — the name of the vLLM inference service to protect. Must
  match the model name exactly; list candidates with `oc get isvc -n $NAMESPACE`.
- `detectorServiceLabelToMatch` — a label name; every `InferenceService` in the namespace
  carrying `<label>: 'true'` is automatically configured as a detector.

Behaviour worth knowing (L2024-2028):

- Anything you specify manually in `orchestratorConfig` or `guardrailsGatewayConfig` **takes
  precedence** over the generated files.
- With `enableGuardrailsGateway: true` a template gateway config named
  `<ORCHESTRATOR_NAME>-gateway-auto-config` is generated. Editing it redeploys the
  Orchestrator automatically and stamps the label
  `trustyai/has-diverged-from-auto-config` on it. Delete the ConfigMap to regenerate the
  original.
- With `enableBuiltInDetectors: true` the built-in detector server is added to the
  Orchestrator config under the name `built-in-detector`, and sampled into the generated
  gateway config.

**`autoConfig` has no NeMo Guardrails equivalent** — this is the single largest migration gap
(L1530). Everything it generates you will hand-write.

Inspect what it produced:

```
$ oc get guardrailsorchestrator -n <your_namespace>
$ oc get configmap -n <your_namespace> | grep auto-config
$ oc get configmap/<auto-generated config map name> -n <your_namespace> -o yaml
```

## Endpoints

- `/api/v2/chat/completions-detection` — guardrailed chat completions (L1447).
- `/api/v2/text/detection/content` — standalone content detection (L2378, L2510).
- `/health` on the separate `-health` route — see [[deploying-the-guardrails-orchestrator]].
- With the gateway enabled, `/<preset>/v1/chat/completions` per named route
  ([[guardrails-gateway]]).

All `/api/v2/` paths disappear under NeMo, which is OpenAI-compatible `/v1/` only (L1540).

## Metrics

Metrics ship as standard with a Guardrails deployment and are sent to Prometheus (L2285).
As of 3.5 (L2287-2295):

| Metric | Labels | What it counts |
|---|---|---|
| `trustyai_guardrails_orchestrators` | `orchestrator_namespace`, `using_built_in_detectors`, `using_sidecar_gateway` | orchestrators deployed in the cluster, grouped by those attributes |
| `trustyai_guardrails_detections` | `detector_kind` (e.g. `regex`, `sequence_classifier`), `detector_name` (e.g. `credit-card`, `granite-guardian-hap-38m`) | requests to a guardrail function that resulted in a flagged detection |
| `trustyai_guardrails_requests` | same | total requests to a guardrail function |
| `trustyai_guardrails_errors` | same | requests that produced no meaningful result due to an internal error |
| `trustyai_guardrails_runtime` | same | cumulative seconds of a guardrail function — the total latency it has induced over its lifespan |

**This whole family goes away under NeMo Guardrails** (L1534); rebuild dashboards and alerts
on NeMo's OpenTelemetry data before migrating. Scraping these requires user-workload
monitoring — see [[collecting-metrics-from-user-workloads]] and
[[exporting-metrics-to-external-tools]].

Separately, the `otelExporter` path emits `incoming_request_count`, `success_request_count`,
`server_error_response_count`, `client_response_count` and `client_request_duration`
(L2279) — see [[configuring-guardrails-otel-exporter]].

## See also

- [[deploying-the-guardrails-orchestrator]] — the install procedure
- [[guardrails-detectors]] · [[guardrails-gateway]]
- [[migrating-from-fms-to-nemo-guardrails]] · [[fms-vs-nemo-guardrails-architecture]]
- [[detecting-hap-and-prompt-injection]] · [[detecting-pii-with-guardrails]]
