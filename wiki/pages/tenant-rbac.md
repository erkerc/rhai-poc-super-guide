---
type: procedure
products: [rhoai, odh]
versions: []
sources:
  - raw/maas/docs/content/configuration-and-management/tenant-rbac.md#L14-150
verified: 2026-10-01
confidence: documented
---

# Granting MaaS tenant RBAC

[[aitenant]] creates the `Role`s a tenant administrator needs, but
**never creates `RoleBinding`s** — binding users/groups/ServiceAccounts to
those Roles is entirely the platform administrator's job, every time.
(raw/maas/docs/content/configuration-and-management/tenant-rbac.md#L14-16)

## The two controller-created Roles, per AITenant

| Role | Namespace | Grants |
|---|---|---|
| `aitenant-<tenant-name>-tenant-admin` | the tenant namespace | full CRUD on [[maasauthpolicy]] and [[maassubscription]]; `get`/`update`/`patch` on `MaasTenantConfig/default-tenant`; read-only on [[maasmodelref]] |
| `aitenant-<tenant-name>-object-admin` | the AITenant infra namespace (`ai-tenants`) | `get` on the specific `AITenant` object only |

(raw/maas/docs/content/configuration-and-management/tenant-rbac.md#L22-45)

**Long tenant names get truncated + hashed** to fit Kubernetes' 63-char
name limit — find the real name by label instead of guessing:
```bash
kubectl get roles -A -l ai-gateway.opendatahub.io/tenant=<tenant-name>
```
(raw/maas/docs/content/configuration-and-management/tenant-rbac.md#L28-30)

## Grant access — default tenant

```bash
kubectl create rolebinding models-as-a-service-tenant-admin \
  --role=aitenant-models-as-a-service-tenant-admin \
  --group=rhoai-admins -n models-as-a-service

kubectl create rolebinding models-as-a-service-aitenant-reader \
  --role=aitenant-models-as-a-service-object-admin \
  --group=rhoai-admins -n ai-tenants
```
(raw/maas/docs/content/configuration-and-management/tenant-rbac.md#L59-74)

## Grant access — additional tenants (user, group, or ServiceAccount)

```bash
# user
kubectl create rolebinding red-team-tenant-admin \
  --role=aitenant-red-team-tenant-admin \
  --user=alice@example.com -n ai-tenant-red-team
```
Group and ServiceAccount subjects need a `RoleBinding` manifest (`kubectl
create rolebinding` has no `--serviceaccount` cross-namespace form that
covers this cleanly):
```yaml
subjects:
  - kind: Group            # or: kind: ServiceAccount, name: tenant-admin, namespace: platform-automation
    apiGroup: rbac.authorization.k8s.io
    name: red-team-admins
roleRef: {apiGroup: rbac.authorization.k8s.io, kind: Role, name: aitenant-red-team-tenant-admin}
```
(raw/maas/docs/content/configuration-and-management/tenant-rbac.md#L89-123)

## Verify

```bash
kubectl auth can-i create maassubscriptions.maas.opendatahub.io \
  --as=alice@example.com -n ai-tenant-red-team
kubectl auth can-i get aitenants.maas.opendatahub.io/red-team \
  --as=alice@example.com -n ai-tenants
```
(raw/maas/docs/content/configuration-and-management/tenant-rbac.md#L136-150)

Note: OIDC-backed users/groups don't need a matching OpenShift `User`
object to be referenced in a `RoleBinding` — `SubjectAccessReview`
authorizes directly off the authenticated request identity.
(raw/maas/docs/content/configuration-and-management/tenant-rbac.md#L46-48)

## Deleting an AITenant does not clean this up

Deleting an [[aitenant]] removes the controller-owned Role/RoleBinding
objects, but **leaves user-managed `RoleBinding`s in place** — in both the
tenant namespace and the infra namespace. Review/delete them yourself
before recreating a tenant under the same name, or stale bindings persist.
(raw/maas/docs/content/configuration-and-management/tenant-rbac.md#L16-18)

## Related

- [[aitenant]] — creates the Roles this page binds; owns tenant namespace/Gateway/OIDC context.
- [[maasauthpolicy]], [[maassubscription]], [[maasmodelref]] — the resource kinds the tenant-admin Role grants access to.
- [[rhoai-user-types-and-permissions]] — the general RHOAI RBAC model this sits alongside.
