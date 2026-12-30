---
type: procedure
products: [rhoai]
versions: [rhoai-3.5]
sources:
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L727-732
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L733-784
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L785-809
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L810-839
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L840-870
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L871-909
verified: 2026-08-28
confidence: documented
---

# Managing MaaS authorization policies

The dashboard CRUD workflow for `MaaSAuthPolicy` objects, which control which
groups can reach model endpoints through the API gateway. Authorization
policies work together with subscriptions but answer a different question — a
subscription gives groups quota for models with token rate limits; an
authorization policy authorizes groups to reach model endpoints through the
gateway at all. Both are required: without an authorization policy, users get
`403 Forbidden` even with a valid subscription. See
[[maas-subscriptions-and-access-control]] for why the two are split.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L733-745)

## Anatomy of an authorization policy

An authorization policy has: **Name** (unique identifier), an optional
**Description**, **Groups** (from OpenShift `Group` objects or an external OIDC
provider's claims, depending on the authentication method), **Models** (the
endpoints the authorized groups can reach), and **Phase** — one of `Pending`,
`Active`, `Degraded`, `Failed`, or `Invalid`.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L747-751)

Creating a subscription with **Create matching authorization policy** checked
creates a policy with the same groups and models as the subscription
automatically — see [[managing-maas-subscriptions]].
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L753-755)

### Lifecycle

- Create manually, or automatically alongside a subscription.
- `Active` phase: the specified groups can reach the configured model
  endpoints through the gateway.
- `Failed` phase: check the policy's status conditions for the error.
- Updating: add or remove groups and models on an existing policy at any time.
  Changes take effect only after the Authorino cache expires — the cache TTL
  is set by the controller, not the policy.
- Deleting: revokes gateway access for every group in the policy, again only
  after the Authorino cache expires.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L757-765)

## Gateway-scoped authentication architecture (3.5+)

In OpenShift AI 3.5 and later, MaaS uses a single gateway-scoped `AuthPolicy`
named `maas-gateway-auth` per tenant gateway, aggregating authentication and
authorization rules for every model served through that gateway. This replaces
the per-model `AuthPolicy` pattern used in earlier releases.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L767-770)

The gateway-scoped `AuthPolicy` enforces, through CEL expressions: API key
validation and OIDC token verification, subscription checks for model access,
group membership validation, and tenant-gateway isolation to prevent
cross-tenant access. Model identity is resolved dynamically at the gateway
level; the end-user authentication requirements are unchanged — a valid API key
or OIDC token, an active subscription, and an authorized group.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L772-778)

Legacy per-model `AuthPolicy` resources are cleaned up automatically by the
controller on the first reconciliation after upgrading to 3.5. The
gateway-scoped `AuthPolicy` requires Kuadrant v1.4.2 or later, for
`spec.defaults.rules` support.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L780-783)

Authorization policies are managed as MaaS custom resources; use either the
dashboard or the OpenShift CLI (`oc`).
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L784)

## View authorization policies

**Prerequisites:** dashboard administrator access; at least one
`MaaSAuthPolicy` exists.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L789-791)

1. **Settings** → **MaaS governance** → **Authorization policies** tab.
2. The table shows: **Authorization policy** (name — policies auto-created
   from a subscription include the subscription name), **Status** (`Active`,
   `Failed`, or `Unknown`), **Groups** (count, expandable), **Models** (count,
   expandable).
3. Optional: filter by keyword, or by name/description search text.
4. Optional: sort by clicking a column header.
5. Click a policy name for its full details — name, description, status,
   resource name, creation date, authorized groups, and included models with
   the namespace each model is deployed in.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L793-800)

**Verification:** the table shows every policy with its current status;
clicking a policy shows its groups and models.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L803-805)

## Create an authorization policy

**Prerequisites:** dashboard administrator access; at least one model already
published to MaaS.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L814-816)

1. **Settings** → **MaaS governance** → **Authorization policies** tab →
   **Create authorization policy**.
2. Configure: a unique **Name** (the resource name matches it by default;
   **Edit resource name** to override — this identifies the underlying
   `MaaSAuthPolicy` object); optional **Description**; **Groups** — select or
   type group names (OpenShift `Group` objects, API-key group snapshots, or
   OIDC token claims, depending on how users authenticate); **Models** → **Add
   models** → browse or search, review the **Subscriptions** and **Policies**
   columns to see what already covers each model, **Add model** for each one,
   then **Add models** to confirm. The selected models and their project
   namespaces appear in the **Models** section.
3. **Create authorization policy**.

You only need to create policies manually when you want gateway access
configured independently of subscription creation — the alternative is
checking **Create matching authorization policy** on the subscription form
(see [[managing-maas-subscriptions]]).
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L818-828)

**Verification:** the new policy appears in the Authorization policies table
in **Active** phase.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L831-832)

## Edit an authorization policy

Effects apply on save: adding groups grants gateway access to those groups;
removing groups revokes access for them, including users with active sessions,
who may then see `403 Forbidden`.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L847-853)

1. **Settings** → **MaaS governance** → **Authorization policies** tab.
2. Row action menu (⋮) → **Edit**.
3. Modify **Name**, **Description**, **Groups** (add via the dropdown or type
   a new group name; remove with the × next to a group — available groups
   depend on your authentication configuration, OpenShift groups vs. OIDC
   group claims), or **Models** (**Add models** to open the picker, or the
   per-model action menu → **Remove**).
4. **Save**.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L855-864)

**Verification:**

```bash
oc get maasauthpolicy <policy-name> -n models-as-a-service -o yaml
```
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L867-869)

## Delete an authorization policy

If another policy grants the same groups access to the same models, those
groups keep access through it. Otherwise, deletion revokes gateway access for
every group in the policy — affected users get `403 Forbidden` even with a
valid subscription.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L875-877,
raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L893-895)

1. **Settings** → **MaaS governance** → **Authorization policies** tab.
2. Row action menu (⋮) → **Delete**.
3. Enter the policy name to confirm.
4. **Delete**.

If the deleted policy was one auto-created alongside a subscription, the
subscription itself remains active and keeps enforcing its token limits —
gateway access needs a new authorization policy.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L879-882,
raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L897-898)

When removing a user from a group, manually revoke their API keys too, if
access must be revoked immediately — group removal alone does not do it.
Consider automating key revocation on group removal.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L900-901)

**Verification:**

```bash
oc get maasauthpolicy <policy-name> -n models-as-a-service
# expect: Error from server (NotFound): maasauthpolicies.maas.opendatahub.io "<policy-name>" not found
```
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L904-906)

## See also

- [[triaging-a-maas-request-failure]]
- [[maas-subscriptions-and-access-control]] — the concept: why authorization
  policies and subscriptions are separate resources
- [[managing-maas-subscriptions]]
- [[migrating-maas-tiers-to-subscriptions]]
- [[maas-dashboard-features]]
- [[kuadrant-authpolicy]]
- [[models-as-a-service]]
