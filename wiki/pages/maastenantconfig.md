---
type: component
products: [rhoai, odh]
versions: []
sources:
  - raw/maas/docs/content/reference/crds/tenant.md#L14-271
  - observed:2026-10-02 live RHOAI 3.5.1 cluster, captureUser merge-patch
    reconciliation timing
verified: 2026-10-02
confidence: documented
---

# MaasTenantConfig (full schema reference, incl. autoscaling)

Supersedes the `Tenant` CRD this wiki's [[models-as-a-service]] page
previously described only as "Tenant (deprecated)." This page is the full
successor schema — including the HPA-based autoscaling knobs that have no
equivalent mentioned anywhere else in this wiki.

Configures MaaS-specific **runtime** settings per tenant — a namespace-
scoped singleton; the resource name **must** be `default-tenant` (CEL-enforced).
Platform context (Gateway, external OIDC) belongs to [[aitenant]] instead —
`MaasTenantConfig` only owns API-key policy and telemetry/replica/autoscaling
settings. (raw/maas/docs/content/reference/crds/tenant.md#L14-18)

## One per tenant namespace

| Tenant type | Config namespace | Config name | `maas-api` deployment | Created by |
|---|---|---|---|---|
| Default | `models-as-a-service` | `default-tenant` | `maas-api` (infra namespace) | default `AITenant` bootstrap |
| Additional | `ai-tenant-{tenantID}` | `default-tenant` | `maas-api-{tenantID}` (infra namespace) | AITenant reconciler |

`maas-api` deployments live in the **infrastructure namespace**
(auto-derived: `odh-ai-gateway-infra` for ODH, `redhat-ai-gateway-infra`
for RHOAI — see [[upgrading-maas-from-3.4-to-3.5]] for the namespace-split
migration), not the tenant namespace.
Additional-tenant configs carry the finalizer
`maas.opendatahub.io/tenant-cleanup`.
(raw/maas/docs/content/reference/crds/tenant.md#L24-37)

## MaasTenantConfigSpec

| Field | Type | Description |
|---|---|---|
| `apiKeys` | TenantAPIKeysConfig | API key lifecycle policy |
| `telemetry` | TenantTelemetryConfig | Telemetry/metrics collection config |
| `maasApi` | MaasAPIConfig | Replica count + resources for the `maas-api` Deployment |
| `payloadProcessing` | PayloadProcessingConfig | Replica count, **autoscaling**, resources for the `payload-processing` Deployment |

(raw/maas/docs/content/reference/crds/tenant.md#L46-52)

### TenantAPIKeysConfig

`spec.apiKeys.maxExpirationDays` (int32, ≥1) — maximum validity for an API key.
(raw/maas/docs/content/reference/crds/tenant.md#L131-137)

### TenantTelemetryConfig

| Field | Default | Description |
|---|---|---|
| `enabled` | `true` | Telemetry collection on/off |
| `metrics.captureOrganization` | `true` | "organization" dimension |
| `metrics.captureUser` | `false` | "user" dimension (authenticated user ID) — **privacy-sensitive, check compliance before enabling** |
| `metrics.captureGroup` | `false` | "group" dimension |
| `metrics.captureModelUsage` | `true` | per-model usage metrics |

(raw/maas/docs/content/reference/crds/tenant.md#L140-156)

**`confidence: tested`**, 2026-10-02 — merge-patching `metrics.captureUser`
alone (nothing else touched) causes the MaaS controller to regenerate the
generated `TelemetryPolicy`'s label set within roughly 5 seconds, with this
object's `Ready` condition and the `TelemetryPolicy`'s own
`Accepted`/`Enforced` conditions staying `True` throughout — safe to apply
live, no restart needed. See [[maas-observability-and-usage-dashboard]] for
what breaks when this is left at its default and how to confirm the fix
end to end.

### MaasAPIConfig

`spec.maasApi.replicas` (default 1, range 1–100) — spec value wins over the
`maas.opendatahub.io/maas-api-replicas` annotation if both are set.
`spec.maasApi.resources` — **full replacement, not merge** of the default
request/limit block (128Mi/100m requests, 256Mi/500m limits); resource
claims unsupported. (raw/maas/docs/content/reference/crds/tenant.md#L58-67)

### PayloadProcessingConfig — the autoscaling knob with no equivalent elsewhere

| Field | Default | Description |
|---|---|---|
| `replicas` | 1 | Static replica count, **or** the HPA `minReplicas` floor if `autoscaling` is also set |
| `autoscaling.maxReplicas` | 10 | HPA ceiling |
| `autoscaling.targetCPUUtilization` | 70% | — |
| `autoscaling.targetMemoryUtilization` | 80% | — |
| `resources` | 128Mi/100m req, 512Mi/1 limit | Full-replacement override |

(raw/maas/docs/content/reference/crds/tenant.md#L88-99)

**Presence of `autoscaling` is the switch** — add the key to enable HPA,
remove it to revert to static `replicas` management (the HPA object is
deleted). Scale-down uses a 300s stabilization window + 25%/60s policy
(anti-flap); scale-up reacts with no stabilization delay, up to 100%/15s
or 4 pods/15s, whichever is higher. (raw/maas/docs/content/reference/crds/tenant.md#L102-108)

**Resource-override trap:** if autoscaling is on, overriding `resources`
requires specifying **both** `requests.cpu` and `requests.memory` — a
partial override is rejected outright and manifest defaults are kept
instead. Because the override is full-block-replacement, a limits-only
override silently **drops the existing requests**, which can cause
`FailedGetResourceMetric` on the HPA for that resource (though the other
metric may still drive scaling fine). (raw/maas/docs/content/reference/crds/tenant.md#L111-113)

```yaml
spec:
  payloadProcessing:
    replicas: 2               # HPA minReplicas floor
    autoscaling:
      maxReplicas: 15
      targetCPUUtilization: 60
      targetMemoryUtilization: 75
```
(raw/maas/docs/content/reference/crds/tenant.md#L217-226)

## Annotations (replica overrides)

| Annotation | Default | Range | Note |
|---|---|---|---|
| `maas.opendatahub.io/maas-api-replicas` | 1 | 1–100 | `spec.maasApi.replicas` wins if also set |
| `maas.opendatahub.io/payload-processing-replicas` | 1 | 1–100 | **Deprecated** — use `spec.payloadProcessing.replicas` |

Invalid values (non-numeric, ≤0, >100) → `Degraded` status with a
remediation message, manifest default preserved rather than failing
closed. (raw/maas/docs/content/reference/crds/tenant.md#L186-196)

## Status

`phase`: `Pending`/`Active`/`Degraded`/`Failed`. Condition types:
`Ready`, `DependenciesAvailable`, `MaaSPrerequisitesAvailable`,
`DeploymentsAvailable`, `Degraded`.
(raw/maas/docs/content/reference/crds/tenant.md#L164-168)

## Migrating from the legacy `Tenant` CRD

The controller **fill-only copies** `Tenant.spec.apiKeys` and
`Tenant.spec.telemetry` into `MaasTenantConfig/default-tenant` where those
fields aren't already set there — once `MaasTenantConfig` has its own
values, it is the source of truth and the legacy object is never
consulted again for those fields. `Tenant.spec.gatewayRef`/`.externalOIDC`
migrate to the owning [[aitenant]] instead, since Gateway/OIDC are
platform context, not MaaS runtime config.
(raw/maas/docs/content/reference/crds/tenant.md#L255-258)

The legacy `Tenant/default-tenant` is deleted **only after verification**
that the target `MaasTenantConfig` exists, is correctly owned, and
contains the migrated config, with migration markers present — if any of
those checks fail, the legacy object is left in place (sometimes already
annotated as migrated even though it wasn't deleted, so don't trust the
annotation alone as proof of completion). A namespace with *only* the
legacy `Tenant/default-tenant` and no `MaasTenantConfig` is **unsupported**
post-migration-window — restore the `AITenant` bootstrap or create the
`MaasTenantConfig` singleton directly. (raw/maas/docs/content/reference/crds/tenant.md#L260-266)

## Related

- [[aitenant]] — creates/adopts the one `MaasTenantConfig/default-tenant` per tenant namespace; owns Gateway/OIDC platform context this CRD does not.
- [[models-as-a-service]] — governance-layer overview; this page replaces that page's prior "Tenant (deprecated)" one-liner with the full successor schema.
- [[maasmodelref]] — unrelated to this CRD directly but shares the tenant-namespace model.
- [[maas-postgresql-setup]], [[maas-observability-and-usage-dashboard]] — the telemetry/capture-user privacy tradeoff documented here is the same one discussed operationally on the observability page.
