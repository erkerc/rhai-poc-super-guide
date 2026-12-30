---
type: procedure
products: [rhoai]
versions: [rhoai-3.4, rhoai-3.5]
sources:
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L502-558
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L559-591
verified: 2026-08-28
confidence: documented
---

# Migrating MaaS tiers to subscriptions

The far side of [[preparing-for-maas-tier-to-subscription-migration]]. Run this
after you have upgraded the OpenShift AI Operator to 3.5 (or the target 3.4+
version) with MaaS disabled and your tier configuration backed up. There is no
automated migration tool — every tier becomes a hand-written `MaaSSubscription`
plus a `MaaSAuthPolicy`, built from the tier mapping table you recorded before
the upgrade.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L502-508)

## Important: the authentication model also changed

OpenShift AI 3.3's MaaS used service account tokens. From 3.4 onward, MaaS uses
subscription-bound API keys instead. After this migration, every user must
generate a new API key through the MaaS dashboard or API — old service account
tokens do not carry over.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L509-510)

## Prerequisites

- Cluster administrator access to the OpenShift cluster.
- The OpenShift AI Operator upgraded to version 3.5.
- The pre-upgrade preparation procedure completed — see
  [[preparing-for-maas-tier-to-subscription-migration]] — including a backed-up
  tier configuration and MaaS disabled.
- The OpenShift CLI (`oc`).
- The tier mapping table recorded before the upgrade.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L512-517)

## Procedure

### 1. Re-enable the MaaS component

In the OpenShift web console: **Installed Operators** (under **Ecosystem** on
OCP 4.20+, or directly under **Operators** on OCP 4.19) → **Red Hat OpenShift
AI** → **Data Science Cluster** tab → `default-dsc` → **YAML**, and set:

```yaml
spec:
  components:
    kserve:
      modelsAsService:
        managementState: Managed
```

Save and wait for the Operator to reconcile, then verify the MaaS controller
created the default gateway policies:

```bash
oc get authpolicy gateway-default-auth -n openshift-ingress
oc get tokenratelimitpolicy gateway-default-deny -n openshift-ingress
```

Both commands should return a resource. If either is missing, check the MaaS
controller logs (`<infrastructure_namespace>` defaults to
`redhat-ai-gateway-infra`):

```bash
oc logs -n <infrastructure_namespace> -l app=maas-controller --tail=50
```
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L520-521)

### 2. Configure a new PostgreSQL secret

MaaS in OpenShift AI 3.4 and later requires a PostgreSQL database for
subscription, API key and usage data — a new requirement that did not exist in
3.3. You must provision a new database; there is no data to migrate from 3.3.
See [[maas-postgresql-setup]].
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L522)

### 3. Verify the MaaS installation

See [[enabling-maas-on-rhoai]] for the verification steps.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L523)

### 4. Publish your models to MaaS

Re-publish every model that was previously accessible through a tier — this
creates the `MaaSModelRef` for each one. See [[maas-dashboard-features]] for the
dashboard wizard, or publish by YAML directly.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L524)

### 5. Create a MaaSSubscription per tier

Map the groups and rate limits from the tier mapping table onto subscription
YAML. Both a subscription and an authorization policy are required for a model
to be reachable — see [[maas-subscriptions-and-access-control]] for why they are
split. Skipping one produces a specific, distinguishable failure:

- `MaaSAuthPolicy` with no matching `MaaSSubscription` → users get `429 Too Many
  Requests` (no token quota defined).
- `MaaSSubscription` with no matching `MaaSAuthPolicy` → users get `403
  Forbidden` (no gateway access).
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L525-527)

```yaml
apiVersion: maas.opendatahub.io/v1alpha1
kind: MaaSSubscription
metadata:
  name: <subscription_name>
  namespace: models-as-a-service
spec:
  owner:
    groups:
      - name: <group_name>
    users: []
  modelRefs:
    - name: <model_name>
      namespace: <model_namespace>
      tokenRateLimits:
        - limit: <token_limit>
          window: 1m
    - name: <additional_model_name>
      namespace: <model_namespace>
      tokenRateLimits:
        - limit: <token_limit>
          window: 1m
```

