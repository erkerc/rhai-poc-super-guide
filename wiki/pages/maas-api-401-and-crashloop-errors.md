---
type: error
products: [rhoai, odh, rhcl]
versions: [rhoai-3.4, rhoai-3.5, maas-0.1.0]
sources:
  - raw/maas/docs/content/install/troubleshooting.md#L18-152
  - raw/maas/docs/content/install/maas-setup.md#L26-85
  - raw/maas/docs/content/install/platform-setup.md#L420-470
  - raw/maas/docs/content/install/prerequisites.md#L22-40
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L264-308
verified: 2026-09-13
confidence: documented
---

# MaaS request failures: crash-loop, 401, 404, 501, 503, 429

The `maas-api` and gateway failures worth keeping in one place, because the HTTP
status is the only thing you get and several of them mean something other than
what they look like.

## Diagnostic order

Work outward. Each layer's failure looks like the next layer's problem.

The namespace differs by version: `redhat-ods-applications` on 3.4,
`redhat-ai-gateway-infra` on 3.5. Resolve it instead of typing it.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L216;
raw/maas/docs/content/migration/upgrade-to-3.5.md#L18-24)

```bash
INFRA_NS=$(oc get maastenantconfig default-tenant -n models-as-a-service \
  -o jsonpath='{.status.infraNamespace}')

# 1. Is the gateway even carrying traffic?
oc get gatewayclass openshift-default
oc get gateway maas-default-gateway -n openshift-ingress

# 2. Is maas-api running?
oc rollout status deployment/maas-api -n "$INFRA_NS"
oc logs deploy/maas-api -n "$INFRA_NS" --tail=50

# 3. Is the tenant healthy?
oc get maastenantconfig default-tenant -n models-as-a-service \
  -o jsonpath='{.status.conditions[?(@.type=="Ready")].message}'

# 4. Are the policies attached?
oc get authpolicy,tokenratelimitpolicy -A | grep -E 'maas|gateway'
```

---

## `maas-api` in CrashLoopBackOff

**Symptom.** The pod never becomes Ready. Logs show a database connection or
migration failure.

