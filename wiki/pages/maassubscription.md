---
type: component
products: [rhoai, odh]
versions: []
sources:
  - raw/maas/docs/content/reference/crds/maas-subscription.md#L14-81
verified: 2026-10-01
confidence: documented
---

# MaaSSubscription (full schema reference)

[[models-as-a-service]] summarizes this CRD behaviorally ("grants named
groups or users a token budget for named models... becomes a
`TokenRateLimitPolicy`"). This page is the full field-level schema that
summary links to — it was previously cited at a glance only.

Defines a subscription plan with per-model token rate limits. Creates
[[kuadrant-tokenratelimitpolicy]] objects enforced by Limitador. **Must be
created in the tenant namespace** (`models-as-a-service` for the default
tenant, `ai-tenant-{tenantID}` for others — see [[aitenant]]).
(raw/maas/docs/content/reference/crds/maas-subscription.md#L14-16)

## MaaSSubscriptionSpec

| Field | Type | Required | Description |
|---|---|---|---|
| `owner` | OwnerSpec | Yes | Who owns this subscription |
| `modelRefs` | []ModelSubscriptionRef | Yes | Models included, with per-model token rate limits |
| `tokenMetadata` | TokenMetadata | No | Metadata for token attribution/metering |
| `priority` | int32 | No | Priority when a user holds multiple subscriptions (higher wins; default 0) |
| `inferencePriority` | int32 | No | **Separate from `priority`.** Scheduling priority for inference requests under this subscription (signed; higher = scheduled first, negative = below scheduler default). Omitting creates no `InferenceObjective`, so the scheduler uses `0`; setting it explicitly to `0` **does** create one. |

(raw/maas/docs/content/reference/crds/maas-subscription.md#L19-25)

**Trap worth flagging:** `priority` and `inferencePriority` look related but
govern completely different decisions — `priority` picks *which
subscription* applies when a user has several; `inferencePriority` affects
*scheduler queue position* for requests made under this one subscription.
Setting one does not imply anything about the other.

## OwnerSpec

| Field | Type | Required | Description |
|---|---|---|---|
| `groups` | []GroupReference | No | Kubernetes group names |
| `users` | []string | No | Kubernetes user names |

(raw/maas/docs/content/reference/crds/maas-subscription.md#L27-32)

## ModelSubscriptionRef

| Field | Type | Required | Description |
|---|---|---|---|
| `name` | string | Yes | Name of the [[maasmodelref]] |
| `namespace` | string | Yes | Namespace where that `MaaSModelRef` lives |
| `tokenRateLimits` | []TokenRateLimit | Unless `unlimited` | At least one entry when set |
| `unlimited` | bool | No | No token budget for this model — **usage is still metered**, just not capped. Mutually exclusive with `tokenRateLimits`. **Cluster discrepancy (`confidence: tested`, RHOAI 3.5.2, 2026-12-09):** rejected by the installed `maas.opendatahub.io/v1alpha1` CRD with `.spec.modelRefs[0].unlimited: field not declared in schema`; supply `tokenRateLimits` instead on RHOAI 3.5.2. |
| `billingRate` | BillingRate | No | Cost per token |

(raw/maas/docs/content/reference/crds/maas-subscription.md#L34-41)

## TokenRateLimit

| Field | Type | Required | Description |
|---|---|---|---|
| `limit` | int64 | Yes | Maximum tokens allowed |
| `window` | string | Yes | Duration, e.g. `1m`, `1h`, `24h`. Pattern `^[1-9]\d{0,3}(s\|m\|h)$`. **Breaking change:** `d` (days) is no longer accepted — use `24h`, not `1d`. |

(raw/maas/docs/content/reference/crds/maas-subscription.md#L43-46)

## Annotations

`openshift.io/display-name`, `openshift.io/description` — standard
OpenShift console display metadata, no functional effect.
(raw/maas/docs/content/reference/crds/maas-subscription.md#L52-58)

## Example

```yaml
apiVersion: maas.opendatahub.io/v1alpha1
kind: MaaSSubscription
metadata:
  name: premium-subscription
  namespace: models-as-a-service
  annotations:
    openshift.io/display-name: "Premium Subscription"
    openshift.io/description: "Premium-tier subscription with 1000 tokens/min rate limit"
spec:
  owner:
    groups: [{name: premium-users}]
  modelRefs:
    - name: granite-7b
      namespace: models
      tokenRateLimits:
        - {limit: 1000, window: 1m}
  priority: 10
```
(raw/maas/docs/content/reference/crds/maas-subscription.md#L62-77)

## Related

- [[models-as-a-service]] — the governance-layer overview this CRD belongs to.
- [[maasauthpolicy]] — the companion CRD; a subscription with no matching auth policy gives a user quota they can't reach — see [[maas-subscriptions-and-access-control]].
- [[maasmodelref]] — what `modelRefs` points at.
- [[aitenant]] — the tenant namespace this CRD must live in.
- [[kuadrant-tokenratelimitpolicy]] — the Kuadrant CRD this resource compiles down to.
- [[managing-maas-subscriptions]] — the dashboard CRUD procedure for this CR.
