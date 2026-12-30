---
type: procedure
products: [rhoai, odh, rhcl]
versions: [rhoai-3.4, rhoai-3.5]
sources:
  - raw/maas/docs/content/migration/upgrade-to-3.5.md#L14-73
  - raw/maas/docs/content/release-notes/index.md#L20-60
  - raw/maas/docs/content/release-notes/index.md#L140-175
  - raw/maas/docs/content/configuration-and-management/infra-namespace-migration.md#L14-90
  - raw/maas/docs/content/configuration-and-management/tenant-rbac.md#L16-32
  - raw/rhoai/3.5/release-notes.md#L1440-1447
verified: 2026-08-31
confidence: documented
---

# Upgrading a working MaaS install from RHOAI 3.4 to 3.5

For a MaaS deployment that was already working on 3.4 (MaaS v0.1.1) moving to
3.5 (MaaS v0.2.1). Nothing here is cluster-tested. Companion to
[[rhoai-3.5-changes-from-3.4]]; for the 3.3-era tier migration see
[[preparing-for-maas-tier-to-subscription-migration]] instead.

## Nothing is required on the day of the upgrade

The DSC field moved from `kserve.modelsAsService` to
`aigateway.modelsAsAService`, but an existing
`kserve.modelsAsService: Managed` keeps deploying MaaS automatically through
3.6. The old field is read-only once set (`self == oldSelf`) and is removed in
3.7. (upgrade-to-3.5.md#L18-24)

Migrate when you choose:

```yaml
spec:
  components:
    aigateway:
      managementState: Managed
      modelsAsAService:
        managementState: Managed
```

GitOps users: add the new block and sync; **do not** try to clear
`kserve.modelsAsService` before 3.7 — it cannot be cleared.
(upgrade-to-3.5.md#L26-38)

KServe is no longer a prerequisite for MaaS in 3.5. If KServe was `Managed`
only to satisfy MaaS, it no longer has to be. (upgrade-to-3.5.md#L18)

Verify:

```bash
oc get aigateway default-aigateway
oc get deployment -n opendatahub ai-gateway-operator
oc get datasciencecluster default-dsc \
  -o jsonpath='{.spec.components.aigateway.modelsAsAService}'
```
(upgrade-to-3.5.md#L40-46)

## What changes underneath you, whether you migrate the field or not

### 1. Infrastructure namespace separation (on by default)

The `maas-api` Deployment and the `maas-db-config` Secret move out of the
controller namespace into a derived infra namespace:
`redhat-ods-applications` → **`redhat-ai-gateway-infra`** (RHOAI), or
`opendatahub` → `odh-ai-gateway-infra` (ODH). The controller namespace keeps
`maas-controller`, the CRDs, RBAC and the webhook.
(infra-namespace-migration.md#L18-40)

Migration is automatic: the secret is copied, the new `maas-api` is deployed,
and the controller deletes the old `maas-api` from the controller namespace.
(infra-namespace-migration.md#L79-90)

**The trap:** the copy is *one-time*. The infra-namespace `maas-db-config` is
now the source of truth and later changes are **not** synced from the old
location. If you rotate DB credentials after the upgrade and edit the old
secret, nothing happens. Confirm where the live secret is:

```bash
oc get maastenantconfig default-tenant -o jsonpath='{.status.infraNamespace}'
```
(upgrade-to-3.5.md#L48-66). See [[maas-postgresql-setup]].

On clusters that block namespace creation (ROSA, some webhook-restricted
clusters) you must disable separation with `INFRA_NAMESPACE=""` on the
`maas-controller` Deployment. (infra-namespace-migration.md#L42-70)

### 2. `X-MaaS-Tenant` header eliminated (RHOAIENG-70517)

The header is no longer sent or expected; tenant identity comes from the
`AITenant` CR and namespace context. **Any client, gateway rule, SDK wrapper or
middleware that sets or reads `X-MaaS-Tenant` must be updated.** This is the
change most likely to break a working 3.4 integration.
(release-notes/index.md#L41-43)

### 3. `AITenant.spec.rbac` deprecated and ignored

Manifests carrying the field stay schema-valid, but the controller no longer
creates RoleBindings from it. It still creates the tenant-admin Roles
(`aitenant-<name>-tenant-admin` in the tenant namespace,
`aitenant-<name>-object-admin` in the AITenant infra namespace, usually
`ai-tenants`). You must create the RoleBindings yourself:

```bash
oc get roles -A -l ai-gateway.opendatahub.io/tenant=<tenant-name>
oc create rolebinding <name>-tenant-admin \
  --role=aitenant-<tenant-name>-tenant-admin \
  --group=<group> -n <tenant-namespace>
```

If tenant admins lose the ability to manage MaaS resources after the upgrade,
this is why. (release-notes/index.md#L45-46,
tenant-rbac.md#L16-32, #L50-64)

### 4. Tenant settings moved to `MaasTenantConfig`

Runtime settings previously on the legacy `Tenant` CR (`apiKeys`, `telemetry`)
now live on the namespace-scoped `MaasTenantConfig`; OIDC and gateway context
moved up to the owning `AITenant`. Existing `Tenant.spec` fields are copied to
`MaasTenantConfig/default-tenant` automatically during a migration grace
window — so update your manifests before the window closes rather than relying
on the copy. (release-notes/index.md#L47-48)

### 5. Gateway-scoped AuthPolicy replaces per-model policies (RHOAIENG-62571)

The controller now creates a single `AuthPolicy/maas-gateway-auth` in the
gateway namespace (`openshift-ingress`) instead of one per model namespace.
**Controller-managed per-model `AuthPolicy` objects are deleted on the first
reconcile after upgrade**, and `status.authPolicies` now points at
`maas-gateway-auth / openshift-ingress`. If you wrote monitoring, GitOps
pruning rules or runbooks against per-model policy names, they break.
End-user auth behaviour is unchanged: valid API key + active subscription +
allowed group still returns 200.
(release-notes/index.md#L143-152). See
[[managing-maas-authorization-policies]].

New admission webhooks (`failurePolicy=Ignore`) now require `MaaSAuthPolicy`
and `MaaSSubscription` to be created in a namespace holding a
`MaasTenantConfig`, and reject `AITenant` created outside the configured
`--aitenant-namespace` — previously these were accepted and only later marked
`Failed/InvalidPlacement`. Pipelines that created these objects loosely will
now fail at admission. (release-notes/index.md#L149-151)

Note this needs Kuadrant **v1.4.2+** on ODH for `spec.defaults.rules` support.
On RHOAI the compatibility table pins RHCL **v1.3** — see the RHCL warning
below. (release-notes/index.md#L153,
raw/maas/docs/content/install/prerequisites.md#L24-27)

## Things you can newly turn on (optional)

- **Body-based routing.** `POST /v1/chat/completions` with the model in the
  request body now works, so OpenAI SDKs, LangChain and OpenWebUI work without
  path manipulation. Legacy path routing still works — no need to change
  existing clients.
- **External OIDC** for MaaS users — see [[maas-external-oidc]].
- **Unified Settings → MaaS governance** page replaces the separate
  Subscriptions and Authorization policies pages.
- **Loki-based showback** and user-scoped usage dashboards (TP) —
  [[maas-observability-and-usage-dashboard]].
- Multi-provider passthrough and the External models tab (TP), both
  off by default.

## Do not upgrade RHCL alongside this

RHCL 1.4.0/1.4.1 silently break MaaS rate limiting on batch gateway
deployments and can OOMKill gateway pods at the default 1Gi
(RHOAIENG-76586); 1.4.0 additionally has a silent auth bypass. Stay on
**RHCL 1.3.5**. Full detail and the in-place workaround are on
[[rhoai-3.5-changes-from-3.4]] item 3.
(raw/rhoai/3.5/release-notes.md#L1440-1447)

## Suggested order

1. Snapshot `MaaSSubscription`, `MaaSAuthPolicy`, `AITenant`, `Tenant` and
   `maas-db-config` before touching anything.
2. Confirm RHCL is on 1.3.5, not 1.4.x.
3. Upgrade the RHOAI Operator to 3.5. Leave the DSC field alone.
4. Verify inference still returns 200 with an existing API key, and that a
   deliberately over-quota client still gets 429 — rate limiting is the thing
   most likely to fail silently.
5. Find the live `maas-db-config` via `status.infraNamespace`, and repoint any
   credential-rotation automation at it.
6. Grep your clients and manifests for `X-MaaS-Tenant` and remove it.
7. Re-create tenant-admin RoleBindings that `AITenant.spec.rbac` used to make.
8. Fix anything referencing per-model `AuthPolicy` names.
9. Later, at your convenience, move the DSC to `aigateway.modelsAsAService`.

## See also

- [[triaging-a-maas-request-failure]]
- [[maas-http-500-errors]]