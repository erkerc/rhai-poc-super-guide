---
source: rhoai
kind: product-docs
product: Red Hat OpenShift AI Self-Managed
version: 3.5
title: Assess and plan for migration from OpenShift AI 2.25.10 (and later) to 3.5
url: "https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.5/html-single/assess_and_plan_for_migration_from_openshift_ai_2.25.10_and_later_to_3.5/index"
tokens: 6291
---

# Assess and plan for migration from OpenShift AI 2.25.10 (and later) to 3.5

---

Red Hat OpenShift AI Self-Managed 3.5

## Assess and plan to migrate OpenShift AI from 2.25.10 (and later) to 3.5

Legal Notice

**Abstract**

Assess and plan to migrate from Red Hat OpenShift AI 2.25.10 (and later) to OpenShift AI 3.5.

---

## PrefaceCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

Assess and plan to migrate from Red Hat OpenShift AI 2.25.10 (and later) to OpenShift AI 3.5.

## Chapter 1. Overview of OpenShift AI migrationCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

Red Hat OpenShift AI 3.5 is the first 3.x release to support migration from OpenShift AI 2.25.10 (and later). The OpenShift AI 3.x release introduces significant technology and component changes, making a direct upgrade from 2.25.10 (and later) technically complex. This guide provides an overview of how to assess and plan migration from OpenShift AI 2.25.10 (and later) to 3.5.

### 1.1. Overview of migration assessment stepsCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

