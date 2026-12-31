# Workbenches

## What you get {#arch kicker="Overview" icon="ICO_STD_ARCHITECT" nav="What you get" num="–"}

A workbench is a private JupyterLab or VS Code in the browser, running as a pod in your project. It keeps its files on a volume and already knows how to reach MLflow. [Module 05](mlflow-runbook.html#step-4) created `poc-workbench` in `llm`. This module explains what is in it, and what to change for your own team.

<!-- diagram: diagram.svg | A workbench in llm | Select a box | The dashboard gateway checks your OpenShift sign-in before the request reaches the pod. -->

| Image in 3.6 | Use it for | Status |
| --- | --- | --- |
| Jupyter CPU universal | Small start image: JupyterLab and Elyra, no data science packages. New in 3.6 | Supported |
| Code Server CPU | Small VS Code image with Python 3.12. New in 3.6 | Supported |
| Standard Data Science | JupyterLab with the common Python packages and MLflow. This guide uses it | Supported |
| Minimal Python, PyTorch, TensorFlow, CUDA, code-server, ROCm | As the name says | Supported |
| TrustyAI, ROCm-PyTorch, ROCm-TensorFlow | Still get security fixes in 3.6 | Deprecated |

The documentation also lists two RStudio images as Technology Preview. Our 3.6.0 cluster didn't have them.

## Open the workbench {#launch step kicker="Use" icon="ICO_STD_DEVELOPER" nav="Open it" num="01"}

If you skipped module 05, create the workbench first:

```bash
export POC_APPS_DOMAIN=$(oc get ingress.config.openshift.io cluster -o jsonpath='{.spec.domain}')
envsubst '$POC_APPS_DOMAIN' < manifests/15-workbench.yaml.in | oc apply -f -
oc -n llm wait pod/poc-workbench-0 --for=condition=Ready --timeout=10m
```

Open **Projects → llm → Workbenches** and select **Open** next to **PoC workbench**. You sign in with your OpenShift account. A request without a sign-in is sent to the login page.

![PoC workbench, Ready, with the image version 3.6 Latest](../../../wiki/assets/screenshots/rhoai-3.6/workbench.jpg "The workbench in the project llm.")

![JupyterLab launcher with the three example scripts](../../../wiki/assets/screenshots/rhoai-3.6/jupyterlab.jpg "JupyterLab with the example scripts from module 05.")

To create one in the dashboard, use **Create workbench**. Pick an image, a hardware profile and storage. Choose a CPU profile here, because Qwen uses the only GPU.

```yaml title="15-workbench.yaml.in" file="../../manifests/15-workbench.yaml.in" fold
```

OpenShift AI adds the rest when you create the object: a sign-in proxy, the certificates, a service account with the name of the workbench, the MLflow variables and the route.

## Work with the model, MLflow and EvalHub {#poc-workflow step kicker="Use" icon="ICO_STD_AI_EXP" nav="Use the services" num="02"}

The manifest gives the workbench the addresses and a key for Qwen. Open a terminal in JupyterLab:

```bash
env | grep -E 'MLFLOW_|MAAS_BASE|MAAS_MODEL|REGISTRY|EVALHUB'
pip install openai model-registry "eval-hub-sdk[client]"
python workbench_poc.py        # calls Qwen, logs a run and a trace (module 05)
python workbench_eval.py       # starts an evaluation and waits (module 06)
```

> [!NOTE] Internal addresses are closed
> OpenShift AI 3.6 adds network policies to its services. From a workbench, the internal addresses of the registry and EvalHub time out. Use the routes, as the manifest does.

> [!WARNING] Packages from pip don't survive a restart
> In our test, everything in `/opt/app-root/src` was still there after a stop and start, but the packages from `pip install` were gone. The 3.6 documentation says both things on the same page. Keep a `requirements.txt` on the volume, or build an image (step 5).

`pip` uses the Red Hat Python index, not PyPI. If it says `No matching distribution found`, the package isn't there. Set `PIP_INDEX_URL` to an index that your cluster can reach.

## Connect data and passwords {#project step kicker="Use" icon="ICO_STD_HIERARCHY" nav="Data and passwords" num="03"}

| You have | Use | Where |
| --- | --- | --- |
| An S3 bucket or an OCI registry | A connection. Several workbenches can share it, and you can test it with **Verify connection** | **Projects → llm → Connections** |
| A password that another tool manages | **Existing secret**. It must have the type `Opaque` and no connection annotation or dashboard label | **Environment variables** in the workbench |
| Files | The volume of the workbench, mounted at `/opt/app-root/src` | **Cluster storage** |
| Files that several workbenches need | A volume with ReadWriteMany, for example `ocs-storagecluster-cephfs` | **Cluster storage** |

If you delete a secret that a workbench uses, the workbench can't start until you remove the reference. If you edit a workbench in the dashboard, it rewrites the `envFrom` list, so put your own entries in `env`, as our manifest does.

## Stop and start {#lifecycle step kicker="Operate" icon="ICO_COMP_OPERATOR" nav="Stop and start" num="04"}

A stopped workbench frees its CPU, memory and GPU, and keeps its volume.

```bash
oc -n llm annotate notebook poc-workbench \
  kubeflow-resource-stopped="$(date -u +%Y-%m-%dT%H:%M:%SZ)" --overwrite
oc -n llm wait pod/poc-workbench-0 --for=delete --timeout=2m
# Start it again
oc -n llm annotate notebook poc-workbench kubeflow-resource-stopped-
```

To stop idle workbenches automatically, set a time limit under **Settings → Cluster settings → General settings → Idle workbench timeout**. We didn't change this setting.

## Build your own image {#custom-img step kicker="Operate" icon="ICO_COMP_PLUGIN" nav="Your own image" num="05"}

Do this when a team needs the same packages every time. Start from one of the small images. Get the exact address from the cluster, because it includes a digest:

```bash
oc -n redhat-ods-applications get istag jupyter-universal-notebook:3.6 \
  -o jsonpath='{.image.dockerImageReference}{"\n"}'
```

```text title="Containerfile"
FROM <address from the command above>
USER root
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt && rm /tmp/requirements.txt
USER 1001
```

Build it, push it to your registry, and import it under **Settings → Environment setup → Workbench images**. Don't put files in `/opt/app-root/src`: the volume hides them. Red Hat supports the import, not the content of your image. We didn't build an image in this test.

## Certificates {#certs kicker="Reference" icon="ICO_STD_CHECKLIST" nav="Certificates" num="–"}

Every workbench trusts the certificates of the cluster. OpenShift AI mounts them at `/etc/pki/tls/custom-certs/ca-bundle.crt` and sets `SSL_CERT_FILE`, `REQUESTS_CA_BUNDLE`, `PIP_CERT` and `GIT_SSL_CAINFO`.

To add the certificate of your company, put it in the cluster-wide proxy bundle, or only in OpenShift AI:

```bash
oc get dscinitialization default-dsci -o jsonpath='{.spec.trustedCABundle}{"\n"}'
# Edit spec.trustedCABundle.customCABundle and paste the certificate
oc edit dscinitialization default-dsci
```

Restart the workbenches after the change. We didn't run this step.

## GitHub Copilot {#copilot kicker="Reference" icon="ICO_STD_DEVELOPER" nav="GitHub Copilot" num="–"}

The code-server images can run GitHub Copilot since 3.6. The extensions aren't in the image, and you need your own subscription. In a terminal of a code-server workbench, run `install-byo-copilot.sh`, accept the terms, and sign in with the code that VS Code shows. The cluster must reach `api.github.com` and `copilot-proxy.githubusercontent.com`. We didn't test it.

> [!DP] Workbenches 2.0
> A new design that runs next to the current one. Set `spec.dashboardConfig.workbenchesV2: true` in `OdhDashboardConfig` to get a **Workbenches v2** tab in each project. The API can still change, so don't use it for a customer PoC.

## Troubleshooting {#troubleshoot kicker="Reference" icon="ICO_STD_ALERT" nav="Troubleshooting" num="–"}

| What you see | Cause | What to do |
| --- | --- | --- |
| Pod stays `ContainerCreating` for minutes | The first start pulls an image of about 6 GB | `oc -n llm get events --field-selector involvedObject.name=poc-workbench-0` |
| Pod stays `Pending` | No free GPU, or the hardware profile doesn't match a node | Pick a CPU profile, or check the profile |
| `CreateContainerConfigError` | A secret is missing, here `poc-qwen-key` | `python3 scripts/prepare_poc_credentials.py` |
| Calls to Qwen return `401` after a day | The key is valid for 24 hours, and the pod still has the old one | `python3 scripts/prepare_poc_credentials.py --renew-maas-keys`, then stop and start |
| `CERTIFICATE_VERIFY_FAILED` | The workbench is older than the certificate change | Stop and start |
| No `MLFLOW_TRACKING_URI` | The annotation is missing, or the gateway wasn't ready | Check `opendatahub.io/mlflow-instance`, then stop and start |
| `No space left on device` | Deleted files go to a hidden trash folder | Empty `/opt/app-root/src/.local/share/Trash` |
| The dashboard marks the image as **Deprecated** | The object has no build commit | Add the annotation `notebooks.opendatahub.io/last-image-version-git-commit-selection`, as in `15-workbench.yaml.in` |
| Your own image restarts all the time | It must answer on `${NB_PREFIX}/api` | `curl -I http://localhost:8888${NB_PREFIX}/api` in the pod |

## What was tested {#tested kicker="Reference" icon="ICO_STD_CHECKLIST" nav="What was tested" num="–"}

On December 31, 2026, we created the workbench in `llm`, ran the scripts from modules 05 and 06 in it, stopped it and started it again. JupyterLab answered inside the pod, and the gateway sent a request without a sign-in to the OpenShift login. We opened JupyterLab in a browser.

Sources: [Create a workbench](https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/develop-create_a_workbench) · [Manage and troubleshoot workbenches](https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/develop-manage_and_troubleshoot_workbenches) · [Release notes](https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/whats_new-red_hat_openshift_ai_3_6_release_notes)
