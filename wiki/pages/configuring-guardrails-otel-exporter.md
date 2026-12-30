---
type: procedure
products: [rhoai, ocp]
versions: [rhoai-3.5]
sources:
  - raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L2034-2280
verified: 2026-09-14
confidence: documented
---

# Configuring the OpenTelemetry exporter for the Guardrails Orchestrator

> **FMS Guardrails is deprecated as of RHOAI 3.5** ([[guardrails-orchestrator]]). The
> `spec.otelExporter` field documented here has **no equivalent in NeMo Guardrails**, which
> has OpenTelemetry built in but exposes no CR-level configuration — you configure it through
> environment variables in `spec.env` instead (L1536). See
> [[migrating-from-fms-to-nemo-guardrails]].

Collects traces and metrics from the `GuardrailsOrchestrator` service so you can observe its
behaviour. The pipeline built here is Orchestrator → OpenTelemetry Collector → TempoStack
(traces, read through Jaeger UI) and Prometheus (metrics, read through the OpenShift console).

This is a self-contained pipeline in your own namespace, distinct from the platform-wide
observability stack in [[enabling-observability-stack]] / [[exporting-metrics-to-external-tools]];
if you already run that, you may be able to point `otlpTracesEndpoint` at its collector
instead of building the MinIO/Tempo stack below — the docs do not say so, so treat that as
untested.

## Preconditions (L2040-2043)

- The **Tempo Operator** installed from the software catalog.
- The **Red Hat build of OpenTelemetry** installed from the software catalog.
- A deployed [[guardrails-orchestrator]] and its ConfigMap —
  [[deploying-the-guardrails-orchestrator]].

## Steps

1. **Enable user workload monitoring** (L2047):
   ```
   $ oc -n openshift-monitoring patch configmap cluster-monitoring-config --type merge \
     -p '{"data":{"config.yaml":"enableUserWorkload: true\n"}}'
   ```
   See also [[collecting-metrics-from-user-workloads]].
2. **Deploy MinIO as Tempo's storage backend** (L2048). `minio.yaml` creates a 10Gi PVC, a
   single-replica Deployment of `quay.io/minio/minio:latest` with `MINIO_ROOT_USER=minio` /
   `MINIO_ROOT_PASSWORD=minio123`, and a Service exposing `9000` (api) and `9001` (console).
   The credentials in the docs are demo credentials — do not carry them into production.
   ```
   $ oc apply -f minio.yaml
   $ oc get pods -l app=minio
   ```
   Expected: `minio-*  1/1  Running`.
3. **Create the Tempo storage secret and bucket** (L2103):
   ```
   $ oc create secret generic tempo-s3-secret \
     --from-literal=endpoint=http://minio:9000 \
     --from-literal=bucket=tempo \
     --from-literal=access_key_id=minio \
     --from-literal=access_key_secret=minio123
   $ oc run -i --tty --rm minio-client --image=quay.io/minio/mc:latest --restart=Never -- \
     sh -c "mc alias set minio http://minio:9000 minio minio123 && mc mb minio/tempo"
   ```
4. **Create the TempoStack** (L2103):
   ```yaml
   apiVersion: tempo.grafana.com/v1alpha1
   kind: TempoStack
   metadata:
     name: <tempo_stack_name>
   spec:
     storage:
       secret:
         name: tempo-s3-secret
         type: s3
     storageSize: 1Gi
     resources:
       total:
         limits:
           memory: 2Gi
           cpu: 2000m
     template:
       queryFrontend:
         jaegerQuery:
           enabled: true
   ```
   `jaegerQuery.enabled: true` is what gives you the Jaeger UI used in verification. Sizings
   here are the doc's demo values, not a recommendation.
   ```
   $ oc apply -f tempo.yaml
   $ oc get pods -l app.kubernetes.io/instance=<tempo_stack_name>
   ```
   Expected: compactor, distributor, ingester, querier and query-frontend pods all `1/1
   Running` (L2152).
