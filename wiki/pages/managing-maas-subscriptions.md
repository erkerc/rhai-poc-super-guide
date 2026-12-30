---
type: procedure
products: [rhoai]
versions: [rhoai-3.4, rhoai-3.5]
sources:
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L592-601
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L602-626
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L627-657
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L658-691
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L692-726
verified: 2026-08-28
confidence: documented
---

# Managing MaaS subscriptions

The dashboard CRUD workflow for `MaaSSubscription` objects — monitoring,
creating, editing and deleting subscriptions through the **Settings** → **MaaS
governance** page. From OpenShift AI 3.4 onward, subscriptions replace the
tier-based model entirely. For what a subscription is and why it is a separate
resource from an authorization policy, see
[[maas-subscriptions-and-access-control]]; this page is only the how-to.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L592-599)

## Monitor subscriptions

**Prerequisites:** logged in to the OpenShift AI dashboard with administrator
access.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L606-608)

1. **Settings** → **MaaS governance**. The **Subscriptions** tab is the default
   view.
2. The table shows: **Subscription** (unique identifier), **Status**
   (`Active` or `Failed`), **Groups** (count — click to expand and see the
   individual group names), **Models** (count of `MaaSModelRef` entries — click
   to expand and see each model's name and token limits), and **Priority**
   (higher numbers win; see [[maas-subscriptions-and-access-control]] for how
   priority resolves multi-group membership).
3. Optional: filter with the **Keyword** dropdown or the **Filter by name or
   description** field, or sort by clicking a column header.
4. Click a subscription name to open its details page — groups, models, token
   limits and synchronization status.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L610-616)

**Verification:** the governance page lists every configured subscription;
each shows `Active` or `Failed`; opening a subscription shows its full
configuration.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L619-621)

## Create a subscription

**Prerequisites:** dashboard administrator access; at least one model already
published to MaaS.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L631-634)

1. **Settings** → **MaaS governance** → **Create subscription**.
2. Configure the subscription:
   - **Name** — a descriptive display name. Optional: **Edit resource name**
     to set the internal identifier; otherwise it is generated from the
     display name automatically.
   - Optional **Description**.
   - **Priority** — a numeric value; higher wins. When a user belongs to
     several groups with different subscriptions, the highest-priority one is
     used (see [[maas-subscriptions-and-access-control]]).
   - **Groups** — select OpenShift groups, or enter custom group names for an
     external OIDC provider. Members of these groups can access the models in
     this subscription.
3. Configure models and token limits:
   - **Add models** → in the dialog, review each candidate model's project,
     model ID, existing subscriptions and policies, then **Add model** for
     each one you want, and **Add models** to confirm.
   - For each model, **Add token limit** → enter the token count, the time
     period value, and the time unit (hour, minute or second). Optional:
     **Add token rate limit** again for an additional window on the same
     model. **Save**.
   - At least one token limit is required per model in the subscription.
4. Optional: select **Create a matching authorization policy** to have the
   dashboard create a `MaaSAuthPolicy` with the same groups and models in the
   same action. A subscription alone is not enough to reach a model — see
   [[managing-maas-authorization-policies]] for why, and note that the
   matching policy is a one-time snapshot: later group or model changes to the
   subscription require manually updating the policy to keep them
   synchronized.
5. **Create subscription**.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L638-649)

**Verification:** the new subscription appears with status `Active`; opening
it confirms groups, models, token limits and priority.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L652-654)

**Next steps:** if you did not check **Create a matching authorization
policy**, see [[managing-maas-authorization-policies]] to create one manually;
then create API keys for users (out of scope for this page — see the guide's
API key chapter).
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L656-657)

## Edit a subscription

Editing modifies the live `MaaSSubscription` custom resource. Effects apply on
save: changing token limits affects everyone in the subscription's groups,
adding/removing groups grants or revokes subscription quota for those groups,
and adding/removing models changes which models the groups can reach.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L664-670)

1. **Settings** → **MaaS governance**, click the subscription's name.
2. Action menu (⋮) → **Edit**.
3. Modify name, description, priority, groups or models (via **Add models** or
   the per-model action menu), or token limits (**Add token limit** or edit
   existing ones). `metadata.name` on the underlying `MaaSSubscription` cannot
   be changed after creation — delete and re-create if you need a different
   resource name.
4. **Save**. If a matching authorization policy was created alongside this
   subscription, its groups and models are **not** kept in sync automatically
   — manually update the corresponding `MaaSAuthPolicy` after every
   subscription edit.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L673-681)

**Verification:**

```bash
oc get maassubscription <subscription-name> -n models-as-a-service -o yaml
```
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L684-686)

## Delete a subscription

Deleting a subscription removes quota for every group it covers. Confirm
affected users have access through some other subscription first, to avoid
service disruption.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L695-699)

1. **Settings** → **MaaS governance**, click the subscription's name.
2. Action menu (⋮) → **Delete**.
3. Review the impact in the **Delete subscription** dialog: users in the
   subscription's groups lose access to its models, and every API key bound to
   this subscription is invalidated. Authorization policies referencing this
   subscription's groups or models are **not** deleted automatically — review
   and update them separately after deletion.
4. Type the subscription name to confirm, then **Delete**.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L703-708)

**Verification:**

```bash
oc get maassubscription -n models-as-a-service
```
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L711-713)

**Next steps:** see [[managing-maas-authorization-policies]] to review and
update any authorization policy that referenced the deleted subscription's
groups or models.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L716-717)

## See also

- [[triaging-a-maas-request-failure]]
- [[maas-subscriptions-and-access-control]] — the concept: why subscriptions
  and authorization policies are separate resources
- [[managing-maas-authorization-policies]]
- [[migrating-maas-tiers-to-subscriptions]]
- [[maas-dashboard-features]]
- [[models-as-a-service]]
