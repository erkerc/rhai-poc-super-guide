---
type: procedure
products: [rhoai]
versions: [rhoai-3.5]
sources:
  - raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L379-412
  - raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L413-422
  - raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L423-439
verified: 2026-09-14
confidence: documented
---

# Configuring OpenTelemetry tracing for NeMo Guardrails

Turn on distributed tracing for a [[nemo-guardrails]] service so you can see
which rail cost what. Without it, a slow guarded request is opaque: you cannot
tell a slow judge model from a slow rail from a slow LLM.
(raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L379-412)

Emitted spans cover per-flow request processing time, LLM call latency and
parameters, input and output rail execution detail, and custom action
performance.

## Preconditions

(raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L379-412)

- RHOAI installed, logged in.
- A model deployed on the model serving platform.
- **A distributed tracing backend already deployed**, such as Grafana Tempo with
  the Jaeger Query UI. See [[enabling-observability-stack]] and
  [[viewing-traces-in-external-tools]].

## Procedure

**1. Put the model configuration and the trace endpoint in one Secret.**

```bash
oc create secret generic nemo-otel-config \
  --from-literal=model-engine=openai \
  --from-literal=model-base-url=https://your-model-predictor.svc.cluster.local:8443/v1 \
  --from-literal=model-name=your-model-name \
  --from-literal=openai-api-key=$(oc create token nemo-guardrails-service-account --duration=336h) \
  --from-literal=tempo-endpoint=http://tempo.observability.svc.cluster.local:4317
```

`model-base-url` **must end with `/v1`**, as everywhere else.
`tempo-endpoint` is your OTLP endpoint. The ServiceAccount comes from
[[deploying-nemo-guardrails-with-an-llm]].

**2. Enable tracing in the configuration.** The interesting part is the
`tracing` block, which sits at the top level of `config.yaml` beside `models`
and `rails`:

```yaml
    tracing:
      enabled: true
      span_format: opentelemetry
      enable_content_capture: true
      adapters:
        - name: OpenTelemetry
```

| Key | Notes |
|---|---|
| `enabled` | switches tracing on |
| `span_format` | `opentelemetry` for OTLP export |
| `enable_content_capture` | captures request and response **content** in spans. **Set `false` in production** |
| `adapters` | `OpenTelemetry` for OTLP-compatible backends |

The same ConfigMap can interpolate the Secret's values through environment
variables, e.g. `engine: ${MAIN_MODEL_ENGINE}` and
`openai_api_base: ${MAIN_MODEL_BASE_URL}`, so no endpoint is written into the
ConfigMap in clear.

**3. Deploy the CR, mapping each Secret key to an env var.**

```yaml
apiVersion: trustyai.opendatahub.io/v1alpha1
kind: NemoGuardrails
metadata:
  name: nemo-otel
  annotations:
    security.opendatahub.io/enable-auth: 'true'
spec:
  nemoConfigs:
    - name: nemo-otel-config
      configMaps:
        - nemo-otel-config
  env:
    - name: MAIN_MODEL_ENGINE
      valueFrom:
        secretKeyRef: {name: nemo-otel-config, key: model-engine}
    - name: MAIN_MODEL_BASE_URL
      valueFrom:
        secretKeyRef: {name: nemo-otel-config, key: model-base-url}
    - name: MODEL_NAME
      valueFrom:
        secretKeyRef: {name: nemo-otel-config, key: model-name}
    - name: OPENAI_API_KEY
      valueFrom:
        secretKeyRef: {name: nemo-otel-config, key: openai-api-key}
    - name: OTEL_EXPORTER_OTLP_ENDPOINT
      valueFrom:
        secretKeyRef: {name: nemo-otel-config, key: tempo-endpoint}
    - name: OTEL_SERVICE_NAME
      value: "nemo-guardrails"
    - name: OTEL_EXPORTER_OTLP_PROTOCOL
      value: "grpc"
    - name: OTEL_METRICS_EXPORTER
      value: "none"
```

| Variable | Notes |
|---|---|
| `OTEL_EXPORTER_OTLP_ENDPOINT` | collector or backend URL |
| `OTEL_SERVICE_NAME` | how the service is named in the tracing UI — this is what you search on |
| `OTEL_EXPORTER_OTLP_PROTOCOL` | `grpc` for best performance with OTLP backends |
| `OTEL_METRICS_EXPORTER` | `none` if you want traces only |

```bash
oc get nemoguardrails nemo-otel -w
```

Wait for `PHASE: Ready`.

## Verification

```bash
export GUARDRAILS_ROUTE=https://$(oc get routes/nemo-otel -o jsonpath='{.status.ingress[0].host}')

curl -k -X POST $GUARDRAILS_ROUTE/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $(oc whoami -t)" \
  -d '{"model": "test", "messages": [{"role": "user", "content": "What is machine learning?"}]}'

oc port-forward -n observability svc/jaeger-query 16686:16686
```

Open `http://localhost:16686` and search for the `nemo-guardrails` service. A
trace shows total request duration, time in input rails, LLM call latency, time
in output rails, and per-span attributes including HTTP method, status code and
(if capture is on) content.

## Span types

(raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L413-422)

| Span | What it is |
|---|---|
| HTTP request span | root span for the whole call to `/v1/chat/completions` or `/v1/guardrail/checks` |
| Input rail spans | one child per input flow, e.g. `detect sensitive data on input`, `self check input` |
| LLM call spans | calls to the configured LLM, with model name and prompt/completion tokens |
| Output rail spans | one child per output flow |
| Custom action spans | any custom Python action you defined |

The LLM call spans are what expose the cost of self-check rails — each
validation is a separate model call, visible with its own token counts. See
[[deploying-nemo-guardrails-with-an-llm]].

## Production considerations

(raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L423-439)

- **`enable_content_capture: false`.** Content capture puts request and response
  bodies into spans — which, on a service whose entire job is catching PII,
  means exporting the PII to your tracing backend.
- Configure sampling in the OpenTelemetry collector for high-traffic services.
- Monitor tracing's own effect on guardrail latency.
- Use the trace data to find slow rails and simplify.

## Rollback

Set `tracing.enabled: false` in the ConfigMap; the service redeploys itself on
the configuration change. Removing the OTEL env vars alone is not enough if
`tracing` stays on.

## See also

- [[nemo-guardrails]]
- [[deploying-nemo-guardrails-with-an-llm]]
- [[enabling-observability-stack]]
- [[viewing-traces-in-external-tools]]
- [[exporting-metrics-to-external-tools]]
- [[enabling-playground-tracing]]

## Tested Perses metrics adaptation (2026-10-21)

A RHOAI 3.5 demo-llm deployment derived Prometheus counters from NeMo request and
rail spans through an OpenTelemetry spanmetrics connector, with user-workload
scraping and Thanos recording rules. The exact Perses datasource proxy returned
both counters. Idle rate division returned NaN despite counters being present.
This supplements the documented tracing procedure above; it does not claim a
native NeMo /metrics endpoint. (confidence: tested; observed collector,
Prometheus/Thanos and Perses queries, 2026-10-21.)

See [[guardrails-perses-dashboard-empty]] for diagnostics and the exported
monitoring guide/manifests.
