---
type: procedure
products: [rhoai, odh, rhcl, ocp]
versions: [rhoai-3.5, ocp-4.19, maas-0.1.0]
sources:
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L116-151
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L175-205
  - raw/maas/docs/content/install/prerequisites.md#L14-84
  - raw/maas/docs/content/install/platform-setup.md#L14-648
  - raw/maas/docs/content/install/maas-setup.md#L14-366
  - raw/maas/docs/content/install/model-setup.md#L14-227
  - raw/maas/docs/content/install/validation.md#L14-188
  - raw/maas/docs/content/configuration-and-management/tls-configuration.md#L48-122
verified: 2026-08-28
confidence: documented
---

# Enabling Models-as-a-Service on RHOAI 3.5

End-to-end enablement of the inference gateway and [[models-as-a-service]],
including the dashboard surfaces. Parametric OpenShift Templates for every step
are in `manifests/templates/`; this page is the narrative, and each step names
the template that performs it.

Roughly 90 minutes on a cluster that already has GPUs and a working ingress,
most of it waiting for operators.

**If OpenShift AI is already installed on this cluster, use
[[patching-an-existing-rhoai-install-for-maas]] instead.** The steps are the
same, but the `DataScienceCluster`, `DSCInitialization` and `OdhDashboardConfig`
already exist and carry settings this procedure did not put there. Creating them
is no longer the operation; patching them is, and getting that wrong on a live
cluster removes components people are using.

## Preconditions

RHOAI 3.5's own platform-and-Operator-prerequisites page lists:
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L116-142)

