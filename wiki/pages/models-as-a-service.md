---
type: component
products: [rhoai, odh, rhcl]
versions: [rhoai-3.5, maas-0.1.0]
sources:
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L39-115
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L116-151
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L240-251
  - raw/maas/docs/content/install/prerequisites.md#L14-84
  - raw/maas/docs/content/install/maas-setup.md#L130-266
  - raw/maas/docs/content/reference/crds/maas-subscription.md#L14-72
  - raw/maas/docs/content/reference/crds/maas-auth-policy.md#L14-104
  - raw/maas/docs/content/reference/crds/ai-tenant.md#L14-122
  - raw/maas/docs/content/reference/crds/tenant.md#L14-271
  - raw/maas/docs/content/reference/crds/external-model.md#L14-120
  - raw/maas/docs/content/reference/crds/maas-model-ref.md#L14-231
verified: 2026-10-01
confidence: documented
---

# Models-as-a-Service (MaaS)

MaaS is a governance layer that sits between users and model serving. It does not
serve models. It decides who may reach a model endpoint, how many tokens they may
spend there, and it records what they spent — without changing the model serving
components underneath.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L39-51)

Concretely it is a controller, an API (`maas-api`), a PostgreSQL database, and a
set of [[kuadrant-authpolicy]] and [[kuadrant-tokenratelimitpolicy]] objects that
the controller generates onto a Gateway API Gateway from higher-level custom
resources.

## When it is the right answer

MaaS earns its complexity when several teams share models and someone has to
answer for the spend. It is overhead when one team serves models to itself.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L57-62)

| Use MaaS | Use plain model serving |
|---|---|
| Centralised governance across teams or projects | Single team, single use case |
| Token limits and usage tracking for cost control | Prototyping, where governance is pure overhead |
| Declarative configuration under GitOps | Simplicity preferred over central control |

RHOAI's own docs also split responsibility by role: cluster administrators enable
MaaS and the infrastructure it needs; OpenShift AI administrators own the
governance structure — subscriptions, authorization policies, group assignments —
day to day.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L63-69)

## The custom resources

RHOAI 3.5's own guide documents eight CR kinds, which is a fuller and more current
list than the five described by the upstream companion docs the rest of this page
was originally built from. Nothing here contradicts the upstream reference — the
upstream CRD pages just document `MaaSSubscription`, `MaaSAuthPolicy`,
`MaaSModelRef`, `AITenant` and `ExternalModel` in schema-level depth, and RHOAI's
guide is the more complete inventory.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L72-97)

**[[aitenant]]** *(Technology Preview)* — bootstraps an isolated tenant from the
infrastructure namespace: a dedicated tenant namespace, a per-tenant `maas-api`
instance, gateway-scoped auth policies, and tenant-admin RBAC Roles. Lives in
`ai-tenants`; creation elsewhere is rejected by a validating webhook. Full
schema, deletion-cleanup behavior, and the 41-char tenant-name limit now on
its own page.
(raw/maas/docs/content/reference/crds/ai-tenant.md#L14-30,
raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L76)

**[[maastenantconfig]]** — per-tenant runtime configuration: API key
expiration, telemetry options, and — not previously documented in this
wiki — HPA-based autoscaling for the `payload-processing` Deployment. The
controller creates exactly one, named `default-tenant`, per tenant namespace.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L76)

**Tenant** *(deprecated, superseded by [[aitenant]] + [[maastenantconfig]])* —
lived in the `models-as-a-service` namespace, not `ai-tenants`. The migration
from `Tenant` to `MaasTenantConfig` is fill-only and has a documented
stuck-migration failure mode — see [[maastenantconfig]]'s migration-notes
section rather than relying on this page's old one-line summary.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L76,
raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L91)