1. Open a proactive support case through the Red Hat Customer Portal at access.redhat.com to let Red Hat know that you are considering upgrading to Red Hat OpenShift AI 3.5, as described in [How to submit a Proactive Case](https://access.redhat.com/articles/5387111).
2. Determine your migration approach: side-by-side environment or in-place migration. For more information, see Prerequisites for OpenShift AI migration.
3. Ensure that you have a full and complete backup of your OpenShift and OpenShift AI environment before you begin the migration process. Because the migration involves many changes, you need to have a backup in case the process does not go as planned.
4. Verify that your environment meets the required prerequisites before you upgrade, as described in Prerequisites for OpenShift AI migration.
5. Deploy a long-living pod for the container image that contains the migration assessment linting CLI and various helper scripts for specific component migrations. See Deploy a persistent pod on your cluster and download the rhai-cli container image.
6. Run the migration assessment script, as described in Run the migration assessment script. The rhai-cli migration assessment script is a command-line utility designed to help administrators perform a gap analysis of your OpenShift AI environment. It identifies workloads and configurations that are impacted by the migration from OpenShift AI version 2.25.10 (and later) to 3.5.
7. Submit the results of the migration assessment script to Technical Support, as described in Submit the assessment output to Red Hat Technical Support.

## Chapter 2. Prerequisites for OpenShift AI migrationCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

Before you begin the OpenShift AI migration, verify that your environment meets the following prerequisites:

The migration assessment script checks your OpenShift AI 2.25.10 (and later) installation to make sure that the status of the Kueue component management is `Removed`.

Optionally, you can check the status of the Kueue component by running the following command:

```shell
$ oc get datasciencecluster -A -o jsonpath='{.items[0].spec.components.kueue.managementState}{"\n"}'
```

- If the output is `Removed` or `Unmanaged`, you can migrate from OpenShift AI 2.25.10 (and later) to 3.5.
- If the output is any other value, such as `Managed`, you must set the status to `Removed` or `Unmanaged`, before you can migrate from OpenShift AI 2.25.10 (and later) to 3.5.

You must set the Kueue management state to either `Removed` or `Unmanaged` before upgrading:

`Removed` Disables Kueue entirely. Use this if you do not need Kueue workload scheduling. `Unmanaged` Integrates with an externally installed Red Hat build of Kueue (RHBOK) Operator. Use this if you want to continue using Kueue for workload scheduling. Before upgrading, ensure the RHBOK Operator is installed and operational. You can use the `rhai-cli` RHBOK migration action to automate this migration.

If the current state is `Managed`, you must migrate to either `Removed` or `Unmanaged` before upgrading.

Note

Migration paths for Kueue component management status of Managed status might be possible for a future release.

### 2.1. Determine your migration approachCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

There are two primary approaches for migrating from OpenShift AI 2.25.10 (and later) to 3.5:

Side-by-side environment Sets up a second environment running 3.5 alongside the existing 2.25.10 (and later) environment. Because the existing environment is untouched, risk of unrecoverable cluster state is greatly minimized and a full backup is a recommended practice, not a critical requirement. Allows an overlap window to re-create or move content into the new environment. In-place migration Uses a single environment, executing in-place migration steps directly. Might be necessary under a strict time frame, for example a maintenance window. Highest effort and risk since the existing environment is directly modified. A full cluster backup is mandatory as it is the only rollback mechanism.

**Coordinate permissions and planning**

The process of migrating from OpenShift AI 2.25.10 (and later) to 3.5 requires internal coordination planning for your company.

Different steps in the migration process require different roles and permissions:

Cluster administrator:

- The primary owner of the migration process
- Performs the upgrade and coordinates migration activities
- Requires cluster-admin privileges and access to a system with Bash and the `oc` CLI
- Must consult with OpenShift AI administrator and users during the planning phase.

OpenShift AI administrator:

- Has access to the OpenShift AI dashboard and projects.
- Handles workbench images and custom runtimes.
- Administers user groups.

OpenShift AI user:

- Has access to the OpenShift AI dashboard and projects
- The user can have different job descriptions in your company, such as data scientist, AI engineer, or ML operations engineer.
- Involvement is optional if the administrator handles all migration tasks.

## Chapter 3. Deploy a persistent pod on your cluster that includes the rhai-cli container imageCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

To prepare for the migration of OpenShift AI 2.25.10 (and later) to 3.5, deploy a long-lived pod on your OpenShift cluster. This pod provides the following conditions for the migration process:

- A **StatefulSet** that runs `sleep infinity` to keep the pod alive. The pod name, `rhai-cli-0`, is stable.
- A persistent volume claim (PVC) mounted at `/tmp/rhoai-upgrade-backup` for persisting reports and backup artifacts between log in sessions. Warning You must make sure to preserve this PVC.
- As part of the pod configuration, specify the `rhai-cli` container image. The container image is available at `registry.redhat.io/rhoai/rhai-cli-rhel9:v3.5`. This image contains the Red Hat AI command line interface (`rhai-cli`) utility that includes the migration assessment linting CLI and several component-specific helper scripts to assist with pre-upgrade steps for the Model Serving, Workbenches, TrustyAI, Llama Stack / OGX, AI Pipelines, and Ray Training Operator components. For details about the container image, including versions, see the [**rhoai/rhai-cli-rhel9** page in the Red Hat Ecosystem Catalog](https://catalog.redhat.com/en/software/containers/rhoai/rhai-cli-rhel9/69a580e6a46d08df99bffe08?image=69a7dc1675d4eb16e91cb5de). Important For disconnected environments: If you are running in an air-gapped environment with limited or no internet connectivity, follow your internal company procedure to mirror this image to a local registry or make the image available within your network

**Prerequisites**

- You have the OpenShift `oc` command line interface installed and configured to access your cluster.
- You have an existing target namespace where you want to deploy the pod.
- You have permission to create and delete `StatefulSets` and PVCs in the target namespace.
- You have a [redhat.com](https://www.redhat.com/) account that allows you to pull images from the Red Hat registry.

**Procedure**

1. In a terminal window, log in to your OpenShift cluster.
2. Create the `StatefulSet`, replacing `<namespace>` with the name of the existing target namespace:

```plaintext
cat <<'EOF' | oc apply -n <namespace> -f -
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: rhai-cli
spec:
  serviceName: rhai-cli
  replicas: 1
  selector:
    matchLabels:
      app: rhai-cli
  template:
    metadata:
      labels:
        app: rhai-cli
    spec:
      containers:
        - name: rhai-cli
          image: registry.redhat.io/rhoai/rhai-cli-rhel9:v3.5
          command:
            - sleep
            - infinity
          resources:
            requests:
              cpu: 100m
              memory: 128Mi
          volumeMounts:
            - name: backup
              mountPath: /tmp/rhoai-upgrade-backup
  volumeClaimTemplates:
    - metadata:
        name: backup
      spec:
        accessModes:
          - ReadWriteOnce
        # storageClassName: <your-storage-class>  # set if PVC stays Pending
        resources:
          requests:
            storage: 1Gi
EOF
```

1. Wait for the pod to be ready: `$ oc wait pod/rhai-cli-0 -n <namespace> --for=condition=Ready --timeout=120s` If the wait times out, run the following commands `$ oc get pods -n <namespace> $ oc describe pod rhai-cli-0 -n <namespace>`
2. Depending on your cluster policy and workload, customize the container (`cpu`/`memory`) and PVC (`storage`) `resources.requests` values. If the PVC stays `Pending`, set `spec.volumeClaimTemplates[0].spec.storageClassName` to match a StorageClass in your cluster. If you are unsure of the `storageClassName`, ask your OpenShift administrator for the correct value.

**Verification**

The `rhai-cli-0` pod is in a **Ready** state.

**Next step**

- Log in to the cluster from within the pod

### 3.1. Log in to the cluster from within the podCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

Authentication for the cluster is handled when you log in from inside the pod. The migration assessment script uses your own credentials; no additional service account or role binding is required for the pod itself. The pod uses the default ServiceAccount namespace; it is sufficient because API access uses your user token after you log in, not the pod service account.

**Prerequisites**

- You deployed the `rhai-cli-0` pod, as described in Deploy a persistent pod on your cluster that includes the rhai-cli container image.
- You have your OpenShift API server URL and a valid authentication token.

**Procedure**

1. Open a shell in the `rhai-cli-0` pod: `$ oc exec -it rhai-cli-0 -n <namespace> -- /bin/bash`
2. Inside that shell, point `KUBECONFIG` to a writable path and log in: `$ export KUBECONFIG=/tmp/.kubeconfig $ oc login --token=<token> --server=<api-server-url>`

**Verification**

- You successfully logged in to OpenShift from within the `rhai-cli-0` pod.
- Verify the `rhai-cli` version: `$ /opt/rhai-cli/bin/rhai-cli version` Expected output: `kubectl-odh version 1.26.4 (commit: unknown, built: unknown)`

**Next step**

- Run the `rhai-cli` migration assessment script

### 3.2. About the rhai-cli container imageCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

The `rhai-cli` container image includes the migration assessment linting CLI and migration actions for specific component migrations.

The container image is available at `registry.redhat.io/rhoai/rhai-cli-rhel9:v3.5`.

Important

**Note for disconnected environments**

If you are running in an air-gapped environment with limited or no internet connectivity, follow your internal company procedure to mirror this image to a local registry or make the image available within your network.

The following table lists the locations of the resources included in the `rhai-cli` container image:

| Resource | Path | Description |
|---|---|---|
| CLI binary | `/opt/rhai-cli/bin/rhai-cli` | Performs the cluster scan, migration readiness analysis, and component migration tasks. |

The following table lists the `rhai-cli migrate` actions that the `rhai-cli` tool registers for automated migration tasks:

| Component | Action name | Description |
|---|---|---|
| Kueue/RHBOK | Migrate Kueue to Red Hat build of Kueue | Migrates from OpenShift AI built-in Kueue to Red Hat Build of Kueue operator. |
| AI Pipelines | AI Pipelines pre-upgrade check | Captures DataSciencePipelinesApplication (DSPA) pod health, migrates v1alpha1 resources to v1, and detects RBAC gaps. |
| AI Pipelines | Update custom DSP roles | Patches custom RBAC roles to add `datasciencepipelinesapplications/api` subresource. |
| AI Pipelines | AI Pipelines post-upgrade check | Verifies pipeline server pods are healthy post-upgrade against pre-upgrade baseline. |
| Model Serving | Convert Serverless InferenceServices to RawDeployment | Converts InferenceServices using Serverless deployment mode to RawDeployment and creates associated auth resources (ServiceAccount, Role, RoleBinding). |
| Model Serving | Convert ModelMesh InferenceServices to RawDeployment | Converts InferenceServices using ModelMesh deployment mode to RawDeployment, updates associated ServingRuntimes, and creates auth resources. |
| Model Serving | Add hardware profile annotations to ignore list | Patches inferenceservice-config ConfigMap to set opendatahub.io/managed=false and add hardware-profile annotations to serviceAnnotationDisallowedList before upgrading to RHOAI 3.x. |
| Model Serving | Add owner references to auth resources | Patches ServiceAccounts, Roles, and RoleBindings associated with RawDeployment InferenceServices with ownerReferences pointing to the InferenceService (ISVC). |
| Model Serving | Restore managed inferenceservice-config | Sets opendatahub.io/managed=true on inferenceservice-config ConfigMap and restarts KServe controller after upgrading to RHOAI 3.x. |
| Workbenches | Upgrade workbenches from 2.x to 3.x | Updates workbench notebook container names for 3.x compatibility. |
| Workbenches | Attach Kueue queue-name label to workbenches | Adds the kueue.x-k8s.io/queue-name label to notebooks in Kueue-managed namespaces. |
| Workbenches | Clean up legacy OAuth resources from workbenches | Removes stale OAuth-proxy resources (Route, Service, Secrets, OAuthClient). |
| Workbenches | Patch workbench auth model from OAuth-proxy to kube-rbac-proxy | Migrates Notebook CRs from oauth-proxy (2.x) to kube-rbac-proxy (3.x) auth. |
| Workbenches | Verify workbench migration status | Verifies migration and cleanup status of workbench notebooks. |
| TrustyAI | Break GPU deployment deadlocks | Detects and fixes GPU deployment deadlocks caused by TrustyAI patching InferenceServices. |
| TrustyAI | Patch GuardrailsOrchestrator readinessProbe | Adds readinessProbe to GuardrailsOrchestrator deployments. |
| TrustyAI | Migrate GuardrailsOrchestrator otelExporter schema | Migrates otelExporter from RHOAI 2.25 schema to current schema. |
| TrustyAI | Backup and restore TrustyAI scheduled metrics | Backups scheduled metrics via REST API before upgrade, restores after upgrade. |
| TrustyAI | Backup and restore TrustyAI data storage | Backups and restores TrustyAI PVC files or MariaDB database. |
| Training | Verify training workloads | Pre-upgrade check for Kubeflow v1 training workloads requiring migration to Trainer v2 TrainJob. |
| Llama Stack | Backup LlamaStack Resources | Backups all LlamaStack resources before upgrade (LlamaStack renamed to OGX in 3.5). |
| Ray | Backup RayCluster resources | Creates backup of RayCluster configurations before migration. |
| Ray | Migrate RayClusters | Migrates RayClusters in-place for RHOAI 3.x compatibility. |

**Additional resources**

- [rhoai/rhai-cli-rhel9 page in the Red Hat Ecosystem Catalog](https://catalog.redhat.com/en/software/containers/rhoai/rhai-cli-rhel9/69a580e6a46d08df99bffe08?image=69a7dc1675d4eb16e91cb5de)

## Chapter 4. Run the migration assessment scriptCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

The `rhai-cli` migration assessment script is a command-line utility designed to help administrators perform a gap analysis of your OpenShift AI environment. It identifies workloads and configurations that are impacted by the migration from OpenShift AI version 2.25.10 (and later) to 3.5.

Important

- The `rhai-cli` script is a diagnostic utility and will not perform any changes to your cluster. It is intended to guide your migration strategy by identifying gaps.
- You must run this script on your 2.25.10 (and later) cluster. If you run the `rhai-cli` script on a cluster that has already been upgraded, it will not accurately report issues or required actions.

**Prerequisites**

- You have logged in to OpenShift as described in Log in to the cluster from within the pod.
- You have cluster administrator privileges for your OpenShift cluster.

**Procedure**

1. For a full cluster scan, run the following command: `$ /opt/rhai-cli/bin/rhai-cli lint --target-version 3.5`
2. Optional. Review the output. For more information, see Understand the migration assessment script output.
3. Optional. To reduce output noise, run a focused check for a specific component by using the `--checks` flag. Enclose the component string value with wildcard (`*`) characters: `$ /opt/rhai-cli/bin/rhai-cli lint --target-version 3.5 --checks *<component>*` For example, to perform a targeted check on the AI Pipelines component, run the following command: `$ /opt/rhai-cli/bin/rhai-cli lint --target-version 3.5 --checks *datasciencepipelines*` The following table lists the valid component values for the `--checks` flag: ExpandEmptyEmptyComponentValue for the `--checks` flag OpenShift AI dashboard `\*dashboard*` AI Pipelines `\*datasciencepipelines*` Guardrails `\*guardrails*` KServe `\*kserve*` Kueue `\*kueue*` Llama Stack / OGX `\*llamastack*` Model Serving `\*modelmesh*` Workbenches `\*notebook*` Ray `\*ray*` Kubeflow Training Operator `\*trainingoperator*`
4. Optional. For information about options that you can use to filter the script output, run the `rhai-cli lint` command with the `--help` flag: `$ /opt/rhai-cli/bin/rhai-cli lint --help`

**Verification**

The migration assessment script provides output about your pre-migration status.

**Next steps**

- Submit the assessment output to Red Hat Technical Support

### 4.1. Understand the migration assessment script outputCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

The `rhai-cli` `lint` command produces a migration assessment report that includes the following categories:

- **`STATUS`**: A status icon that indicates the severity of the item: ✗ for `critical`, ⚠ for `warning`, and ✓ for `info`.
- **`GROUP`**: The diagnostic category that classifies the assessment check. Groups include: `dependency`, `service`, `component`, and `workload`.
- **`KIND`**: A specific OpenShift AI component, dependency, or resource. For example, `kserve`, `notebook`, `cert-manager`, or `datasciencepipelines`.
- **`CHECK`**: The type of check for the item. For example, a `version-requirement` check might validate if your environment meets the minimum version requirement for a particular software.
- **`IMPACT`**: The severity of the item. Blocking issues have a `critical` impact.
- **`MESSAGE`**: A description of the item. For `critical` items, this field indicates required actions to resolve blocking issues.

You can assess output items by impact:

| Impact | Description | Action required |
|---|---|---|
| prohibited | Upgrade is not possible. | Do not continue with the upgrade. |
| critical | A blocker for the upgrade. The component or workload will fail. | You must fix this blocking item by using the pre-upgrade steps in the relevant component tab, or component-specific helper scripts where available. |
| warning | Potential issues or deprecated fields. | Review and remediate this item to ensure the long-term stability of your OpenShift AI environment. |
| info | Prerequisite met or no migration required. | No action required. |

The `rhai-cli lint` command returns the following exit codes:

| Exit code | Description |
|---|---|
| 0 | No `critical` or `prohibited` findings detected. |
| 1 | One or more `critical` or `prohibited` findings detected. This is expected behavior, not a tool error. |

Important

Before upgrading to OpenShift AI 3.5, ensure that no items with `prohibited` or `critical` impact appear in the migration assessment script output.

#### 4.1.1. Retrieve data from the rhai-cli podCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

To retrieve reports and backup artifacts from the `rhai-cli` pod, run the following command from your local workstation:

```shell
$ oc cp -n <namespace> rhai-cli-0:/tmp/rhoai-upgrade-backup ./local-reports
```

where:

`<namespace>` Specifies the namespace where you deployed the `rhai-cli` pod.

## Chapter 5. Submit the assessment output to Red Hat Technical SupportCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

Submit the results of the migration assessment script to Technical Support.

**Prerequisites**

- You deployed the `rhai-cli-0` pod, as described in Deploy a persistent pod on your cluster that includes the rhai-cli container image. The pod name is `rhai-cli-0`. The PVC is mounted at `/tmp/rhoai-upgrade-backup`.
- You have logged in to OpenShift as described in Log in to the cluster from within the pod.
- You have cluster administrator privileges for your OpenShift cluster.

**Procedure**

1. Run the following command that sends the output of the migration script to a YAML file, where the target version is the 3.x version that you want to migrate to. In the following example commands, the target version is `3.5`. `$ /opt/rhai-cli/bin/rhai-cli lint --target-version 3.5 --output yaml > /tmp/rhoai-upgrade-backup/<filename>.yaml` For example, to send the output of the migration script to a YAML file named `rhai-cli-output.yaml`: `$ /opt/rhai-cli/bin/rhai-cli lint --target-version 3.5 --output yaml > /tmp/rhoai-upgrade-backup/rhai-cli-output.yaml`
2. Copy the output file from the rhai-cli container to your local workstation: Open a new terminal window for your local workstation. Copy the output file from the rhai-cli container to your local workstation. `<namespace>` is the namespace where you deployed the pod that includes the rhai-cli container image: `$ oc cp <namespace>/rhai-cli-0:/tmp/rhoai-upgrade-backup/<filename>.yaml ./<filename>.yaml` For example, if you deployed the pod that includes the rhai-cli container image in the `rhai-migration` namespace, run the following command to copy a YAML file named `rhai-cli-output.yaml` located in the `/tmp/rhoai-upgrade-backup` directory of the rhai-cli container to the current directory of your local workstation: `$ oc cp rhai-migration/rhai-cli-0:/tmp/rhoai-upgrade-backup/rhai-cli-output.yaml ./rhai-cli-output.yaml`
3. If you have not already done so, open a proactive support case through the Red Hat Customer Portal at access.redhat.com to let Red Hat know that you are considering upgrading Red Hat OpenShift AI 2.25.10 (and later) to 3.5, as described in [How to submit a Proactive Case](https://access.redhat.com/articles/5387111).
4. Upload the YAML output file as an attachment to your Red Hat support case. For more information about uploading a file to your support case, see [How to provide files to Red Hat Support](https://access.redhat.com/solutions/2112).

**Verification**

- The YAML file is an attachment that you can see in the case history for your Red Hat support case.

## Legal NoticeCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

Copyright Empty© Red Hat.

Except as otherwise noted below, the text of and illustrations in this documentation are licensed by Red Hat under the Creative Commons Attribution–Share Alike 3.0 Unported license . If you distribute this document or an adaptation of it, you must provide the URL for the original version.

Red Hat, as the licensor of this document, waives the right to enforce, and agrees not to assert, Section 4d of CC-BY-SA to the fullest extent permitted by applicable law.

Red Hat, the Red Hat logo, JBoss, Hibernate, and RHCE are trademarks or registered trademarks of Red Hat, LLC. or its subsidiaries in the United States and other countries.

Linux® is the registered trademark of Linus Torvalds in the United States and other countries.

XFS is a trademark or registered trademark of Hewlett Packard Enterprise Development LP or its subsidiaries in the United States and other countries.

The OpenStack® Word Mark and OpenStack logo are trademarks or registered trademarks of the Linux Foundation, used under license.

All other trademarks are the property of their respective owners.
