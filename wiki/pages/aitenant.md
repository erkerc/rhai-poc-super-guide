---
type: component
products: [rhoai, odh]
versions: []
sources:
  - raw/maas/docs/content/reference/crds/ai-tenant.md#L14-122
verified: 2026-10-01
confidence: documented
---

# AITenant (full schema reference)

Technology Preview. Bootstraps a MaaS tenant from an infrastructure
namespace: creates/labels the derived tenant namespace, validates an
existing tenant `Gateway`, owns tenant platform context (Gateway + OIDC
refs), creates the [[maastenantconfig]], and creates tenant-admin `Role`s.
(raw/maas/docs/content/reference/crds/ai-tenant.md#L14-16)

**Namespace rule:** must be created in the infrastructure namespace
(default `ai-tenants`, overridable via the controller's `--aitenant-namespace`
flag). A validating admission webhook rejects creation anywhere else, before
persistence. (raw/maas/docs/content/reference/crds/ai-tenant.md#L16-20)

## The default tenant is auto-created, once

The controller creates `AITenant/models-as-a-service` automatically, once
per `Config/default` lifecycle, targeting the existing default Gateway.
For migration compatibility the default tenant keeps legacy resource names
(`maas-api`, `maas-api-route`, `maas-api-auth-policy`); non-default
tenants get tenantID-suffixed names instead. **If an admin deletes the
default `AITenant` after bootstrap, it is not recreated** until the
`Config/default` anchor itself is recreated.
(raw/maas/docs/content/reference/crds/ai-tenant.md#L22-24)

## AITenantSpec

| Field | Type | Required | Description |
|---|---|---|---|
| `gateway` | AITenantGatewayRef | No | Existing `Gateway` to reference. Defaults the Gateway name to the `AITenant` name if omitted. |
| `oidc` | TenantExternalOIDCConfig | No | OIDC settings for this tenant's platform context. AITenant-managed tenants do **not** mirror this into `MaasTenantConfig`. |
| `rbac` | AITenantRBACConfig | No | **Deprecated.** Accepted but ignored — create standard `RoleBinding`s instead. |

(raw/maas/docs/content/reference/crds/ai-tenant.md#L29-36)

`AITenantGatewayRef.name` defaults to `metadata.name` if omitted. The
Gateway namespace is **controller configuration, not a spec field**. The
controller only *reads* the Gateway (resolving it into `status.gatewayRef`)
— it never creates, labels, adopts, or deletes `Gateway` resources.
(raw/maas/docs/content/reference/crds/ai-tenant.md#L68-75)

## Tenant namespace naming and the 41-character limit

Non-default tenants get `ai-tenant-<aitenant-name>` as their namespace.
**`AITenant` names are capped at 41 characters** specifically so the
derived per-tenant resource names stay within Kubernetes' 63-character
limit. The default `AITenant/models-as-a-service` keeps the configured
MaaS tenant namespace (usually `models-as-a-service`) instead, for
migration compatibility. (raw/maas/docs/content/reference/crds/ai-tenant.md#L40-42)

## Namespace discovery (opt-in)

`AITenant` labels its tenant namespace `ai-gateway.opendatahub.io/tenant=<name>`
and `maas.opendatahub.io/managed-by-aitenant=true`. With the controller flag
`--enable-tenant-namespace-discovery=true`, [[maasauthpolicy]] and
[[maassubscription]] resources *in those namespaces* get reconciled against
the owning `AITenant`'s platform context (`status.gatewayRef`,
`spec.oidc`) automatically — without this flag, that linkage must be
established some other way. (raw/maas/docs/content/reference/crds/ai-tenant.md#L50-54)

## Deletion cleanup — what actually gets removed

Deleting an `AITenant` revokes active API keys through the tenant's own
`maas-api` instance, deletes the bridge [[maastenantconfig]], deletes
tenant-scoped `MaaSSubscription`/`MaaSAuthPolicy` resources, removes
per-tenant `maas-api` platform resources and AITenant-owned RBAC, and
releases ownership metadata from the namespace. **The tenant namespace
itself is never deleted** — non-MaaS objects in it survive. **The shared
Gateway is never touched**, but tenant-scoped gateway `AuthPolicy`/claim
resources are cleaned up. (raw/maas/docs/content/reference/crds/ai-tenant.md#L44-46)

Stays `Terminating` while finalizers run; a failed cleanup step reports
`Ready=False` / `DeletionBlocked`. A tenant namespace that's *already*
terminating does not itself block `AITenant` cleanup.
(raw/maas/docs/content/reference/crds/ai-tenant.md#L46-48)

## Tenant administration

The controller creates tenant-admin `Role`s but **never creates
`RoleBinding`s** — not from `spec.rbac`, not from anywhere. Platform
admins grant access by creating standard `RoleBinding`s referencing those
Roles themselves. See [[tenant-rbac]] for Role names and examples.
(raw/maas/docs/content/reference/crds/ai-tenant.md#L80-82)

## Status

| Field | Type | Description |
|---|---|---|
| `phase` | string | `Pending`, `Active`, `Failed`, `Terminating` |
| `tenantNamespace` | string | Reconciled tenant namespace |
| `gatewayRef` | TenantGatewayRef | Resolved tenant Gateway reference |
| `conditions` | []Condition | Latest observations |

(raw/maas/docs/content/reference/crds/ai-tenant.md#L88-93)

## Example

```yaml
apiVersion: maas.opendatahub.io/v1alpha1
kind: AITenant
metadata:
  name: red-team
  namespace: ai-tenants
spec:
  gateway: {name: red-team}
  oidc:
    issuerUrl: "https://keycloak.example.com/realms/red-team"
    clientId: red-team-maas
```
(raw/maas/docs/content/reference/crds/ai-tenant.md#L100-111)

## Related

- [[models-as-a-service]] — overview; this is one of the eight CR kinds RHOAI's guide inventories.
- [[maastenantconfig]] — the MaaS-runtime-config object this CR creates/adopts one of, per tenant namespace.
- [[maasauthpolicy]], [[maassubscription]] — must live in the namespace this CR derives/manages.
- [[maasmodelref]] — auto-resolves its owning tenant from this CR's Gateway.
- [[maas-external-oidc]] — the operational procedure for `spec.oidc` behavior (authenticator ordering, claim rules, JWKS TTL).
- [[tenant-rbac]] — granting the tenant-admin Roles this CR creates.
