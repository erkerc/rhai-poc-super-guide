---
type: procedure
products: [rhoai, odh, rhcl]
versions: [rhoai-3.5, rhoai-3.6]
sources:
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L249-263
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L1674-1882
  - raw/maas/docs/content/observability/setup.md#L14-184
  - raw/maas/docs/content/install/prerequisites.md#L66-84
  - raw/maas/docs/content/install/troubleshooting.md#L72-109
  - https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/configure-maas_usage_reference
  - observed:2026-12-31 lab cluster, RHOAI 3.6.0, usage logs in Loki
  - observed:2026-10-02 live RHOAI 3.5.1 cluster, captureUser removed then
    reapplied via MaasTenantConfig only, with PromQL verification against the
    Thanos querier backing dashboard-3-maas-usage-admin
verified: 2026-10-02
confidence: documented
---

# MaaS observability and the Usage dashboard

Token consumption, request counts and rate-limit violations, per subscription and
optionally per user, surfaced in the OpenShift AI dashboard under
**Observe & monitor → Metrics → Usage** (3.5: **Dashboard**). Technology Preview.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L1674-1700)

## What it is for, and what it is not for

Showback. Telling a team what they spent, so the conversation about capacity has
numbers in it.

Not billing. The documentation is explicit that these metrics are not
billing-grade and should not drive external invoicing. For chargeback that has to
survive a dispute, read the Limitador metrics endpoint directly rather than going
through Prometheus or the dashboard's CSV export.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L1690-1700)

## Four things must be true

Each is a separate switch, in a separate place, and the dashboard fails
differently depending on which is missing.

**1. User Workload Monitoring.** Without it MaaS reports `Degraded` and no
component metrics are scraped at all.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L112-124)

```bash
oc get cm cluster-monitoring-config -n openshift-monitoring \
  -o jsonpath='{.data.config\.yaml}' | grep enableUserWorkload
```

**2. Kuadrant observability**, which creates the Limitador PodMonitor. Without
it, `authorized_calls` and `limited_calls` never appear.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L1747-1774)

```bash
oc patch kuadrant kuadrant -n kuadrant-system --type=merge \
  -p '{"spec":{"observability":{"enable":true}}}'
oc get podmonitor kuadrant-limitador-monitor -n kuadrant-system
```

Template `01-operators-template.yaml` sets this on the `Kuadrant` CR already.

**3. MaaS telemetry**, which creates the TelemetryPolicy and the Istio Telemetry
that put `subscription`, `model` and `organization_id` labels on those metrics.
Without it the metrics exist but carry no dimension you can group by.
(raw/maas/docs/content/observability/setup.md#L42-87)

Template `10-observability-template.yaml`, or:

```bash
oc patch maastenantconfig default-tenant -n models-as-a-service --type=merge \
  -p '{"spec":{"telemetry":{"enabled":true}}}'
oc get telemetry -n openshift-ingress latency-per-subscription
```

Older MaaS exposes the same settings on `Tenant` rather than `MaasTenantConfig`.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L1775-1800)

**4. The dashboard stack**: Cluster Observability Operator, the OpenTelemetry
operator, DSCI `monitoring.metrics` configured, and
`observabilityDashboard: true` on `OdhDashboardConfig`. Without these the tab
either does not appear or returns 503.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L249-263,
raw/maas/docs/content/install/prerequisites.md#L75-80)

```bash
oc get dscinitialization default-dsci -o json | jq '.status.conditions[]
  | select(.type=="MonitoringReady" or .type=="MonitoringStackAvailable" or .type=="PersesAvailable")
  | {type, status}'
```