**[[maasmodelref]]** — registers a served model with MaaS so it appears in the
catalog and in `/maas-api/v1/models`. Points at an `LLMInferenceService` **or**
an [[externalmodel]] by name, in the same namespace as the backend. The
controller fills in `status.endpoint` and `status.phase`; if `phase` is not
`Ready` or `endpoint` is empty, nothing downstream works. Tenant resolution is
automatic via the backend's Gateway, enforced 1:1 with [[aitenant]].
(raw/maas/docs/content/install/model-setup.md#L61-77,
raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L76)

**[[externalmodel]]** — configures an external LLM provider endpoint
(OpenAI/Anthropic/Azure OpenAI/Vertex/Bedrock), its auth credential, and the
Istio-level TLS-origination behavior. One `ExternalModel` can be referenced by
several `MaaSModelRef`s. Technology Preview.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L76)

**Documented disagreement, not resolved:** RHOAI 3.5's guide describes a
*separate* `ExternalProvider` CRD that several `ExternalModel` resources
share, with the controller auto-creating the `Service`/`ServiceEntry`/
`DestinationRule` from it. The upstream MaaS CRD reference
([[externalmodel]]'s source) shows **no such CRD** — `credentialRef` and
provider config are inlined directly on `ExternalModel` itself, one
`ExternalModel` per `credentialRef`/endpoint, and the `ServiceEntry`/
`DestinationRule` are generated straight from that single object. Per rule
4, this is recorded rather than silently resolved: either RHOAI 3.5
ships/shipped a product-specific `ExternalProvider` layer not reflected in
the upstream repo this ingest read, or the RHOAI guide describes a planned/
differently-versioned design. Confirm against an actual RHOAI 3.5 cluster
(`oc get crd | grep -i externalprovider`) before telling a customer which
model applies.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L76,
raw/maas/docs/content/reference/crds/external-model.md#L14-120)

**[[maassubscription]]** — grants named groups or users a token budget for named
models, and carries a `priority` used to pick between subscriptions when a user
holds several (plus a separate `inferencePriority` for scheduler queue
position — easy to confuse with `priority`, see that page). Must live in the
tenant namespace. Becomes a [[kuadrant-tokenratelimitpolicy]] enforced by
Limitador.
(raw/maas/docs/content/reference/crds/maas-subscription.md#L14-32,
raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L76)

**[[maasauthpolicy]]** — grants named groups or users *access* to named models. Must
live in the tenant namespace. Becomes [[kuadrant-authpolicy]] objects that
validate the API key by calling back to `maas-api`.
(raw/maas/docs/content/reference/crds/maas-auth-policy.md#L14-30,
raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L76)

Every kind is inspectable through **Administration → CustomResourceDefinitions**
in the OpenShift console, or with `oc get`/`oc get ... -o yaml` — including
`aitenants -n ai-tenants`, `maastenantconfigs.maas.opendatahub.io -n
<tenant_namespace>`, and `tenants.maas.opendatahub.io -n models-as-a-service` for
the deprecated kind.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L88-99)

### Subscription and auth policy are both required

This is the most common configuration mistake and it produces two different
confusing failures.

