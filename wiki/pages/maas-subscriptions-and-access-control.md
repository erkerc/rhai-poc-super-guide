---
type: concept
products: [rhoai, odh]
versions: [rhoai-3.5, maas-0.1.0]
sources:
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L380-468
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L733-784
  - raw/maas/docs/content/reference/crds/maas-subscription.md#L14-72
  - raw/maas/docs/content/reference/crds/maas-auth-policy.md#L14-104
  - raw/maas/docs/content/install/model-setup.md#L78-104
  - raw/maas/docs/samples/maas-system/free/maas/maas-subscription.yaml.md#L14-35
  - raw/maas/docs/samples/maas-system/premium/maas/maas-subscription.yaml.md#L14-35
verified: 2026-08-28
confidence: documented
---

# MaaS subscriptions and access control

Two resources, two questions. `MaaSAuthPolicy` answers *may this group reach this
model at all*. `MaaSSubscription` answers *how many tokens may they spend there*.
Neither implies the other, and configuring one without the other is the most
common way a MaaS install appears broken while every object reports healthy.

## Why the split exists

Access and quota change on different schedules and are usually owned by different
people. Whether the fraud team may call the model at all is a security decision.
How many tokens per minute they get is a capacity and cost decision, revisited
monthly. Splitting them means a quota change never touches an access policy, and
an access review never has to reason about token budgets.

It also matches how the enforcement works: access is decided by Authorino before
the request is admitted, and quota is decided by Limitador as tokens are counted.
Two engines, two policies.

RHOAI 3.5's own docs put it more plainly: **subscriptions** give groups quota for
specific models with token rate limits, and **authorization policies** grant
groups access to model endpoints through the gateway. Both are required — a
subscription alone defines a quota nobody can spend, and an authorization policy
alone grants access to a zero-token budget.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L452-461)

## Tiers are just subscriptions with different numbers

There is no tier object. A "free tier" and a "premium tier" are two
`MaaSSubscription` objects naming different groups with different limits and
different priorities.
(raw/maas/docs/samples/maas-system/free/maas/maas-subscription.yaml.md#L14-35,
raw/maas/docs/samples/maas-system/premium/maas/maas-subscription.yaml.md#L14-35)

```yaml
apiVersion: maas.opendatahub.io/v1alpha1
kind: MaaSSubscription
metadata:
  name: simulator-subscription
  namespace: models-as-a-service
spec:
  owner:
    groups:
      - name: system:authenticated
  modelRefs:
    - name: facebook-opt-125m-simulated
      namespace: llm
      tokenRateLimits:
        - limit: 100
          window: 1m
  priority: 10
```

RHOAI 3.3 used a tier-based model backed by ConfigMaps. From 3.4 onwards tiers
are replaced by subscriptions, which are CRD-based and therefore GitOps-friendly,
and which allow a user to belong to more than one.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L382-388)

A cluster still running MaaS as it shipped in 3.3 must run a one-time cleanup
procedure before upgrading — see [[preparing-for-maas-tier-to-subscription-migration]].

## Subscription properties

A `MaaSSubscription` has five properties: `Name` (becomes the Kubernetes resource
name), an optional `Description` shown in the dashboard, one or more `Groups`
(from OpenShift Group objects or an external OIDC provider's claims — a user in
several groups therefore has several subscriptions), a numeric `Priority level`
(higher wins, 0 is lowest, and it matters only at API-key creation time), and a
`Models` list, each entry carrying its own token limit.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L408-410)

## Priority resolves multiple memberships

A user in several groups holds several subscriptions. When they mint an API key
without naming one, the highest `priority` wins; naming a subscription explicitly
bypasses priority selection entirely.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L416-420)

Worked example from the docs: a user in `analytics-team` (priority 1) and
`production-apps` (priority 2) who mints a key without naming a subscription gets
`production-apps`, because it is higher.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L418)

### Recommended priority scheme

RHOAI's docs suggest a concrete numbering rather than an arbitrary one: 100 for
production workloads (customer-facing apps, production APIs, critical business
processes), 50 for staging/pre-production (QA, UAT, performance testing), 0 for
development and experimentation (the default value), and -10 for personal and
sandbox use.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L430)

Leave gaps between tiers generally — 10, 20, 30 rather than 1, 2, 3 — so a tier
can be inserted later without renumbering the ones around it. Avoid giving every
subscription the same priority: it makes default-subscription selection
unpredictable. And use priority for convenience and defaults, not for access
control — that is what authorization policies are for.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L440-442)

