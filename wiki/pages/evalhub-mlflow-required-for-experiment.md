---
type: error
products: [rhoai]
versions: [rhoai-3.5]
sources:
  - raw/rhoai/3.5/evaluating-ai-systems.md#L92-118
  - raw/rhoai/3.5/evaluating-ai-systems.md#L607-626
  - raw/rhoai/3.5/evaluating-ai-systems.md#L855-865
  - raw/rhoai/3.5/evaluating-ai-systems.md#L977-1011
  - user-reported error on 2026-10-26
verified: null
reviewed: 2026-10-26
confidence: documented
---

# EvalHub: mlflow_required_for_experiment

## Symptom

User-reported on 2026-10-26, not independently reproduced:

```text
Failed to start evaluation
EvalHub error on operation CreateEvaluationJob:
message_code: mlflow_required_for_experiment
message: MLflow is required for experiment tracking. Please configure MLflow in the service configuration and try again.
trace: a24251d4-88d1-42c0-a388-1320fd3eb428
```

The job requests an MLflow experiment while EvalHub lacks a configured tracking URI. The service setting is `mlflow.tracking_uri`, or environment variable `MLFLOW_TRACKING_URI`. RHOAI 3.5 says tracking is disabled without this setting and requires an accessible MLflow instance for experiment tracking. Sources: raw/rhoai/3.5/evaluating-ai-systems.md#L607-626, #L855-865; the exact error above is user-provided. The dashboard evaluation workflow requires MLflow tracking as a prerequisite: #L977-1011.

## Diagnose in order

The following commands inspect the documented EvalHub CR and its generated workloads. Replace names using the discovery output; the installed CRD must be checked before changing fields. The CR API and env mapping are documented in raw/rhoai/3.5/evaluating-ai-systems.md#L92-118. Commands are a proposed diagnostic sequence, not cluster-tested here.

```sh
oc get evalhubs.trustyai.opendatahub.io -A
oc explain evalhub.spec.env --api-version=trustyai.opendatahub.io/v1
oc get evalhub <name> -n <namespace> -o yaml
oc get pods -n <namespace> -l app=eval-hub
oc get deployment -n <namespace> -l app=eval-hub
```

Inspect whether the CR sets MLFLOW_TRACKING_URI, and whether the generated server deployment receives it. An MLflow server existing elsewhere does not itself set this EvalHub service configuration; the docs explicitly require both an accessible instance and a configured tracking URI. Source: raw/rhoai/3.5/evaluating-ai-systems.md#L615-616.

## Correct the configuration

RHOAI 3.5 documents setting the environment on the operator-managed EvalHub CR. Preserve existing entries and update/add the named variable, using the actual MLflow endpoint, scheme, port and any required path. The fragment below is not a complete resource and the endpoint is a placeholder. Source: raw/rhoai/3.5/evaluating-ai-systems.md#L110-111.

```sh
oc edit evalhub <name> -n <namespace>
```

```yaml
spec:
  env:
    # Preserve other entries already present.
    - name: MLFLOW_TRACKING_URI
      value: "https://<actual-mlflow-tracking-endpoint>"
```

Where the service is configured directly rather than by this CR, the corresponding setting is:

```yaml
mlflow:
  tracking_uri: "https://<actual-mlflow-tracking-endpoint>"
```

Configure the required CA, token-file and workspace settings for the selected MLflow deployment. RHOAI 3.5 lists MLFLOW_CA_CERT_PATH, MLFLOW_TOKEN_PATH and MLFLOW_WORKSPACE; the appropriate values depend on deployment and are not supplied by this error. Source: raw/rhoai/3.5/evaluating-ai-systems.md#L855-865. TLS failures or authorization errors after setting the URI need separate diagnosis; the current message alone does not establish either.

## Verify

Allow operator reconciliation and check the actual deployment rollout and server pods, then retry the evaluation. A successful job submission removes this configuration rejection; completion and an MLflow experiment link verify tracking end to end. RHOAI documents checking running pods and service health at #L115-118 and the results.mlflow_experiment_url on a completed job at #L624-626.

```sh
oc rollout status deployment/<actual-evalhub-deployment> -n <namespace>
oc get pods -n <namespace> -l app=eval-hub
```

If the same rejection remains, inspect the actual server deployment configuration and confirm the dashboard's EvalHub target is the instance edited; this is a diagnostic inference, not an observed cause here. For rollback, restore the previous env entry or remove only the newly added entry; preserve unrelated settings (proposed change-management step).

## Evidence limits and related pages

A read-only cluster request on 2026-10-26 returned `the server has asked for the client to provide credentials`. No live EvalHub namespace, CR schema, MLflow URI or running configuration was verified; no resources changed. This authentication failure was observed through the Kubernetes connector and is separate from the user-reported EvalHub failure.

[[enabling-playground-tracing]] describes another MLflow-dependent workflow. [[enabling-observability-stack]] covers platform observability prerequisites; neither substitutes for EvalHub's own tracking URI.