5. **Create the OpenTelemetryCollector** (L2163). The collector receives OTLP on `4317`
   (gRPC) and `4318` (HTTP) and exports traces to the Tempo distributor and metrics to
   Prometheus:
   ```yaml
   apiVersion: opentelemetry.io/v1beta1
   kind: OpenTelemetryCollector
   metadata:
     name: <otelcol_name>
   spec:
     observability:
       metrics:
         enableMetrics: true
     config:
       exporters:
         otlp:
           endpoint: 'tempo-<tempo_stack_name>-distributor:4317'
           tls:
             insecure: true
         prometheus:
           add_metric_suffixes: false
           endpoint: '0.0.0.0:8889'
           resource_to_telemetry_conversion:
             enabled: true
       processors:
         batch:
           send_batch_size: 10000
           timeout: 10s
         memory_limiter:
           check_interval: 1s
           limit_percentage: 75
           spike_limit_percentage: 15
       receivers:
         otlp:
           protocols:
             grpc:
               endpoint: '0.0.0.0:4317'
             http:
               endpoint: '0.0.0.0:4318'
       service:
         pipelines:
           metrics:
             exporters: [prometheus, debug]
             processors: [batch]
             receivers: [otlp]
           traces:
             exporters: [otlp, debug]
             processors: [batch]
             receivers: [otlp]
     mode: deployment
   ```
   Note the doc's full example also sets `exporters.debug: null` while listing `debug` in both
   pipelines, and includes a `telemetry.metrics` Prometheus reader on port `8888`; reproduce
   the raw source verbatim if you hit a validation error.
   ```
   $ oc apply -f opentelemetry.yaml
   $ oc get pods -l app.kubernetes.io/name=<otelcol_name>-collector
   ```
   Expected: `<otelcol_name>-collector-*  1/1  Running` (L2244).
6. **Point the Orchestrator at the collector** (L2250) by adding `otelExporter` to the
   `GuardrailsOrchestrator` CR:
   ```yaml
   apiVersion: trustyai.opendatahub.io/v1alpha1
   kind: GuardrailsOrchestrator
   metadata:
     name: gorch-test
   spec:
     orchestratorConfig: "fms-orchestr8-config-nlp"
     replicas: 1
     otelExporter:
       otlpProtocol: grpc
       otlpTracesEndpoint: http://<otelcol_name>-collector.<namespace>.svc.cluster.local:4317
       otlpMetricsEndpoint: http://<otelcol_name>-collector.<namespace>.svc.cluster.local:4317
       enableMetrics: true
       enableTracing: true
   ```
   - `otlpProtocol` — `grpc` or `http`. Defaults `grpc`; endpoint defaults are
     `localhost:4317` (grpc) and `localhost:4318` (http) (L1950).
   - **Field-name disagreement in the docs**: the CR parameter table (L1950) names the trace
     toggle `enableTraces`, this worked example (L2250) writes `enableTracing`. Both default
     to false. Check the CRD on your cluster (`oc explain
     guardrailsorchestrator.spec.otelExporter`) before trusting either.
   ```
   $ oc apply -f orchestrator_otel_cr.yaml
   ```

## Verification (L2275-2279)

1. **Traces** — port-forward the Tempo query frontend and use the Jaeger UI:
   ```
   $ oc port-forward svc/tempo-<tempo_stack_name>-query-frontend 16686:16686
   ```
   Browse `http://localhost:16686`, select service **`fms_guardrails_orchestr8`** and click
   **Find Traces**. Send a request through the guardrails service first, or there is nothing
   to find. (Compare [[viewing-traces-in-external-tools]].)
2. **Metrics** — in the OpenShift console Administrator perspective, **Observe → Metrics**,
   query any of: `incoming_request_count`, `success_request_count`,
   `server_error_response_count`, `client_response_count`, `client_request_duration`.

These are distinct from the `trustyai_guardrails_*` Prometheus family described on
[[guardrails-orchestrator]], which is exported independently of this pipeline and which has no
NeMo successor (L1534).

## Rollback

The docs describe none. Removing the `otelExporter` block from the CR and reapplying stops the
export; the Tempo/MinIO/collector objects are independent and can be deleted separately.

## See also

- [[guardrails-orchestrator]] · [[deploying-the-guardrails-orchestrator]]
- [[enabling-observability-stack]] · [[exporting-metrics-to-external-tools]] ·
  [[viewing-traces-in-external-tools]] · [[collecting-metrics-from-user-workloads]]
- [[migrating-from-fms-to-nemo-guardrails]]
