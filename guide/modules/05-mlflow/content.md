# MLflow and Model Registry

## What you build {#arch kicker="Overview" icon="ICO_STD_ARCHITECT" nav="What you build" num="–"}

MLflow records what you tried: runs, metrics, files, traces and prompts. Model Registry records what you decided to keep. Both work in the `llm` project: MLflow gives every OpenShift project its own workspace, and the registry lets the service accounts of `llm` in.

<!-- diagram: diagram.yaml -->

| Component | Version in 3.6.0 | Where it runs |
| --- | --- | --- |
| MLflow | 3.17.0 | `redhat-ods-applications`, one instance named `mlflow` |
| Model Registry | One `ModelRegistry` object per registry | `rhoai-model-registries` |
| Model catalog, MCP catalog, agent catalog | Part of AI hub | `rhoai-model-registries` |

Module 00 already set `mlflowoperator` and `aiHub` to `Managed`. In the DataScienceCluster v3 API, `aiHub` is the new name of `modelregistry`.

## Create the credentials and storage {#cluster-execution step kicker="Install" icon="ICO_STD_CLUSTER" nav="Credentials and storage" num="01"}

The script creates the database passwords and a 24-hour MaaS key for Qwen. It leaves existing Secrets alone. The bucket stores MLflow files.

```bash
oc get crd mlflows.mlflow.opendatahub.io modelregistries.modelregistry.opendatahub.io
oc apply -f manifests/00-projects.yaml
python3 scripts/prepare_poc_credentials.py
oc apply -f manifests/01-storage.yaml
oc -n redhat-ods-applications wait obc/super-guide-mlflow \
  --for=jsonpath='{.status.phase}'=Bound --timeout=5m
```

```yaml title="01-storage.yaml" file="../../manifests/01-storage.yaml" fold
```

## Start MLflow {#step-2 step kicker="Install" icon="ICO_COMP_OPERATOR" nav="Start MLflow" num="02"}

Start MLflow before EvalHub in [module 06](evalhub-runbook.html). EvalHub looks for MLflow workspaces when it starts.

```bash
export POC_BUCKET=$(oc -n redhat-ods-applications get cm super-guide-mlflow \
  -o jsonpath='{.data.BUCKET_NAME}')
export POC_S3_HOST=$(oc -n openshift-storage get route s3 -o jsonpath='{.spec.host}')
envsubst '$POC_BUCKET $POC_S3_HOST' < manifests/02-mlflow.yaml.in | oc apply -f -
oc -n redhat-ods-applications rollout status deploy/mlflow --timeout=10m
```

```yaml title="02-mlflow.yaml.in" file="../../manifests/02-mlflow.yaml.in"
```

The object has no namespace, because `MLflow` is cluster-scoped and must have the name `mlflow`. Run metadata goes to SQLite on a volume, so keep one replica.

The dashboard now shows two entries for the same experiments:

- **Develop & train → Experiments** opens the classic view with runs and metrics.
- **Observe & monitor → Agent traces** opens traces, evaluations, prompts and feedback. This entry is new in 3.6.

<details><summary>For production: PostgreSQL, two replicas and trace archiving</summary>

This example passed a check against the 3.6 API. We didn't run it.

```yaml
apiVersion: mlflow.opendatahub.io/v1
kind: MLflow
metadata:
  name: mlflow
spec:
  replicas: 2
  # Secret in redhat-ods-applications with a postgresql:// address, sslmode=verify-full
  backendStoreUriFrom:
    name: mlflow-db-credentials
    key: backend-store-uri
  artifactsDestination: s3://my-mlflow-bucket/artifacts
  serveArtifacts: true
  envFrom:
    - secretRef:
        name: mlflow-s3-credentials
  # Large uploads get their own pods
  artifactsServer:
    enabled: true
  traceArchival:
    enabled: true
    schedule: "0 */6 * * *"
    location: s3://my-mlflow-bucket/trace-archive
    retention: 30d
```

Archived traces stay visible, but you can no longer search their text.

</details>

## Create the registry {#step-3 step kicker="Install" icon="ICO_COMP_ORCHESTRATOR" nav="Create the registry" num="03"}

