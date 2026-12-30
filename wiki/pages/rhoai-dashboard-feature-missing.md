---
type: error
products: [rhoai, odh]
versions: [rhoai-3.4, rhoai-3.5]
sources:
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L254-276
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L2295-2306
  - raw/rhoai/3.5/release-notes.md#L1461-1466
  - raw/rhoai/3.5/release-notes.md#L1467-1472
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L1322-1332
  - raw/rhoai/3.5/deploying-models.md#L426-484
  - observed:2026-08-30 RHOAI 3.5.0 self-managed cluster, DataScienceCluster v2 aigateway module
verified: 2026-09-14
confidence: documented
---

# A dashboard area is missing, empty, or says a feature is not enabled

The dashboard itself loads — you are logged in and the nav renders — but a
page, tab or nav item that should be there is absent, empty, or reports that
the feature is not enabled. This is a different failure from the dashboard
being unreachable, which is [[rhoai-dashboard-not-accessible]].

Almost every one of these has the same shape: **a dashboard flag and a
platform prerequisite that the flag does not check.** The flag makes the UI
appear; the prerequisite makes it work. Set one without the other and you get
a visible-but-broken surface, or a silently absent one.

The flag-to-prerequisite table lives in [[maas-dashboard-features]] — read it
before changing anything here.

## Diagnostic order

Work top-down. Each step rules out everything below it.

```bash
# 1. Is the dashboard's own config what you think it is?
oc get odhdashboardconfig odh-dashboard-config -n redhat-ods-applications \
  -o jsonpath='{.spec.dashboardConfig}' | jq

# 2. Is the component behind the flag actually Managed?
#    Read v2 — see the trap below.
oc get datasciencecluster.v2.datasciencecluster.opendatahub.io default-dsc \
  -o jsonpath='{.spec.components}' | jq

# 3. Are the component's readiness conditions true?
oc get datasciencecluster.v2.datasciencecluster.opendatahub.io default-dsc \
  -o jsonpath='{.status.conditions}' | jq '.[] | select(.status!="True")'

# 4. What does the dashboard pod say it saw?
oc logs -n redhat-ods-applications \
  "$(oc get pods -n redhat-ods-applications -o name | grep dashboard | head -1)" \
  --tail=50
```
(steps 1 and 4 per raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L2295-2306)

## Cause 1 — the flag is off

`spec.dashboardConfig` on `OdhDashboardConfig` gates each surface. The two
that matter most here:

- `modelAsService: true` — the admin MaaS area, including **Settings → MaaS
  governance**.
- `genAiStudio: true` — the user-facing Gen AI studio surfaces, including the
  **Models** tab on **AI asset endpoints**.

(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L2295-2306,
raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L254-276)

Apply these server-side as a partial object rather than editing the whole CR —
see [[patching-an-existing-rhoai-install-for-maas]] for why a full apply on
`OdhDashboardConfig` loses fields.

## Cause 2 — the component behind the flag is not Managed

The flag does not verify its own prerequisite. `genAiStudio` needs
`spec.components.ogx.managementState: Managed`; `modelAsService` needs the MaaS
path enabled in the DSC. The pairs are tabulated in
[[maas-dashboard-features]].

### The v2 module trap (`confidence: tested`)

Observed on an RHOAI 3.5.0 self-managed cluster, 2026-08-30. MaaS lives under
the **`aigateway` module**, which has its own `managementState` above the
`modelsAsAService` submodule:

```yaml
# datasciencecluster.opendatahub.io/v2
spec:
  components:
    aigateway:
      managementState: Managed          # the module — omitted defaults to Removed
      modelsAsAService:
        managementState: Managed        # the submodule
```

Setting only the submodule does nothing at all: no error, no event. The module
is off, so the submodule is never reconciled, `redhat-ai-gateway-infra`,
`models-as-a-service` and `maas-api` never appear, and the dashboard therefore
has nothing to show even with `modelAsService: true`.

Two conditions name it:

- `AIGatewayReady = False`, *"Module ManagementState is set to Removed"*
- `ModelsAsAServiceReady = False`, *"Submodule ManagementState is set to Removed"*

