# GitOps

## Two ways to install {#arch kicker="Overview" icon="ICO_STD_ARCHITECT" nav="Overview" num="–"}

This module installs the objects of modules 00 to 08 and 11 from Git instead of by hand. Two parts of module 01 are not in the packages: Redis for lasting token counters, and usage logs. Step 4 says what that means. Use it when you want to repeat the setup or hand it to Argo CD. Do either this module or the others, not both.

<!-- diagram: diagram.yaml -->

| Folder | What it does |
| --- | --- |
| `gitops/versions.env` | Operator channels and options |
| `gitops/overlays` | The operators only: namespaces, operator groups and subscriptions |
| `gitops/scripts` | Installs the operators, then OpenShift AI and its settings, and checks the result |
| `gitops/submodules` | One Kustomize package per module, 00 to 08 and 11, plus two unsupported workarounds |

> [!NOTE] One source for the YAML
> All packages except 01 are copies of `guide/manifests`. `make gitops` writes them and `make check` fails if they differ. Don't edit the copies.

## Choose the operators {#step2 step kicker="Prepare" icon="ICO_STD_CONTROL_PANEL" nav="Choose operators" num="01"}

Run all commands from the `gitops` folder. Edit `versions.env`, or answer the questions:

```bash
./scripts/configure.sh --interactive     # writes overlays/custom
oc kustomize overlays/custom | head -n 50
```

The defaults are the versions that this guide was tested with. Set `ENABLE_NVIDIA_GPU=false` for a cluster without a GPU.

## Install the platform {#step3 step kicker="Install" icon="ICO_COMP_OPERATOR" nav="Install platform" num="02"}

```bash
./scripts/apply-idempotent.sh --dry-run
./scripts/apply-idempotent.sh
./scripts/verify-deps.sh                 # must end with 0 FAIL(s)
```

The script leaves a correct subscription alone. It waits for each operator before it creates objects that need it. It also makes three changes that YAML alone can't: it turns on TLS for Authorino, lets Authorino trust the service CA of the cluster, and restarts the OpenTelemetry operator once if the dashboards need it.

> [!WARNING] An overlay alone isn't a platform
> `oc apply -k overlays/poc-gpu-full` installs operators and nothing else. OpenShift AI itself, the hardware detection and the dashboard settings come from the script, or from [module 00](platform-operators-runbook.html).

## Create the Secrets {#secrets step kicker="Install" icon="ICO_STD_ALERT" nav="Secrets" num="03"}

No password is in Git. Create these Secrets yourself, or let your secret manager do it.

| Secret | Project | When | How |
| --- | --- | --- | --- |
| `postgres-creds`, `maas-db-config` | `redhat-ai-gateway-infra` | Before package 01 | Commands in [module 01](../maas-guide/maas-poc-runbook.html) |
| `poc-registry-db-credentials`, `poc-ogx-db-credentials`, `poc-evalhub-db-credentials`, `poc-qwen-key` | `rhoai-model-registries`, `llm`, `evalhub` | After package 02 | `python3 ../guide/scripts/prepare_poc_credentials.py` |
| `external-model-key` | `llm` | Before package 08 | Command in [module 08](external-models-runbook.html) |

The three small databases in package 00 wait until their Secrets exist. That is normal.

## Apply the packages {#step5 step kicker="Install" icon="ICO_STD_AUTOMATION" nav="Apply packages" num="04"}

The files contain `REPLACE_CLUSTER_DOMAIN`. This function fills it in and applies one package:

```bash
DOMAIN=$(oc get ingress.config.openshift.io cluster -o jsonpath='{.spec.domain}')
package() { oc kustomize "submodules/$1" | sed "s/REPLACE_CLUSTER_DOMAIN/$DOMAIN/g" | oc apply -f -; }

package 00-base
package 01-maas          # needs the two MaaS Secrets
package 02-gpu           # downloads Qwen, then starts it
```

Wait for Qwen and create the other Secrets. Then add what you need:

```bash
oc -n llm wait llminferenceservice/qwen3-8-27b-int4 --for=condition=Ready --timeout=30m
python3 ../guide/scripts/prepare_poc_credentials.py

package 03-mcp
package 05-mlflow        # before EvalHub, which logs to MLflow
package 06-evalhub
package 04-agents
package 07-workbenches
```

