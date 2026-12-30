---
type: procedure
products: [rhoai, odh]
versions: [rhoai-3.5]
sources:
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L254-276
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L338-379
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L592-726
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L727-909
  - raw/rhoai/3.5/deploy-models-using-distributed-inference-with-llm-d.md#L100-121
  - raw/maas/docs/content/install/maas-setup.md#L267-295
  - raw/maas/docs/content/install/prerequisites.md#L66-84
verified: 2026-08-28
confidence: documented
---

# MaaS dashboard features and feature flags

Every MaaS surface in the OpenShift AI dashboard is behind a flag on
`OdhDashboardConfig`, and most flags have a second prerequisite — a DSC component
or an operator — that the flag does not check. Turning a flag on without its
prerequisite produces a visible-but-broken tab, which is worse than an absent
one, so the pairs matter.

## The flags

RHOAI 3.5's dashboard-configuration reference lists these `spec.dashboardConfig`
keys:
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L254-276)

| Flag                     | Turns on                                            | Also needs                                                                                   |
| ------------------------ | --------------------------------------------------- | -------------------------------------------------------------------------------------------- |
| `modelAsService`         | the Models-as-a-Service area (admin)                | MaaS Managed in the DSC                                                                      |
| `maasAuthPolicies`       | the authorization-policy editor (admin)             | `modelAsService`                                                                             |
| `genAiStudio`            | GenAI Studio / playground (user)                    | `spec.components.ogx.managementState: Managed` (RHOAI) or `llamastackoperator` Managed (ODH) |
| `externalModels`         | the **External models** tab                         | Technology Preview; no additional component listed                                           |
| `observabilityDashboard` | Observe & monitor → Dashboard → **Usage** tab       | COO + OpenTelemetry operators, DSCI `monitoring.metrics`                                     |
| `vLLMDeploymentOnMaaS`   | vLLM runtimes offered for MaaS in the deploy wizard | Tech Preview                                                                                 |
| `llmGatewayField`        | the Gateway picker in the deploy wizard             | Tech Preview                                                                                 |

`modelAsService` gates the admin MaaS area outright; `genAiStudio` needs `ogx`
Managed specifically to avoid a broken tab, since RHOAI's own docs make that
component dependency explicit rather than leaving it implied.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L258-263,
raw/maas/docs/content/install/maas-setup.md#L267-295,
raw/rhoai/3.5/deploy-models-using-distributed-inference-with-llm-d.md#L100-121)

## Apply them server-side

Template `manifests/templates/09-dashboard-features-template.yaml`.

```bash
oc process -f manifests/templates/09-dashboard-features-template.yaml \
  -p APP_NAMESPACE=redhat-ods-applications \
  --ignore-unknown-parameters=true \
  | oc apply -f - --server-side --force-conflicts --field-manager=maas-templates
```

Server-side apply matters here. The operator creates `OdhDashboardConfig` itself,
re-creates it with factory defaults if it is deleted, and does not overwrite user
changes to existing fields. A client-side apply that names only these keys can
drop other `dashboardConfig` keys that were set outside the template.
Server-side apply claims ownership of exactly the fields listed and leaves the
rest alone.
(raw/maas/docs/content/install/maas-setup.md#L285-295)

The equivalent patch, if you prefer:

```bash
oc patch odhdashboardconfig odh-dashboard-config -n redhat-ods-applications \
  --type=merge -p '{"spec":{"dashboardConfig":{"modelAsService":true,"maasAuthPolicies":true,"genAiStudio":true,"observabilityDashboard":true}}}'
```

For ODH, replace the namespace with `opendatahub` or your DSCI
`spec.applicationsNamespace`.

## What each surface actually does

### Admin: deploying and publishing a model

The full deploy-model procedure, from RHOAI 3.5's own docs:
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L354-363)

1. **Projects** → open the target project → **Deployments** tab → **Deploy model**.
2. In **Model details**, set the storage connection and model path, then select
   **Generative AI model (Example, LLM)** as the model type.
3. If `vLLMDeploymentOnMaaS` is enabled, leave **Use legacy deployment method**
   unchecked and, in **Model deployment**, choose either **Distributed inference
   with llm-d** or a vLLM-based `LLMInferenceServiceConfig` (Technology Preview).
   If the flag is off, **Distributed inference with llm-d** is the only option.
   Either way the result is an `LLMInferenceService`, never a legacy KServe
   `InferenceService` — that architecture is what integrates with the MaaS
   gateway for quota enforcement.