```bash
oc -n rhoai-model-registries rollout status deploy/poc-registry-db
oc apply -f manifests/03-model-registry.yaml
oc -n rhoai-model-registries wait modelregistry/poc-registry \
  --for=condition=Available --timeout=5m
```

```yaml title="03-model-registry.yaml" file="../../manifests/03-model-registry.yaml"
```

Without the role binding, workbenches and pipelines in `llm` get `403` from the registry. Your own user gets access when you add it to the registry under **Settings → Model resources and operations → Model registry settings → Manage permissions**.

> [!NOTE] Use the route, also from inside the cluster
> OpenShift AI 3.6 closes the registry's internal address with a network policy. From a pod in `llm`, `poc-registry.rhoai-model-registries.svc:8443` timed out. The route `poc-registry-rest` worked.

The database in this guide has no TLS and one replica. For production, use an external PostgreSQL with `sslMode: verify-full` and `sslRootCertificateConfigMap`.

## Open the workbench {#step-4 step kicker="Use" icon="ICO_STD_DEVELOPER" nav="Open the workbench" num="04"}

This is a JupyterLab workbench on CPU, so Qwen keeps the GPU. [Module 07](workbenches-runbook.html) explains it and uses the same one. The first start pulls a 5.8 GB image and took about two minutes.

```bash
export POC_APPS_DOMAIN=$(oc get ingress.config.openshift.io cluster -o jsonpath='{.spec.domain}')
envsubst '$POC_APPS_DOMAIN' < manifests/15-workbench.yaml.in | oc apply -f -
oc -n llm wait pod/poc-workbench-0 --for=condition=Ready --timeout=10m
oc -n llm exec poc-workbench-0 -c poc-workbench -- env | grep MLFLOW
```

```text title="Expected output"
MLFLOW_K8S_INTEGRATION=true
MLFLOW_TRACKING_AUTH=kubernetes-namespaced
MLFLOW_TRACKING_URI=https://rh-ai.apps.cluster.example.com/mlflow
```

The annotation `opendatahub.io/mlflow-instance: mlflow` adds these variables and a role binding. You don't set a workspace: MLflow takes it from the project of the pod.

## Log a run, a trace and a prompt {#step-5 step kicker="Use" icon="ICO_COMP_OBSERVABILITY" nav="Log a run" num="05"}

Copy the three example scripts into the workbench and run the first one. You can also open the workbench from the dashboard and paste the code into a notebook.

```bash
for script in poc register eval; do
  oc -n llm cp scripts/workbench_$script.py poc-workbench-0:/opt/app-root/src/ -c poc-workbench
done
oc -n llm exec poc-workbench-0 -c poc-workbench -- \
  pip install -q openai model-registry "eval-hub-sdk[client]"
oc -n llm exec poc-workbench-0 -c poc-workbench -- python workbench_poc.py
```

```python title="workbench_poc.py" file="../../scripts/workbench_poc.py"
```

`mlflow.openai.autolog()` records every call to Qwen as a trace, with the prompt, the answer, the tokens and the time. Open **Observe & monitor → Agent traces**, select the `llm` project and the `qwen-lab` experiment, then **Traces** and **Prompts**.

![Experiments page with three experiments](../../../wiki/assets/screenshots/rhoai-3.6/mlflow-experiments.jpg "Develop & train → Experiments: the Playground, this module and the evaluations each have an experiment.")

![Prompts page with one prompt](../../../wiki/assets/screenshots/rhoai-3.6/prompts.jpg "Gen AI studio → Prompts: the prompt that the workbench registered.")

> [!TP] How Playground calls get to MLflow
> The Playground page has no field for an MLflow address. The dashboard finds the `MLflow` object by itself. You turn it on in two places:
>
> 1. For the cluster: `genAiTracing: true` under `spec.dashboardConfig` in `OdhDashboardConfig`. Module 00 sets it.
> 2. For each Playground: **⋮ → Update playground → Enable tracing → Update and restart playground**.
>
> The dashboard then starts the collector `gen-ai-trace-collector` in `redhat-ods-monitoring`. The Playground and its OGX server send their traces to it, and it writes them to the MLflow experiment **Gen AI studio Playground** of the project. Open them with **View trace** under an answer, or under **Observe & monitor → Agent traces**.
>
> The product doesn't give the collector the right to write into your project. Without the role binding `playground-traces-mlflow` from `02-mlflow.yaml.in`, no trace arrives, and the log of the collector says `HTTP Status Code 403`.

