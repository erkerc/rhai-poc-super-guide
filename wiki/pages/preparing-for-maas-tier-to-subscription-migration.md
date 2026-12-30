---
type: procedure
products: [rhoai]
versions: [rhoai-3.3, rhoai-3.4, rhoai-3.5]
sources:
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L469-501
verified: 2026-08-28
confidence: documented
---

# Preparing for MaaS tier-to-subscription migration

This applies only if you ran Models-as-a-Service as a Technology Preview feature
in OpenShift AI 3.3. RHOAI 3.3's MaaS used a tier-based model, backed by
ConfigMaps and an `alpha.maas.opendatahub.io/tiers` annotation. From 3.4 onward,
tiers are replaced entirely by [[maas-subscriptions-and-access-control|subscriptions]]
— a different, CRD-based configuration model. There is no automatic, in-place
conversion: this page is the backup-and-disable procedure that must run
**before** you upgrade the OpenShift AI Operator past 3.3.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L473)

If you installed MaaS for the first time on 3.4 or later, none of this applies —
you were never on tiers.

## This causes downtime

Completing this procedure disables MaaS. Users lose access to models through
MaaS until the migration finishes on the far side of the upgrade. Plan a
maintenance window; do not run this expecting to stay live.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L477)

## Prerequisites

- Cluster administrator access.
- OpenShift AI 3.3 installed, with MaaS enabled as a Technology Preview feature.
- The OpenShift CLI (`oc`).
- You have rehearsed this procedure in a non-production environment first.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L481-484)

## Procedure

### 1. Back up the tier-based configuration

Skip any individual backup step whose resource does not exist in your
environment.

```bash
mkdir -p migration-backup

# The tier-to-group mapping ConfigMap
oc get configmap tier-to-group-mapping -n <infrastructure_namespace> -o yaml \
  > migration-backup/tier-to-group-mapping.yaml
# If not found in the infra namespace, it may be elsewhere:
oc get configmap tier-to-group-mapping --all-namespaces

# The gateway authentication policy
oc get authpolicy gateway-auth-policy -n openshift-ingress -o yaml \
  > migration-backup/gateway-auth-policy.yaml

# The TokenRateLimitPolicy resources
oc get tokenratelimitpolicy -n openshift-ingress -o yaml \
  > migration-backup/gateway-rate-limits.yaml

# The LLMInferenceService resources — repeat per namespace if models
# are spread across more than one, saving each to its own file
oc get llminferenceservice -n <model_namespace> -o yaml \
  > migration-backup/llm-models.yaml
```

`<infrastructure_namespace>` defaults to `redhat-ai-gateway-infra`.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L488)

### 2. Record the tier-to-subscription mapping by hand

There is no automated converter — the mapping you write down here is what you
will re-create as `MaaSSubscription` objects after the upgrade. Save it
somewhere durable, e.g. `migration-backup/tier-mapping.txt`, built from:

- `tier-to-group-mapping.yaml` — which groups belonged to which tier
- `gateway-rate-limits.yaml` — the token rate limit per tier
- `llm-models.yaml` — the `alpha.maas.opendatahub.io/tiers` annotation on each
  model, giving which tiers could reach which models

Example shape of the table you are reconstructing:

| Tier | Groups | Models | Rate limit (tokens/min) |
|---|---|---|---|
| free | `system:authenticated` | simulator, qwen3 | 100 |
| premium | premium-users | simulator, qwen3, llama | 50000 |
| enterprise | enterprise-users | all models | 100000 |

(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L489)

### 3. Disable MaaS

In the OpenShift web console: **Installed Operators** (under **Ecosystem** on
OCP 4.20+, or directly under **Operators** on OCP 4.19) → **Red Hat OpenShift
AI** → **Data Science Cluster** tab → `default-dsc` → **YAML**, and set:

```yaml
spec:
  components:
    kserve:
      modelsAsService:
        managementState: Removed
```

Save and wait for the Operator to reconcile.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L490)

## Verification

```bash
# Backups present
ls migration-backup/
# expect: tier-to-group-mapping.yaml, gateway-auth-policy.yaml,
#         gateway-rate-limits.yaml, llm-models.yaml

# MaaS pods gone
oc get pods -n <infrastructure_namespace> -l app=maas-controller
# expect: no results
```
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L494-495)

## Next steps

1. Upgrade the OpenShift AI Operator to 3.5 (or the target 3.4+ version).
2. Complete the migration by re-creating the tier mapping as
   `MaaSSubscription` objects — see [[migrating-maas-tiers-to-subscriptions]].
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L499-500)

## See also

- [[models-as-a-service]]
- [[maas-subscriptions-and-access-control]] — what you are migrating to, and why the tier model was replaced
- [[enabling-maas-on-rhoai]]
- [[patching-an-existing-rhoai-install-for-maas]]