- OpenShift 4.19.9 or later. Older versions are not suitable, not merely untested.
- Cluster-admin access, to install Operators and create cluster-scoped resources.
- A functional ingress controller with valid TLS certificates for external access.
- `oc`, `jq`, and `curl`. `kustomize` and `envsubst` only if you follow the
  upstream script path rather than these templates.
  (raw/maas/docs/content/install/prerequisites.md#L42-50)
- Red Hat Connectivity Link Operator **version 1.4.x**, installed to
  `openshift-operators`, with a ready `Kuadrant` CR in `kuadrant-system` —
  RHOAI's own docs state this version pin explicitly, narrower than the "1.3 or
  later" figure the upstream compatibility table gives.
- PostgreSQL 14 or later, reachable from the cluster network. OpenShift AI does
  not provide one. See [[maas-postgresql-setup]].
- A `DataScienceCluster` with the `kserve` component `Managed`.
- **OpenShift Service Mesh v2 must not be installed.** It conflicts with the
  Gateway API path — see [[gatewayclass-stuck-waiting-for-controller]] before you
  start, not after.

## The order matters, in two specific places

Most of this is a normal operator install. Two orderings are load-bearing and
both fail in ways that do not point at the cause:

1. **The Gateway must exist before `modelsAsAService` goes `Managed`.** The
   operator attaches its auth and rate-limit policies to an existing Gateway; if
   there is none, it has nothing to attach to.
   (raw/maas/docs/content/install/maas-setup.md#L86-100)
2. **`maas-db-config` must exist before `maas-api` starts.** `maas-api` blocks on
   the schema migration and crash-loops until the connection succeeds.
   (raw/maas/docs/content/install/maas-setup.md#L26-45)

`manifests/scripts/apply-all.sh` encodes this order.

## Step 1 — Cluster prerequisites

Template `00-prereq-cluster-config-template.yaml`.

Enable User Workload Monitoring. This is not optional decoration: RHOAI's own
prerequisites page states MaaS needs it to collect and expose usage metrics for
token consumption, request counts and rate limiting, and that without it the
MaaS deployment reports `Degraded`.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L141)

```bash
oc process -f manifests/templates/00-prereq-cluster-config-template.yaml \
  --param-file=params.env --ignore-unknown-parameters=true | oc apply -f -
```

Verify:

```bash
oc get cm cluster-monitoring-config -n openshift-monitoring \
  -o jsonpath='{.data.config\.yaml}' | grep enableUserWorkload
```

Expected: `enableUserWorkload: true`.

If a TLS-inspecting enterprise proxy sits between the cluster and anything it
must reach, set `TRUSTED_CA_BUNDLE` here and again on the DSCI in step 5. See
[[maas-disconnected-and-proxy-install]].

## Step 2 — Operators

Template `01-operators-template.yaml`: cert-manager, LeaderWorkerSet, Red Hat
Connectivity Link, and the RHOAI operator.
(raw/maas/docs/content/install/platform-setup.md#L42-644)

cert-manager must be installed **before** LeaderWorkerSet.
(raw/maas/docs/content/install/platform-setup.md#L42-48)

LWS is strictly required only for multi-node inference — a single server whose
tensor, pipeline or data parallelism spans more than 8 accelerators. Installing
it anyway costs little and saves a second visit.
(raw/rhoai/3.5/deploy-models-using-distributed-inference-with-llm-d.md#L45-66)

Three operator settings in the template are there because of known failures, not
because they are tidy:

- `RATELIMIT_CHECK_SERVICE_FAILURE_MODE` and `RATELIMIT_REPORT_SERVICE_FAILURE_MODE`
  set to `deny`. Left at the default, a Limitador outage means rate limits are
  simply not enforced — traffic flows unmetered and nothing reports an error.
  (raw/maas/docs/content/install/platform-setup.md#L345-360)
- `AUTH_SERVICE_TIMEOUT` set to `2s`. RHCL defaults the Wasm auth timeout to
  200ms, which shows up under concurrency as intermittent 500s and 503s from a
  backend that is perfectly healthy.
  (raw/maas/docs/content/install/platform-setup.md#L420-470)
- `observability.enable: true` on the `Kuadrant` CR, which creates the Limitador
  PodMonitor that the usage dashboard reads from. See [[kuadrant-cr]].

Wait for each:

```bash
oc wait --for=jsonpath='{.status.state}'=AtLatestKnown \
  subscription/kuadrant-operator -n kuadrant-system --timeout=300s
oc wait --for=condition=Available --timeout=300s \
  deployment/kuadrant-operator-controller-manager -n kuadrant-system
oc get deployments -n kuadrant-system
```

Expected on RHOAI: `authorino`, `authorino-operator`, `dns-operator-controller-manager`,
`kuadrant-console-plugin`, `kuadrant-operator-controller-manager`,
`limitador-limitador`, `limitador-operator-controller-manager`.
(raw/maas/docs/content/install/platform-setup.md#L519-542)

**Do not install OpenShift Service Mesh by hand.** On OCP 4.19, 4.20 and 4.21
before 4.21.22, the ingress operator manages OSSM 3 through OLM and pins the
version; a manual `servicemeshoperator` or `servicemeshoperator3` subscription
leaves the GatewayClass stuck and all Gateway API traffic dead.
(raw/maas/docs/content/install/platform-setup.md#L212-260)

## Step 3 — Database

Template `02-postgresql-template.yaml` for an in-cluster instance, or
`03-external-database-template.yaml` when you already run PostgreSQL elsewhere.
Production should use the latter. See [[maas-postgresql-setup]].

Verify:

```bash
oc get secret maas-db-config -n redhat-ods-applications
```

## Step 4 — Gateway

Template `04-gateway-clusterip-route-template.yaml` (on-premise, bare metal,
disconnected) or `05-gateway-loadbalancer-template.yaml` (ROSA, OSD, cloud).
See [[maas-gateway-patterns]] for which and why.

```bash
oc wait --for=condition=Programmed gateway/maas-default-gateway \
  -n openshift-ingress --timeout=120s
```

Expected: `gateway.gateway.networking.k8s.io/maas-default-gateway condition met`.
(raw/maas/docs/content/install/maas-setup.md#L100-118)

Two annotations on the Gateway are required and easy to lose when hand-editing:
`opendatahub.io/managed: "false"` stops the ODH model controller overwriting
MaaS-managed auth policies, and `security.opendatahub.io/authorino-tls-bootstrap: "true"`
makes the MaaS controller emit the EnvoyFilter that puts TLS on the
Envoy-to-Authorino hop.
(raw/maas/docs/content/install/maas-setup.md#L119-127)

Do **not** add `hostname` to the listener. Hostname-based listener matching
causes TLS/SNI failures with this pattern.
(raw/maas/docs/content/install/maas-setup.md#L296-306)

## Step 5 — Authorino TLS

`manifests/scripts/setup-authorino-tls.sh`.

Not a template, because all three steps patch objects the Connectivity Link
operator owns; declaring them would fight the operator for ownership.
(raw/maas/docs/content/configuration-and-management/tls-configuration.md#L48-110)

RHOAI 3.5's own docs give this as a four-step manual procedure, and the script
performs the same four steps:
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L189-192)

1. Annotate the Authorino service so `service-ca` mints a serving certificate:
   `oc annotate service authorino-authorino-authorization -n kuadrant-system
   service.beta.openshift.io/serving-cert-secret-name=authorino-server-cert
   --overwrite` — this lands the cert in the `authorino-server-cert` Secret.
2. Patch the `Authorino` CR to enable the TLS listener with that Secret:
   `oc patch authorino authorino -n kuadrant-system --type=merge --patch
   '{"spec":{"listener":{"tls":{"enabled":true,"certSecretRef":{"name":"authorino-server-cert"}}}}}'`
3. Point Authorino's outbound HTTP client at the cluster service-CA bundle, by
   setting `SSL_CERT_FILE` and `REQUESTS_CA_BUNDLE` on the Deployment directly —
   the Authorino CR has no `envVars` field, so this step patches the Deployment
   rather than the CR: `oc -n kuadrant-system set env deployment/authorino
   SSL_CERT_FILE=/etc/ssl/certs/openshift-service-ca/service-ca-bundle.crt
   REQUESTS_CA_BUNDLE=/etc/ssl/certs/openshift-service-ca/service-ca-bundle.crt`
4. Annotate the Gateway with `security.opendatahub.io/authorino-tls-bootstrap:
   "true"` — the MaaS controller watches for this and creates the EnvoyFilter
   that puts TLS on the Envoy-to-Authorino hop.

```bash
AUTHORINO_NAMESPACE=kuadrant-system manifests/scripts/setup-authorino-tls.sh
```

On some RHOAI-managed installs Authorino lives in `rh-connectivity-link` rather
than `kuadrant-system`; check before running.
(raw/maas/docs/content/install/platform-setup.md#L420-435)

Verify each of the four steps individually — the service annotation, the
`authorino-server-cert` Secret's existence, `.spec.listener.tls.enabled` on the
`Authorino` CR, and the Gateway's bootstrap annotation:
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L196-200)

```bash
oc get service authorino-authorino-authorization -n kuadrant-system \
  -o jsonpath='{.metadata.annotations.service\.beta\.openshift\.io/serving-cert-secret-name}'
oc get secret authorino-server-cert -n kuadrant-system
oc get authorino authorino -n kuadrant-system -o jsonpath='{.spec.listener.tls.enabled}'
oc get gateway maas-default-gateway -n openshift-ingress \
  -o jsonpath='{.metadata.annotations.security\.opendatahub\.io/authorino-tls-bootstrap}'
```

## Step 6 — DSCInitialization and DataScienceCluster

Template `06-dsci-template.yaml`, then either `07-dsc-rhoai-template.yaml`
(RHOAI 3.5) or `08-dsc-odh-aigateway-template.yaml` (ODH / DSC v2 aigateway
path).

Which DSC template depends on your version, and the two source families
genuinely disagree — see the version note in [[models-as-a-service]]. Confirm
against your own cluster before choosing:

```bash
oc explain datasciencecluster.spec.components --recursive | grep -iE 'modelsAsService|modelsAsAService|aigateway'
```

All three are **partial objects** — they carry only the fields MaaS needs — and
must be applied server-side:

```bash
oc process -f manifests/templates/06-dsci-template.yaml \
  --param-file=params.env --ignore-unknown-parameters=true \
  | oc apply -f - --server-side --force-conflicts --field-manager=maas-templates
```

This matters even on a supposedly bare cluster, because the RHOAI operator
creates its own `DSCInitialization` as soon as it starts. By the time you reach
this step it already exists, and a client-side apply would be offering the API
server an object that omits every field the operator set.

Then:

```bash
oc rollout status deployment/maas-api -n redhat-ods-applications --timeout=600s
```

A crash-looping `maas-api` at this point is almost always the database. See
[[maas-api-401-and-crashloop-errors]].

## Step 7 — Dashboard features

Template `09-dashboard-features-template.yaml`. Server-side again, for the same
reason:

```bash
oc process -f manifests/templates/09-dashboard-features-template.yaml \
  --param-file=params.env --ignore-unknown-parameters=true \
  | oc apply -f - --server-side --force-conflicts --field-manager=maas-templates
```

The operator creates `OdhDashboardConfig` itself and re-creates it with factory
defaults if deleted; a client-side apply can drop flags set elsewhere. See
[[maas-dashboard-features]] for what each flag turns on and what it depends on.
(raw/maas/docs/content/install/maas-setup.md#L267-295)

## Step 8 — Telemetry

Template `10-observability-template.yaml`. See
[[maas-observability-and-usage-dashboard]].

## Step 9 — Deploy and publish a model

Template `11-model-simulator-template.yaml`, then
`13-maas-publish-template.yaml`.

Start with the simulator, not a real model. It answers the OpenAI API without
loading weights, so it proves the gateway, auth and rate limiting in about a
minute instead of waiting on a model download and a GPU.
(raw/maas/docs/content/install/model-setup.md#L107-120)

The model namespace must carry `maas.opendatahub.io/gateway-access: "true"`. The
Gateway listener selects namespaces on that label; without it the HTTPRoute is
not attached and requests 404 with everything else looking healthy.

Publication is three resources in order — `MaaSModelRef`, then
`MaaSSubscription`, then `MaaSAuthPolicy`. RHOAI's own dashboard-driven flow
creates the `MaaSModelRef` for you as part of "Publish as MaaS" in the deploy
wizard; the subscription and authorization policy remain separate, deliberate
steps — see [[maas-dashboard-features]].
(raw/maas/docs/content/install/model-setup.md#L36-104,
raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L362-372)

```bash
oc get maasmodelref -n llm \
  -o jsonpath='{range .items[*]}{.metadata.name}: phase={.status.phase} endpoint={.status.endpoint}{"\n"}{end}'
```

Expected: `phase=Ready` and a non-empty endpoint. Empty means the controller is
still reconciling, or the `LLMInferenceService` does not reference
`maas-default-gateway`.
(raw/maas/docs/content/install/model-setup.md#L163-187)

For a real model on GPU, `12-model-vllm-gpu-template.yaml`.

## Verification

`manifests/scripts/validate.sh params.env` runs all of the below. The manual
sequence, which is worth doing once by hand:
(raw/maas/docs/content/install/validation.md#L21-131)

```bash
CLUSTER_DOMAIN=$(oc get ingresses.config.openshift.io cluster -o jsonpath='{.spec.domain}')
HOST="https://maas.${CLUSTER_DOMAIN}"

# 1. Mint an API key. The plaintext key is returned only here, only once.
API_KEY=$(curl -sS -H "Authorization: Bearer $(oc whoami -t)" \
  -H 'Content-Type: application/json' -X POST \
  -d '{"name":"validation-key","expiresIn":"1h","subscription":"simulator-subscription"}' \
  "${HOST}/maas-api/v1/api-keys" | jq -r .key)

# 2. List models
MODEL=$(curl -sS -H "Authorization: Bearer ${API_KEY}" \
  "${HOST}/maas-api/v1/models" | jq -re '[.data[]|select(.ready==true)][0].id')

# 3. Infer — expect 200
curl -sS -H "Authorization: Bearer ${API_KEY}" -H 'Content-Type: application/json' \
  -d "{\"model\":\"${MODEL}\",\"messages\":[{\"role\":\"user\",\"content\":\"Hello\"}],\"max_tokens\":50}" \
  "${HOST}/v1/chat/completions" | jq

# 4. No token — expect 401
curl -sS -o /dev/null -w '%{http_code}\n' -H 'Content-Type: application/json' \
  -d "{\"model\":\"${MODEL}\",\"messages\":[{\"role\":\"user\",\"content\":\"Hello\"}],\"max_tokens\":50}" \
  "${HOST}/v1/chat/completions"

# 5. Exhaust the budget — expect 200s then 429
for i in $(seq 1 16); do
  curl -sS -o /dev/null -w '%{http_code}\n' -H "Authorization: Bearer ${API_KEY}" \
    -H 'Content-Type: application/json' \
    -d "{\"model\":\"${MODEL}\",\"messages\":[{\"role\":\"user\",\"content\":\"Hello\"}],\"max_tokens\":50}" \
    "${HOST}/v1/chat/completions"
done
```

Steps 4 and 5 are the ones that matter. Step 3 proves a model is serving; steps 4
and 5 prove MaaS is governing it. At a 100-tokens-per-minute limit with 50-token
responses, expect the 429 after roughly four requests.
(raw/maas/docs/content/install/validation.md#L106-131)

## Rollback

Set `modelsAsAService` (or `modelsAsService`) to `Removed` in the DSC. This stops
the operator reconciling MaaS workloads. It does not remove the Gateway, the
database, or the MaaS custom resources you created — those are yours.

Do **not** delete `AITenant/models-as-a-service` in `ai-tenants` as a way to
reset. The controller bootstraps the default AITenant only once per
`Config/default` lifecycle, and does not recreate it after deletion; MaaS UI and
API workflows depending on the default tenant stop working until the state is
restored by hand.
(raw/maas/docs/content/install/maas-setup.md#L349-361)

## Common failures

- Gateway not `Programmed` → [[gatewayclass-stuck-waiting-for-controller]]
- `maas-api` crash-looping, or 401 minting a key →
  [[maas-api-401-and-crashloop-errors]]
- Model 404s through the gateway → check the namespace label
  `maas.opendatahub.io/gateway-access=true` and that the `LLMInferenceService`
  references `maas-default-gateway`
- Intermittent 500/503 under load → `AUTH_SERVICE_TIMEOUT`, step 2

## See also

- [[triaging-a-maas-request-failure]]
- [[maas-http-500-errors]]
- [[patching-an-existing-rhoai-install-for-maas]] — when RHOAI is already running
- [[models-as-a-service]]
- [[maas-postgresql-setup]]
- [[maas-gateway-patterns]]
- [[maas-dashboard-features]]
- [[maas-subscriptions-and-access-control]]
- [[preparing-for-maas-tier-to-subscription-migration]]
- [[maas-external-oidc]]
- [[maas-disconnected-and-proxy-install]]
- [[maas-observability-and-usage-dashboard]]
- [[llm-d-scheduler-configuration]]