## Register the model version {#step-6 step kicker="Use" icon="ICO_STD_CHECKLIST" nav="Register the version" num="06"}

Pass the run ID that the previous step printed. The version keeps a link to the run, so you can find out later how it was tested.

```bash
read -r -p "Run ID: " RUN_ID
oc -n llm exec poc-workbench-0 -c poc-workbench -- python workbench_register.py "$RUN_ID"
```

```python title="workbench_register.py" file="../../scripts/workbench_register.py"
```

Open **AI hub → Models → Registry → poc-registry** to see the model, the version and its properties. Values that start with `https://` are links.

![Two registered models in poc-registry](../../../wiki/assets/screenshots/rhoai-3.6/registry.jpg "The workbench registered the first model.")

From here you can deploy a version with **Deploy**. To copy a model from S3 or Hugging Face to an OCI registry first, use **Register model → Register and store**. We didn't run these two dashboard steps.

## Preview features {#rhoai36 kicker="Reference" icon="ICO_RH_AI" nav="Preview features" num="–"}

> [!TP] Skill Registry
> Register, version and download agent skills from Git, OCI, ZIP or a local folder. It uses the same MLflow workspaces.

> [!TP] Data Registry
> Register tables and documents as data assets. Turn it on with `spec.components.data.dataRegistry.managementState: Managed` in the DataScienceCluster.

## Troubleshooting {#troubleshooting kicker="Reference" icon="ICO_STD_ALERT" nav="Troubleshooting" num="–"}

| What you see | Cause | What to do |
| --- | --- | --- |
| No **Experiments** or **Agent traces** in the dashboard | `mlflowoperator` isn't `Managed`, or the `MLflow` object is missing | `oc get mlflow mlflow`. The old `mlflow` flag in `OdhDashboardConfig` has no effect. |
| Playground answers have no **View trace** | Tracing is off for this Playground | **⋮ → Update playground → Enable tracing** |
| **View trace** is there, but no trace arrives | The collector may not write to the project | Apply `02-mlflow.yaml.in` again: it has the role binding `playground-traces-mlflow` |
| The SDK gets an HTML sign-in page | No token, or an old one | Outside the cluster, run `oc login` and set `MLFLOW_TRACKING_AUTH=kubernetes-namespaced` |
| `403` from MLflow | The account can't write experiments in this project | `oc auth can-i create experiments.mlflow.kubeflow.org -n llm`. The `edit` role is enough. |
| The workbench has no `MLFLOW_TRACKING_URI` | The dashboard gateway wasn't ready when the workbench started | Stop and start the workbench |
| A change to `opendatahub.io/mlflow-instance` is refused | You can't change it while the workbench runs | Stop the workbench first |
| The registry client hangs | It uses the internal address | Use the route |
| The registry settings show **No project permissions**, but the workbench can use it | The role binding has no dashboard labels | Use the labels from `03-model-registry.yaml` |
| `403` from the registry | The account has no role in the registry | Check the role binding from step 3 |
| `ModuleNotFoundError: openai` after a restart | Packages you install with `pip` are gone after a restart | Install them again, or build an image (module 07) |

## What was tested {#tested kicker="Reference" icon="ICO_STD_CHECKLIST" nav="What was tested" num="–"}

We ran steps 1 to 6 on December 30 and 31, 2026. The run, one trace, one prompt version and `answer.txt` arrived in the `llm` workspace. The registry returned the version with its run ID. We ran the scripts from a pod, not through the JupyterLab page. We opened the experiments, runs, traces, prompts and the registry in a browser.

Sources: [Install and configure MLflow](https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/develop-install_and_configure_mlflow) · [Release notes](https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/whats_new-red_hat_openshift_ai_3_6_release_notes)
