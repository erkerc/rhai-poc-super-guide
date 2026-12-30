---
type: procedure
products: [rhoai, odh, rhcl]
versions: [rhoai-3.4, rhoai-3.5]
sources:
  - raw/maas/docs/content/install/troubleshooting.md#L18-210
  - raw/maas/docs/content/install/validation.md
  - raw/maas/docs/content/architecture-internals/authentication-internals.md#L20-40
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L2278-2366
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L2857-2995
  - raw/maas/docs/content/migration/upgrade-to-3.5.md#L18-73
verified: 2026-09-13
confidence: documented
---

# Triaging a MaaS request failure

The entry point for "MaaS is returning an error". Works on RHOAI 3.4 and 3.5;
where they differ, the step says so. Each symptom hands off to the page that
owns it — this page exists to stop you debugging the wrong layer.

## Preconditions

`oc` logged in as a cluster admin, and the failing request reproducible with
`curl` so you can see the status code rather than a dashboard message.

## Step 0 — Resolve the namespaces before anything else

The single most common waste of time is running the right command against the
wrong namespace. MaaS moved namespaces between 3.4 and 3.5; the gateway did not.

```bash
export MAAS_NS=models-as-a-service
export INFRA_NS=$(oc get maastenantconfig default-tenant -n "$MAAS_NS" \
  -o jsonpath='{.status.infraNamespace}')
echo "infra namespace: ${INFRA_NS:-<empty — MaaS is probably not reconciled>}"
export GW_NS=openshift-ingress
export CLUSTER_DOMAIN=$(oc get ingresses.config cluster -o jsonpath='{.spec.domain}')
```

An empty `infraNamespace`, or no `maastenantconfig` at all, means MaaS was never
reconciled — go to [[enabling-maas-on-rhoai]] and stop here. On 3.4 the default
is `redhat-ods-applications`; on 3.5 it is `redhat-ai-gateway-infra`.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L216;
raw/maas/docs/content/migration/upgrade-to-3.5.md#L18-24)

## Step 1 — Take the state snapshot

Run this whole block before forming a theory. It is also what to attach to a
support case.

```bash
oc get maastenantconfig -A
oc get gatewayclass openshift-default
oc get gateway -n "$GW_NS"
oc get pods -n "$INFRA_NS"
oc get pods -n kuadrant-system
oc get kuadrant -n kuadrant-system
oc get maasmodelref,maassubscription,maasauthpolicy -A
oc get authpolicy,tokenratelimitpolicy,ratelimitpolicy -A
oc get httproute -A
```

Verification: every Gateway `PROGRAMMED True`, GatewayClass `ACCEPTED True`,
`maas-api` and `maas-controller` `Running`, `Kuadrant` `Ready`, and every policy
carrying `Enforced=True`:

```bash
oc get authpolicy,tokenratelimitpolicy -A -o jsonpath='{range .items[*]}{.kind}{" "}{.metadata.namespace}/{.metadata.name}:{range .status.conditions[*]}{" "}{.type}={.status}{end}{"\n"}{end}'
```

## Step 2 — Get the status code, not the message

Dashboard text hides the status code, and several MaaS failures present in the
dashboard as something unrelated to their cause.

```bash
# Management API
curl -sS -o /tmp/body -w '%{http_code}\n' \
  -H "Authorization: Bearer $API_KEY" \
  "https://maas.${CLUSTER_DOMAIN}/maas-api/v1/models"; cat /tmp/body

# Inference
curl -sS -o /tmp/body -w '%{http_code}\n' \
  -H "Authorization: Bearer $API_KEY" -H 'Content-Type: application/json' \
  -d '{"model":"<model>","messages":[{"role":"user","content":"hi"}],"max_tokens":8}' \
  "https://maas.${CLUSTER_DOMAIN}/llm/<model>/v1/chat/completions"; cat /tmp/body
```