`<subscription_name>` a name for the subscription, e.g.
`premium-models-subscription`. `<group_name>` the OpenShift group that maps to
the original tier — add multiple `name` entries for tiers that mapped to
multiple groups. `<model_name>`/`<additional_model_name>` each model this
subscription grants quota for — one `modelRefs` entry per model.
`<model_namespace>` the namespace the model's `MaaSModelRef` lives in.
`<token_limit>` the token cap per window for that model.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L528)

For the ongoing CRUD workflow once migrated, see
[[managing-maas-subscriptions]].

### 6. Create a MaaSAuthPolicy per access mapping

Without an authorization policy, users get `403 Forbidden` even with a valid
subscription.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L529)

```yaml
apiVersion: maas.opendatahub.io/v1alpha1
kind: MaaSAuthPolicy
metadata:
  name: <policy_name>
  namespace: models-as-a-service
spec:
  modelRefs:
    - name: <model_name>
      namespace: <model_namespace>
  subjects:
    groups:
      - name: <group_name>
    users: []
```

`<policy_name>` a name for the policy, e.g. `premium-models-access`.
`<model_name>` the model to grant access to. `<model_namespace>` the namespace
the model's `MaaSModelRef` lives in. `<group_name>` the OpenShift group that
maps to the original tier.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L530)

For the ongoing CRUD workflow once migrated, see
[[managing-maas-authorization-policies]].

## Verification

```bash
# MaaSModelRef resources are created in the model's own project namespace,
# not in models-as-a-service. Ready status on every one:
oc get maasmodelref --all-namespaces
oc get maasmodelref -n <model_namespace>

# All subscriptions and policies exist:
oc get maassubscription -n models-as-a-service
oc get maasauthpolicy -n models-as-a-service

# The controller generated per-model gateway policies:
oc get authpolicy -n <model_namespace>
oc get tokenratelimitpolicy -n <model_namespace>
```

If the gateway policies are missing, check the MaaS controller logs
(`oc logs -n <infrastructure_namespace> -l app=maas-controller --tail=50`,
`<infrastructure_namespace>` defaults to `redhat-ai-gateway-infra`).
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L534-542)

Test inference as an authorized user with a subscription-bound API key:

```bash
HOST="maas.$(oc get ingresses.config.openshift.io cluster -o jsonpath='{.spec.domain}')"
curl -H "Authorization: Bearer <api_key>" \
  "https://${HOST}/llm/<model_name>/v1/chat/completions" \
  -H "Content-Type: application/json" \
  -d '{"model":"<model_name>","messages":[{"role":"user","content":"test"}],"max_tokens":10}'
```

Expect HTTP `200`. `<api_key>` is a MaaS API key generated for a user in one of
the subscription groups — see [[maas-dashboard-features]] on generating one from
the dashboard.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L543-546)

Optional: test rate limiting against a subscription with a low token limit (for
example, 100 tokens/min) by firing 20 rapid requests and checking the status
codes are a mix of `200` and `429`:

```bash
for i in $(seq 1 20); do
  curl -s -o /dev/null -w "%{http_code}\n" \
    -H "Authorization: Bearer <api_key>" \
    "https://${HOST}/llm/<model_name>/v1/chat/completions" \
    -H "Content-Type: application/json" \
    -d '{"model":"<model_name>","messages":[{"role":"user","content":"test"}],"max_tokens":50}'
done | sort | uniq -c
```

If the subscription's limit is high enough that this never trips, confirm the
`TokenRateLimitPolicy` exists instead (`oc get tokenratelimitpolicy -n
<model_namespace>`).
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L547)

Verify an invalid API key is rejected — expect `401` or `403`:

```bash
curl -s -o /dev/null -w "%{http_code}\n" \
  -H "Authorization: Bearer invalid-key" \
  "https://${HOST}/llm/<model_name>/v1/chat/completions" \
  -H "Content-Type: application/json" \
  -d '{"model":"<model_name>","messages":[{"role":"user","content":"test"}],"max_tokens":10}'
```
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L548)

