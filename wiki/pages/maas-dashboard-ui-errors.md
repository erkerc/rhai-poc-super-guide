---
type: error
products: [rhoai, odh, rhcl]
versions: [rhoai-3.4, rhoai-3.5]
sources:
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L2284-2294
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L2295-2306
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L2307-2317
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L2318-2329
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L2330-2341
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L2342-2354
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L2355-2366
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L2400-2440
  - raw/rhoai/3.5/release-notes.md#L1492-1500
  - observed:2026-08-30 RHOAI 3.5.0 self-managed cluster, maas-default-gateway listener hostname
verified: 2026-09-14
confidence: documented
---

# MaaS pages in the dashboard load but fail

Keyed by what the MaaS surfaces in the OpenShift AI dashboard actually show.
The MaaS area is present in the nav — if it is absent entirely, that is
[[rhoai-dashboard-feature-missing]], not this page.

The distinction that saves the most time: **the dashboard is a client of
`maas-api`.** Almost every message here is a failed HTTP call rendered as UI
text. Get the status code before forming a theory — [[maas-http-500-errors]]
and [[maas-api-401-and-crashloop-errors]] are keyed by that code, and
[[triaging-a-maas-request-failure]] is the entry point.

```bash
# The namespace is version-dependent. Ask the cluster, do not assume.
INFRA_NS=$(oc get maastenantconfig default-tenant -n models-as-a-service \
  -o jsonpath='{.status.infraNamespace}')
echo "$INFRA_NS"

oc get pods -n "$INFRA_NS" -l app.kubernetes.io/name=maas-api
oc logs -n "$INFRA_NS" -l app.kubernetes.io/name=maas-api --tail=100 | grep -i error
```
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L2284-2294)

---

## The API keys page says "Error loading components"

Two unrelated causes produce the same string. Both leave `maas-api` looking
perfectly healthy — `Running 1/1`, zero restarts, Gateway `Programmed: True`.

### Cause A — the Gateway has no external hostname (`confidence: tested`)

Observed on an RHOAI 3.5.0 self-managed cluster, 2026-08-30. The dashboard
calls `GET /v1/tenants` before it can list API keys. `maas-api` resolves the
tenant's public endpoint from the Gateway and accepts exactly two sources:
`spec.listeners[].hostname`, or a LoadBalancer address on the Gateway Service.
A ClusterIP + Route pattern with no listener hostname gives it only the
in-cluster service name, and the call 500s:

```plaintext
gateway openshift-ingress/maas-default-gateway is not configured with an
external hostname (found internal service name: ...svc.cluster.local).
Please configure the Gateway with spec.listeners[].hostname and use
LoadBalancer service type
```

Fix in place — safe while the controller-generated HTTPRoutes carry no
hostnames of their own (a route with no hostname attaches to any listener
hostname):

```bash
oc patch gateway maas-default-gateway -n openshift-ingress --type=json \
  -p '[{"op":"add","path":"/spec/listeners/0/hostname","value":"<route host>"}]'
```

The upstream MaaS install guide's advice to avoid hostname filters on listeners
applies to the LoadBalancer pattern; with `Route host == listener hostname`,
SNI matches. Full write-up and the gateway-pattern trade-off:
[[maas-http-500-errors]] §1 and [[maas-gateway-patterns]].

### Cause B — a secure gateway rejects the dashboard's own HTTPRoute

When the MaaS Gateway restricts route attachment by namespace selector, the
`redhat-ods-applications` namespace must carry the label too. OpenShift AI
creates an internal `HTTPRoute` in that namespace to serve the MaaS API;
without the label the gateway rejects the route and the API Keys page shows
"Error loading components".

