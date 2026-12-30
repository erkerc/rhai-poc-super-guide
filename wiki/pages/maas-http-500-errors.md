---
type: error
products: [rhoai, odh, rhcl]
versions: [rhoai-3.4, rhoai-3.5]
sources:
  - raw/maas/docs/content/install/troubleshooting.md#L68-71
  - raw/maas/docs/content/install/troubleshooting.md#L195-203
  - raw/maas/docs/content/install/platform-setup.md#L423-480
  - raw/maas/docs/content/architecture-internals/authentication-internals.md#L20-40
  - raw/maas/docs/content/migration/upgrade-to-3.5.md#L18-73
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L206-240
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L2278-2366
  - raw/rhcl/1.4/troubleshoot.md#L172
  - observed:2026-09-12 gateway istio-proxy access log + authorino log, customer RHOAI 3.5 cluster (gbai-model-mngmt-prod)
  - upstream:models-as-a-service@be5c10d8 maas-api/internal/tenant/handler.go
  - upstream:models-as-a-service@be5c10d8 maas-api/internal/handlers/models.go
  - upstream:models-as-a-service@be5c10d8 maas-api/internal/token/handler.go
  - upstream:models-as-a-service@be5c10d8 maas-api/internal/subscription/handler.go
  - upstream:models-as-a-service@be5c10d8 maas-api/internal/auth/tenant_auth_middleware.go
  - upstream:models-as-a-service@be5c10d8 maas-api/internal/api_keys/handler.go
  - upstream:models-as-a-service@be5c10d8 maas-controller/pkg/controller/maas/maasauthpolicy_controller.go#L730-1170
verified: 2026-09-13
confidence: documented
---

# MaaS returns HTTP 500

The product documentation for 3.4 and 3.5 documents 401, 403, 404 and 429 for
MaaS and says nothing about 500.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L2857-2995)
Everything below therefore comes from the upstream `models-as-a-service`
repository — its troubleshooting guide and its Go source — except the sections marked `confidence: tested`, which were observed on
clusters.