A subscription with no auth policy gives a user quota they cannot spend: the
gateway denies them before the quota is consulted. An auth policy with no
subscription gives a user access to a zero-token budget, because the
`gateway-default-deny` TokenRateLimitPolicy that MaaS installs denies
unsubscribed traffic by default.
(raw/maas/docs/content/install/maas-setup.md#L130-266,
raw/maas/docs/content/install/model-setup.md#L78-104)

See [[maas-subscriptions-and-access-control]].

## What the operator deploys

With `modelsAsAService` in `Managed` state, `maas-controller` self-bootstraps
`AITenant/models-as-a-service`, which creates or adopts
`MaasTenantConfig/default-tenant` and reconciles:
(raw/maas/docs/content/install/maas-setup.md#L130-200)

- `maas-api` — Deployment, Service, ServiceAccount, ClusterRole/Binding, HTTPRoute
- `maas-api-auth-policy` — protects the MaaS API itself
- `gateway-default-auth` — denies unauthenticated traffic at the gateway
- `gateway-default-deny` — a zero-token TokenRateLimitPolicy, so unsubscribed
  traffic is denied by default; it explicitly excludes `/maas-api` paths
- `TelemetryPolicy` and an Istio `Telemetry` when telemetry is enabled
- a `DestinationRule` when TLS is enabled
- `NetworkPolicy` `maas-authorino-allow`, so Authorino can reach `maas-api`

## Hard dependencies

Per RHOAI 3.5's own platform prerequisites:
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L116-142)

- OpenShift 4.19.9 or later
- Cluster-admin access, to install Operators and create cluster-scoped resources
- A functional ingress controller with valid TLS certificates
- [[kuadrant-cr]] via Red Hat Connectivity Link — RHOAI 3.5's own docs specify
  the RHCL Operator at **version 1.4.x** installed to `openshift-operators`, with
  a ready `Kuadrant` CR in `kuadrant-system`. This is a narrower, version-pinned
  statement than the broader upstream MaaS compatibility table below; treat the
  RHOAI-specific figure as authoritative for the RHOAI path.
- a Gateway API Gateway named `maas-default-gateway`, created **before**
  MaaS goes Managed — see [[maas-gateway-patterns]]
- PostgreSQL 14+, which OpenShift AI does not provide — see [[maas-postgresql-setup]]
- User Workload Monitoring; MaaS reports `Degraded` without it
  (raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L141)
- a `DataScienceCluster` with the `kserve` component `Managed`
  (raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L140)
- ServingRuntime and InferenceService (KServe CRDs) for `LLMInferenceService`, on the RHOAI path

## Version note: where MaaS lives in the DataScienceCluster

The two source families disagree, and both are current for their own version.
RHOAI 3.5 documents `spec.components.kserve.modelsAsService.managementState`.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L240-251)
Upstream MaaS documents `spec.components.aigateway.modelsAsAService.managementState`,
where MaaS is a sub-component of the AI Gateway Operator and KServe is not
required for MaaS itself.
(raw/maas/docs/content/install/maas-setup.md#L130-160)

Check which path your cluster's DSC CRD actually accepts before writing the
manifest. See [[enabling-maas-on-rhoai]].

## RHCL 1.4.0 silently bypasses gateway authentication

A Wasm shim bug in Red Hat Connectivity Link 1.4.0 means management endpoints
return `AUTH_FAILURE` while inference endpoints work — unauthenticated. Upgrade
to 1.4.1 or later. (raw/maas/docs/content/install/prerequisites.md#L22-40)

Version compatibility as documented upstream:
(raw/maas/docs/content/install/prerequisites.md#L22-32)

| MaaS | OCP | Kuadrant (ODH) / RHCL (RHOAI) | Gateway API |
|---|---|---|---|
| v0.0.2 | 4.19.9+ | v1.3+ / v1.2+ | v1.2+ |
| v0.1.0+ | 4.19.9+ | v1.4.2+ / v1.3 | v1.2+ |

RHOAI 3.5's own prerequisites page states the RHCL requirement more narrowly, as
version **1.4.x** — see Hard dependencies above.

## See also

- [[enabling-maas-on-rhoai]] — the install procedure end to end
- [[maas-subscriptions-and-access-control]]
- [[maas-dashboard-features]] — the UI surfaces and their feature flags
- [[preparing-for-maas-tier-to-subscription-migration]] — for clusters that ran MaaS as Tech Preview in RHOAI 3.3
- [[maas-observability-and-usage-dashboard]]
- [[maas-external-oidc]]
- [[maas-api-401-and-crashloop-errors]]
- [[aitenant]], [[maastenantconfig]], [[maasmodelref]], [[externalmodel]], [[maassubscription]], [[maasauthpolicy]] — full field-level schema reference for each of the CR kinds summarized above.
- [[tenant-rbac]] — granting the tenant-admin Roles [[aitenant]] creates.