**Cause, nearly always.** `maas-db-config` is missing, in the wrong namespace, or
its connection string is wrong. `maas-api` blocks on connecting and running the
schema migration at startup and crash-loops until it succeeds.
(raw/maas/docs/content/install/maas-setup.md#L26-45)

**Telling the variants apart.**

```bash
oc get secret maas-db-config -n redhat-ods-applications      # RHOAI apps namespace
oc get secret maas-db-config -n redhat-ai-gateway-infra      # infra namespace
```

With infrastructure namespace separation enabled — the default on newer MaaS —
the Secret belongs in the **infrastructure** namespace, and putting it in the
applications namespace produces exactly the same crash-loop as omitting it.
(raw/maas/docs/content/install/maas-setup.md#L30-40)

Otherwise the logs distinguish: connection refused (wrong host or port),
authentication failed (wrong credentials), or an SSL error (`sslmode=require`
against a server without TLS).

**Fix.** Create the Secret in the right namespace, then:

```bash
oc rollout restart deployment/maas-api -n "$INFRA_NS"
```

See [[maas-postgresql-setup]].

---

## `501 Not Implemented`

Traffic is not reaching the Gateway at all. Verify Gateway status and HTTPRoute
configuration.
(raw/maas/docs/content/install/troubleshooting.md#L20-21)

If the GatewayClass is not Accepted, go to
[[gatewayclass-stuck-waiting-for-controller]] first.

---

## `401` when creating an API key

Authentication to `maas-api` itself is failing.
(raw/maas/docs/content/install/troubleshooting.md#L22-47)

First check `maas-api-auth-policy` is applied. Then check the cluster's
TokenReview audience, which is the non-obvious cause:

```bash
AUD="$(oc create token default --duration=10m 2>/dev/null | cut -d. -f2 \
  | jq -Rr '@base64d | fromjson | .aud[0]' 2>/dev/null)"
echo "Cluster audience: ${AUD}"
```

If that is not `https://kubernetes.default.svc`, the AuthPolicy is validating
against the wrong audience and must be patched:

```bash
oc patch authpolicy maas-api-auth-policy -n "$INFRA_NS" \
  --type=merge --patch "
spec:
  rules:
    authentication:
      openshift-identities:
        kubernetesTokenReview:
          audiences:
            - ${AUD}
            - maas-default-gateway-sa"
```

---

## `401` when listing models

Different layer, different policy. Mint a fresh API key first — keys expire, and
the plaintext value is returned only at creation, so a stale one in a shell
variable is a common false alarm. Then verify `gateway-auth-policy` is applied,
and that the service account has `post` access to `llminferenceservices` per the
`MaaSAuthPolicy` (normally automated by the ODH controller).
(raw/maas/docs/content/install/troubleshooting.md#L48-52)

---

## `403 Forbidden` on inference

Access, not authentication. The user's groups match no `MaaSAuthPolicy` for that
model, or — with external OIDC — the token's `azp` claim does not match the
configured `clientId`, or its `groups` claim contains characters outside
`[A-Za-z0-9:._/-]`. See [[maas-external-oidc]].

---

## `404` on models

(raw/maas/docs/content/install/troubleshooting.md#L53-56)

In order of likelihood:

1. The model namespace lacks `maas.opendatahub.io/gateway-access: "true"`, so the
   Gateway listener does not select it and no HTTPRoute attaches.
2. The `LLMInferenceService` does not reference `maas-default-gateway`.
3. `model-route` HTTPRoute does not exist.
4. The `MaaSModelRef` has not reconciled — `status.phase` is not `Ready` or
   `status.endpoint` is empty.

```bash
oc get maasmodelref -n llm \
  -o jsonpath='{range .items[*]}{.metadata.name}: phase={.status.phase} endpoint={.status.endpoint}{"\n"}{end}'
```

---

## `503` on routes

Check whether the Gateway is `Programmed` and the HTTPRoute resolves its backend.
If the request already selected an InferencePool, continue with the
[OpenShift AI 3.5 flow control response reasons](https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.5/html-single/deploy_models_using_distributed_inference_with_llm-d/index#managing-mixed-workloads-with-priority-queuing)
and [[triaging-a-maas-request-failure]] (documentation checked 2026-12-30).
(raw/maas/docs/content/install/troubleshooting.md#L64-67)

Distinguish this from the dashboard's Observability tab returning 503 with
`FST_REPLY_FROM_SERVICE_UNAVAILABLE` — that is a Fastify-level error meaning the
dashboard cannot reach Perses, and has nothing to do with the gateway. See
[[maas-observability-and-usage-dashboard]].
(raw/maas/docs/content/install/troubleshooting.md#L101-109)

---

## `500` of any kind

Covered in full on its own page, because a 500 has five unrelated causes across
three components and the status code alone tells you nothing:
[[maas-http-500-errors]]. The short version — an intermittent 500 under burst
load only is the RHCL Wasm auth path timing out at its `200ms` default, fixed by
raising `AUTH_SERVICE_TIMEOUT` to `2s` on the RHCL operator Subscription.
(raw/maas/docs/content/install/troubleshooting.md#L68-71,
raw/maas/docs/content/install/platform-setup.md#L423-480)

A consistent 500 is not that, and is not a permissions or subscription problem
either — those come back as 403.

---

## Rate limiting not enforced

### Tested: distinguish a token budget from a request-count limit

**`confidence: tested`, 2026-10-27, a lab cluster, RHOAI 3.6.0-ea.2 /
RHCL 1.5.0.** Live `MaaSSubscription/maas-standard` in
`models-as-a-service` configured 1,000 tokens per minute for
`demo-llm/qwen38-27b-nvfp4`, keyed by `auth.identity.userid` in the generated
TokenRateLimitPolicy. The policy reported `Accepted=True` and
`Enforced=True`; Limitador contained the same 1,000/60s limit.

A bounded, non-streaming test through the public MaaS endpoint with the
discovered model alias returned HTTP 200 with `prompt_tokens=1157`,
`completion_tokens=8`, and `total_tokens=1165`. The immediately following
small request returned HTTP 429 with `type=rate_limit_exceeded`. This proves
enforcement for this tested path and caller: the request crossing the token
budget completed, then the next request was blocked. Small calls returning
200 alone did not establish a failure. Source: live policy reads, Limitador
metrics, and two HTTP test results; no cluster configuration changed.

The recent `Task failed: "0"` log entries inspected during the same query
accompanied `GET /v1/models`, which the generated model policy explicitly
excluded. Those entries did not demonstrate an inference-limit failure.

See [[maas-subscriptions-and-access-control]] and
[[maas-observability-and-usage-dashboard]].

429s never appear no matter how much traffic you send.
(raw/maas/docs/content/install/troubleshooting.md#L57-63)

Check `gateway-rate-limits` RateLimitPolicy and the TokenRateLimitPolicies —
`gateway-default-deny` plus per-route ones — are applied. If several
TokenRateLimitPolicies target the same HTTPRoute, the interaction is not
additive; see the upstream quota configuration guide.

Then check the failure mode. If Limitador is unavailable and
`RATELIMIT_CHECK_SERVICE_FAILURE_MODE` is not `deny`, limits are silently not
enforced — traffic flows unmetered and nothing errors.
(raw/maas/docs/content/install/platform-setup.md#L345-360)

---

## Everything authenticates but nothing is actually authenticated

Management endpoints return `AUTH_FAILURE` while inference endpoints work — and
work *unauthenticated*. This is a Wasm shim bug in Red Hat Connectivity Link
**1.4.0**. Upgrade to 1.4.1 or later.
(raw/maas/docs/content/install/prerequisites.md#L22-40)

This is the most dangerous entry on the page, because the visible symptom
(management API broken) is much less serious than the invisible one (inference
open to anyone who can reach the gateway). Check the RHCL version before
investigating anything else on a 1.4.0 cluster.

---

## Tenant reports `Degraded` or `Ready=False`

```bash
oc get maastenantconfig default-tenant -n models-as-a-service \
  -o jsonpath='{.status.conditions[?(@.type=="Ready")].message}'
```

Usual causes, in order: User Workload Monitoring not enabled; `maas-db-config`
missing; Connectivity Link not installed or the `Kuadrant` CR not ready.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L264-308)

Older MaaS versions expose this as `Tenant` rather than `MaasTenantConfig`.

## See also

- [[triaging-a-maas-request-failure]]
- [[maas-http-500-errors]]
- [[enabling-maas-on-rhoai]]
- [[maas-postgresql-setup]]
- [[maas-gateway-patterns]]
- [[gatewayclass-stuck-waiting-for-controller]]
- [[maas-external-oidc]]
- [[maas-observability-and-usage-dashboard]]
- [[maas-dashboard-ui-errors]]