**Sources marked `upstream:` are not in `raw/`.** They are the
[opendatahub-io/models-as-a-service](https://github.com/opendatahub-io/models-as-a-service)
repository at commit `be5c10d8` (2026-09-12). Line numbers there move; the
function names do not.

## The one thing to establish first

A 500 is produced by two completely different things that share a status code:

- **`maas-api` itself** answering a management call (`/maas-api/v1/...`). The
  body is JSON from Go, and `oc logs deploy/maas-api` has a matching `ERROR`
  line at the same second.
- **The gateway** failing to evaluate policy on an inference call
  (`/llm/.../v1/chat/completions` or body-based routing). `maas-api` logs
  nothing, and the model pod logs nothing.

Establish which one before reading further:

```bash
# Does the management API 500 on its own?
curl -sS -o /dev/null -w '%{http_code}\n' \
  -H "Authorization: Bearer $API_KEY" \
  "https://maas.${CLUSTER_DOMAIN}/maas-api/v1/models"

# Does inference 500?
curl -sS -o /dev/null -w '%{http_code}\n' \
  -H "Authorization: Bearer $API_KEY" -H 'Content-Type: application/json' \
  -d '{"model":"<model>","messages":[{"role":"user","content":"hi"}],"max_tokens":8}' \
  "https://maas.${CLUSTER_DOMAIN}/llm/<model>/v1/chat/completions"

# Whoever is unhealthy says so here, within the same second.
oc logs deploy/maas-api -n "$INFRA_NS" --tail=100 | grep -i error
```

`$INFRA_NS` is version-dependent — see
[Namespaces differ between 3.4 and 3.5](#namespaces-differ-between-34-and-35)
below. Get it from the cluster rather than assuming:

```bash
oc get maastenantconfig default-tenant -n models-as-a-service \
  -o jsonpath='{.status.infraNamespace}{"\n"}'
```

(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L325)

---

## 1. `GET /v1/tenants` 500s, and the dashboard says "error loading API Keys"

**`confidence: tested`** — observed on an RHOAI 3.5.0 self-managed cluster,
2026-08-30. This is the one on the list that looks like nothing is wrong.

**Symptom.** The dashboard's API keys page fails to load. `maas-api` is
`Running 1/1` with zero restarts, the Gateway is `Programmed: True`, and the
AuthPolicy and TokenRateLimitPolicy are attached. The dashboard calls
`/v1/tenants` before it lists keys, and that call returns 500:

```json
{"error":"Failed to resolve gateway",
 "details":"Unable to determine external hostname from Gateway status"}
```

with this in the `maas-api` log:

```text
gateway openshift-ingress/maas-default-gateway is not configured with an
external hostname (found internal service name: ...svc.cluster.local).
Please configure the Gateway with spec.listeners[].hostname and use
LoadBalancer service type
```

**Cause.** `extractGatewayMetadata` resolves the tenant's public endpoint from
exactly two places, in order: `spec.listeners[].hostname`, then
`status.addresses[0].value`. It then *rejects* any result ending in
`.svc.cluster.local` rather than return a misleading internal name.
(upstream `maas-api/internal/tenant/handler.go`, `extractGatewayMetadata`)

On the ClusterIP + Route gateway pattern there is no LoadBalancer address, so if
the listener carries no `hostname` the only candidate left is the internal
service name, and the call 500s.

**Second, less obvious variant of the same code path.**
`selectBestListener` skips any listener whose `status.listeners[].attachedRoutes`
is `0`. A Gateway with a perfectly good listener hostname still falls through to
the `status.addresses` branch while no HTTPRoute is attached — during initial
bring-up, or when the model namespace is missing the
`maas.opendatahub.io/gateway-access: "true"` label. Fixing the label makes the
500 disappear on its own, which makes this easy to misdiagnose as flapping.
(upstream `maas-api/internal/tenant/handler.go`, `selectBestListener`)

**Diagnose.**

```bash
oc get gateway maas-default-gateway -n openshift-ingress \
  -o jsonpath='{range .spec.listeners[*]}{.name}{" host="}{.hostname}{" port="}{.port}{"\n"}{end}'
oc get gateway maas-default-gateway -n openshift-ingress \
  -o jsonpath='{range .status.listeners[*]}{.name}{" attachedRoutes="}{.attachedRoutes}{"\n"}{end}'
oc get gateway maas-default-gateway -n openshift-ingress \
  -o jsonpath='{.status.addresses}{"\n"}'
```

A 500 is expected when every listener shows an empty `host` **and**
`status.addresses` holds a `.svc.cluster.local` value, or when every listener
shows `attachedRoutes=0`.

**Fix** (ClusterIP + Route pattern), setting the listener hostname to the Route
host:

```bash
ROUTE_HOST=$(oc get route maas-gateway-route -n openshift-ingress -o jsonpath='{.spec.host}')
oc patch gateway maas-default-gateway -n openshift-ingress --type=json \
  -p "[{\"op\":\"add\",\"path\":\"/spec/listeners/0/hostname\",\"value\":\"${ROUTE_HOST}\"}]"
```

**This contradicts the upstream install guide**, which says not to put a
`hostname` on a MaaS Gateway listener because it causes TLS/SNI problems.
(raw/maas/docs/content/install/maas-setup.md#L304-305) That warning is written
for the **LoadBalancer** pattern. On the ClusterIP + Route pattern the Route host
and the listener hostname are the same string, so SNI matches. The patch is safe
while the controller-generated HTTPRoutes carry no hostnames of their own — a
route with no hostname attaches to any listener hostname. Check before patching:

```bash
oc get httproute -A -o jsonpath='{range .items[*]}{.metadata.namespace}/{.metadata.name}: {.spec.hostnames}{"\n"}{end}'
```

See [[maas-gateway-patterns]].

---

## 2. `AUTH_FAILURE` with an `exceptionCode` — a 500 that is really an auth-plumbing failure

**Symptom.** A management endpoint returns **500** (not 401) with:

```json
{"error":"Exception thrown while generating token",
 "exceptionCode":"AUTH_FAILURE","refId":"001"}
```

**Cause.** `maas-api` trusts Authorino to inject the caller's identity as
request headers, and treats their absence as a server misconfiguration rather
than as a client authentication failure. The `refId` names the missing piece:

| `refId` | Meaning |
|---|---|
| `001` | `X-MaaS-Username` header missing or empty |
| `002` | `X-MaaS-Group` header missing or empty |
| `003` | `X-MaaS-Group` present but unparsable (expected form `[group1 group2]`) |

(upstream `maas-api/internal/token/handler.go`; header names in
`maas-api/internal/constant/const.go`)

So a 500 here means the request reached `maas-api` **without passing through a
working Authorino evaluation**. In order of likelihood:

1. **RHCL v1.4.0.** A Wasm shim bug stops auth calls reaching Authorino. The
   upstream troubleshooting guide records the same symptom — management
   endpoints return `AUTH_FAILURE` while inference endpoints keep working.
   Upgrade to v1.4.1 or later.
   (raw/maas/docs/content/install/troubleshooting.md#L195-203,
   raw/maas/docs/content/install/prerequisites.md#L29-33)
   Inference "working" here means working *unauthenticated*; treat a 1.4.0
   cluster as open at the gateway until it is upgraded.
2. The `maas-api-auth-policy` AuthPolicy is not attached to the maas-api
   HTTPRoute, or is not `Enforced`.
3. Something is reaching the Service directly, bypassing the Gateway.

```bash
oc get subscription -A -o custom-columns='NS:.metadata.namespace,NAME:.metadata.name,CSV:.status.currentCSV' | grep -iE 'rhcl|kuadrant'
oc get authpolicy -A | grep maas-api
oc get authpolicy maas-api-auth-policy -n "$INFRA_NS" \
  -o jsonpath='{range .status.conditions[*]}{.type}={.status} {.message}{"\n"}{end}'
```

A related and *separate* trap: a missing user context inside `maas-api` produces
a plain `{"error":{"message":"Internal server error","type":"server_error"}}`
from `/v1/models` and `/v1/subscriptions` with the log line
`User context not found - ExtractUserInfo middleware not called`. Same root
cause, different message.
(upstream `maas-api/internal/handlers/models.go`,
`maas-api/internal/subscription/handler.go`)

---

## 3. Management-API 500s that mean the database is unreachable

**Symptom.** Model listing works; anything touching API keys 500s with a flat
message:

```json
{"error":"Failed to create API key"}
```

Also seen: `Failed to retrieve API key`, `Failed to revoke API key`,
`Failed to search API keys`, `Key revoked but failed to retrieve metadata`.
(upstream `maas-api/internal/api_keys/handler.go`)

**Cause.** API keys are the only MaaS object stored in PostgreSQL. If the
connection is refused, the credentials are wrong, or `sslmode=require` is set
against a server without TLS, key operations 500 while everything backed by the
Kubernetes API keeps working.

If the database is unreachable **at startup** you get a `CrashLoopBackOff`
instead of 500s, because `maas-api` blocks on connecting and running the schema
migration — see [[maas-api-401-and-crashloop-errors]]. Getting 500s rather than a
crash-loop means the database was reachable when the pod started and is not now.

```bash
oc logs deploy/maas-api -n "$INFRA_NS" --tail=100 | grep -iE 'database|postgres|migrat|dial|refused'
oc get secret maas-db-config -n "$INFRA_NS"
```

See [[maas-postgresql-setup]].

---

## 4. Management-API 500s that mean `maas-api` cannot reach the Kubernetes API

**Symptoms and their handlers:**

| Response | Handler | Means |
|---|---|---|
| `{"error":"Failed to fetch Gateway","details":"Unable to query Gateway resource"}` | `tenant/handler.go` | Gateway GET failed with an error that is *not* NotFound, Forbidden or Timeout. NotFound gives 404, Forbidden 403, Timeout 504 — so a 500 here is an apiserver or client problem, not RBAC. |
| `{"error":"Authorization check failed","details":"Unable to verify authenticated user status"}` | `auth/tenant_auth_middleware.go` | The `SubjectAccessReview` create call failed. The `maas-api` ServiceAccount cannot create SARs, or the apiserver is unreachable. |
| `{"error":{"message":"Failed to list models","type":"server_error"}}` | `handlers/models.go` | Listing from the `MaaSModelRef` informer cache failed. |
| `{"error":{"message":"Failed to get subscriptions","type":"server_error"}}` | `handlers/models.go` | Subscription selector failed for a user-token request. |
| `{"error":{"message":"Subscription system not configured","type":"server_error"}}` | `handlers/models.go` | No subscription selector is wired up at all — a deployment/flag problem, not a data problem. |
| `{"error":{"message":"Failed to list subscriptions","type":"server_error"}}` | `subscription/handler.go` | `GetAllAccessible` failed. |

```bash
oc get events -n "$INFRA_NS" --sort-by=.lastTimestamp | tail -20
oc get clusterrole,clusterrolebinding | grep maas
oc auth can-i create subjectaccessreviews \
  --as=system:serviceaccount:"$INFRA_NS":maas-api
```

(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L2290-2300)

---

## 5. Inference 500s that only happen under load

**`confidence: tested`** — confirmed on a customer RHOAI 3.5 cluster
(`gbai-model-mngmt-prod`, gateway `maas-default-gateway-openshift-default`),
2026-09-12. See [Confirmed signature](#confirmed-signature-2026-09-12) below.

**Symptom.** Single requests succeed. A burst produces a mix of 200, 500 and
503, with no error in the model pod and none in `maas-api`.

**Cause.** RHCL configures the Kuadrant Wasm plugin with an authentication
service timeout of `200ms`. Under concurrency the auth call exceeds it and
gateway policy evaluation fails.
(raw/maas/docs/content/install/troubleshooting.md#L68-71,
raw/maas/docs/content/install/platform-setup.md#L423-425)

**Fix.** Raise `AUTH_SERVICE_TIMEOUT` to `2s` on the RHCL operator Subscription.
Three patch shapes exist depending on whether `spec.config` and
`spec.config.env` already exist; the Subscription is `kuadrant-operator` in
`kuadrant-system` on a manual install and commonly `rhcl-operator` in
`rh-connectivity-link` on RHOAI-managed clusters.
(raw/maas/docs/content/install/platform-setup.md#L427-480)

```bash
oc patch subscription rhcl-operator -n rh-connectivity-link --type='json' -p='[
  {"op":"add","path":"/spec/config/env/-","value":{"name":"AUTH_SERVICE_TIMEOUT","value":"2s"}}
]'
```

Keep it as low as the workload allows — the same value also delays how quickly a
genuinely failed auth call returns.

This is the only 500 whose fix is a tuning value rather than a correction. Do not
reach for it first: confirm the errors track concurrency and not any particular
user, key, or model.

### Confirmed signature (2026-09-12)

Taken from gateway `istio-proxy` access logs and the Authorino log on a
customer cluster. Four things identify this failure and no other:

1. **The 500 never reaches the model.** In the Envoy access log the response
   flags field is empty — no `via_upstream` — and the upstream host is `-`:

   ```text
   "POST /<ns>/<model>/v1/chat/completions HTTP/1.1" 500 -  - "-" 127 23 206 - ... "-" outbound|54321||...-inference-pool-...
   ```

   The 23-byte body is Envoy's own, not the model's. vLLM logs only `200 OK`
   over the same window.

2. **The duration is pinned at the timeout, not scattered.** 543 local 500s:
   243 at 201 ms, 164 at 202 ms, 45 at 200 ms, the rest 203-235 ms. A failing
   evaluator gives a spread; a timeout gives a cliff at the configured value —
   here the 200 ms `AUTH_SERVICE_TIMEOUT` default.

3. **Authorino reports `UNAVAILABLE`, not a denial.** One line per 500, gRPC
   code 14, because Envoy cut the ext_authz stream mid-evaluation:

   ```text
   "msg":"outgoing authorization response","authorized":false,"response":"UNAVAILABLE","object":{"code":14}
   ```

   Real auth failures in the same log are `UNAUTHENTICATED` and map to 401.
   Over 24 h: 11487 `OK`, 542 `UNAVAILABLE`, 145 `UNAUTHENTICATED` — a 4.5%
   error rate that is invisible in single-request testing.

   ```bash
   oc logs -n kuadrant-system -l authorino-resource=authorino --tail=20000 \
     | grep -c UNAVAILABLE
   ```

4. **It tracks concurrency, not identity.** Failures appear at a median of
   9.5 incoming authorization requests/second against an overall median of 4,
   and the worst second took 100 requests and failed 85 of them. Successes and
   failures interleave for the same route, the same key and the same model.

**Adjacent effect worth knowing.** The same burst that trips the auth timeout
can push a backend out of its endpoint slice — 166 `503 UH no_healthy_upstream`
on an embeddings route inside one minute of the same load test, while the
chat-completions route on the same gateway kept returning 200. Raising the
timeout does not fix that; it is a readiness-probe and replica-count problem on
that model. Do not read those 503s as evidence against this diagnosis.

---

## 6. Inference 500s at every concurrency level

If inference 500s consistently, the auth filter is failing rather than timing
out. Work through the chain the AuthPolicy actually uses.

**The chain.** The controller-generated gateway AuthPolicy authenticates the
caller, then calls `maas-api` over HTTPS at
`POST https://maas-api.<infra-ns>.svc.cluster.local:8443/internal/v1/subscriptions/select`
(and `/internal/v1/api-keys/validate` for API keys) as an Authorino *metadata*
fetch.
(raw/maas/docs/content/architecture-internals/authentication-internals.md#L20-40;
upstream `maas-controller/pkg/controller/maas/maasauthpolicy_controller.go`,
`buildGatewayAuthPolicySpec`)

**What this rules out.** The select endpoint returns HTTP 200 for *every*
outcome, including its own internal errors, because Authorino expects 200 with
metadata fields rather than HTTP error codes. The generated AuthPolicy defines
only two denial responses: `unauthenticated` → 401 and `unauthorized` → 403,
where the 403 body carries `auth.metadata["subscription-info"].error`.
(upstream `maas-api/internal/subscription/handler.go`, `SelectSubscription`;
`maasauthpolicy_controller.go`)

So: **no subscription, no access, unhealthy model and wrong groups all surface as
403, never as 500.** A 500 means the metadata fetch itself failed — connection
refused, TLS failure, or timeout — or the filter is not there at all.

```bash
# 1. Is maas-api answering on the internal port at all?
oc get endpoints maas-api -n "$INFRA_NS"
oc logs deploy/maas-api -n "$INFRA_NS" --tail=100 | grep -i 'subscriptions/select'

# 2. Is Authorino healthy, and is it logging the metadata call?
oc get pods -n kuadrant-system -l authorino-resource=authorino
oc logs -n kuadrant-system -l authorino-resource=authorino --tail=100

# 3. Is the Envoy-to-Authorino TLS hop configured?
oc get gateway maas-default-gateway -n openshift-ingress \
  -o jsonpath='{.metadata.annotations}{"\n"}'
# expect security.opendatahub.io/authorino-tls-bootstrap: "true"

# 4. Is the policy actually on the data plane? Empty output means traffic is
#    bypassing every policy.
oc port-forward deploy/maas-default-gateway-openshift-default -n openshift-ingress 15000:15000
curl -s localhost:15000/listeners
```

(step 4: raw/rhcl/1.4/troubleshoot.md#L172)

If the AuthPolicy reports `Enforced=False`, fix that before anything else:

```bash
oc get authpolicy -A -o jsonpath='{range .items[*]}{.metadata.namespace}/{.metadata.name}: {range .status.conditions[*]}{.type}={.status} {end}{"\n"}{end}'
```

---

## 7. The 500 is the model's own

The gateway forwards a backend 500 unchanged. Before blaming MaaS, call the model
Service directly from inside the cluster, bypassing gateway and policy entirely:

```bash
oc run curl-test --rm -it --image=registry.access.redhat.com/ubi9/ubi-minimal \
  -n "$MODEL_NS" --restart=Never -- \
  curl -sS -o /dev/null -w '%{http_code}\n' \
  -X POST "http://<model-svc>:8080/v1/chat/completions" \
  -H 'Content-Type: application/json' \
  -d '{"model":"<model>","messages":[{"role":"user","content":"hi"}],"max_tokens":8}'
```

Same 500 there means it is vLLM's — out of KV cache, a bad
`max_model_len`, a chat template that does not accept the request shape — and
belongs in the model's own logs, not in MaaS.

```bash
oc logs -n "$MODEL_NS" -l app.kubernetes.io/name=<model> --tail=100
```

---


## 8. `500 NC cluster_not_found` for a migrated external model

**confidence: tested — read-only diagnosis, 2026-10-21, RHOAI 3.5 sandbox.**
Observed sources: live `demo-llm` ExternalModel (both API groups),
ExternalProvider, HTTPRoute, Service, ServiceEntry, DestinationRules and
`openshift-ingress/maas-default-gateway-openshift-default-58c57db987-phw78`
Envoy `config_dump`. Remediation has not been applied or tested.

Symptom supplied by the user:

```text
"POST /v1/chat/completions HTTP/2" 500 NC cluster_not_found
route: demo-llm.guarded-qwen3.1
```

The live route selects `outbound|443||nemo-quickstart.demo-llm.svc.cluster.local`,
but the active Envoy cluster list contains only
`outbound|80||nemo-quickstart.demo-llm.svc.cluster.local` for that backend.
The NeMo Service exposes 80 -> 8000. This confirms the immediate missing-cluster
cause, before any request reaches NeMo. The HTTPRoute reports Accepted and
ResolvedRefs, and MaaSModelRef Ready, despite the data-plane inconsistency.
(Source: observed resources and config_dump above.)

The legacy `maas.opendatahub.io` ExternalModel has HTTP/80 annotations, but the
migrated native ExternalModel/ExternalProvider have no corresponding annotations.
Generated alias Service, HTTPRoute and ServiceEntry use 443/HTTPS; a generated
DestinationRule originates SIMPLE TLS. This records the observed configuration
mismatch; it does not establish whether annotations were dropped during migration
or whether the installed native controllers implement the documented settings.
(Source: observed resources above.)

A second provider, `guarded-qwen38`, targets the same NeMo hostname and owns a
SIMPLE TLS DestinationRule. The active port-80 Envoy cluster cites that rule and
has an upstream TLS transport. Correcting only the HTTPRoute port therefore does
not resolve all observed HTTP-versus-HTTPS inconsistencies.
(Source: observed DestinationRule and config_dump above.)

Diagnostic commands, scoped to this observed deployment:

```bash
oc get svc nemo-quickstart,guarded-qwen3 -n demo-llm -o yaml
oc get httproute guarded-qwen3 -n demo-llm -o yaml
oc get externalmodels.maas.opendatahub.io guarded-qwen3 -n demo-llm -o yaml
oc get externalmodels.inference.opendatahub.io guarded-qwen3 -n demo-llm -o yaml
oc get externalproviders.inference.opendatahub.io guarded-qwen3 -n demo-llm -o yaml
oc get serviceentry,destinationrule -n demo-llm -o yaml
oc exec -n openshift-ingress \
  maas-default-gateway-openshift-default-58c57db987-phw78 -c istio-proxy -- \
  pilot-agent request GET config_dump
```

Required repair state (inferred, untested): controller-owned backend references
must agree on NeMo's HTTP service port, and every applicable DestinationRule for
that hostname must agree with the HTTP backend. Verify the installed native
controller's configuration mechanism before editing generated resources. The
RHOAI 3.5 guide documents TLS/port annotations on native ExternalModel, but the
legacy object already carrying those annotations did not yield that state here.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L2248;
observed resources above.)

After repair, verify the selected route cluster exists in Envoy, the port-80
cluster has no upstream TLS origination, and repeat a MaaS chat request to confirm
a backend response. No successful repair/request is claimed by this record.
See [[externalmodel]], [[nemo-guardrails]], [[triaging-a-maas-request-failure]].

### Release-source follow-up: route workaround (not executed)

Source inspection at `red-hat-data-services/ai-gateway-payload-processing`
`92643aec8287a59922a4ed76fe1045dbb9f88f78` (`rhoai-3.5`) confirms
`externalprovider/reconciler.go` sets `port := ctrlcommon.DefaultTLSPort` and
always builds a SIMPLE TLS DestinationRule. `externalmodel/reconciler.go` also
uses `DefaultTLSPort`; `legacymigration/reconciler.go` propagates endpoint/spec
changes but not legacy connection annotations. This explains the observed state;
the exact installed image's source revision was not independently resolved.
Source: https://github.com/red-hat-data-services/ai-gateway-payload-processing/tree/92643aec8287a59922a4ed76fe1045dbb9f88f78/pkg/controller

A repeat read showed `enable-auth="false"` and Service 80 -> 8000, while the
original NeMo Route still used `reencrypt`. Do not assume that old Route can
forward to the now-HTTP service. (confidence: tested, read-only cluster
observations, 2026-10-21.)

Proposed workaround (confidence: inferred, untested): create an independent edge
TLS Route to NeMo's named service port, then change the *legacy* ExternalModel
endpoint to that Route hostname so migration propagates it. The gateway's
HTTPS/443 assumptions then match the edge Route; the router forwards HTTP to
NeMo. This changes the transport topology, rather than asserting an unsupported
HTTP annotation has taken effect. Keep the existing credential Secret.

```bash
oc create route edge nemo-maas -n demo-llm \
  --service=nemo-quickstart --port=nemo-quickstart --insecure-policy=Redirect
NEMO_HOST=$(oc get route nemo-maas -n demo-llm -o jsonpath='{.spec.host}')
oc patch externalmodels.maas.opendatahub.io guarded-qwen3 -n demo-llm \
  --type=merge -p "{\"spec\":{\"endpoint\":\"${NEMO_HOST}\"}}"
```

Verify native provider endpoint, HTTPRoute Host rewrite and generated ServiceEntry
and DestinationRule now target that Route host; then repeat the MaaS request.
The old same-host `guarded-qwen38` TLS rule targets the internal DNS name, so it
should no longer govern the new Route host (inference; validate config_dump).
Rollback: restore the legacy endpoint to
`nemo-quickstart.demo-llm.svc.cluster.local`, then delete `route/nemo-maas`.
Restoring it restores the previously failing configuration, not a working setup.

### Recreated model: upstream router 503 replaces missing-cluster failure

**confidence: tested — read-only diagnosis, 2026-10-21, same sandbox.**
The recreated provider points at
`demo-route-7.apps.example.com`.
Gateway access logs at 13:40:58Z and 13:41:11Z show `503 - via_upstream`,
upstream `13.58.99.253:443`, and the corresponding existing HTTPS cluster.
A direct HTTPS GET `/v1/models` returns router HTML `503 Service Unavailable` /
`Application is not available`. Thus this is a different failure from `NC`.
(Source: live provider/HTTPRoute, gateway logs and direct curl response.)

The original Route still has `termination: reencrypt`; NeMo auth is false,
Service port is 80 targeting pod port 8000, and EndpointSlice names a running
ready NeMo pod. Pod logs show successful HTTP `GET /` readiness calls and
`Invalid HTTP request received` warnings. Together these identify an HTTPS-to-HTTP
mismatch between the router and NeMo. (Source: live Route, NemoGuardrails,
Service, EndpointSlice, Pod and container logs.)

Immediate repair candidate (inferred, not executed): change that Route's TLS
termination to `edge`, then GET its HTTPS root and repeat a MaaS chat request.
Because the Route is operator-owned, an independent edge Route plus a provider
endpoint update is the persistent alternative described above.

```bash
oc patch route nemo-quickstart -n demo-llm --type=merge \
  -p '{"spec":{"tls":{"termination":"edge"}}}'
curl -i https://demo-route-7.apps.example.com/
```

A separate direct pod HTTP check of `/v1/models` returned JSON 502
`{"detail":"MAIN_MODEL_BASE_URL is not set"}`; it is therefore not a suitable
health check for this deployment. That application response is distinct from
the router HTML 503 and does not establish that chat completions fail.
(Source: direct loopback HTTP request with urllib proxy handling disabled.)
No cluster configuration changed; the proposed edge repair is not claimed tested.

### Edge Route recovery and reusable export

**confidence: tested — read-only observations, 2026-10-21.** A later Route read
shows `termination: edge`. Gateway access logs at 13:46:22Z–13:46:45Z show
HTTP 200 `via_upstream` for `demo-llm.guarded-qwen3.1`. Adjacent warnings say
`Missing json property: /usage/total_tokens`. This confirms transport recovery
but does not verify response quality, guardrail behavior or token accounting.
(Source: live Route and gateway access logs.)

Cleaned live manifests, separate native alternatives/generated references and
an HTML deployment guide are saved under
`deliverables/nemo-qwen3-maas-quickstart/`. The guide calls out input-only rails,
the preserved `models/` model-name prefix, credentials/model weights excluded,
and the unverified token accounting. Local syntax checks passed; a fresh install
and server admission validation were not performed. No live resources were
changed by the export operation. See [[nemo-guardrails]], [[externalmodel]].

### Authenticated NeMo replaces the earlier edge workaround

**confidence: tested — live configuration read, 2026-10-21.** The user enabled
`security.opendatahub.io/enable-auth: "true"`. A fresh read confirms NeMo Ready,
an operator-created `reencrypt` Route, and the replacement Service on port 443
targeting kube-rbac-proxy 8443. The native provider remains Ready and references
`nemo-proxy-cred`, key `api-key`; the legacy model references the same Secret.
(Source: live NemoGuardrails, Route, Service, ExternalProvider and legacy
ExternalModel reads. Secret values were not read.)

The user reports supplying the NeMo auth token in the provider Secret. The token
subject and expiry were not inspected, and no new inference call was made during
the export update. The old edge workaround above applies only to the earlier
unauthenticated HTTP service; it must not be applied to this authenticated TLS
proxy service. The guide now uses the operator's reencrypt Route, an example
service-account/view binding for the NeMo caller token, and separate MaaS,
NeMo-caller and downstream-model credentials. Documentation says authenticated
NeMo route access requires service view permission in the namespace.
(raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L114;
observed resources above.)

Updated export: `deliverables/nemo-qwen3-maas-quickstart/guide.html` and its ZIP.
The Route moved from deployable edge override to generated reference; no live
resources changed. Local syntax checks passed; fresh deployment and authenticated
inference remain untested by this operation. See [[nemo-guardrails]],
[[deploying-nemo-guardrails-with-an-llm]], [[externalmodel]].

## Namespaces differ between 3.4 and 3.5

Most 500 hunts go wrong here first: the commands are run against a namespace that
holds nothing.

| | RHOAI 3.4 | RHOAI 3.5 |
|---|---|---|
| DSC field that enables MaaS | `kserve.modelsAsService.managementState` | `aigateway.modelsAsAService.managementState`, **and** the `aigateway` module's own `managementState` |
| Infrastructure namespace (default) | `redhat-ods-applications` | `redhat-ai-gateway-infra` |
| `maas-db-config` Secret lives in | `redhat-ods-applications` | the infrastructure namespace |
| KServe required for MaaS | yes | no |

Sources: 3.4 field and namespace,
[Deploy and manage MaaS 3.4 §1.5, §1.6](https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.4/html/govern_llm_access_with_models-as-a-service/deploy-and-manage-models-as-a-service_maas);
3.5 namespace,
raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L216-229;
field move and the KServe prerequisite dropping,
raw/maas/docs/content/migration/upgrade-to-3.5.md#L18-24.

Three traps follow from that table.

1. **The 3.5 product documentation still gives the 3.4 spelling.** §1.6 says to
   set `spec.components.kserve.modelsAsService.managementState`.
   (raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L246) That is the
   legacy alias, kept working through 3.6 and removed in 3.7, and it is not wrong
   — but it does not mention the `aigateway` module switch, which on 3.5 must
   also be `Managed` or nothing is reconciled. See
   [[enabling-maas-on-rhoai]] and [[upgrading-maas-from-3.4-to-3.5]].
2. **Gateways stayed put.** `maas-default-gateway` is in `openshift-ingress` on
   both versions. Only the MaaS workload namespaces moved.
3. **After an upgrade the Secret is not synced.** With infrastructure namespace
   separation the controller copies `maas-db-config` into the infrastructure
   namespace once and never again; later credential rotations must be applied
   there.
   (raw/maas/docs/content/migration/upgrade-to-3.5.md#L48-63)

Do not hardcode either name. Read it back:

```bash
oc get maastenantconfig default-tenant -n models-as-a-service \
  -o jsonpath='{.status.infraNamespace}{"\n"}'
```

---

## What a 500 is not

Ruling these out early saves the most time:

- **403** — no `MaaSAuthPolicy`, wrong groups, model not in the subscription,
  model unhealthy. All of these are decided inside subscription selection and
  come back as 403 with an explanatory message, never 500.
- **429 immediately, on the first request** — a `MaaSAuthPolicy` exists without a
  matching `MaaSSubscription`, so `gateway-default-deny` rate-limits to zero.
  (raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L528)
- **501** — traffic is not reaching the Gateway at all.
  (raw/maas/docs/content/install/troubleshooting.md#L20-21)
- **503 on the dashboard's Observability tab**, with
  `FST_REPLY_FROM_SERVICE_UNAVAILABLE` — a Fastify error from the dashboard
  failing to reach Perses. Nothing to do with the gateway.
  (raw/maas/docs/content/install/troubleshooting.md#L100-107)

All of these are covered in [[maas-api-401-and-crashloop-errors]].

## See also

- [[triaging-a-maas-request-failure]]
- [[maas-api-401-and-crashloop-errors]]
- [[maas-gateway-patterns]]
- [[maas-postgresql-setup]]
- [[enabling-maas-on-rhoai]]
- [[upgrading-maas-from-3.4-to-3.5]]
- [[managing-maas-authorization-policies]]
- [[managing-maas-subscriptions]]
- [[gatewayclass-stuck-waiting-for-controller]]
- [[maas-dashboard-ui-errors]]