4. Set replica count (default 1; at least 2 recommended for production HA).
5. In **Advanced settings**, under **Model availability**, select **Publish as
   MaaS**. This creates the `MaaSModelRef` for you and stops there — an
   administrator still has to create a subscription and an authorization policy
   before anyone can use the model.
6. **Review** → **Deploy model**.

Verify with `oc get maasmodelref -n <project-namespace>` — expect an object for
the deployment — and by checking the **Deployments** tab for a status checkmark.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L367-368)

### Admin: subscriptions, policies, API keys

The **Settings** → **MaaS governance** page is the CRUD surface for
`MaaSSubscription` and `MaaSAuthPolicy` objects — view, create, edit and delete
either from the dashboard rather than by YAML. It has two tabs: **Subscriptions**
and **Authorization policies**, each with keyword/name filtering and sortable
columns, and each row opens a details page with the full resource
configuration.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L610-616,
raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L793-800)

Creating a subscription can also create its matching `MaaSAuthPolicy` in the
same action, by checking **Create matching authorization policy** — but that
match is a one-time snapshot: editing the subscription's groups or models
afterward does not update the policy automatically, and the two must be kept
in sync by hand.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L645-649,
raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L678-681)

Deleting either resource from this page has a one-way effect the other resource
does not share: deleting a subscription does not delete authorization policies
that referenced its groups or models, and deleting a policy does not touch the
subscription that may have auto-created it — the subscription keeps enforcing
its token limits, it just has no gateway access left to enforce them through.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L703-708,
raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L897-898)

See [[managing-maas-subscriptions]] and
[[managing-maas-authorization-policies]] for the full step-by-step procedures,
and [[maas-subscriptions-and-access-control]] for why the two resources are
split in the first place. Provisioning or revoking API keys on behalf of users
— including bulk revocation — is a separate part of this same page, covered by
this guide's chapter 1.16 and scoped to a later ingest batch, not cited here.

### User: finding and using models

Users see the MaaS models they have a subscription for, their own token limits
and access levels, and their subscriptions. They can generate a temporary API key
or manage persistent ones, and test a model in the playground or in a notebook.
(This guide's Chapter 2, "Use models through Models-as-a-Service", covers the
end-user view in detail and is scoped to a later ingest batch — not yet cited
here.)

The key is shown once, at creation. There is no retrieval path — MaaS stores only
a hash.
(raw/maas/docs/content/install/validation.md#L60-70)

### Gateway discovery

`llmGatewayField` adds a Gateway dropdown to the wizard's Advanced settings. A
Gateway appears there only if you can create `LLMInferenceService` resources in
the target namespace **and** the Gateway has a listener accepting routes from
that namespace. Two conditions, and an empty dropdown does not say which failed.
(raw/rhoai/3.5/deploy-models-using-distributed-inference-with-llm-d.md#L79-121)

Gateway selection does not support MaaS gateways, and editing a deployment with
several gateways shows only the first. For multiple gateway refs, use YAML.
(raw/rhoai/3.5/deploy-models-using-distributed-inference-with-llm-d.md#L122-192)

## Verification

```bash
oc get odhdashboardconfig odh-dashboard-config -n redhat-ods-applications \
  -o jsonpath='{.spec.dashboardConfig}' | jq
```

Then log in to the dashboard and confirm the tab is present *and* loads. A tab
that appears and then errors is the flag-without-prerequisite case.

## Failure

**GenAI Studio tab missing.** `llamastackoperator` (ODH) or `ogx` (RHOAI) is not
Managed in the DSC, or the flag is off.
(raw/maas/docs/content/install/troubleshooting.md#L110-113)

**Observability tab returns 503.** A Fastify-level
`FST_REPLY_FROM_SERVICE_UNAVAILABLE`, not a gateway 503 — the dashboard cannot
reach the Perses backend. Usually missing COO or OpenTelemetry operators, or DSCI
`monitoring.metrics` not configured. See
[[maas-observability-and-usage-dashboard]].
(raw/maas/docs/content/install/troubleshooting.md#L101-109)

**Flags revert.** Something applied `OdhDashboardConfig` client-side, or the
resource was deleted and the operator re-created it with factory defaults.

**Model published but nobody can reach it.** Expected — publishing only creates
the `MaaSModelRef`. A subscription and an authorization policy are separate,
required steps.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L372)

## See also

- [[enabling-maas-on-rhoai]]
- [[maas-observability-and-usage-dashboard]]
- [[maas-subscriptions-and-access-control]]
- [[managing-maas-subscriptions]]
- [[managing-maas-authorization-policies]]
- [[models-as-a-service]]
- [[rhoai-dashboard-feature-missing]]
- [[maas-dashboard-ui-errors]]