## Rollback

If migration fails or models are unreachable after the upgrade, restore the
previous configuration from the backups made during pre-upgrade preparation.
A partial rollback is supported: if only specific models have issues, delete
just that model's `MaaSModelRef`, `MaaSAuthPolicy` and `MaaSSubscription` and
restore its tier annotation from the backup — a full rollback is not required.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L551-553)

```bash
# 1. Delete the migration's custom resources
oc delete maasmodelref <model_name> -n <model_namespace>
oc delete maasauthpolicy <policy_name> -n models-as-a-service
oc delete maassubscription <subscription_name> -n models-as-a-service

# 2. Restore the backed-up resources
oc apply -f migration-backup/gateway-auth-policy.yaml
oc apply -f migration-backup/gateway-rate-limits.yaml
oc apply -f migration-backup/tier-to-group-mapping.yaml

# 3. Re-add tier annotations to the LLMInferenceService resources
oc apply -f migration-backup/llm-models.yaml

# 4. Restart the MaaS API to reload the tier configuration
oc rollout restart deployment/maas-api -n <infrastructure_namespace>
```

Skip any restore command whose backup step was itself skipped because the
resource did not exist.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L554-557)

Verify the rollback:

```bash
oc get configmap tier-to-group-mapping -n <infrastructure_namespace>
oc get authpolicy gateway-auth-policy -n openshift-ingress
oc get llminferenceservice -n <model_namespace> -o jsonpath='{.items[0].metadata.annotations}'
```

The first two commands should return the restored resources; the third should
show the `alpha.maas.opendatahub.io/tiers` annotation restored on the model.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L558)

## Clean up the old tier-based configuration

Only after you have verified that every model is accessible through MaaS.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L559-564)

1. Remove the tier annotation from every migrated model:

   ```bash
   oc annotate llminferenceservice <model_name> -n <model_namespace> \
     alpha.maas.opendatahub.io/tiers- --ignore-not-found
   ```
   (raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L568)

2. Delete the old gateway authentication policy:

   ```bash
   oc delete authpolicy gateway-auth-policy -n openshift-ingress --ignore-not-found
   ```
   (raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L569)

3. Delete the old tier-based `TokenRateLimitPolicy` resources, but **not**
   `gateway-default-deny` — the MaaS controller created that one and it
   replaces the old policies:

   ```bash
   oc get tokenratelimitpolicy -n openshift-ingress
   oc delete tokenratelimitpolicy <policy_name> -n openshift-ingress --ignore-not-found
   ```
   (raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L570-572)

4. Delete the `tier-to-group-mapping` ConfigMap:

   ```bash
   oc delete configmap tier-to-group-mapping -n <infrastructure_namespace> --ignore-not-found
   ```
   (raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L573)

5. Tell users they must generate new API keys. OpenShift AI 3.3 used service
   account tokens; 3.4 and later requires subscription-bound API keys, and
   inference endpoints accept only keys with the `sk-oai-` prefix. Users
   generate keys from the dashboard: **Models-as-a-Service** → **API Keys**.
   Do not store API keys in shell history, environment variables, or version
   control.
   (raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L574)

### Verification

```bash
# No model should carry the old tier annotation
oc get llminferenceservice -n <model_namespace> \
  -o jsonpath='{range .items[*]}{.metadata.name}{"\t"}{.metadata.annotations}{"\n"}{end}'

# Both should return "not found"
oc get authpolicy gateway-auth-policy -n openshift-ingress
oc get configmap tier-to-group-mapping -n <infrastructure_namespace>
```
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L578-590)

## See also

- [[preparing-for-maas-tier-to-subscription-migration]] — the backup-and-disable
  procedure that must run first
- [[models-as-a-service]]
- [[maas-subscriptions-and-access-control]]
- [[managing-maas-subscriptions]]
- [[managing-maas-authorization-policies]]
- [[maas-postgresql-setup]]
- [[enabling-maas-on-rhoai]]