A `lastTransitionTime` equal to the DSC's own `creationTimestamp` means the
operator has never once seen MaaS as Managed.

**Read the v2 object, not v1.** v1 `kserve.modelsAsService` is the legacy alias
of v2 `aigateway.modelsAsAService`, and v2 is the stored version. Observed: v1
reported `Managed` while v2 reported `Removed`, with the real edit stashed in
the `conversion.opendatahub.io/aigateway-state` annotation. Always address v2
explicitly:

```bash
oc get datasciencecluster.v2.datasciencecluster.opendatahub.io default-dsc -o yaml
```

## Cause 3 — the backing service is in the wrong namespace

The dashboard's Backend-for-Frontend (BFF) looks for some services only in its
own namespace, regardless of where an administrator deployed them.

**Evaluations report as not enabled** when the MLflow multi-tenant instance is
hosted anywhere other than `redhat-ods-applications` — the BFF always looks in
`redhat-ods-applications`. Other instances still work; they are simply not
discoverable from the dashboard. Deploy the multi-tenant instance in
`redhat-ods-applications`.
(RHOAIENG-66068, raw/rhoai/3.5/release-notes.md#L1461-1466)

**A new evaluation run fails** with `INVALID_PARAMETER_VALUE` — *"Workspace
context is required for this request"* — when the MLflow CR was created after
the Evaluations CR, which leaves `workspaces_enabled: false`. Create the MLflow
CR first.
(RHOAIENG-67534, raw/rhoai/3.5/release-notes.md#L1467-1472)

## Cause 4 — RBAC: the feature is there, you cannot see it

Admin surfaces require administrator access. A user who is not in an RHOAI
admin group simply does not get the MaaS governance area — see
[[rhoai-user-types-and-permissions]] and [[managing-rhoai-user-groups]].
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L2295-2306)

For prompts specifically: **global prompts do not appear** until the
`mlflow-view` RoleBinding exists in the target namespace, and the MLflow
Operator creates that binding only when an active MLflow server is present in
that namespace.

```bash
oc get rolebindings -n <namespace> | grep mlflow-view
```
(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L1322-1332)

## Cause 5 — the dashboard has not caught up yet

Two distinct delays, and neither is a fault:

- The dashboard **polls configuration every 30 seconds**; a change can take up
  to 60 seconds to appear.
  (raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L1322-1332)
- The browser caches the dashboard bundle. Hard-refresh
  (`Ctrl+Shift+R` / `Cmd+Shift+R`) before believing a flag did not take effect.
  (raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L2295-2306)

Do both before changing any configuration a second time. A large share of
"the flag did not work" reports are one of these two.

## Cause 6 — the model is deployed, but not where you are looking

A model deployment does not appear on **Gen AI studio → AI asset endpoints**
unless **Add as AI asset endpoint** was selected in the deploy wizard's
Advanced settings, and it cannot be tested in the playground unless it is an AI
asset endpoint. This is a per-deployment checkbox, not a cluster setting.
(raw/rhoai/3.5/deploying-models.md#L426-484)

For a model missing specifically from the MaaS model list, that is a different
chain — see [[maas-dashboard-ui-errors]].

## Telling the causes apart

| What you see | Look at first |
|---|---|
| Nav item absent entirely | flag (cause 1), then RBAC (cause 4) |
| Nav item present, page empty or errors | component not Managed (cause 2) |
| "Feature is not enabled" for evaluations | BFF namespace (cause 3) |
| Change applied but nothing happened | poll delay and browser cache (cause 5) |
| One specific model missing | deployment-side, not dashboard (cause 6) |

## See also

- [[maas-dashboard-features]] — the flag/prerequisite table
- [[maas-dashboard-ui-errors]] — MaaS pages that render but fail
- [[rhoai-dashboard-not-accessible]] — the dashboard itself is unreachable
- [[troubleshooting-rhoai-operator-installation]] — failures at install time
- [[troubleshooting-the-genai-playground]] — the playground loads but misbehaves
- A model deployment fails, never becomes Ready, or does not appear — the deployment itself never becomes Ready
- [[patching-an-existing-rhoai-install-for-maas]] — server-side-apply discipline