All three should be `True`.
(raw/maas/docs/content/observability/setup.md#L16-38)

## The telemetry label switches, and why two of them are off

(raw/maas/docs/content/observability/setup.md#L44-60,
raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L1775-1800)

| Field | Default | |
|---|---|---|
| `captureOrganization` | `true` | organization_id, for showback |
| `captureModelUsage` | `true` | model labels on usage metrics |
| `captureUser` | `false` | usernames on metrics |
| `captureGroup` | `false` | group labels |

`captureUser` and `captureGroup` are the two that turn a bounded metric into an
unbounded one. Cardinality grows with your user count, and enabling `captureUser`
with a large user base can significantly increase the Prometheus database size.
`captureUser` also puts usernames into a metrics store, which is a privacy
decision as much as a capacity one.

They are off by default and the per-user table in the Usage dashboard is empty
until you turn `captureUser` on. That is the trade, stated plainly: you cannot
have per-user showback without per-user cardinality.

## Tested: `captureUser: false` zeroes the whole admin dashboard, not just the per-user table

**`confidence: tested`** — reproduced and fixed on a live RHOAI 3.5.1
cluster, 2026-10-02.

The framing above (and the product docs it's drawn from) suggests
`captureUser` only affects a per-user breakdown table. On this cluster that
undersold it: **every** panel on `dashboard-3-maas-usage-admin` — including
what should be aggregate "total tokens" / "total requests" panels — is
written as

```promql
round(sum by (user, subscription, model) (
  increase(authorized_hits_total{user!=""}[$__range])
))
```

`label!=""` in PromQL excludes any series where that label was never set at
all — not just series where it happens to be an empty string. With
`captureUser: false`, the Kuadrant `TelemetryPolicy` the MaaS controller
generates never attaches a `user` label to `authorized_hits_total` /
`authorized_calls_total` in the first place, so this filter matches **zero
series** and the whole dashboard reads 0 — even though the counters
underneath are correct and rate limiting is working. Confirm which state
you're in before assuming the scrape pipeline itself is broken:

```bash
# the counters have data...
oc exec -n redhat-ods-monitoring statefulset/prometheus-data-science-monitoringstack \
  -c prometheus -- sh -c "curl -sk 'https://localhost:9090/api/v1/query?query=authorized_hits_total'" \
  | jq '.data.result | length'

# ...but none of it carries a "user" label
oc exec -n redhat-ods-monitoring statefulset/prometheus-data-science-monitoringstack \
  -c prometheus -- sh -c 'curl -sk --data-urlencode "query=authorized_hits_total{user!=\"\"}" https://localhost:9090/api/v1/query' \
  | jq '.data.result | length'
# 0 confirms the gap
```

**The fix is exactly the documented flag — patch `MaasTenantConfig`, not the
generated `TelemetryPolicy`.** Verified two ways on this cluster:

```bash
oc patch maastenantconfig default-tenant -n models-as-a-service --type=merge \
  -p '{"spec":{"telemetry":{"metrics":{"captureUser":true}}}}'
```

1. A hand-patch directly on `TelemetryPolicy/maas-telemetry` (adding a
   `user` label expression manually) does work in the moment — Kuadrant
   enforces whatever is on the object — but it is not the source of truth.
   The object is owned by `Config/default` and regenerated from
   `MaasTenantConfig.spec.telemetry`; a hand-edit risks silently reverting
   on the controller's next reconcile. Don't do this.
2. Removing that hand-patch entirely and applying *only* the
   `MaasTenantConfig` patch above, the MaaS controller regenerated
   `TelemetryPolicy.spec.metrics.default.labels.user` **on its own, within
   5 seconds** — using `auth.identity.userid` directly, cleaner than a
   hand-written `has()`-guarded expression. `MaasTenantConfig`'s `Ready`
   condition and the `TelemetryPolicy`'s `Accepted`/`Enforced` conditions
   all stayed `True` throughout: this is a safe, live patch, not a
   disruptive one.

**Only new traffic gets the label — history is not rewritten.** Prometheus
series identity is fixed by the full label set at scrape time. Requests
sent before the patch stay in a series with no `user` label forever;
requests sent after it land in a new series that has one. Expect a step
change at the moment of the fix, not backfilled history — and expect the
first sample of that new series to show `increase() == 0`, because there is
nothing yet to diff against. Wait one more scrape-plus-export cycle (around
60s with the default `limitadorScrapeInterval: 30s`) before concluding the
fix didn't work.

## The metrics underneath

(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L1727-1746)

| Metric | Source | Is |
|---|---|---|
| `authorized_hits` | Limitador | tokens consumed; the only one carrying a `model` label |
| `authorized_calls` | Limitador | successful requests past auth and rate limiting |
| `limited_calls` | Limitador | requests rejected with 429 |
| `istio_request_duration_milliseconds_bucket` | gateway | latency, tagged by subscription |
| `auth_server_authconfig_duration_seconds` | Authorino | auth latency, by policy |

`model` appears only on `authorized_hits`, because of a Kuadrant wasm-shim
limitation. Any query that tries to break requests or 429s down by model will
come back empty, and the metric is not the place to look for why.

## Log-based usage dashboards

A separate, more accurate path: structured access logs rather than metrics,
producing admin and user-scoped Perses dashboards. Tech preview, and it needs
Loki — a `LokiStack` named `usage` with the right OTLP stream labels.
(raw/maas/docs/content/observability/setup.md#L88-141)

```bash
oc patch configs.maas.opendatahub.io default --type=merge \
  -p '{"spec":{"usageLogging":true}}'
```

That creates an EnvoyFilter emitting OTLP access logs, an OpenTelemetry collector
exporting to Loki, a tenancy proxy that scopes non-admin users to their own data,
and two Perses dashboards.

**`confidence: tested`**, 2026-10-02 — on a live RHOAI 3.5.1 cluster with
`usageLogging: true` already set but **no LokiStack installed at all**,
setting the flag alone was not sufficient. The `usage-logs`
`OpenTelemetryCollector` the MaaS controller creates exports with:

```yaml
exporters:
  otlp_http/loki:
    endpoint: https://usage-gateway-http.${env:NAMESPACE}.svc:8080/api/logs/v1/application/otlp
    auth: { authenticator: bearertokenauth }
```

— the standard application-tenant gateway route of a Red Hat OpenShift
Logging `LokiStack`, which MaaS does not deploy itself. With no `LokiStack`
and no `usage-gateway-http` Service, the collector's exporter fails silently
and the Perses `PersesDatasource/usage-logs-all` that reads the logs back
out sits `Degraded`:

```text
configmaps "usage-gateway-ca-bundle" not found
```

— that CA bundle is also meant to arrive via service-ca injection from the
LokiStack gateway, and nothing requests it until one exists.
`usageLogging: true` is necessary but not sufficient: budget installing the
Loki Operator + Red Hat OpenShift Logging Operator + a `LokiStack` (and
aliasing its generated gateway Service as `usage-gateway-http` in the
monitoring namespace) as a separate piece of infrastructure work, not a
one-line patch.

## Verification

Send some traffic, then in the OpenShift console under **Observe → Metrics**
query `authorized_calls`. Empty is expected before any model has been called; it
appears with the first request.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L1793-1800)

Then open the dashboard's **Usage** tab. Overview should show non-zero Total
Tokens and Total Requests; the Token Consumption by User table populates only
with `captureUser: true`.

## Failure

### Tested on 3.6.0: Usage shows a Loki error 400

**`confidence: tested`**, 2026-12-31, RHOAI 3.6.0, `spec.monitoring.usageLogs`.

What you see: **Total tokens**, the chart and the table show `Loki query_range error: 400 Bad Request - pipeline error: 'SampleExtractionErr'`, with `strconv.ParseFloat: parsing "-"`. The other panels work. Loki, its pods and the storage are healthy.

Cause: the panels run `unwrap tokens_total`. One record with `tokens_total="-"` fails the whole query. We sent single requests to a model on the cluster and read the records:

| Request | `model` | `tokens_total` |
| --- | --- | --- |
| `/v1/chat/completions`, with and without streaming, with tools | correct | correct |
| `/v1/messages`, `"stream": true` | correct | correct |
| `/v1/messages`, not streaming | `-` | `-` |

It doesn't depend on a guardrail or on external models: we saw it with an external model before any guardrail existed, with a model that has a guardrail, and with one that has none. Not tested: a cluster that has neither.

Observed in the configuration:

1. The EnvoyFilter `maas-model-access-logs`, which the MaaS controller writes, picks the filter that reads tokens by the path at the start of the chain. It knows `/v1/chat/completions`, `/v1/completions` and `/v1/embeddings`.
2. The ConfigMap `payload-processing-plugins` then rewrites `/v1/messages` to `/v1/chat/completions`. The only condition is the path.
3. The access log checks the path at the end, so it writes a record, but without tokens and model.
4. The script for streaming answers runs after the rewrite, so streaming works.

What to do:

- Select models in the **Model** filter. `model=~".*"` includes `-`, a list of names doesn't. Tested: all panels had numbers again.
- In your own LogQL, add `| tokens_total!="-"` before `unwrap`. Tested.
- Turn on streaming in clients of `/v1/messages`.
- For a lab only, not supported: `guide/manifests/workarounds/usage-dashboard-missing-tokens.yaml` makes three panels of each dashboard skip these records. Applied on December 31, 2026: no error with all filters on **All**. The controller had not reverted it when we looked a few minutes later. We don't know what an operator update does.

The documentation says that token limits don't apply to `/v1/messages` and `/v1/responses` (https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/configure-maas_usage_reference). It doesn't mention the dashboard. We found no known issue for it.

### Tested: rejection data present while the UI is reported empty

**`confidence: tested`, 2026-10-27, a lab cluster, RHOAI 3.6.0-ea.2 /
RHCL 1.5.0.** After the token-budget test recorded in
[[maas-api-401-and-crashloop-errors]], Limitador exposed
`limited_calls{user="admin",subscription="maas-standard",limitador_namespace="demo-llm/qwen38-27b-nvfp4-kserve-route"} 8`.
The data-science Prometheus exposed the corresponding `limited_calls_total`
series; its sampled values increased from 1 to 5 to 8. The installed
`dashboard-3-maas-usage-admin` rate-limited panel used `increase()` with
user/subscription filters and a join to `authorized_hits_total` for the
model filter. Evaluating this calculation with all filters and a one-hour
window returned a nonzero value (~7.66). The dashboard's actual Thanos
datasource also returned a nonzero one-hour rejection increase (~8.14).
These are query-time estimates, not exact event counts. Source: live
PersesDashboard/PersesDatasource reads, Limitador metrics, Prometheus and
Thanos query results.

The browser's selected filters/time window were not inspected, so this
query confirmed the backend pipeline, not the cause of the reported UI
display. No dashboard or cluster configuration was changed.

**Tab returns 503** with `FST_REPLY_FROM_SERVICE_UNAVAILABLE` — the dashboard
cannot reach Perses. Missing COO or OpenTelemetry operators, or DSCI
`monitoring.metrics` unset. This is a dashboard-level error, not a gateway one,
so do not go looking at the Gateway.
(raw/maas/docs/content/install/troubleshooting.md#L101-109)

**No `authorized_calls` / `limited_calls`** — Kuadrant observability is off,
condition 2 above.
(raw/maas/docs/content/install/troubleshooting.md#L87-100)

**Metrics present but `subscription` label empty** — the Istio Telemetry reads
the `X-MaaS-Subscription` header injected by the AuthPolicy. No header injection,
no label.
(raw/maas/docs/content/observability/setup.md#L78-86)

**No metrics at all** — check `prometheus-user-workload` pods are running and
the monitors exist:

```bash
oc get pods -n openshift-user-workload-monitoring
oc get servicemonitor,podmonitor -A | grep -E "(maas|kuadrant|limitador)"
```

(raw/maas/docs/content/install/troubleshooting.md#L72-86)

**Every panel on the admin usage dashboard reads 0, but `authorized_calls` /
`authorized_hits` have data when queried directly** — `captureUser: false`.
See the tested section above; confirm with its two `oc exec ... promql`
one-liners before assuming the scrape pipeline is broken.
(`confidence: tested`, 2026-10-02)

**`usage-logs-all` datasource `Degraded` with
`configmaps "usage-gateway-ca-bundle" not found`** — `usageLogging: true`
was set with no `LokiStack` backing it. See the tested addendum under
Log-based usage dashboards above. (`confidence: tested`, 2026-10-02)

## See also

- [[maastenantconfig]] — full schema for the `captureUser` /
  `captureGroup` / `captureOrganization` / `captureModelUsage` fields
  patched above
- [[maas-dashboard-features]]
- [[maas-subscriptions-and-access-control]]
- [[enabling-maas-on-rhoai]]
- [[collecting-metrics-from-user-workloads]]
