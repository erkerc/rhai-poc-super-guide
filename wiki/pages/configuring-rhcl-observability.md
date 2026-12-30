---
type: procedure
products: [rhcl]
versions: [rhcl-1.4]
sources:
  - raw/rhcl/1.4/observability.md#L29-433
verified: 2026-10-01
confidence: documented
---

# Configuring Connectivity Link observability

General RHCL observability — dashboards, tracing, access logs — distinct
from [[configuring-nemo-guardrails-observability]] (RHOAI/guardrails-specific)
and from [[mcp-gateway-audit-trail]] (MCP-protocol-specific; same source
guide, Chapter 2). This page is [[kuadrant-cr]]'s own forward-reference
finally being filled in: "observability/tracing... out of scope for this
ingest — see the walkthrough page for pointers."

## What's included

Metrics (Prometheus), tracing (Red Hat build of OpenTelemetry), access logs
(Envoy, with request correlation), and pre-built Grafana dashboards — built
from component metrics, Gateway API state metrics, and standard Envoy
metrics (Envoy runs as part of OpenShift Service Mesh here, as a gateway
deployment). (raw/rhcl/1.4/observability.md#L35-48)

## Enable observability monitoring

One field on the `Kuadrant` CR:

```yaml
apiVersion: kuadrant.io/v1beta1
kind: Kuadrant
metadata: {name: kuadrant-sample}
spec:
  observability:
    enable: true
```
This creates `ServiceMonitor`/`PodMonitor` CRs in Connectivity Link's own
namespace, plus one set per gateway namespace (scraping both the gateway
and its `istio-system`-like system namespace). Monitors are **only created
or deleted, never updated** — delete and let it recreate to pick up
changes. Set `enable: false` and hand-roll your own `ServiceMonitor`/
`PodMonitor` CRs if you need something the defaults don't cover.
(raw/rhcl/1.4/observability.md#L82-100)

**Verify:** `oc get servicemonitor,podmonitor -A -l kuadrant.io/observability=true`

Prerequisite: OpenShift user workload monitoring enabled
(`enableUserWorkload: true` in `cluster-monitoring-config`), plus Grafana
installed separately — not part of the RHCL install.
(raw/rhcl/1.4/observability.md#L62-78)

## Dashboards: three personas, by design

| Dashboard | Grafana ID | Focus |
|---|---|---|
| Platform Engineer | 20982 | policy compliance/governance, resource consumption, error rates, latency/throughput, multi-burn-rate alert templates, multicluster split |
| App Developer | 21538 | per-API latency/throughput, requests/errors by API path (deliberately less policy-focused) |
| Business User | 20981 | requests/sec per API, usage-rate trend |
| DNS Operator | 22695 | — |

(raw/rhcl/1.4/observability.md#L120-163)

Import via **Dashboards → New → Import** (upload JSON / Grafana-dashboard
ID / paste JSON), or automate with a `GrafanaDashboard` CR referencing a
`ConfigMap` mounted at `/etc/grafana/provisioning/dashboards`. **Gotcha:**
for some panels to populate, your `HTTPRoute` objects need `service` and
`deployment` labels matching the actual Service/Deployment name (e.g.
`service=my-app`, `deployment=my-app`) — without these, Istio/Envoy
low-level metrics can't be joined to Gateway API state metrics.
(raw/rhcl/1.4/observability.md#L165-196)

Alerts ship as `PrometheusRule` resources (adjust thresholds to your
environment) plus Sloth-generated SLO alerts, pairable with the [SLO
Grafana dashboard](https://grafana.com/grafana/dashboards/14348-slo-detail/).
(raw/rhcl/1.4/observability.md#L198-202)

## Tracing: control plane vs. data plane are separate, correlate manually

- **Control-plane tracing** — reconciliation loops, internal operator
  behavior. Configured per-Operator via env vars
  (`OTEL_EXPORTER_OTLP_ENDPOINT`, `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT`,
  `OTEL_EXPORTER_OTLP_INSECURE`, `OTEL_SERVICE_NAME`,
  `OTEL_SERVICE_VERSION`) on each of `kuadrant-operator`,
  `authorino-operator`, `limitador-operator` separately — there is no
  single switch. (raw/rhcl/1.4/observability.md#L204-240)
- **Data-plane tracing** — actual request flow through Istio/Authorino/
  Limitador/`wasm-shim`. Needs the OpenShift Service Mesh `Telemetry` CR,
  an `Istio` CR extension provider, and the `Kuadrant` CR's
  `spec.observability.dataPlane`/`.tracing` fields:
  ```yaml
  spec:
    observability:
      dataPlane:
        defaultLevels: [{debug: "true"}]
        httpHeaderIdentifier: x-request-id
      tracing:
        defaultEndpoint: grpc://tempo.tempo.svc.cluster.local:4317
        insecure: true
  ```
  `defaultLevels` controls **trace span filtering sent to the observability
  backend**, not Envoy's own log verbosity — a frequent point of confusion.
  (raw/rhcl/1.4/observability.md#L204-278)
- **Correlation across the two is manual**: note a wall-clock timestamp
  when you apply a policy change, then separately note one when you send a
  test request, and line the two trace timelines up by time. There is no
  automatic trace-ID bridge between control- and data-plane traces.
  (raw/rhcl/1.4/observability.md#L214-221)
- **Known limitation:** trace IDs do **not** propagate into WebAssembly
  modules under OpenShift Service Mesh — requests reaching Limitador lack
  the parent trace ID unless the trace originated outside the mesh. This
  breaks Limitador-to-Authorino/gateway trace correlation specifically.
  (raw/rhcl/1.4/observability.md#L259-261)

## Access logs and request correlation

Enable via the Istio `Telemetry` API (mesh-wide or per-workload, JSON or
text, CEL-filterable e.g. `response.code >= 400` or
`!request.url_path.startsWith("/healthz")`).
(raw/rhcl/1.4/observability.md#L322-357)

Correlation hinges on `x-request-id` — generated per-request by Envoy,
appearing in access logs, traces (as a span attribute), and
(`httpHeaderIdentifier`-configured) Limitador's own log lines. Set
`spec.observability.dataPlane.httpHeaderIdentifier: x-request-id` on the
`Kuadrant` CR to make Limitador's logs carry it too. Bump `Limitador`'s
`spec.verbosity: 3` to actually see per-request log lines including the
`traceparent` field. (raw/rhcl/1.4/observability.md#L293-308, #L402-421)

Walking one `request_id` through Envoy → Authorino → Limitador logs is the
documented worked troubleshooting pattern: Envoy's access log has
`request_id` and `route_name`; Authorino's log has the same `request_id`
plus `identity`; Limitador's log has the same `request_id` in its headers
dump. (raw/rhcl/1.4/observability.md#L422)

## Related

- [[kuadrant-cr]] — the `spec.observability`/`spec.mtls` fields this page fleshes out.
- [[mcp-gateway-audit-trail]] — the MCP-protocol-specific observability chapter from the same source guide (OTel for the MCP gateway, router spans, audit-log JSON schema).
- [[configuring-nemo-guardrails-observability]] — the unrelated RHOAI/TrustyAI tracing feature; do not conflate the two "observability" surfaces.
- [[viewing-traces-in-external-tools]], [[exporting-metrics-to-external-tools]] — the equivalent RHOAI-side procedures for a different telemetry pipeline.
