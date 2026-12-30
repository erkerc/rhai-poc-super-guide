---
type: error
products: [rhoai, ocp]
versions: [rhoai-3.5]
sources:
  - "observed:2026-10-21 demo-llm NeMo, collector, ServiceMonitor, PrometheusRule and Perses resources"
  - "observed:2026-10-21 collector metrics endpoint, user-workload Prometheus, Thanos and exact Perses datasource proxy queries"
verified: 2026-10-21
confidence: tested
---

# Guardrails Perses dashboard has empty panels while metrics exist

## Symptom and scope

User reported no guardrail metrics in Perses after adapting
[williamcaban/demo-guardrails](https://github.com/williamcaban/demo-guardrails/tree/202b5f7359a61d74be13e3c36b44e20b48b68a15).
Observed on the RHOAI 3.5 demo-llm sandbox, 2026-10-21. Browser UI inspection
was unavailable; the diagnosis below is based on resource inspection and API
responses for the current cluster-login identity, not a claim about another
viewer's permissions. (Source: user report and observed API checks.)

## What worked

- [[nemo-guardrails]] had tracing enabled with content capture false. Its CR sent
  OTLP gRPC traces to otel-collector:4317; OTEL_METRICS_EXPORTER remained none.
- Collector exposed traces_span_metrics_calls_total on port 8889, with request
  and rail spans and rail_stop attributes. User-workload Prometheus scraped it.
- Thanos recording rules returned guardrails_requests_total=9 and
  guardrails_requests_blocked_total=5, the latter attributed to regex check input.
- The exact Perses proxy for project demo-llm, datasource guardrails-thanos,
  returned the same counters. A five-minute increase query returned about 5.26.
  These are historical query results, not fixed expected deployment values.

(Source: live CRs, collector endpoint and executed Prometheus/Thanos/Perses
queries, 2026-10-21.)

## Confirmed query behavior

The last-minute request rate returned zero. Dividing last-minute blocked rate
by request rate returned NaN. The dashboard uses interval increases/rates, not
accumulated counters, so idle panels can be zero or undefined while counters
remain present. Before blocked traffic arrived, the collector had request and
rail_stop=false series but no blocked series; later a blocked series existed.
(Source: executed queries and two collector/counter snapshots.)

The following guarded expression returned 0 in that idle interval:

```promql
(sum(rate(guardrails_requests_blocked_total{namespace="demo-llm"}[1m])) or vector(0))
/
clamp_min((sum(rate(guardrails_requests_total{namespace="demo-llm"}[1m])) or vector(0)), 1e-9)
```

Displaying idle ratio as zero is a presentation choice; no-traffic block fraction
is undefined. The prepared idle-safe dashboard was not applied or visually tested.

## Diagnose in order

1. Check NeMo tracing in its ConfigMap and OTLP environment in the CR. See
   [[configuring-nemo-guardrails-observability]].
2. Inspect collector logs and Service port prometheus=8889. Query the raw
   endpoint and look for guardrails.request and guardrails.rail counters.
3. In user-workload Prometheus, query the raw counter with namespace=demo-llm.
4. Query the recorded counters through Thanos Querier. The inspected rules run
   in user-workload Thanos Ruler, which enforces namespace labels.
5. Query through the actual Perses proxy with the intended viewer identity.
   Resource Available=True alone is not a data-query verification.
6. Inspect recent interval math and time range before restarting components.

The following administrator command was used for the Thanos check:

```bash
oc exec -n openshift-monitoring deploy/thanos-querier -c thanos-query -- \
  curl -sS -G localhost:9090/api/v1/query --data-urlencode \
  'query=guardrails_requests_total{namespace="demo-llm"}'
```

(Source: executed diagnostic sequence and live ServiceMonitor/ruler configuration.)

## Reusable exports and limits

`deliverables/nemo-qwen3-maas-quickstart/guide.html` steps 11–14 include cleaned
live NeMo tracing configuration, OpenTelemetryCollector, ServiceMonitor,
PrometheusRule, PersesDatasource and PersesDashboard. The optional console UIPlugin
matches the already-enabled source cluster. The live dashboard and the optional
idle-safe variant are separate files. No chat app or continuous traffic generator
was deployed by this investigation. No live resources changed, Secret values
exported, or new inference requests generated. (Source: export operation.)

Related: [[nemo-guardrails]], [[configuring-nemo-guardrails-observability]],
[[collecting-metrics-from-user-workloads]], [[maas-observability-and-usage-dashboard]].
