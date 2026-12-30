---
type: component
products: [rhoai, odh]
versions: []
sources:
  - raw/maas/docs/content/reference/crds/maas-auth-policy.md#L14-103
verified: 2026-10-01
confidence: documented
---

# MaaSAuthPolicy (full schema reference)

The full field-level schema behind [[models-as-a-service]]'s summary
("grants named groups or users access to named models... becomes Kuadrant
`AuthPolicy` objects"). Defines who (groups/users) can access which
models. Creates [[kuadrant-authpolicy]] objects that validate API keys via
a `maas-api` callback and perform subscription selection. **Must be
created in the tenant namespace** (`models-as-a-service` for the default
tenant, `ai-tenant-{tenantID}` for others — see [[aitenant]]).
(raw/maas/docs/content/reference/crds/maas-auth-policy.md#L14-20)

## MaaSAuthPolicySpec

| Field | Type | Required | Description |
|---|---|---|---|
| `modelRefs` | []ModelRef | Yes | `{name, namespace}` references to [[maasmodelref]] resources |
| `subjects` | SubjectSpec | Yes | Who has access — **OR logic**, any match grants access |
| `meteringMetadata` | MeteringMetadata | No | Billing/tracking info |

(raw/maas/docs/content/reference/crds/maas-auth-policy.md#L22-27)

## SubjectSpec

| Field | Type | Required | Description |
|---|---|---|---|
| `groups` | []GroupReference | No | Kubernetes group names |
| `users` | []string | No | Kubernetes user names |

At least one of `groups` or `users` is required.
(raw/maas/docs/content/reference/crds/maas-auth-policy.md#L30-36)

## MeteringMetadata

| Field | Type | Required | Description |
|---|---|---|---|
| `organizationId` | string | No | Billing org identifier |
| `costCenter` | string | No | Cost-center attribution |
| `labels` | map[string]string | No | Free-form tracking labels |

(raw/maas/docs/content/reference/crds/maas-auth-policy.md#L51-57)

## Status

| Field | Type | Description |
|---|---|---|
| `phase` | string | `Pending`, `Active`, `Degraded`, `Failed`, `Invalid`. `Degraded` = some model refs or AuthPolicies unhealthy. `Invalid` = spec missing/structurally invalid. |
| `conditions` | []Condition | Latest observations |
| `authPolicies` | []AuthPolicyRefStatus | Per-underlying-AuthPolicy status, one per `modelRef` |

`AuthPolicyRefStatus` fields: `name`, `namespace`, `model`, `modelNamespace`,
`ready` (bool), `reason` (`Ready`/`NotReady`/`Unknown`), `message`. This is
the first thing to check when `MaaSAuthPolicy` as a whole is `Degraded` —
it tells you exactly which model's underlying `AuthPolicy` is the problem.
(raw/maas/docs/content/reference/crds/maas-auth-policy.md#L60-80)

## Example

```yaml
apiVersion: maas.opendatahub.io/v1alpha1
kind: MaaSAuthPolicy
metadata:
  name: premium-access
  namespace: models-as-a-service
  annotations:
    openshift.io/display-name: "Premium Access Policy"
    openshift.io/description: "Grants premium-users group access to premium models"
spec:
  modelRefs:
    - name: granite-7b
      namespace: models
  subjects:
    groups: [{name: premium-users}]
```
(raw/maas/docs/content/reference/crds/maas-auth-policy.md#L93-101)

## Related

- [[models-as-a-service]] — the governance-layer overview.
- [[maassubscription]] — the companion CRD; an `AuthPolicy` with no matching subscription gives access to a zero-token budget (`gateway-default-deny` denies it) — see [[maas-subscriptions-and-access-control]].
- [[maasmodelref]] — what `modelRefs` points at.
- [[aitenant]] — the tenant namespace this CRD must live in.
- [[kuadrant-authpolicy]] — the Kuadrant CRD this resource compiles down to.
- [[managing-maas-authorization-policies]] — the dashboard CRUD procedure for this CR.