If `curl` fails with `(60) SSL certificate problem` you have not reached MaaS at
all — use `--cacert` with the ingress chain rather than `-k`.
(raw/maas/docs/content/install/troubleshooting.md#L252-300)

## Step 3 — Route on the status code

| Code | Means | Go to |
|---|---|---|
| **400 on a multipart audio POST** | A JSON processor may have rejected the multipart boundary. | See the audio checks below and [[deploying-whisper-llminferenceservice-maas]]. |
| **500** | Either `maas-api` failed a management call, or gateway policy evaluation failed. Never a subscription or permission problem. | [[maas-http-500-errors]] |
| 501 | Traffic is not reaching the Gateway at all. | [[maas-api-401-and-crashloop-errors]], then [[maas-gateway-patterns]] |
| 401 on key creation | `maas-api-auth-policy` missing, or the cluster's TokenReview audience is not the default. | [[maas-api-401-and-crashloop-errors]] |
| 401 on inference | Expired/revoked key, wrong header form, or an OpenShift token used where an API key is required. | [[maas-api-401-and-crashloop-errors]] |
| 403 | No `MaaSAuthPolicy` for the caller's groups, model not in the subscription, or the model is unhealthy. All are decided in subscription selection. | [[managing-maas-authorization-policies]], [[managing-maas-subscriptions]] |
| 404 | Namespace missing the gateway-access label, `LLMInferenceService` not bound to `maas-default-gateway`, or `MaaSModelRef` not `Ready`. | [[maas-api-401-and-crashloop-errors]] |
| 429 on the first request | A `MaaSAuthPolicy` exists with no matching `MaaSSubscription`, so `gateway-default-deny` limits to zero. | [[managing-maas-subscriptions]] |
| 429 under sustained load | Working as designed. Check `Retry-After` handling before changing limits. | [[maas-observability-and-usage-dashboard]] |
| 503 on inference | Check Gateway and HTTPRoute conditions, the selected backend, the upstream host and the response headers. Follow the llm-d checks below if the route selects an InferencePool. | [[maas-gateway-patterns]], [[llm-d-endpoint-picker]] |
| No 429 ever | Rate limiting not enforced, possibly silently — Limitador unavailable with a permissive failure mode. | [[maas-api-401-and-crashloop-errors]] |

(status-code meanings: raw/maas/docs/content/install/troubleshooting.md#L18-80;
401/403/404/429 client-side symptoms:
raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L2857-2995)

### HTTP 503 after a route selects an InferencePool in 3.5

For failures during model startup, compare the existing workload’s Ready condition, current pool matches, picker service endpoints and the picker’s ready endpoint count before, during and after loading. Accepted and ResolvedRefs alone cannot establish runtime readiness. [Section 11.1](https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.5/html/deploy_models_using_distributed_inference_with_llm-d/managing-mixed-workloads-with-priority-queuing) describes direct routing when the picker is unavailable under the default fail-open behavior. A reachable picker can still reject a request. Check the effective failure mode and distinguish a connection failure from an explicit rejection.

For a failed inference POST, record the UTC timestamp, request ID, sanitized response body and `x-llm-d-request-dropped-reason` if present. Compare the same request path on success. A successful model listing checks the catalog. It does not test dispatch to the model. A pool name in a gateway log identifies a routing decision. If the upstream host is empty, correlate scheduler and gateway policy logs before attributing the response to a model server.

With llm-d flow control enabled, [OpenShift AI 3.5, section 11.1](https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.5/html/deploy_models_using_distributed_inference_with_llm-d/managing-mixed-workloads-with-priority-queuing) documents four 503 reasons. Check pool readiness for `rejected-no-endpoints`, queue time for `rejected-ttl-expired`, client cancellation for `rejected-context-cancelled`, and scheduler lifecycle for `rejected-shutting-down`. An absent header leaves the cause open. Compare [EPP metrics](https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.5/html-single/deploy_models_using_distributed_inference_with_llm-d/index#llmd-epp-metrics-reference_monitoring-llmd) including `llm_d_epp_ready_endpoints` and `llm_d_epp_request_error_total` with the affected interval. The [3.5 known issues](https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.5/html/release_notes/known-issues_relnotes) also describe authorization timeouts under load (RHOAIENG-71638). Check timing and Authorino errors before changing a timeout.

The [OpenShift AI 3.5 known issues](https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.5/html/release_notes/known-issues_relnotes) also identify EPP bypass on an Istio 1.26 wildcard listener (INFERENG-6962) and scheduler crashes for architectures requiring Transformers 5.x when the [precise prefix cache scorer](https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.5/html/deploy_models_using_distributed_inference_with_llm-d/configuring-llm-scheduler) runs (RHOAIENG-73389). Check the active EPP plugins. The vLLM option `--enable-prefix-caching` alone cannot establish the scheduler configuration. If Kuadrant restarts coincide with 503s, check the installed release and the history of EnvoyFilter updates against CONNLINK-1567, fixed in [Connectivity Link 1.4.3](https://docs.redhat.com/en/documentation/red_hat_connectivity_link/1.4/whats_new-rhcl_relnotes_1_4_3_z_stream).

### Check the effective picker when routes share an Istio gateway

Compare the model match, destination InferencePool and per-route `envoy.filters.http.ext_proc` gRPC cluster on each replica. Two HTTPRoutes can legitimately reuse an explicit rule name. In affected Istio builds a [merge keyed by rule name](https://github.com/istio/istio/blob/release-1.28/pilot/pkg/config/kube/gateway/route_collections.go#L787-L835) can cause the [route builder](https://github.com/istio/istio/blob/release-1.28/pilot/pkg/networking/core/route/route.go#L472-L490) to attach the other pool’s Endpoint Picker. A correct backend in an access log cannot establish which picker was called. [Istio PR #61601](https://github.com/istio/istio/pull/61601) describes how a picker with no ready candidates can cause an immediate 503.

[Istio 1.28.5](https://istio.io/latest/news/releases/1.28.x/announcing-1.28.5/) fixed lost configuration during merging (#58392). The separate cross-route name collision fix is in [1.29.9](https://istio.io/latest/news/releases/1.29.x/announcing-1.29.9/), [1.30.6](https://istio.io/latest/news/releases/1.30.x/announcing-1.30.6/) and [1.31.2](https://istio.io/latest/news/releases/1.31.x/announcing-1.31.2/). Verify the shipped gateway control plane and vendor backports before recommending a product upgrade. For a managed route with `InvalidKind` on the older pool group, check for [KServe migration to v1](https://github.com/kserve/kserve/blob/master/pkg/controller/v1alpha2/llmisvc/router.go#L373-L435) and a current-generation `ResolvedRefs=True` before assuming two active picker configurations. Upstream implementation and release notes checked 2026-12-30. No live reproduction.

#### Test for a rule-name collision

If the wrong picker is attached, check whether policies refer to the named rule sections before testing a change. In a test deployment, copy the current KServe router preset’s full rule list into the service’s `spec.router.route.http.spec.rules` and omit only each rule’s top-level `name`. Keep all nested names and routing behavior intact. [Istio 1.28.5 conversion code](https://github.com/istio/istio/blob/1.28.5/pilot/pkg/config/kube/gateway/conversion.go#L96-L102) gives unnamed rules a unique `<namespace>.<httproute>.<index>` identifier. This addresses collisions across HTTPRoutes. It does not separate multiple backends within one rule.

Check the reconciled routes, each replica’s picker selection, authorization and request success during a second model’s startup. Restore the previous route specification to roll back. This mitigation is inferred from upstream code checked 2026-12-30. Product support and runtime behavior require verification on the installed build.

### Multiple llm-d services in one namespace in 3.5

[Sections 13.4–13.5](https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.5/html/deploy_models_using_distributed_inference_with_llm-d/autoscaling-llmd-model-deployments) describe one inference stack per namespace in the WVA chapter, including an example serving the same model across accelerator types. [Sections 6.1 and 6.6](https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.5/html/deploy_models_using_distributed_inference_with_llm-d/controlled-deployment_distributed-inference) cover a separate pattern. Controlled versions share a namespace and routing group, with separate pools, schedulers and routes. Services without a group and weight are standalone. Neither example explicitly settles support for two distinct, fixed-replica standalone models in one namespace. The [3.5.6 release entry](https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.5/html/release_notes/resolved-issues_relnotes) lists security updates. Confirm the specific topology with Red Hat Support before claiming support or diagnosing a namespace conflict.

Checked the 3.5 guides and release notes on 2026-12-30 using the Red Hat Offline Knowledge Portal and live Red Hat Docs MCP. These checks describe documentation and diagnostic guidance. No cluster was tested.

### HTTP 400 on multipart audio in 3.5

The [OpenShift AI 3.5 release notes](https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.5/html/release_notes/new-features-and-enhancements_relnotes#enhancements) describe the addition of body-based routing and continued support for per-model URLs. The [MaaS guide, section 1.21.3.7](https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.5/html/govern_llm_access_with_models-as-a-service/deploy-and-manage-models-as-a-service#multi-provider-passthrough-formats-reference_maas-external-models) describes a pre-authentication filter that reads the model from a request body.

In the [[deploying-whisper-llminferenceservice-maas|3.5.2 Whisper lab]] on 9 December 2026, the gateway returned `inference error: BadRequest - failed to parse request body: invalid character '-' in numeric literal` on multipart uploads. The recorded string measures 100 UTF-8 bytes without a newline (count checked 15 December 2026). The length is a clue. Verify the actual body and correlate the request with IPP and, where present, EPP logs to identify the parser. Confirm the service is ready and compare the same synthetic audio file and model ID directly against the workload and through MaaS.

Treat the route-specific lab workaround as experimental. [Service Mesh 3.5 feature support](https://docs.redhat.com/en/documentation/red_hat_openshift_service_mesh/3.5/html-single/release_notes/index#ossm-release-notes-feature-support-tables) excludes custom EnvoyFilter use from support unless explicitly documented. Check the installed version with Support before changing policy or metering behavior.

## Step 4 — Check the two version-specific traps before deep diagnosis

**RHCL v1.4.0 silently bypasses gateway authentication.** Management endpoints
return `AUTH_FAILURE`; inference works, but unauthenticated. Check the version
before investigating anything else — on a 1.4.0 cluster most other findings are
noise.
(raw/maas/docs/content/install/prerequisites.md#L29-33,
raw/maas/docs/content/install/troubleshooting.md#L195-203)

```bash
oc get subscription -A -o custom-columns='NS:.metadata.namespace,NAME:.metadata.name,CSV:.status.currentCSV' | grep -iE 'rhcl|kuadrant'
```

**On 3.5, MaaS lives under the `aigateway` module, which has its own
`managementState`.** Setting only `modelsAsAService` reconciles nothing, with no
error and no event, and the v1 view of the DSC can show `Managed` while v2 shows
`Removed`. Read it back at v2:

```bash
oc get datasciencecluster.v2.datasciencecluster.opendatahub.io default-dsc \
  -o jsonpath='{.spec.components.aigateway}{"\n"}'
oc get datasciencecluster default-dsc \
  -o jsonpath='{range .status.conditions[?(@.type=="AIGatewayReady")]}{.status}{" "}{.message}{"\n"}{end}'
```

See [[enabling-maas-on-rhoai]] and [[upgrading-maas-from-3.4-to-3.5]].

## Step 5 — Walk the request path, outside in

Only if the status-code route did not settle it. Each layer's failure looks like
the next layer's problem, so stop at the first one that is wrong.

1. **DNS and TLS** — does the host resolve, does the certificate verify.
2. **Route and Gateway** — `Programmed=True`, listener has a hostname (on the
   ClusterIP + Route pattern) and non-zero `attachedRoutes`.
   [[maas-gateway-patterns]]
3. **Envoy policy attachment** — `curl -s localhost:15000/listeners` through a
   port-forward to the gateway Deployment. Empty means every policy is being
   bypassed. (raw/rhcl/1.4/troubleshoot.md#L172)
4. **Authorino** — pods healthy in `kuadrant-system`, AuthPolicy `Enforced`.
5. **maas-api** — the Authorino metadata call goes to
   `POST /internal/v1/subscriptions/select` on `maas-api:8443`. That endpoint
   returns 200 for every outcome including its own errors, so failures here
   surface as 403 with a message, or as 500 if the call itself cannot complete.
   (raw/maas/docs/content/architecture-internals/authentication-internals.md#L20-40)
6. **Limitador** — token accounting; a failure here shows as unexpected 429s or
   as no 429s at all.
7. **The model** — call the model Service directly from a pod in the model
   namespace. If it fails there too, MaaS is not involved.

## Step 6 — File what you found

An answer that took real work becomes a page. If the cause is not already
covered by one of the linked pages, add it there — not to a chat log.

## See also

- [[maas-http-500-errors]]
- [[maas-api-401-and-crashloop-errors]]
- [[maas-gateway-patterns]]
- [[enabling-maas-on-rhoai]]
- [[maas-postgresql-setup]]
- [[upgrading-maas-from-3.4-to-3.5]]
- [[rhoai-3.5-changes-from-3.4]]
- [[managing-maas-subscriptions]]
- [[managing-maas-authorization-policies]]
- [[maas-observability-and-usage-dashboard]]
- [[maas-dashboard-ui-errors]]
- [[rhoai-dashboard-feature-missing]]