| Package | Creates | Check it with |
| --- | --- | --- |
| `00-base` | Projects, the MLflow bucket, three small databases | [Module 00](platform-operators-runbook.html) |
| `01-maas` | MaaS database, gateways, route, simulator model | [Module 01](../maas-guide/maas-poc-runbook.html) |
| `02-gpu` | Hardware profile, CephFS volume, download, Qwen | [Module 02](gpu-management-runbook.html) |
| `03-mcp` | MCP servers in `mcp-server`, the MCP gateway, the Playground list | [Module 03](mcp-management-runbook.html) |
| `04-agents` | OGX server, NeMo Guardrails | [Module 04](agent-management-runbook.html) |
| `05-mlflow` | MLflow, Model Registry | [Module 05](mlflow-runbook.html) |
| `06-evalhub` | EvalHub in its own project | [Module 06](evalhub-runbook.html) |
| `07-workbenches` | Workbench `poc-workbench` in `llm` | [Module 07](workbenches-runbook.html) |
| `08-external-models` | One external model | [Module 08](external-models-runbook.html) |
| `11-gateway-guardrails` | Checks for the MaaS gateway. They are off until you switch them on for a model | [Module 11](gateway-guardrails-runbook.html) |
| `11-workaround-external-models` | **Not officially supported.** Lab workaround for guardrails with external models | [Module 11](gateway-guardrails-runbook.html#workaround) |
| `01-workaround-usage-dashboard` | **Not officially supported.** Lab workaround for a Loki error in the Usage dashboard. Apply it as shown below | [Module 01](../maas-guide/maas-poc-runbook.html#workaround) |

> [!NOTE] What package 01 leaves out
> - **Token counters stay in memory.** A restart of Limitador resets every token budget. Step 04 of [module 01](../maas-guide/maas-poc-runbook.html) adds Redis.
> - **Usage logs stay off,** so the **Usage** dashboard is empty. Step 10 of module 01 turns them on.

For package 08, replace two more values:

```bash
oc kustomize submodules/08-external-models \
  | sed "s/REPLACE_EXTERNAL_HOST/maas.example.com/; s/REPLACE_EXTERNAL_MODEL/glm-5-3-flash/" \
  | oc apply -f -
```

The package `01-workaround-usage-dashboard` holds only the changed queries of two dashboards that the product created. It needs server-side apply, not the `package` function:

```bash
oc apply --server-side --force-conflicts --field-manager=poc-guide -k submodules/01-workaround-usage-dashboard
```

> [!WARNING] Package 01 replaces the monitoring ConfigMap
> `monitoring.yaml` sets `openshift-monitoring/cluster-monitoring-config`. If your cluster already has settings there, merge them first.

## Let Argo CD do it {#step13 step kicker="Operate" icon="ICO_STD_AUTOMATION" nav="Argo CD" num="05"}

Argo CD can't replace the placeholders. In your own copy of this repository, replace `REPLACE_CLUSTER_DOMAIN` in `gitops/submodules` once and commit. Then create one application per package:

```yaml title="application.yaml"
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: poc-05-mlflow
  namespace: openshift-gitops
spec:
  project: default
  source:
    repoURL: https://github.com/YOUR-ORG/rhai-poc-super-guide
    targetRevision: main
    path: gitops/submodules/05-mlflow
  destination:
    server: https://kubernetes.default.svc
  syncPolicy:
    automated:
      prune: false
      selfHeal: true
    syncOptions:
      - ServerSideApply=true
      - SkipDryRunOnMissingResource=true
```

- Install the platform with the script first. Argo CD then only manages the packages.
- The application needs rights to create objects in all the projects above. The default OpenShift GitOps instance doesn't have them.
- `make check` in your copy reports the files with your domain as different. That is expected.
- `prune: false` keeps volumes and models if you remove a file by mistake.

## If something goes wrong {#troubleshooting kicker="Help" icon="ICO_STD_ALERT" nav="Problems" num="–"}

| You see | Cause | Fix |
| --- | --- | --- |
| `no matches for kind` | The operator isn't ready, or the platform script didn't run | `./scripts/verify-deps.sh` |
| `REPLACE_CLUSTER_DOMAIN` in a route | You used `oc apply -k` | Use the `package` function |
| `CreateContainerConfigError` on a database | Its Secret is missing | Step 3 |
| The download Job can't be changed | Jobs are immutable | Leave it if it is complete |
| Policies stay `MissingDependency` | Connectivity Link started before the GatewayClass | Run `apply-idempotent.sh` again |

## What was tested {#tested kicker="Evidence" icon="ICO_STD_QUESTION" nav="What was tested" num="–"}

- All packages and overlays build with Kustomize 5.4.3.
- The objects in the packages are the ones that modules 00 to 08 and 11 used on an OpenShift 4.22.27 cluster with OpenShift AI 3.6.0. They were applied there by module, not with these commands.
- Not run for 3.6: the three scripts from start to end, and Argo CD. The memory settings for Connectivity Link are the ones of module 00. Our cluster ran with half of them, without a restart in 19 hours.