An API key is bound to exactly one subscription at creation time. That is why
`GET /v1/models` with an API key needs no `X-MaaS-Subscription` header: the list
is already scoped. With an OpenShift user token instead, the header optionally
filters across the subscriptions the user can reach.
(raw/maas/docs/content/install/validation.md#L79-91)

## Token limits

Tokens are the basic unit of text processing counted against a limit. A limit is
configured per model, per subscription, through the dashboard when the
subscription is created or edited — different models in the same subscription can
carry different limits.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L446-450)

`window` accepts `s`, `m` or `h` with a magnitude from 1 to 9999, matching
`^[1-9]\d{0,3}(s|m|h)$`. Days are **not** accepted — this is a breaking change
from earlier versions, and `1d` must be written `24h`.
(raw/maas/docs/content/reference/crds/maas-subscription.md#L40-46)

## Creating the matching authorization policy at the same time

The dashboard's subscription-creation form offers a **Create matching
authorization policy** checkbox: checking it creates a `MaaSAuthPolicy` with the
same groups and models as the subscription in the same action, so users can reach
the models as soon as the subscription exists rather than waiting on a second,
separate step. That match is a one-time snapshot, not a live link: editing the
subscription's groups or models afterward does not update the policy, and the
two must be kept in sync manually.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L463,
raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L678-681)

See [[maas-dashboard-features]] for where that lives in the UI, and
[[managing-maas-subscriptions]] / [[managing-maas-authorization-policies]] for
the full CRUD procedures for each resource.

## Gateway-scoped authentication architecture (3.5+)

In OpenShift AI 3.5 and later, MaaS enforces both resources through a single
gateway-scoped `AuthPolicy` named `maas-gateway-auth` per tenant gateway, rather
than a separate `AuthPolicy` per model as in earlier releases. It aggregates
authentication and authorization rules for every model served through that
gateway, resolving model identity dynamically at the gateway level, and
enforces — through CEL expressions — API key validation, OIDC token
verification, subscription checks, group membership, and tenant-gateway
isolation. End-user requirements are unchanged: a valid API key or OIDC token,
an active subscription, and an authorized group.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L767-778)

Legacy per-model `AuthPolicy` resources are cleaned up automatically by the
controller on the first reconciliation after upgrading to 3.5. The
gateway-scoped `AuthPolicy` requires Kuadrant v1.4.2 or later, for
`spec.defaults.rules` support — a cluster on an older Kuadrant build should not
expect this consolidation.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L780-783)

This changes the mechanism, not the model described above: a subscription
still defines quota, a policy still grants access, and both are still
required. It does mean that inspecting `AuthPolicy` objects directly to debug a
single model's access, a habit from pre-3.5 releases, now means reading one
shared policy object instead of finding the model's own.

## Group names must match the identity source exactly

With OpenShift authentication, group names are OpenShift groups, or
`system:authenticated` for everyone with a cluster login.

With external OIDC, they are the group claims in the IdP's token — and the
gateway rejects OIDC tokens whose `groups` claim contains anything outside
`[A-Za-z0-9:._/-]`, so an IdP that emits group names with spaces or `@` will
fail before subscription selection ever runs.
(raw/maas/docs/content/advanced-administration/external-oidc.md#L152-165)

See [[maas-external-oidc]].

## Metering metadata

`MaaSAuthPolicy.spec.meteringMetadata` carries `organizationId`, `costCenter` and
free-form labels for billing attribution; `MaaSSubscription.spec.tokenMetadata`
and `modelRefs[].billingRate` carry cost-per-token.
(raw/maas/docs/content/reference/crds/maas-auth-policy.md#L48-56,
raw/maas/docs/content/reference/crds/maas-subscription.md#L20-38)

`organizationId` reaches metrics only when `captureOrganization` is on — see
[[maas-observability-and-usage-dashboard]]. Note that the usage numbers are
documented as suitable for showback, not for billing-grade metering; for
chargeback that must be defensible, read Limitador's metrics endpoint directly
rather than Prometheus or the dashboard export.

## See also

- maas service provider costs and plans — proposed service-provider cost, plan and pricing templates; organization pooling requires installed-release verification.

- [[models-as-a-service]]
- [[kuadrant-tokenratelimitpolicy]] — what a subscription becomes
- [[kuadrant-authpolicy]] — what an auth policy becomes
- [[enabling-maas-on-rhoai]]
- [[maas-dashboard-features]] — the console UI for both resources
- [[managing-maas-subscriptions]] — subscription CRUD procedure
- [[managing-maas-authorization-policies]] — authorization-policy CRUD
  procedure, including the 3.5 gateway-scoped AuthPolicy architecture
- [[preparing-for-maas-tier-to-subscription-migration]]
- [[migrating-maas-tiers-to-subscriptions]]