```bash
oc label namespace redhat-ods-applications maas-gateway-access=true
```
(RHOAIENG-83207, raw/rhoai/3.5/release-notes.md#L1492-1500)

Tell them apart by which object is unhappy: cause A leaves the HTTPRoute
`Accepted: True` and produces a 500 with the hostname text in the `maas-api`
log; cause B leaves the HTTPRoute `Accepted: False` with a
`NotAllowedByListeners` reason and nothing in the `maas-api` log.

```bash
oc get httproute -n redhat-ods-applications -o json | \
  jq '.items[].status.parents[].conditions[] | select(.status!="True")'
```

---

## A model is missing from the MaaS model list

Four things must all be true. Check them in this order, because each one
explains the next.

1. **Publish as MaaS was selected** in Advanced settings when the model was
   deployed. It is a per-deployment choice, not a cluster setting.
2. **The `MaaSModelRef` exists** in the model's project namespace:
   `oc get maasmodelref -n <project-namespace>`
3. **`maas-api` is running** in the infrastructure namespace (command above).
4. **The deployment is Ready**: `oc get llminferenceservice -n <project-namespace>`

(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L2307-2317)

If the deployment itself is not reaching Ready, stop here and go to
A model deployment fails, never becomes Ready, or does not appear.

---

## Users get 403 Forbidden even though a subscription exists

Access and quota are **two separate resources**, and the docs are explicit that
you need both: a `MaaSSubscription` grants quota for specific models with token
limits; a `MaaSAuthPolicy` authorizes groups to reach model endpoints through
the API gateway. Having only the subscription is the most common cause of a
403 that looks like it should be a 200.

```bash
oc get maassubscriptions -n "$INFRA_NS"
oc get maassubscription <name> -n "$INFRA_NS" -o yaml     # is the model listed?
oc get maasauthpolicies -n "$INFRA_NS"
oc get maasauthpolicy <name> -n "$INFRA_NS" -o yaml       # are the user's groups listed?
```
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L2318-2329)

The model behind the separation is in [[maas-subscriptions-and-access-control]];
the 3.5 gateway-scoped `maas-gateway-auth` architecture that replaced
per-model policies is in [[managing-maas-authorization-policies]].

## Unexpected access denials with a subscription that looks correct

Beyond the two-resource rule above:

- Subscription **phase must be `Active`**:
  `oc get maassubscription <name> -n "$INFRA_NS" -o jsonpath='{.status.phase}'`
- Read the conditions for the real reason:
  `oc get maassubscription <name> -n "$INFRA_NS" -o jsonpath='{.status.conditions}'`
- The model deployment must be Ready, and its `MaaSModelRef` must exist.
- Authorization errors are decided by Authorino:
  `oc logs -n kuadrant-system -l app=authorino --tail=50`

(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L2330-2341)

When several subscriptions match one user, **priority resolves it — higher
numbers win.** A user hitting limits they do not recognize is usually matching
a different subscription than the one you are reading. Each model in a
subscription needs at least one token limit configured.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L2342-2354)

```bash
oc logs -n "$INFRA_NS" -l app.kubernetes.io/name=maas-api --tail=50 | grep subscription
```

## A subscription shows phase `Failed`

```bash
oc describe maassubscription <name> -n "$INFRA_NS"
```

Documented reasons, in the order worth checking: a referenced model does not
exist or has no valid `MaaSModelRef`; a group named in the subscription is not
a valid OpenShift group; a model in the list has no token limit configured.
Then read the `maas-api` log for the detailed message.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L2355-2366)

Dashboard-side CRUD for subscriptions is [[managing-maas-subscriptions]].

---

## The MaaS area is present but the Usage tab is empty

The Usage tab is behind four independent switches, not one — the
`observabilityDashboard` flag alone does nothing without the Cluster
Observability and OpenTelemetry operators and the DSCI monitoring settings.
The whole chain, including the `captureUser` cardinality/privacy trade, is in
[[maas-observability-and-usage-dashboard]].

## Everything in the UI is fine but requests are never rate limited

Not a dashboard fault. Rate limiting silently stops working on Red Hat
Connectivity Link 1.4.0 and 1.4.1 — see
[[maas-api-401-and-crashloop-errors]] and [[rhoai-3.5-changes-from-3.4]].
The UI has no way to show this; only a request loop that never returns 429
reveals it.

## See also

- [[triaging-a-maas-request-failure]] — start here for any MaaS request failure
- [[maas-http-500-errors]] — every path that produces a 500
- [[maas-api-401-and-crashloop-errors]] — 401/403/404/429/503 and crash loops
- [[rhoai-dashboard-feature-missing]] — the MaaS area is not in the nav at all
- [[maas-dashboard-features]] — the flags and their hidden prerequisites
- [[managing-maas-subscriptions]], [[managing-maas-authorization-policies]]
- [[models-as-a-service]] — the five CRs and what the operator deploys
