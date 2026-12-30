---
source_url: https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/whats_new-red_hat_openshift_ai_3_6_release_notes
version: 3.6
last_modified: 2026-12-01
fetched_date: 2026-12-19
---

Red Hat OpenShift AI 3.6 Release Notes
======================================



Red Hat OpenShift AI 3.6 Release Notes
======================================

The release notes describe new features and enhancements, technology preview and developer preview features, support removals, known issues, and resolved issues in Red Hat OpenShift AI.

New Features and Enhancements
-----------------------------

Red Hat OpenShift AI 3.6 GA includes the following New Features and Enhancements

### AI Core Dashboard

AI Core Dashboard includes the following new features and enhancements for OpenShift AI 3.6.

Monitor cluster queue utilization for Kueue accelerator quotas
:   Cluster administrators can monitor Kueue accelerator resource distribution and queue quotas from the Cluster queue utilization tab on the Infrastructure page in the OpenShift AI dashboard. This view displays ClusterQueue accelerator utilization cards organized by Kueue cohort, surfacing nominal allocations, hardware resource flavors, active and pending workload counts, and real-time borrowing and lending metrics across shared capacity pools. Administrators can also view a Kueue coverage banner summarizing managed data science projects and open a slide-out panel to inspect active workloads, consumed accelerators, priorities, and project origins across cohort member queues.

Connection verification
:   Connection verification is now generally available. You can verify S3-compatible object storage, OCI-compliant registry, and URI connections to test whether OpenShift AI can reach your configured endpoints with the provided credentials before you use them in data science workloads. This feature was previously available as a Technology Preview in OpenShift AI 3.5 and required a feature flag. The feature flag is removed, and connection verification is now available to all users.

### AI Core Platform

AI Core Platform in Red Hat OpenShift AI 3.6 includes the following new features and enhancements.

DataScienceCluster v3 API
:   OpenShift AI 3.6 introduces version 3 of the DataScienceCluster (DSC) API, `datasciencecluster.opendatahub.io/v3`, which reorganizes the configuration of several platform components. DSC v3 is the storage version, and Red Hat recommends it for new and upgraded clusters. The DSC v2 API is still served and supported through automatic conversion, and existing v2 configurations keep their effective component state after upgrade. DSC v1 is no longer served.

    The following components change configuration paths in DSC v3:

    * Feature Store moves to `spec.components.data.featureStore`.
    * Data Registry becomes a separate component at `spec.components.data.dataRegistry`.
    * Model Registry moves to `spec.components.aiHub`.
    * Dashboard nests under `spec.components.dashboard.standard`, and the Models-as-a-Service (MaaS) portal moves to `dashboard.maasPortal`.
    * Models-as-a-Service moves to `spec.components.aigateway.modelsAsAService`.
    * Training Operator and Llama Stack Operator are removed from the v3 spec and status.

    For the full field mapping and migration examples, see the [DataScienceCluster v3 updates](whats_new-red_hat_openshift_ai_3_6_release_notes#GUID-b14f8ebd-c7bc-48be-b727-c089f0a89458 "Red Hat OpenShift AI 3.6 introduces version 3 of the DataScienceCluster API (datasciencecluster.opendatahub.io/v3).") page.

Red Hat AI Python index path for OpenShift AI 3.6
:   Python packages for OpenShift AI 3.6 are published to a release-specific path on the Red Hat AI Python index. To install packages for this release, set the index URL to `https://packages.redhat.com/api/pypi/public-rhai/rhoai/3.6/variant/simple/`, where variant matches your runtime, for example `cuda12.9-ubi9`. Indexes for earlier releases remain available. If you pinned an earlier release path, or you use the `console.redhat.com` host, update your `pip` configuration and any mirroring scripts to the 3.6 path on `packages.redhat.com`. For the list of available indexes, see [Red Hat AI Components Indexes](https://packages.redhat.com/domains/public-rhai/distributions).

Operator-managed network policies improve workload isolation
:   Red Hat OpenShift AI 3.6 introduces `NetworkPolicy` resources for all Red Hat OpenShift AI-managed operand workloads. Each operator creates and maintains policies for the pods it manages, restricts incoming traffic to documented communication paths, and defines explicit outgoing traffic behavior for each workload.

    If a policy is deleted, the operator recreates it. When an operand is deleted, the operator removes its policies. These changes improve workload isolation and support OpenShift 5.0 network security requirements and control 5.3.2 of the Center for Internet Security Kubernetes Benchmark. No administrator action is required, and existing workload traffic is preserved.

#### DataScienceCluster API v3

Red Hat OpenShift AI 3.6 introduces version 3 of the DataScienceCluster API (`datasciencecluster.opendatahub.io/v3`).

##### Overview

Red Hat OpenShift AI 3.6 introduces version 3 of the DataScienceCluster API (`datasciencecluster.opendatahub.io/v3`). This release reorganizes several user-facing component configurations to better support modular platform architecture and decouples component-level lifecycle logic:

* **Data and Feature Store**: Feast is reorganized under a new structural data component (`data.featureStore`), alongside an independently manageable `data.dataRegistry`.
* **AI Hub**: Model Registry is renamed and consolidated under `aiHub`.
* **Models-as-a-Service (MaaS)**: MaaS serving moves from KServe to AI Gateway (`aigateway.modelsAsAService`).
* **Dashboard**: Restructured into independent sub-components for the standard user interface (`dashboard.standard`) and the MaaS consumer portal (`dashboard.maasPortal`).
* **Retired Components**: Obsolete fields deprecated in previous releases (`trainingoperator`, `llamastackoperator`, `kserve.modelsAsService`) and the Workload Variant Autoscaler (`kserve.wva`) are removed from the v3 specification.

Because `spec.components` represents a user-facing custom resource definition (CRD) contract, altering component paths represents a breaking schema change. Introducing `datasciencecluster.opendatahub.io/v3` establishes a clean storage version while maintaining full backward compatibility for existing v2 installations through a bidirectional conversion webhook.

##### API Version Support and Compatibility

| API Version | Status in RHOAI 3.6 | Description and Operational Guidance |
| --- | --- | --- |
| **v3** (`datasciencecluster.opendatahub.io/v3`) | **Storage version** (Recommended) | The primary API version used internally by operator controllers, status reporting, and module orchestration. Recommended for all new installations and post-upgrade GitOps configurations. |
| **v2** (`datasciencecluster.opendatahub.io/v2`) | **Served and supported** (Deprecated) | Fully supported through automatic bidirectional conversion. Existing v2 manifests, scripts, pipelines, and GitOps engines (such as Argo CD) continue to operate without disruption until the next end-of-support (EOS) release. |
| **v1** (`datasciencecluster.opendatahub.io/v1`) | **Retired** (Not served) | No longer served or recognized by the CRD. Any cluster carrying v1 in its stored versions must perform a storage-version migration prior to upgrading to 3.6. |

##### Conversion Webhook Semantics

The operator installs a conversion webhook that translates resources dynamically between v2 and v3 on every read and write operation:

* **State Preservation**: Component operational states (Managed, Removed) are preserved in both directions across all supported components.
* **Structural Separation in Data**: The data component is purely structural and lacks a top-level `managementState`. The sub-components `featureStore` and `dataRegistry` are toggled independently.
* **Removed Fields**: The retired fields `trainingoperator`, `llamastackoperator`, and `kserve.wva` do not exist in v3. Conversion from v2 to v3 discards them; reading a v3 resource through the v2 API reports these fields as Removed.
* **KServe to AI Gateway MaaS Conversion**: Legacy configurations targeting `kserve.modelsAsService` continue to function through conversion by mapping to `aigateway.modelsAsAService`. However, administrators must migrate configurations to the `aigateway` stanza before managing resources directly via v2 to prevent accidental disabling of MaaS endpoints.

##### What Changes per Component: Component Mapping Reference

| Component / Sub-component | DSC v2 Path (RHOAI 3.5) | DSC v3 Path (RHOAI 3.6) | Nature of Change |
| --- | --- | --- | --- |
| **Dashboard** | `spec.components.dashboard.managementState` | `spec.components.dashboard.standard.managementState` | Restructured; standard dashboard interface is configured as an explicit sub-component. |
| **MaaS Portal** | `spec.components.dashboard.maasConsumerPortal.managementState` | `spec.components.dashboard.maasPortal.managementState` | Renamed sub-component under dashboard. |
| **Model Registry / AI Hub** | `spec.components.modelregistry.managementState` | `spec.components.aiHub.managementState` | Component renamed from `modelregistry` to `aiHub`. |
| **Registry Namespace** | `spec.components.modelregistry.registriesNamespace` | `spec.components.aiHub.instancesNamespace` | Field renamed. Defaults to `rhoai-model-registries`. Once populated, this value cannot be changed while `aiHub` is Managed. |
| **Feature Store** | `spec.components.feastoperator.managementState` | `spec.components.data.featureStore.managementState` | Relocated into the structural data component. |
| **Data Registry** | `spec.components.feastoperator.dataRegistry.managementState` | `spec.components.data.dataRegistry.managementState` | Promoted to a sibling sub-component under data. |
| **Models-as-a-Service** | `spec.components.kserve.modelsAsService.managementState` | `spec.components.aigateway.modelsAsAService.managementState` | Legacy KServe path removed from v3 schema. Managed under `aigateway`. |
| **Workload Variant Autoscaler** | `spec.components.kserve.wva.managementState` | *(Removed)* | Workload Variant Autoscaler (WVA) has been dropped. |
| **Training Operator** | `spec.components.trainingoperator` | *(Removed)* | Deprecated in favor of Kubeflow Trainer (`trainer`), which is available in both v2 and v3. |
| **Llama Stack Operator** | `spec.components.llamastackoperator` | *(Removed)* | Replaced by OGX (`ogx`), which reached GA in RHOAI 3.5. |

Note:

**Unchanged Components**: All other component definitions—including workbenches, aipipelines, kserve, kueue, ray, trustyai, ogx, mlflowoperator, trainer, sparkoperator, aigateway, mcplifecycleoperator, and databaseservice—remain identical between v2 and v3.

Kubeflow Trainer remains available in both v2 and v3 using the same configuration path (`spec.components.trainer`). It is unaffected by the Training Operator removal. Use Kubeflow Trainer for all new jobs.

##### Status and Condition Names

Status blocks and readiness conditions reflect the updated naming conventions across both API versions:

| DSC v2 Status / Condition | DSC v3 Status / Condition |
| --- | --- |
| `status.components.modelregistry` / `ModelRegistryReady` | `status.components.aiHub` / `AIHubReady` |
| `status.components.feastoperator` / `FeastOperatorReady` | `status.components.data` / `DataReady` |
| `status.components.maasConsumerPortal` / `MaaSConsumerPortalAvailable` | `status.components.maasPortal` / `MaaSPortalAvailable` |

##### Configuration Examples: Side-by-Side Comparison: OpenShift AI 3.5 (v2) Specification

```
apiVersion: datasciencecluster.opendatahub.io/v2
kind: DataScienceCluster
metadata:
  name: default-dsc
spec:
  components:
    dashboard:
      managementState: Managed
      maasConsumerPortal:
        managementState: Removed
    kserve:
      managementState: Managed
      modelsAsService:
        managementState: Removed
    aigateway:
      managementState: Managed
      modelsAsAService:
        managementState: Managed
    modelregistry:
      managementState: Managed
      registriesNamespace: rhoai-model-registries
    feastoperator:
      managementState: Managed
      dataRegistry:
        managementState: Managed
```

##### OpenShift AI 3.6 (v3) Specification

```
apiVersion: datasciencecluster.opendatahub.io/v3
kind: DataScienceCluster
metadata:
  name: default-dsc
spec:
  components:
    dashboard:
      standard:
        managementState: Managed
      maasPortal:
        managementState: Removed
    kserve:
      managementState: Managed
    aigateway:
      managementState: Managed
      modelsAsAService:
        managementState: Managed
    aiHub:
      managementState: Managed
      instancesNamespace: rhoai-model-registries
    data:
      featureStore:
        managementState: Managed
      dataRegistry:
        managementState: Managed
```

##### Component-Level Stanzas (v3): Data and Feature Store

```
spec:
  components:
    data:
      featureStore:
        managementState: Managed
      dataRegistry:
        managementState: Managed
```

##### AI Hub (Model Registry)

```
spec:
  components:
    aiHub:
      managementState: Managed
      instancesNamespace: rhoai-model-registries
```

Important:

**Important**: If you must modify `instancesNamespace`, you must first transition `spec.components.aiHub.managementState` to Removed, update the namespace value, and set the state back to Managed.

##### Dashboard and MaaS Portal

```
spec:
  components:
    dashboard:
      standard:
        managementState: Managed
      maasPortal:
        managementState: Managed
```

##### Pre-Upgrade Assessment and Migration Procedure

Before starting an upgrade from RHOAI 3.5 to 3.6, cluster administrators must evaluate their environment using the `rhai-cli upgrade-readiness` tool. This process identifies blocking components and checks for obsolete v1 storage versions.

##### Prerequisites

* Workstation with `podman` installed.
* Red Hat subscription account credentials with pull access to `registry.redhat.io`.
* OpenShift cluster API endpoint and an administrator authentication token.

##### Procedure

1. **Launch the rhai-cli Container**: Start an interactive container session overriding the default image entrypoint:

   ```
   podman run --rm -it \
     --entrypoint /bin/bash \
     registry.redhat.io/rhoai/rhai-cli-rhel9:v3.6
   ```
2. **Authenticate to the OpenShift Cluster**: Configure a writable kubeconfig path inside the container and authenticate:

   ```
   export KUBECONFIG=/tmp/.kubeconfig
   oc login --token=<cluster-admin-token> --server=<api-server-url>
   ```
3. **Run the Upgrade Assessment**: Execute the readiness scan targeting release 3.6:

   ```
   /opt/rhai-cli/bin/rhai-cli lint --target-version 3.6.0
   ```

   *Exit code 0 indicates no blocking issues. Exit code 1 indicates critical conditions that prevent upgrade.*
4. **Remediate Identified Issues**: Common blocking findings and required resolutions include:

   * **components.kserve.wva-removal**: Workload Variant Autoscaler is active. Set `spec.components.kserve.wva.managementState` to Removed and delete any residual VariantAutoscaling custom resources.
   * **components.trainingoperator.removal**: Training Operator is active. Set `spec.components.trainingoperator.managementState` to Removed. Deploy new workloads using Kubeflow Trainer (`trainer`).
   * **platform.dsc.storage-version**: Indicates v1 is still listed in the CRD's `status.storedVersions`. Run the migration utility from the container:

     ```
     /opt/rhai-cli/bin/rhai-cli migrate run --migration dsc.storage-version.migrate --target-version 3.6.0
     ```
5. **Verify Readiness**: Re-run the linter to confirm all findings have cleared:

   ```
   /opt/rhai-cli/bin/rhai-cli lint --target-version 3.6.0
   ```

### AI Hub

AI Hub includes the following new features and enhancements in Red Hat OpenShift AI 3.6.

Network Policies for RHOAI Operands
:   RHOAI 3.6 introduces runtime-reconciled NetworkPolicies for all RHOAI-managed operand workloads. Each RHOAI operator now creates and maintains least-privilege NetworkPolicy objects for the pods it manages, restricting ingress to documented traffic paths only and declaring explicit egress behavior for every workload. Policies are automatically recreated if deleted and removed when the owning operand is deleted. This change improves network isolation for RHOAI workloads in compliance with Red Hat OpenShift 5.0 network security requirements (HPSTRAT-104) and CIS Kubernetes Benchmark control 5.3.2. No administrator action is required; existing workload traffic is preserved.

Dashboard blocks deployment of the MCP server for Red Hat OpenShift without an MCP gateway with guardrails
:   The Red Hat OpenShift AI dashboard disables the **Deploy** action for the MCP server for Red Hat OpenShift in the MCP Catalog when no MCP gateway with guardrails is available. This requirement helps ensure that tool calls from the server pass through guardrails for security. As a result, if the gateway, the guardrails, or both are missing, the dashboard displays a message that identifies the missing requirement and links to the setup steps. Other MCP servers in the catalog are not affected.

    This check applies only to deployments from the dashboard. Deployments made by using the CLI or other tools are not blocked.

MCP Lifecycle Operator is generally available
:   The MCP Lifecycle Operator, which deploys and manages Model Context Protocol (MCP) servers as workloads on Red Hat OpenShift, is generally available in Red Hat OpenShift AI 3.6. This operator was previously available as a Technology Preview feature. For each MCPServer resource, the operator creates a Deployment, a Service, and a network policy, and then verifies the server's MCP endpoint. As a result, you can deploy and maintain MCP servers on your cluster with a supported component.

    The integration between the MCP Lifecycle Operator and the MCP gateway remains a Technology Preview feature in this release. This integration registers MCP servers with the gateway when you set `spec.gateway` on an `MCPServer` resource. The MCP gateway is part of Red Hat Connectivity Link, which a cluster administrator installs and configures separately.

    The general availability status applies to lifecycle management only. The gateway integration and the AI Hub MCP Catalog remain Technology Preview features, and individual MCP servers retain the support levels shown in their catalog entries.

The Model Catalog has two default categories
:   The AI Hub Model Catalog groups shipped models into two default categories, **Red Hat Validated Models** and **Other Models**. This structure removes the overlap between the former **Red Hat AI Models** category and validated models, so you can identify validated models more easily. Validated models appear in **Red Hat Validated Models**. All other models appear in **Other Models**.

### AI Pipelines

AI Pipelines includes the following new features and enhancements in OpenShift AI 3.6.

Kubeflow Pipelines support GRPO fine-tuning with LoRA
:   You can fine-tune language models using reinforcement learning by running a GRPO LoRA fine-tuning pipeline.

    The pipeline automates five stages: dataset preparation and validation, LoRA (Low-Rank Adaptation) GRPO training via a Kubeflow TrainJob, RL (reinforcement learning) metrics evaluation, promotion-gated model registration that registers the merged model URI and LoRA adapter checkpoint path, and model deployment that creates a KServe InferenceService with vLLM to serve the trained model.

    Two variants are available: [lora\_grpo](https://github.com/red-hat-data-services/pipelines-components/tree/rhoai-3.6/pipelines/training/finetuning/lora_grpo) with full parameter control, and [lora\_grpo\_minimal](https://github.com/red-hat-data-services/pipelines-components/tree/rhoai-3.6/pipelines/training/finetuning/lora_grpo_minimal) with approximately 12 key parameters for fast experimentation. The pipelines follow the same compile-and-import process as existing SFT and LoRA fine-tuning pipelines.

    For more information, see the [GRPO pipeline guide in the red-hat-ai-examples repository](https://github.com/red-hat-data-services/red-hat-ai-examples/tree/main/examples/fine-tuning/pipelines/rhoai-3.6/grpo).

### AI Safety

AI Safety includes the following new features and enhancements for OpenShift AI 3.6.

The LightEval provider is available in EvalHub
:   The LightEval model evaluation provider in EvalHub is now available in OpenShift AI. Before this update, LightEval was available only as a community-tier adapter without official Red Hat production support, release qualification, or enterprise container scanning. With this release, you can run fully supported evaluation jobs directly through the EvalHub REST API, receiving standardized evaluation cards and environment card reports. LightEval provides a number of capabilities, including multilingual evaluation, advanced mathematical reasoning, and instruction-following assessments.

EvalHub supports Kubernetes-native lifecycle events
:   EvalHub now emits Kubernetes events and applies status labels and annotations to Kubernetes Job resources when an evaluation starts, completes, fails, or breaches a threshold. Before this update, tracking evaluation lifecycle states required calls to the EvalHub REST API, making it incompatible with standard cluster tooling. With this enhancement, operators and GitOps workflows can monitor evaluations by using native Kubernetes tools like `kubectl` GET events.

Monitor models with the Python-native TrustyAI service
:   The TrustyAI service is now a fully Python-native implementation that replaces the Java-based core. This migration simplifies operational deployments through a single runtime and reduced dependency chains, lowers the barrier to entry for AI and machine learning developers, and functions as a drop-in replacement for existing deployments. The service retains model monitoring capabilities, including KServe payload parsing, bias and drift metric computation, Prometheus integration, and data management. Drift detection includes improved streaming Kolmogorov-Smirnov, and Maximum Mean Discrepancy algorithms.

Inspect AI evaluation provider is available in EvalHub
:   EvalHub provides the AI Safety Institute (AISI) Inspect AI evaluation provider. Before this update, this feature was only available as a community-tier contribution. It is now delivered as an enterprise-grade container image built with container signing and automated vulnerability scanning. You can execute standardized model evaluations across reasoning, coding, and safety domains, and generate reports designed to support regulatory review, such as evaluation cards which cite AISI framework provenance.

PostgreSQL storage backend for TrustyAI
:   TrustyAI now supports PostgreSQL as an SQL storage backend alongside MariaDB. This enhancement aligns TrustyAI with existing PostgreSQL infrastructure in Red Hat OpenShift AI deployments. As a result, you can use PostgreSQL for TrustyAI data storage without provisioning and maintaining a separate MariaDB instance.

Support for Hugging Face Hub datasets in EvalHub
:   EvalHub now supports Hugging Face Hub as a storage source for evaluation datasets and benchmark artifacts. Previously, you needed to manually download and transfer external datasets to object storage before running evaluations. With this release, you directly reference public and gated Hugging Face repositories in your evaluation job configurations to run model evaluations.

Git repositories as EvalHub evaluation data sources
:   You can submit EvalHub evaluation jobs by using a Git repository, in addition to S3 and a persistent volume claim (PVC), as the source for test data. Specify a repository URL, a ref such as a branch, tag, or commit SHA, and an optional subpath in the `test_data_ref.git` field. For private repositories, provide a reference to a Kubernetes Secret containing Git credentials scoped to the git-clone init container. EvalHub records commit-level provenance as job metadata to support reproducible evaluation runs. You can source evaluation data directly from a Git repository without manually cloning the repository, uploading the data to S3, and staging it again for each data set update.

View metric result types in EvalHub job results
:   The EvalHub API `GET /api/v1/evaluations/jobs/{id}` response includes a `metrics_schema` array alongside the existing `metrics` map. Each entry identifies a metric and its `result_type` . Supported values are `numeric` , `categorical` , `array_ordered` , `array_unordered` , and `time_series` . For results submitted before this change, `result_type` defaults to `numeric` to preserve existing behavior.

Preconfigured guardrail configurations in NeMo Guardrails
:   NeMo Guardrails now provides preconfigured guardrail configurations for common safety use cases, such as jailbreak detection, prompt injection detection, and sensitive data filtering. Previously, you had to manually author custom guardrail configurations from scratch to set up basic safety protections. With this release, you can quickly activate ready-to-use guardrails through the custom resource to secure model interactions without developing custom rules. Additionally, these preconfigured profiles do not require network access, are supported on disconnected clusters, and are optimized for CPU-only nodes without requiring a GPU.

Configurable external route creation for NeMo Guardrails
:   You can configure whether an external OpenShift Route is created for NeMo Guardrails deployments by using the new `spec.exposeRoute: true | false` field in the NemoGuardrails custom resource (CR). If not specified, the default value is `true` . Previously, NeMo Guardrails automatically created an external route for every deployment, which exposed unused endpoints when accessing guardrails through internal gateways. With this release, you can disable external route creation when deploying behind internal gateways.

### AutoML

AutoML includes the following new features and enhancements in OpenShift AI 3.6.

AutoML is generally available
:   AutoML is generally available in OpenShift AI 3.6. You can train and compare models for classification, regression, and time series forecasting. Evaluate the candidate models against your data, then use a selected model in a workbench or deploy it to serve prediction requests.

    MLflow integration remains a Technology Preview capability.

AutoML experiment notebooks for new training runs
:   You can download an experiment notebook from an AutoML run to review its configuration, change the input data or parameters, and submit another training run through AI Pipelines. Open the notebook in a workbench to submit the run and inspect its results. The experiment notebook is separate from the per-model notebook for running predictions with a trained model.

Large tabular data inputs for AutoML
:   You can train AutoML classification and regression models from large CSV files in S3-compatible object storage. AutoML samples the training input according to the run preset: up to 100 MiB with **Faster**, 1 GiB with **Better quality**, or 10 GiB with **Best quality**. These limits apply to the retained training sample. Choose a preset to balance the amount of training data with the resources available for your run.

Separate test data for AutoML model evaluation
:   You can evaluate AutoML models with a test CSV file that is separate from the training input. This option is available for classification, regression, and time series forecasting when you create a run through AI Pipelines. The test file must be accessible through the connection used for training data.

### AutoRAG

AutoRAG includes the following new features and enhancements in OpenShift AI 3.6.

AutoRAG is generally available
:   AutoRAG is generally available in OpenShift AI 3.6. You can compare retrieval-augmented generation (RAG) configurations against evaluation questions and expected answers, then index your documents and test the configuration you select. AutoRAG supports Milvus and PGVector vector databases for this workflow.

    AutoRAG 3.6 GA does not support reusing Technology Preview runs, pipeline definitions, or vector-store configurations. After your administrator makes the GA pipelines available, prepare your connections and evaluation data, and create a new optimization run.

    Graph-based retrieval and application deployment remain Technology Preview capabilities.

Models-as-a-Service integration in AutoRAG
:   You can select foundation and embedding models available through Models-as-a-Service (MaaS) when creating an AutoRAG optimization run. Use model access configured by your administrator or service owner to compare configurations that use different models.

Text extraction from scanned documents and images in AutoRAG
:   You can use scanned PDFs and JPG, JPEG, PNG, TIFF, and TIF images as source material for AutoRAG without manually extracting their text. AutoRAG applies optical character recognition (OCR) automatically to these inputs. OCR uses English and Chinese model bundles, with the OCR language selected from the evaluation-question language.

Audio files as AutoRAG source material
:   You can include MP3, WAV, and M4A recordings in AutoRAG source material. AutoRAG transcribes the audio and processes the resulting text so that you can use information from recordings in your retrieval-augmented generation (RAG) workflow.

### Distributed Inference with llm-d

llm-d in includes the following new features and enhancements in OpenShift AI 3.6.

Observability for tool calling through Distributed Inference with llm-d
:   Platform Operators can use Prometheus metrics and OpenTelemetry traces to verify that tool-calling request fields are preserved across the Distributed Inference with llm-d serving path. The observability signals help distinguish request-transformation failures from parser failures and responses without tool calls. The telemetry does not expose tool definitions, schemas, function names, arguments, or request and response bodies. Tool-calling observability is generally available in Red Hat OpenShift AI 3.6.

llm-d: Hierarchical KV Cache Tiering (GPU → CPU → POSIX File System)
:   Platform Operators can configure KV cache to span three storage tiers: GPU memory, CPU memory, and any POSIX-compliant file system (local or networked). Cache entries migrate between tiers based on access frequency, so previously computed prefixes remain available from lower tiers without recomputation even under GPU memory pressure.

P/D Disaggregation for llm-d on OpenShift + NVIDIA - Infiniband
:   Platform Operators can assign prefill and decode phases to separate pod pools on OpenShift with NVIDIA GPUs, each independently scaled and resource-configured. KV cache transfers between phases over RDMA ( Infiniband ) networking, so long-input workloads do not compete with token generation for concurrent requests.

Implement batch inference compatible with OpenAI batch APIs in llm-d
:   Distributed Inference with llm-d now supports batch inference via the OpenAI-compatible /v1/batches API, enabling clients to submit large volumes of requests asynchronously and retrieve results on their own schedule without maintaining an active connection. Batch workloads are automatically scheduled during periods of low cluster activity and run at a lower priority than real-time traffic, so live user SLAs are never impacted.

llm-d support for Vera Rubin, ConnectX-9 RDMA
:   Platform Operators can serve large language models on NVIDIA Vera Rubin NVL72 with Day 0 support.

Distributed tracing extended to Models-as-a-Service
:   Platform Operators can trace a single inference request end-to-end across Models-as-a-Service (MaaS), the endpoint picker (EPP), and vLLM as one connected trace in Tempo, making it easier to pinpoint where a request spends its time or where it fails.

KServe client request audit logging — LLMInferenceService
:   You can now enable audit logging for `LLMInferenceService` workloads exposed via Gateway API. Platform engineers can record which client accessed which model, when, and with which request method and path, as structured JSON records. This capability supports compliance requirements in regulated industries such as public sector, banking, insurance, and healthcare.

### Feature Store

Feature Store includes the following new features and enhancements in OpenShift AI 3.6.

Governed feature access for AI agents with Feast MCP
:   In Red Hat OpenShift AI 3.6, you can connect MCP-compatible AI agents to Feature Store through the Feast Model Context Protocol (MCP) server. Agents can retrieve online feature values, list feature views, and push feature data through MCP tools. The server uses Feast’s existing OpenID Connect (OIDC) and Kubernetes role-based access control (RBAC) model to authenticate requests and enforce feature access permissions. You can enable MCP through the FeatureStore custom resource and discover Feast MCP through the AI Hub MCP catalog. The Feast MCP container image is also included for disconnected installations.

### Gen AI Studio

Gen AI Studio includes the following new features and enhancements in OpenShift AI 3.6.

Gen AI Studio is generally available
:   Gen AI Studio is now generally available in OpenShift AI 3.6. Before this update, Gen AI Studio was available as a Technology Preview feature.

    The following Gen AI Studio features are generally available and enabled by default:

    * The playground, including model controls
    * Prompt management
    * AI asset endpoints
    * Inline retrieval-augmented generation (RAG)
    * MCP servers that you configure in a config map

    The following features remain in Technology Preview: custom endpoints, MCP Registry discovery, guardrails, tracing, and image and audio inferencing.

    The following features remain in Developer Preview: external vector stores, agent saving, and agent deployment.

### IBM Z

IBM Z includes the following new features and enhancements in OpenShift AI 3.6.

Support for OGX on IBM Z and IBM LinuxONE
:   OGX is now supported on IBM Z and IBM LinuxONE (s390x) for inference functionality. OGX replaces Llama Stack.

### Kubeflow Trainer

Kubeflow Trainer includes the following new features and enhancements in OpenShift AI 3.6.

TLS profile support for Kubeflow Trainer
:   In Red Hat OpenShift AI 3.6, Kubeflow Trainer supports TLS minimum versions, cipher suites, and named groups, including X25519 and X25519MLKEM768, to align its TLS settings with your cluster’s security policy. The Trainer Operator applies the effective OpenShift TLS security profile to Trainer’s metrics, webhook, and status endpoints and automatically rolls the Trainer deployment when the profile changes.

### MLflow

MLflow in Red Hat OpenShift AI 3.6 includes the following new features and enhancements.

Dedicated navigation entry for MLflow GenAI observability
:   Red Hat OpenShift AI provides an **Agent observability** entry under **Observe & monitor** in the dashboard navigation. Selecting an experiment from this entry opens the generative AI (GenAI) view, showing traces, evaluations, prompts, and feedback.

    The **Agent observability** entry shows the same experiment list as **Experiments** and appears only when the MLflow Operator is enabled. For workloads that are not yet instrumented, it includes an empty state with introductory resources.

    Before this update, the **Experiments** entry under **Develop & train** included a toggle to switch between the GenAI and model training views. This release removes that toggle. The **Experiments** entry always opens the model training view, showing runs, metrics, parameters, and artifacts.

    Both entries use your existing MLflow installation, so you do not need additional MLflow configuration, and existing dashboard links into **Experiments** continue to work as before.

Faster experiment traces overview for large-scale MLflow deployments
:   MLflow keeps the experiment traces overview page responsive on deployments with millions of traces, using denormalized trace, span, and assessment analytics columns together with optional SQL daily rollups.

    A scheduled job maintains daily rollups automatically, running nightly by default. You can override the schedule or disable rollups through MLflow server configuration. Existing deployments upgrade automatically through a single database migration, and you can optionally prepopulate the new analytics columns before upgrading to reduce migration time on large datasets.

    Viewing data across very wide time ranges, such as a full year, still relies on unoptimized queries and can take longer to load.

Workspace-aware artifact serving for multi-tenant MLflow deployments
:   You can enable workspace-validated artifact serving in MLflow by combining the existing `--artifacts-only` and `--enable-workspaces` flags with a `--workspace-store-uri`. This requires no new flag or deployment mode.

    When enabled, the server validates every artifact request against workspace membership, so users can retrieve artifacts only from workspaces they belong to. The server denies artifact requests if the workspace store becomes unreachable, so an infrastructure outage cannot bypass tenant isolation.

    The MLflow Operator deploys this capability as a dedicated artifacts-only instance with its own Deployment, Service, and HTTPRoute, separate from the main tracking server, and automatically routes artifact traffic to it. This lets you scale artifact serving independently of experiment tracking and model registry operations while meeting compliance requirements for tenant data separation in shared MLflow infrastructure.

    Workspace-aware artifact serving is disabled by default. Deployments that do not enable workspaces continue to work exactly as before, with no configuration changes required.

Constant-memory, streaming artifact serving for MLflow
:   MLflow streams experiment and trace artifacts instead of buffering them in server memory, so tracking server memory use no longer scales with artifact size. Uploads write to a temporary file that becomes visible only after the transfer completes, so concurrent readers cannot access partial or corrupted artifacts during an upload. Trace artifacts use the same streaming and atomic-write behavior as run artifacts.

    For Amazon S3, Microsoft Azure Blob Storage, and Google Cloud Storage artifact backends, the MLflow tracking server can generate presigned URLs so the Python client and the MLflow UI transfer artifacts directly to and from object storage instead of routing through the tracking server. The client and UI detect this capability automatically, so you do not need to set any environment variables.

    Note:

    Because presigned transfers go directly to object storage, the cloud provider's Identity and Access Management (IAM) policy enforces authorization for these transfers instead of the tracking server's Kubernetes role-based access control.

    Filesystem-backed deployments and object storage configurations that do not use presigned URLs continue to work without any configuration changes.

### Models-as-a-Service

Models-as-a-Service includes the following new features and enhancements in OpenShift AI 3.6.

**Models-as-a-Service guardrails enforcement**
:   Models-as-a-Service (MaaS) guardrails enforcement is now generally available as a feature in OpenShift AI 3.6. Organizations can configure MaaS to enforce content safety and security policies directly at the inference gateway, blocking unsafe prompts before model processing and validating responses before client release. Integrated guardrails execute checks at the MaaS gateway, ensuring consistent, auditable protection across all inference traffic without requiring code changes.

    Key capabilities include:

    * **Bidirectional enforcement:** As a cluster administrator, you can execute safety checks on both input prompts (before model inference) and output responses (before client release), protecting models from adversarial attacks and blocking toxic or dangerous content generated by models.
    * **Multi-scope policy layering:** As a cluster administrator, you can attach guardrails at the tenant level for organization-wide compliance policies or at the subscription level for team-specific requirements. When both scopes are configured, all checks must pass for requests to succeed, ensuring that organization-wide policies cannot be bypassed.
    * **NeMo Guardrails integration:** As a cluster administrator, you can leverage NeMo Guardrails detectors supporting PII detection, prompt injection detection, jailbreak prevention, toxicity filtering, bias detection, and custom validation logic through the /v1/checks API.
    * **Fail-closed enforcement:** If guardrails evaluation fails, times out, or the NeMo endpoint is unreachable, requests are rejected rather than bypassed, ensuring that safety policies are not silently skipped.
    * **Transparent integration:** As a data scientist or developer, you can access models through the same MaaS API endpoints with guardrails enforcement automatically applied based on your tenant and subscription membership, without changes to application code or SDKs.

    This feature enables organizations to integrate MaaS guardrails into existing compliance and safety workflows while maintaining centralized policy enforcement across all AI applications.

    For more information about configuring guardrails, see *Protect AI applications with MaaS guardrails* in the *Securing OpenShift AI* guide.

**External model egress via inference gateway**
:   This feature is now generally available. You now route model inference requests to external model providers through the Models-as-a-Service inference gateway. This feature enables you to apply MaaS governance policies, token tracking, and rate limiting to third-party LLM services such as OpenAI, Anthropic, or other external providers.

    Key capabilities include:

    * **External model configuration:** As a cluster administrator, you can define external LLM provider configurations using the ExternalModel custom resource, specifying the provider endpoint, authentication method, and model identifiers.
    * **Unified governance:** As a cluster administrator, you can apply the same subscription-based access controls, authorization policies, and token quotas to external models as you do for models served within the cluster.
    * **Centralized usage tracking:** As a cluster administrator, you can monitor token consumption and request metrics for external models alongside internally-served models in the observability dashboard, providing a unified view of LLM usage across your organization.
    * **Consistent API interface:** As a user, you access external models through the same OpenAI-compatible API endpoints and authentication methods as internally-served models, providing a seamless experience regardless of where models are hosted.

    External model egress enables organizations to maintain centralized governance and cost visibility when using external LLM providers while preserving flexibility for teams to leverage best-in-class models from multiple sources.

Known limitations for Models-as-a-Service guardrails
:   * Streaming inference is not supported when output guardrails are configured. Requests with `stream: true` are rejected when output guardrails are attached to the tenant or subscription.
    * Guardrails execution adds 50-500ms latency per check type depending on check complexity and content size.

**Loki-based showback for Models-as-a-Service is now generally available**
:   The Loki-based usage logs pipeline for Models-as-a-Service (MaaS) showback is now generally available. This log-based approach replaces the Technology Preview metrics-based dashboard and addresses high-cardinality performance issues with per-user tracking in Prometheus.

    The usage logs pipeline provides extended data retention on object storage to support monthly billing cycles and long-term cost attribution. The platform automatically handles log collection, storage, and querying without requiring manual Loki deployment or configuration.

    Both administrators and non-administrator users can access usage dashboards with server-side data isolation:

    * **Admin dashboards** provide subscription-level metrics with drill-down capabilities to analyze per-user consumption patterns.
    * **User-scoped dashboards** allow non-administrator users to view their own token consumption, request counts, and model usage.

    The legacy metrics-based showback dashboard is now opt-in only. After upgrading from Red Hat OpenShift AI 3.5 to 3.6, the operator removes the metrics-based dashboard unless explicitly re-enabled.

    For more information about configuring and using the usage logs pipeline, see *Monitor Models-as-a-Service usage with Loki-based showback dashboards* in the *Configuring and managing OpenShift AI* guide.

### Observability

Observability in Red Hat OpenShift AI 3.6 includes the following new features and enhancements.

Red Hat OpenShift AI Monitoring Stack
:   The centralized platform observability stack, including metrics, traces, and built-in alerts, is now generally available. This dedicated, pre-configured observability stack for OpenShift AI allows cluster administrators to perform the following actions:

    * View platform metrics (Prometheus) and distributed traces (Tempo) for OpenShift AI components and workloads.
    * Manage a set of built-in alerts (Alertmanager) that cover critical component health and performance issues.
    * Export platform and workload metrics and traces to external third-party observability tools by editing the DataScienceClusterInitialization (DSCI) custom resource.

    To use this feature, install the Cluster Observability Operator, Red Hat build of OpenTelemetry, and Tempo Operator, and then configure monitoring in the DSCI custom resource. For more information, see Managing observability.

### Model serving

Model serving includes the following new features and enhancements in OpenShift AI 3.6.

Shared persistent storage for model-cache weights
:   You can configure a namespace-scoped model cache to store imported model weights on a persistent volume claim (PVC) that serving workloads share. This avoids downloading and storing a separate copy of the model weights on each node. To use shared storage, set the `pvcRef` field in the `LocalModelNamespaceCache` resource. The PVC must be in the same namespace, support `ReadWriteMany`, and provide enough capacity for the model weights. Shared storage is an alternative to configuring node groups for the cache.

KServe client request audit logging — InferenceService
:   You can now enable audit logging for `InferenceService` workloads that are exposed through OpenShift Routes. Platform engineers can record which client accessed which model, when, and with which request method and path, as structured JSON records. This capability supports compliance requirements in regulated industries such as public sector, banking, insurance, and healthcare.

### Serving Orchestration

Serving Orchestration includes the following new features and enhancements in OpenShift AI 3.6.

ClusterServingRuntime support for simplified model deployment
:   OpenShift AI now includes cluster-scoped ClusterServingRuntime (CSR) resources as the default mechanism for delivering platform-managed model serving runtimes. Eleven default CSRs are installed at cluster scope, covering vLLM (CUDA, ROCm, Gaudi, CPU, and Spyre variants), MLServer, MLServer CUDA, and OpenVINO Model Server.

    You can now deploy models via the Kubernetes API (`kubectl apply`) by referencing a CSR directly in your InferenceService manifest — no Dashboard interaction or per-namespace ServingRuntime setup required. This enables CLI and GitOps-based model deployment workflows that were previously only possible through the Dashboard.

    When you deploy a model through the OpenShift AI dashboard, the CSR spec is automatically copied into a namespace-scoped ServingRuntime as a frozen snapshot, ensuring that CSR updates do not affect existing deployments. Both CSR-based and existing Template-based runtimes coexist — no migration is required.

### TLS

TLS includes the following new features and enhancements in OpenShift AI 3.6.

Central TLS profile consistency
:   Supported OpenShift AI 3.6 components inherit TLS settings from the cluster-wide TLS security profile configured on your OpenShift cluster. If the profile is invalid or a component cannot read it, the component stops and restarts until you correct the configuration or the required permissions. This behavior prevents the components from serving traffic with unverified TLS settings, but it can resemble a crash loop.

    The **Old** profile permits older cipher suites by design. Components negotiate HTTP/2 automatically when the selected TLS settings allow it, and fall back to HTTP/1.1 when they do not. Compatible components can use ML-KEM post-quantum key exchange, but support is best effort and not guaranteed.

### Workbench images

The following workbench images are introduced as new features in OpenShift AI 3.6.

#### GitHub Copilot support in code-server workbenches

Red Hat OpenShift AI 3.6 introduces GitHub Copilot support in code-server workbench images. Code-server workbenches have been upgraded to v4.122.1 with Visual Studio Code 1.122.1, enabling compatibility with GitHub Copilot extensions.

Users can optionally install GitHub Copilot and GitHub Copilot Chat extensions under their own GitHub subscription using the included bring-your-own (BYO) installation script. The implementation supports both connected and air-gapped environments:

* **Connected environments** - The BYO script automatically downloads GitHub Copilot extensions from the Visual Studio Marketplace.
* **Disconnected environments** - The BYO script supports offline installation using pre-downloaded VSIX files.

GitHub Copilot uses Device Code Flow for authentication, which works reliably in Red Hat OpenShift AI's Kubeflow OAuth proxy environment where traditional OAuth redirect flows fail.

**Prerequisites:**

* Active GitHub Copilot subscription (Individual, Business, or Enterprise)
* Network egress to GitHub API endpoints (`api.github.com`, `copilot-proxy.githubusercontent.com`) for AI completion features
* Code-server workbench v4.122.1 or later

For installation instructions, see *Use AI coding assistance in code-server workbenches* in the Creating a workbench guide.

**Additional code-server improvements:**

* JavaScript debugger extension upgraded to v1.117.0 with integrated browser debugging support
* Updated build system with multi-architecture hermetic build support for `ppc64le` and `s390x`

#### Multi-architecture workbench image support

Red Hat OpenShift AI workbench images now support both x86\_64 and ARM64 (aarch64) architectures, enabling you to run workbenches on ARM-based platforms such as AWS Graviton and NVIDIA Grace Hopper. Supported workbench images include Jupyter minimal, Jupyter data science, code-server, and CUDA-enabled variants. The new Jupyter CPU universal and Code Server CPU minimal images support x86\_64, aarch64, ppc64le, and s390x. When you create a workbench, the platform automatically selects the appropriate architecture based on your cluster's node architecture. For custom workbench images, you can import multi-architecture container images and verify the architecture using `skopeo inspect` or `podman manifest inspect`. This support expands deployment options and enables cost-effective ARM instances for machine learning workloads.

For information about which workbench images support ARM64 architecture and platform-specific considerations, see the multi-architecture workbench support section in the *Working with connected applications* guide.

#### New minimal workbench images

OpenShift AI 3.6 introduces two new CPU-based minimal workbench images designed for flexibility and customization:

* **Jupyter CPU universal**: A dual-mode image that serves as both an interactive JupyterLab workbench and an Elyra pipeline runtime. This image includes JupyterLab, Elyra, Kale (Technology Preview), and the full JupyterLab extension set, but contains no data science framework libraries, allowing you to install only the packages your project requires. The Kale extension is disabled by default; you must enable it before use.
* **Code Server CPU**: A minimal code-server-based development environment with Python 3.12, terminal tooling, and no data science packages. This image provides a familiar code editor interface for users who prefer code-server over Jupyter notebooks.

Both images support all four CPU architectures: x86\_64, aarch64, ppc64le, and s390x.

These minimal images use the AIPCC CPU base image and follow hermetic build practices with digest-pinned dependencies. You can customize them at runtime by installing packages with `pip`, or build custom images from these minimal bases for persistent, team-wide standardization.

#### Disconnected environment support

The new minimal workbench images are available for disconnected Red Hat OpenShift AI installations. The images are included in the `rhoai-disconnected-images.yaml` catalog with digest-pinned references for mirroring.

For runtime package customization in disconnected environments, configure a PyPI mirror accessible from your cluster. For build-time customization, mirror the minimal base images to your internal image registry.

Known issues
------------

Understand how newly identified and previously known issues might affect your use of Red Hat OpenShift AI, and how to work around them.

### AI Gateway

AI Gateway has the following known issues in Red Hat OpenShift AI 3.6.

MCP gateway controller can restart repeatedly because it runs out of memory
:   The MCP gateway controller in Red Hat Connectivity Link (RHCL) 1.5 can run out of memory and restart repeatedly on Red Hat OpenShift AI 3.6 clusters. As a consequence, the controller does not reconcile `MCPGatewayExtension` resources in time while it restarts or recovers, and operations that create or update gateway configuration for MCP servers can be delayed or time out. These operations complete after the controller recovers.

    No known workaround exists.

Restricted NetworkPolicy gateway peer admits only the MCPGatewayExtension namespace, not the Gateway data plane
:   MCP gateway tool calls return HTTP 504 when the gateway data plane runs in a separate namespace:: In Red Hat OpenShift AI 3.6, the Lifecycle Operator generates a restrictive ingress network policy for each Model Context Protocol (MCP) server it manages. For a server that uses the Kuadrant gateway provider, the default gateway peer in this policy selects only the namespace of the `MCPGatewayExtension` resource, where the broker runs. As a consequence, when the gateway data-plane pods run in a different namespace, tool calls through the gateway return an HTTP 504 error. Server registration and tool discovery still succeed.

    **Workaround:**To work around this problem, set explicit `spec.network.ingressFrom` peers on the `MCPServer` resource. The explicit list replaces the generated peers, so include the Lifecycle Operator, the broker, the gateway data-plane pods, and every client that needs direct access. As a result, the gateway can reach the server and tool calls succeed.

### AI Hub

AI Hub has the following known issues in Red Hat OpenShift AI 3.6.

Upgrading from 3.5 to 3.6 can reset the AI Hub management state to Removed
:   During an upgrade from Red Hat OpenShift AI 3.5.x to 3.6, Operator Lifecycle Manager (OLM) briefly serves the `DataScienceCluster` custom resource definition with `v3` as the storage version and the conversion strategy set to `None`. If the 3.5 Operator writes to the `DataScienceCluster` resource during this interval, the write is stored in the v3 format without structural conversion, and the v2 field paths are pruned instead of mapped to their v3 equivalents. As a consequence, `spec.components.modelregistry.managementState` is not mapped to `spec.components.aiHub.managementState`, and the AI Hub management state is absent after the upgrade. An empty management state is interpreted as `Removed`, so the Operator disables and removes AI Hub even though it was set to `Managed` before the upgrade. The Dashboard (`spec.components.dashboard.standard.managementState`) and Feature Store (`spec.components.data.featureStore.managementState`) components can be lost in the same way. Restoring the conversion webhook does not recover the pruned configuration.
:   **Workaround:** Before you start the upgrade, scale the Red Hat OpenShift AI Operator deployment down to 0 replicas, and then approve the OLM upgrade to 3.6. The 3.6 Operator pods are scaled back up and the Operator upgrades normally. As a result, the `DataScienceCluster` resource converts to v3 with the AI Hub management state preserved. For more information, see [After upgrade from Red Hat OpenShift AI 3.5 to 3.6, Managed state for AIHub, Dashboard and Feature Store is lost in DataScienceCluster (Red Hat Knowledgebase)](https://access.redhat.com/solutions/7150032).

Editing an MCP deployment in the dashboard removes its gateway registration
:   In Red Hat OpenShift AI 3.6, the dashboard reads and saves Model Context Protocol (MCP) server deployments through the `v1alpha1` API, which does not include the `spec.gateway` field. As a consequence, when you edit a gateway-registered server in the dashboard, including a change as small as the deployment name, the save removes `spec.gateway` and the server loses its gateway registration. A `gateway` key entered in the deployment YAML in the dashboard is ignored.
:   **Workaround:** Manage gateway-registered MCP servers with the OpenShift CLI (`oc`) instead of the dashboard. Edit the `MCPServer` resource through the `mcp.x-k8s.io/v1beta1` API. As a result, `spec.gateway` is preserved and the server stays registered with the gateway.

### AI Safety

AI Safety has the following known issues in OpenShift AI 3.6.

All MLflow job submissions fail after EvalHub upgrade
:   After upgrading from Red Hat OpenShift AI 3.5 to 3.6, EvalHub ignores `MLFLOW_INSECURE_SKIP_VERIFY`, and the generated MLflow CA bundle does not include the cluster default self-signed ingress CA. As a consequence, EvalHub evaluation job submissions that use the external MLflow route fail with `HTTP 400` and an `x509: certificate signed by unknown authority` error, even though the EvalHub custom resource reports `Ready`.

    To work around this problem:

    1. Create a `ConfigMap` in the EvalHub namespace that contains the ingress CA from `ca-bundle.crt` in `openshift-config-managed/default-ingress-cert`.
    2. Reference this `ConfigMap` in the EvalHub custom resource `spec.mlflow.tls.caBundle` field.
    3. Restart the EvalHub pods.

    As a result, EvalHub can verify the MLflow route certificate and successfully submit evaluation jobs that use MLflow.

The `ifeval` benchmark fails when loading its dataset in EvalHub
:   The `datasets` Python library in the LMES job image does not support the `Json` feature type declared in the Hugging Face `google/IFEval` dataset metadata. As a consequence, the `ifeval` benchmark fails with the error `Feature type 'Json' not found`, and the evaluation job results in the partially failed state.

    To work around this problem, run `ifeval` in offline mode with a pre-staged copy of the dataset that does not use the `Json` feature type, or use the alternative `leaderboard_ifeval` benchmark, which uses a different dataset.

EvalHub evaluations fail for benchmarks that require custom dataset loading code
:   EvalHub evaluations fail for benchmarks that require custom dataset loading code The EvalHub `lm_evaluation_harness` adapter does not support `trust_remote_code=True` when loading Hugging Face datasets that require custom code. As a consequence, evaluations that use affected `ACLUE`, `CMMLU`, `Pile`, and `SCROLLS` benchmarks fail during dataset loading.

    No workaround is currently available.

EvalHub risk assessment jobs cannot reach the Data Science Pipelines API
:   For risk assessment jobs that use `provider_id: garak-kfp`, the job fails with `401 Unauthorized` or `ConnectTimeoutError` before scanning starts, and no workflow is created. This is because, on a default installation, no API server port is reachable from the job pod. Port 8443 requires a token that the job cannot send, and the Data Science Pipelines Network Policy drops the job's connection to port 8888.

    **Workaround**:

    1. Set the API server port to 8888 in kfp\_config.endpoint:

       ```
       "kfp_config": {
         "endpoint": "https://ds-pipeline-dspa.<namespace>.svc.cluster.local:8888",
         "namespace": "<namespace>"
       }
       ```
    2. Apply a NetworkPolicy that admits job pods to port 8888. Adjust the namespace if EvalHub is not installed in `evalhub`:

       ```
       $ oc apply -f - <<'EOF'
       apiVersion: networking.k8s.io/v1
       kind: NetworkPolicy
       metadata:
         name: allow-evalhub-jobs-to-dspa-apiserver
         namespace: evalhub
       spec:
         podSelector:
           matchLabels:
             app: ds-pipeline-dspa
             component: data-science-pipelines
         policyTypes: [Ingress]
         ingress:
         - from:
           - podSelector:
               matchLabels:
                 app: evalhub
                 component: evaluation-job
           ports:
           - protocol: TCP
             port: 8888
       EOF
       ```
    3. Resubmit the job. `oc get workflows -n evalhub` shows a new workflow.

    Note:

    * Use port 8888 only with this NetworkPolicy. On its own, port 8888 is blocked.
    * Do not disable `apiServer.enableOauth`. That disables authentication for the whole namespace.
    * Review this workaround after each upgrade, because the permanent fix changes the endpoint and authentication method.

### AutoRAG

AutoRAG has the following known issues for OpenShift AI 3.6.

Local file uploads fail with affected NetApp ONTAP S3 endpoints in AutoRAG and AutoML
:   When you use an S3-compatible data connection to an affected NetApp ONTAP S3 endpoint, uploading a local file in AutoRAG or AutoML can fail with a `400 InvalidArgument` error. Files that already exist in the same S3 bucket can still be selected.
:   **Workaround:** Set `AWS_S3_DISABLE_UPLOAD_CHECKSUM_TRAILERS=true` on the data connection Secret. If `AWS_S3_UPLOAD_CHECKSUM_ALGORITHM` is set, remove it first because the two settings cannot be combined. This setting is required for endpoints that reject optional streaming checksum trailers; it is not enabled by default in OpenShift AI 3.6.

### Distributed inference with llm-d

Distributed inference with llm-d has the following known issues in OpenShift AI 3.6.

llm-d: OCP Gateway API istiod (OSSM 1.30.4) crashes with 'concurrent map writes' in mergeHTTPRoutes; new LLMInferenceServices stay HTTPRoutesNotReady
:   The `istiod-openshift-gateway` crashes with fatal error: concurrent map writes in `mergeHTTPRoutes` (route\_collections.go:870) and goes into a crash loop. It happens on a gateway where the oldest HTTPRoute has no InferencePool backend and two or more newer routes do, while routes are being created or updated. A MaaS gateway has that shape once it serves more than one model, because maas-api-route is created first. LLMInferenceServices created while istiod is down stay in HTTPRoutesNotReady state.

    **Workaround:** No workaround is currently available.

Red Hat Connectivity Link caches missing dependencies and does not enforce authentication or rate limiting
:   If the Red Hat Connectivity Link (RHCL) operator starts before its dependencies are installed, the operator records a `MissingDependency` state at startup, skips registering its authentication and rate limiting controllers, and never re-evaluates its dependencies. The missing dependency can be the Authorino or Limitador custom resource definitions (CRDs), or the Gateway API provider, such as the Istio or Envoy Gateway implementation. The `MissingDependency` message names the dependency that was missing when the operator started. This issue is confirmed on Red Hat OpenShift AI 3.6.0 with Red Hat Connectivity Link 1.4.3 and 1.5.0.

    This ordering is common on a fresh installation, because the required operators can be installed after you create the `Kuadrant` custom resource. In Red Hat OpenShift AI 3.6, the `DataScienceCluster` installs Red Hat OpenShift Service Mesh 3 and the Limitador operator during its reconcile. Installing the missing dependencies, or creating a `GatewayClass` and `Gateway` that reach `Accepted` and `Programmed` status, after the operator has started does not clear the condition.

    As a result, the `Kuadrant` custom resource reports `Ready=False` with reason `MissingDependency`, even though the dependencies are installed and running. The `AuthPolicy`, `RateLimitPolicy`, and `TokenRateLimitPolicy` resources that are generated for the gateway and for each `LLMInferenceService` report `Accepted=False` and are never enforced. Authentication is enabled by default for `LLMInferenceService` resources, so inference endpoints are served without authentication or rate limiting: requests that contain no API key or an invalid API key return HTTP 200 instead of HTTP 401 or HTTP 403.

    This condition fails open. The custom resources appear to be created, but governance is not applied, and there is no automatic recovery. The operator checks its dependencies only at startup, so the condition never clears on its own. You must restart the RHCL operator after its dependencies are installed.
:   **Workaround:** after the dependent operators are installed, restart the RHCL operator pod in the namespace where the operator is installed:

    ```
    $ oc delete pod -n <RHCL_OPERATOR_NAMESPACE> -l app=kuadrant,control-plane=controller-manager
    ```

    Use `kuadrant-system` if the operator was installed to a specific namespace, or `openshift-operators` if it was installed cluster-wide.

    Alternately, restart the operator deployment directly:

    ```
    $ oc rollout restart deployment/kuadrant-operator-controller-manager -n <RHCL_OPERATOR_NAMESPACE>
    ```

    Select the pod by using both the `app` and `control-plane` labels. In Red Hat Connectivity Link 1.5, the Limitador operator runs in the same namespace as the RHCL operator and also carries the `control-plane=controller-manager` label, so a selector without `app=kuadrant` restarts the Limitador operator as well.

    After the pod restarts, verify that the `Kuadrant` custom resource is ready and that the policies are enforced:

    ```
    $ oc get kuadrant kuadrant -n kuadrant-system \
      -o jsonpath='{.status.conditions[?(@.type=="Ready")].status}'
    $ oc get authpolicy,ratelimitpolicy,tokenratelimitpolicy -A \
      -o jsonpath='{range .items[*]}{.metadata.name}{"\t"}{.status.conditions[?(@.type=="Enforced")].status}{"\n"}{end}'
    ```

    The expected output is `True` for the `Kuadrant` custom resource and `Enforced=True` for each policy. In Red Hat OpenShift AI 3.6.0 with Red Hat Connectivity Link 1.4.3, the `Kuadrant` custom resource reported `Ready=True` about 30 seconds after the new pod came up. Model endpoints then return HTTP 401 for requests that contain no API key and HTTP 403 for requests that contain an invalid API key.

    You can also wait for the condition instead of polling:

    ```
    $ oc wait kuadrant/kuadrant -n kuadrant-system --for=condition=Ready --timeout=120s
    ```

    Note:

    If you install Red Hat OpenShift AI with your own automation, detect the `MissingDependency` reason after the `Gateway` reports `Programmed` status and restart the RHCL operator pod. The operator does not re-evaluate its dependencies after startup, so installation automation must work around this condition.

### Lifecycle Operator

Lifecycle Operator in Red Hat OpenShift AI 3.6 has the following known issues.

MCP gateway tool calls return HTTP 504 when the gateway data plane runs in a separate namespace
:   In Red Hat OpenShift AI 3.6, the Lifecycle Operator generates a restrictive ingress network policy for each Model Context Protocol (MCP) server it manages. For a server that uses the Kuadrant gateway provider, the default gateway peer in this policy selects only the namespace of the `MCPGatewayExtension` resource, where the broker runs. As a consequence, when the gateway data-plane pods run in a different namespace, tool calls through the gateway return an HTTP 504 error. Server registration and tool discovery still succeed.
:   **Workaround:** Set explicit `spec.network.ingressFrom` peers on the `MCPServer` resource. The explicit list replaces the generated peers, so include the Lifecycle Operator, the broker, the gateway data-plane pods, and every client that needs direct access. As a result, the gateway can reach the server and tool calls succeed.

### Models-as-a-Service

Models as a Service (MaaS) has the following known issues in OpenShift AI 3.6.

Red Hat Connectivity Link caches missing dependencies and does not enforce authentication or rate limiting
:   If the Red Hat Connectivity Link (RHCL) operator starts before its dependencies are installed, the operator records a `MissingDependency` state at startup, skips registering its authentication and rate limiting controllers, and never re-evaluates its dependencies. The missing dependency can be the Authorino or Limitador custom resource definitions (CRDs), or the Gateway API provider, such as the Istio or Envoy Gateway implementation. The `MissingDependency` message names the dependency that was missing when the operator started. This issue is confirmed on Red Hat OpenShift AI 3.6.0 with Red Hat Connectivity Link 1.4.3 and 1.5.0.

    This ordering is common on a fresh installation, because the required operators can be installed after you create the `Kuadrant` custom resource. In Red Hat OpenShift AI 3.6, the `DataScienceCluster` installs Red Hat OpenShift Service Mesh 3 and the Limitador operator during its reconcile, which can occur after you install the RHCL operator and create the `Kuadrant` custom resource. Installing the missing dependencies, or creating a `GatewayClass` and `Gateway` that reach `Accepted` and `Programmed` status, after the operator has started does not clear the condition.

    As a result, the `Kuadrant` custom resource reports `Ready=False` with reason `MissingDependency`, even though the dependencies are installed and running. The `AuthPolicy`, `RateLimitPolicy`, and `TokenRateLimitPolicy` resources that are generated for the gateway and for each `LLMInferenceService` report `Accepted=False` and are never enforced. The `MaaSSubscription` and `MaaSAuthPolicy` resources report a `Degraded` status because the policies that they create are not accepted or enforced. Model endpoints that are published through Models as a Service are therefore served without authentication or rate limiting: requests that contain no API key or an invalid API key return HTTP 200 instead of HTTP 401 or HTTP 403.

    This condition fails open. The custom resources appear to be created, but governance is not applied, and there is no automatic recovery. The operator checks its dependencies only at startup, so the condition never clears on its own. You must restart the RHCL operator after its dependencies are installed.
:   **Workaround:** after the dependent operators are installed, restart the RHCL operator pod in the namespace where the operator is installed:

    ```
    $ oc delete pod -n <RHCL_OPERATOR_NAMESPACE> -l app=kuadrant,control-plane=controller-manager
    ```

    Use `kuadrant-system` if the operator was installed to a specific namespace, or `openshift-operators` if it was installed cluster-wide.

    Alternately, restart the operator deployment directly:

    ```
    $ oc rollout restart deployment/kuadrant-operator-controller-manager -n <RHCL_OPERATOR_NAMESPACE>
    ```

    Select the pod by using both the `app` and `control-plane` labels. In Red Hat Connectivity Link 1.5, the Limitador operator runs in the same namespace as the RHCL operator and also carries the `control-plane=controller-manager` label, so a selector without `app=kuadrant` restarts the Limitador operator as well.

    After the pod restarts, verify that the `Kuadrant` custom resource is ready and that the policies are enforced:

    ```
    $ oc get kuadrant kuadrant -n kuadrant-system \
      -o jsonpath='{.status.conditions[?(@.type=="Ready")].status}'
    $ oc get authpolicy,ratelimitpolicy,tokenratelimitpolicy -A \
      -o jsonpath='{range .items[*]}{.metadata.name}{"\t"}{.status.conditions[?(@.type=="Enforced")].status}{"\n"}{end}'
    ```

    The expected output is `True` for the `Kuadrant` custom resource and `Enforced=True` for each policy. In Red Hat OpenShift AI 3.6.0 with Red Hat Connectivity Link 1.4.3, the `Kuadrant` custom resource reported `Ready=True` about 30 seconds after the new pod came up, and the full Models-as-a-Service flow passed, including API key creation, HTTP 401 on missing and invalid keys, and rate limiting. Model endpoints then return HTTP 401 for requests that contain no API key and HTTP 403 for requests that contain an invalid API key.

    You can also wait for the condition instead of polling:

    ```
    $ oc wait kuadrant/kuadrant -n kuadrant-system --for=condition=Ready --timeout=120s
    ```

    Note:

    If you install Red Hat OpenShift AI with your own automation, detect the `MissingDependency` reason after the `Gateway` reports `Programmed` status and restart the RHCL operator pod. The operator does not re-evaluate its dependencies after startup, so installation automation must work around this condition.

Token rate limits are not enforced for the `/v1/messages` and `/v1/responses` endpoints
:   Models-as-a-Service (MaaS) enforces `TokenRateLimitPolicy` token limits only for inference requests that use the OpenAI Chat Completions format at `/v1/chat/completions`. Requests to `/v1/messages` (Anthropic Messages API) and `/v1/responses` (OpenAI Responses API) are not subject to token rate limits, even when a token rate limit policy applies to the subscription.

    Limitador counts token consumption for MaaS from the `usage.total_tokens` field in the response body. Anthropic Messages and OpenAI Responses report usage as `input_tokens` and `output_tokens` without a `total_tokens` field, so the gateway cannot extract a token count, the Limitador counters are not incremented, and no token limit exceeded response is returned. Clients that use `/v1/messages`, such as Claude Code, or `/v1/responses`, such as Codex, can consume model capacity without consuming subscription token quota.

    Authentication, subscription validation, and authorization policies are not affected. Requests without a valid API key, or for a model that the subscription and authorization policy do not grant, are still rejected.
:   **Workaround:** route the workload through `/v1/chat/completions`, which is metered, or use provider-level rate limits when the workload must use the `/v1/messages` or `/v1/responses` format. Monitor usage for these endpoints through your observability tooling instead of the subscription token counters.

All ExternalModel requests fail with 401 or 403 errors when an AIGuardrail is attached to the tenant
:   When any `AIGuardrail` is attached to a MaaS scope, on an `AITenant`, `MaaSTenantConfig`, or `MaaSSubscription` resource, requests to `ExternalModel` resources fail, regardless of provider, independent of whether guardrails detect or mask content before forwarding the request.

    Clean requests to OpenAI `ExternalModel` resources receive a `401` error because the request reaches the `ExternalModel` without the required `Authorization` header. Both clean and flagged requests to Anthropic `ExternalModel` resources receive a `403` error because API translation from `/v1/chat/completions` to `/v1/messages` runs before guardrails, forwarding an unsupported request body format to guardrails. Affected `ExternalModel` resources continue to report `Ready`.

    Internal models, such as `LLMInferenceService` resources, are unaffected. This issue is limited to `ExternalModel` resources.

    **Workaround:** To work around this problem, do not attach an `AIGuardrail` to any MaaS scope (`AITenant`, `MaaSTenantConfig`, or `MaaSSubscription`) in a tenant that also serves `ExternalModel` resources.

ExternalProvider resources that use GCP OAuth2 or AWS SigV4 authentication fail to reconcile
:   In Red Hat OpenShift AI 3.6, `ai-gateway-controller` accepts only `apikey` and `bearer_token` as credential types when reconciling `ExternalProvider` resources. As a consequence, `ExternalProvider` resources configured with GCP OAuth2 (`oauth2`) or AWS SigV4 (`sigv4`) authentication, which worked in Red Hat OpenShift AI 3.5, fail reconciliation, even though the custom resource definition still accepts these values. `ExternalModel` resources that depend on an affected `ExternalProvider` do not work.

    No known workaround exists. If your workflow requires GCP OAuth2 or AWS SigV4 authentication, remain on Red Hat OpenShift AI 3.5. For AWS Bedrock access, Bedrock Mantle (`bedrock-openai`) with `apikey` authentication works as an alternative path.

Long-running requests are cut off after about 45 to 50 seconds with Red Hat Connectivity Link 1.5.0
:   In Red Hat OpenShift AI 3.6, the `maas-telemetry` `TelemetryPolicy` is enabled by default. On Red Hat Connectivity Link 1.5.0, the kuadrant-operator renders the `TelemetryPolicy` metric labels in an unstable order, so the gateway wasm `EnvoyFilter` is rewritten every few seconds with the same entries reordered. Each rewrite drains the gateway listener, and Envoy closes connections that are still open after its 45-second drain time. Requests that are open for more than about 45 to 50 seconds are cut off: non-streamed requests return a truncated response with no error, and streamed responses end without a `[DONE]` marker. The churn can also restart the gateway pod in a loop. Endpoints for both internal models and external models are affected.

    The fix is included in Red Hat Connectivity Link 1.5.1. This issue is limited to Red Hat OpenShift AI 3.6. In Red Hat OpenShift AI 3.5, tenant telemetry is opt-in, and long-running streams complete.
:   **Workaround:** upgrade to Red Hat Connectivity Link 1.5.1 or later (channel `stable-1.5`).

### Model serving

Model serving has the following known issues in OpenShift AI 3.6.

vLLM-Omni is not supported in FIPS-enabled environments
:   vLLM-Omni fails FIPS validation and is not supported on FIPS-enabled hosts or clusters.

Qwen3-TTS models can return overly long audio for single-word prompts
:   When a request sends a prompt that contains only one word, such as `Hello`, the `Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice` model can return audio that is longer than expected and that contains trailing white noise. In testing, the response contained about 10 seconds of additional audio compared with a multi-word prompt. The behavior also occurs with the upstream Qwen3-TTS implementation and is not specific to vLLM-Omni.
:   **Workaround:** use a prompt that contains more than one word. If a single-word prompt cannot be avoided, add a period after the word, for example `Hello.`

Technology Preview features
---------------------------

Red Hat OpenShift AI 3.6 includes the following Technology Preview features. Technology Preview features are not supported with Red Hat production service level agreements (SLAs) and might not be functionally complete.

### Agent Ops

Agent Ops includes the following Technology Preview features in Red Hat OpenShift AI 3.6.

OpenShell for AI agent workloads (Technology Preview)
:   OpenShift AI 3.6 introduces OpenShell as a Technology Preview. OpenShell provides isolated execution environments ("sandboxes") for AI agents, with administrator controls over how an agent accesses models, tools, services, and other resources. In this release, OpenShell is delivered as a standalone, Helm-based deployment: an install script deploys the OpenShell gateway and its standalone admin dashboard separately from the OpenShift AI Operator and dashboard. The documentation covers installing and preparing the environment and configuring access and model connections for administrators, and running an agent in a sandbox and verifying its response for developers. This Technology Preview is the downstream, Red Hat-built delivery for OpenShift AI 3.6 and is distinct from experimental upstream OpenShell configurations.

OpenShell deployment on OpenShift AI (Technology Preview)
:   OpenShell is available as a Technology Preview in Red Hat OpenShift AI 3.6. Administrators can deploy the OpenShell gateway and standalone dashboard on OpenShift by using Helm charts and an installation script.

    OpenShell provides isolated execution environments for AI agents, with gateway-mediated access controls, credential management, and workspace-based access management.

    The installation requires an existing Agent Sandbox installation and a configured OpenID Connect (OIDC) identity provider. OpenShell is not installed or managed by the OpenShift AI Operator, and its standalone dashboard is separate from the OpenShift AI dashboard.

OpenShell deployment with the Kubernetes compute driver (Technology Preview)
:   On OpenShift Container Platform, OpenShell uses the Kubernetes compute driver to provision sandboxes for agent workloads. The deployment uses one OpenShell gateway per namespace, with the standalone dashboard in the same namespace as its gateway. This deployment method is available as a Technology Preview.

    Platform administrators install the gateway and dashboard as separate Helm releases and configure authentication through a customer-managed OpenID Connect (OIDC) identity provider. They manage the deployment independently of the OpenShift AI Operator.

OpenShell installation on a restricted network (Technology Preview)
:   In Red Hat OpenShift AI 3.6, administrators can install OpenShell on a restricted network as a Technology Preview. Use the OpenShift AI image-mirroring workflow with the oc-mirror plugin v2. Check the mirroring inventory against the release-matched OpenShell image references and add any missing images. Keep the digest-pinned source references in the installer configuration and use `ImageDigestMirrorSet` resources to direct cluster image pulls to the mirror.

    The installation workstation must reach the OpenShift API and both configured Helm chart locations. If network policy blocks either approved upstream location, use Helm to mirror both release-matched charts to a reachable Open Container Initiative (OCI) registry. Use an approved Python package source or locally staged dependencies. The deployment also requires access to the configured OpenID Connect (OIDC) identity provider and a separately provisioned PostgreSQL database.

Standalone OpenShell administration dashboard (Technology Preview)
:   Administrators can use the standalone OpenShell dashboard to manage workspace membership and open a browser terminal for a running sandbox. Each gateway has its own dashboard in the same OpenShift namespace. Administrators open the dashboard at its own URL and sign in through the configured OpenID Connect (OIDC) identity provider. The dashboard is available as a Technology Preview in Red Hat OpenShift AI 3.6.

OpenShell RPM packages for RHEL 9 (Technology Preview)
:   OpenShell RPM packages are available as a Technology Preview for Red Hat Enterprise Linux 9 under Red Hat OpenShift AI and Red Hat AI Enterprise entitlements. Administrators can install the OpenShell CLI and gateway by using the system package manager, without extracting binaries from container images.

**Related information**  

* [Install and enable OpenShell](install-install_and_enable_openshell)
* [Install OpenShell on a restricted network](install-install_openshell_on_a_restricted_network)
* [Log in to the OpenShell dashboard as an administrator](install-log_in_to_the_openshell_dashboard_as_an_administrator)

### AI Core Platform

AI Core Platform includes the following Technology Preview features in Red Hat OpenShift AI 3.6.

Workload visibility in the dashboard (Technology Preview)
:   As a Technology Preview in OpenShift AI 3.6, the dashboard includes a new Workloads tab on the Infrastructure page (Observe & monitor > Infrastructure > Workloads) that provides workload visibility for data scientists. The Workloads tab displays workbenches, train jobs, Ray jobs, and inference services (KServe `InferenceService` and `LLMInferenceService`). It enriches them with Kueue scheduling information such as queue position, priority, admission status, and resource allocation when corresponding Kueue `Workload` resources are available in the namespace. Data scientists can monitor their workload status and resource allocation without requiring cluster-level permissions.

    Display of the Infrastructure page is controlled by the `spec.dashboardConfig.gpuaas` setting in the `OdhDashboardConfig` custom resource. The Admissions tab on the Infrastructure page is visible only to cluster administrators.

Gateway API ingress sharding for workbenches (Technology Preview)
:   Administrators can configure `GatewayConfig.spec.additionalIngresses[]` to expose workbenches through administrator-managed ingress shards. Each configured entry provisions a dedicated Gateway on the existing GatewayClass with an HTTPS listener on port 443, a provider Service, a labeled reencrypt OpenShift Route, and a per-ingress authentication stack. The default Gateway and existing default routes remain unchanged.

    The topology supports OpenShift `OcpRoute` mode, administrator-managed shard-domain hostnames, and independent browser authentication. Sharding assignment is namespace-scoped and requires annotating the namespace with `opendatahub.io/ingress-name` and the ingress name configured in the GatewayConfig. For administration and operations guidance, see the administration guide.

MIG allocation with DRA partitionable devices (Technology Preview)
:   Hardware profiles support NVIDIA Multi-Instance GPU (MIG) allocation through the Kubernetes Dynamic Resource Allocation (DRA) framework. The `HardwareProfile` custom resource includes a new `spec.dra.resourceClaimTemplateName` field that references an existing `ResourceClaimTemplate` in the namespace of the workload. Workloads can then request specialized hardware resources dynamically at run time instead of using a static node configuration.

    Administrators must manually create and manage the referenced `ResourceClaimTemplate` in each namespace that uses the profile. You can configure this feature only in YAML. The OpenShift AI dashboard does not support this feature in this release.

GPU allocation and utilization showback metrics with Kueue (Technology Preview)
:   Kueue workload management exposes GPU allocation and utilization metrics that you can use to attribute GPU costs to the teams that consume them, for showback and chargeback reporting. As a platform administrator, you can configure Kueue to track GPU allocation by using the built-in Kueue metrics, and actual GPU utilization by using NVIDIA Data Center GPU Manager (DCGM) telemetry through the GPU Operator.

    Kueue `CustomMetricLabels` support tenant attribution, so that you can associate metrics with specific namespaces or organizational units for multi-tenant showback. Prometheus exposes the metrics, and you can integrate them with observability dashboards for resource accountability and cost allocation.

**Related information**  

* [Example cluster configuration and workload for Kueue GPU showback (Red Hat Knowledgebase article 7150978)](https://access.redhat.com/articles/7150978)

### AI Hub

AI Hub in includes the following Technology Preview features Red Hat OpenShift AI 3.6.

Skill Registry for managing AI agent skills
:   The Skill Registry provides a central, governed location where you can register, discover, version, and download agent skills. You can manage skills by using the Python SDK, the command-line interface, or the REST API. The Skill Registry accepts skills from local uploads and from Git, OCI, and ZIP sources. It also provides lifecycle management, aliases, tags, and workspace-scoped access control.

### AI Safety

AI Safety includes the following technology preview features for OpenShift AI 3.6.

Benchmark collections in the Evaluations Dashboard
:   OpenShift AI dashboard now provides groups of benchmarks with tested metrics, thresholds, and weights that you can run against a model. These collections mean that you can choose from a group of benchmark pre-filtered to your needs, instead of choosing from several hundred options. You can create your own collections, set *per-benchmark* thresholds and relative weights, and supply your own test data from S3-compatible object storage. *Benchmark collections* lists the collections in your project. *Runs* lists evaluation runs and their results.

    This release supports evaluating models. Evaluating other asset types is not yet available.

EvalHub failure diagnostics for evaluation jobs
:   You can now view detailed failure information and execution logs for failed evaluation jobs directly in the OpenShift AI dashboard. Previously, failed jobs displayed only a `Failed` status without diagnostic details.

    From the Evaluation result page, you can inspect job-level failure messages, error origins (server, runtime, adapter, or SDK), failure categories, and inline execution logs without requiring cluster access. For multi-benchmark jobs, per-benchmark errors and warnings help you identify which benchmarks failed and why, including jobs in the partially failed state. You can also view individual pod logs for each benchmark and download log files.

OpenTelemetry execution traces for the EvalHub adapter framework
:   You can now view distributed traces for evaluation jobs run through the EvalHub Python SDK adapter framework. Previously, multi-hour evaluation jobs that consumed significant GPU resources provided no visibility into which pipeline phase, such as dataset loading, inference, scoring, or result logging, caused slowdowns or failures. With this update, you can use OpenTelemetry-compatible tools to inspect per-phase latency spans, such as `evalhub.evaluation.inference` or `evalhub.evaluation.dataset_load`, correlate GPU usage with specific execution phases, and quickly identify bottlenecks in long-running evaluation jobs.

Evaluation-domain metrics in EvalHub
:   EvalHub provides evaluation-domain metrics through Prometheus and OpenTelemetry as a Technology Preview. Previously, EvalHub emitted only basic HTTP-level metrics, which prevented you from monitoring evaluation workloads and identifying operational issues. With this release, you can track job lifecycles, queue depth, error rates, and benchmark durations to monitor system health and configure capacity alerts.

EvalHub controller exposes metrics and distributed traces for reconciliation observability
:   The EvalHub Kubernetes controller exposes OpenTelemetry and Prometheus metrics and OpenTelemetry distributed traces for its reconciliation loop. You can monitor controller health through metrics or Prometheus alerts that cover reconciliation error rates and latency thresholds. You can also trace individual reconciliation cycles to identify slow or failing phases.

### AutoRAG

AutoRAG in Red Hat OpenShift AI 3.6 includes the following technology preview features.

Graph-based retrieval in AutoRAG (Technology Preview)
:   Graph-based retrieval with Neo4j is available as a Technology Preview in AutoRAG. You can use relationships between entities extracted from your documents to expand the context retrieved for a retrieval-augmented generation (RAG) application.

AutoRAG starter kits for application deployment (Technology Preview)
:   AutoRAG can generate a starter kit from a completed optimization run. The kit contains a RAG agent service, its configuration, OpenShell deployment assets, a Makefile, and instructions. Application deployment with the starter kit is a Technology Preview capability; the dashboard does not provide a one-click deployment action.

### Data Registry API

Data Registry includes the following technology preview features in OpenShift 3.6.

Data Registry API for data asset registration and discovery
:   In OpenShift AI 3.6, the Data Registry API is available as a Technology Preview. You can register and manage metadata for structured data assets, such as tables and CSV or Parquet datasets, and unstructured document collections stored in S3-compatible storage. You can organize assets into collections, retrieve schema and location information, and search by metadata, descriptions, and tags. The API provides a subset of Iceberg REST Catalog endpoints, with extensions for non-Iceberg assets and document collections. Access is scoped to individual OpenShift projects and controlled through Kubernetes role-based access control (RBAC). The registry stores metadata and references to data; it does not ingest or copy the underlying data.

### Data Registry in the dashboard

Data Registry includes the following technology preview features in OpenShift 3.6.

Data asset registration and discovery in the dashboard
:   In OpenShift AI 3.6, you can register, browse, search, and filter data assets in the dashboard as a Technology Preview. Asset detail views display the information provided during registration, including descriptions, formats, locations, schemas, and labels. You can organize tabular and unstructured assets into collections, search across collections within the current project, and inspect asset metadata. Asset visibility and operations follow namespace-scoped access permissions, helping team members discover registered data without manually exchanging storage paths.

    Administrators enable the Data Registry backend through the DataScienceCluster custom resource. When registering an asset, you can reference an existing OpenShift AI connection or select an eligible Data Connect Hub connection when Data Connect Hub is enabled. Data Connect Hub remains a Developer Preview. The Data Registry stores metadata and connection references, not data content or credentials; it does not ingest, copy, or preview the underlying data. Cross-namespace search is not included in this preview.

### Distributed inference with llm-d

Distributed inference with llm-d in Red Hat OpenShift AI 3.6 includes the following technology preview features.

Multimodal-Aware Prefix Cache Routing in llm-d
:   Platform Operators running multimodal models can route requests containing shared images, audio, or video to pods that already hold the corresponding key-value (KV) cache entries. The scheduler factors multimodal content into its prefix cache affinity scoring alongside text, so repeated content avoids redundant encoding and prefill work.

Wide EP for llm-d on OpenShift + NVIDIA
:   Platform Operators can deploy large Mixture-of-Experts (MoE) models across multiple NVIDIA GPU nodes using wide expert parallelism (EP). Experts are distributed across GPUs spanning multiple nodes, so models that exceed single-node GPU memory can be served at production scale without hardware upgrades.

### Distributed workloads

Distributed workloads includes the following technology preview features in OpenShift AI 3.6.

MPI support for TrainJobs in Kubeflow Trainer v2 (Technology Preview)
:   As a Technology Preview in OpenShift AI 3.6, you can run Message Passing Interface (MPI) workloads in Distributed Workloads by using Kubeflow Trainer v2 (KFTv2). This feature enables multi-node distributed AI training and high-performance computing (HPC) workloads that require tightly coupled inter-process communication across nodes. KFTv2 provides a preconfigured `openmpi-cuda` ClusterTrainingRuntime with CUDA-aware OpenMPI and PyTorch support, which runs under OpenShift's default restricted Security Context Constraints (SCC) without requiring elevated privileges. Training jobs leverage Kueue gang scheduling to ensure synchronized, simultaneous pod startup across distributed nodes, utilizing CUDA-aware MPI for low-latency inter-node communication alongside NCCL for intra-node GPU acceleration.

**Related concepts**  

* [MPI TrainJobs in Kubeflow Trainer v2](develop-mpi_trainjobs_in_kubeflow_trainer_v2#mpi-trainjobs-in-kubeflow-trainer-v2 "Kubeflow Trainer v2 provides OpenMPI runtimes and training images that you can use to run Message Passing Interface (MPI) workloads as TrainJobs on Red Hat OpenShift AI.")

### Gen AI Studio

Gen AI Studio in Red Hat OpenShift AI 3.6 includes the following technology preview features.

Document attachments in the Gen AI Studio playground
:   You can now attach text-based documents to a chat message in the Gen AI Studio playground, and then ask the model questions about the content. You can attach PDF, DOCX, PPTX, CSV, Markdown, and plain text files of up to 50 MB each. The playground extracts the text from each document and adds it to the model request. As a result, document attachments work with any deployed model, including models that do not support multimodal input.

    Attached documents stay available for follow-up questions for the rest of the conversation. You can view the text that the playground extracts from each attachment. If the extracted text exceeds the context window of the selected model, the playground shows an error in the chat.

### KubeRay

KubeRay includes the following technology preview features in OpenShift AI 3.6.

CodeFlare SDK multi-worker group support
:   In OpenShift AI 3.6, you can use the CodeFlare SDK to create Ray clusters with multiple heterogeneous worker groups as a Technology Preview. You can configure different CPU, memory, GPU, and replica requirements for each group, enabling workloads such as CPU-based preprocessing and GPU-based inference within a single cluster. The unified RayCluster object provides a common configuration interface for standalone clusters and RayJob-managed clusters, with WorkerGroup and WorkerSpec objects defining each worker group and its resources.When using Kueue, configure the ClusterQueue with ResourceFlavor resources that cover the resource types required by all worker groups, because Kueue admits or rejects the entire cluster as a unit.

### Models-as-a-Service

Models-as-a-Service in Red Hat OpenShift AI includes the following technology preview features.

MaaS supports flexible multi-tenant deployments (Technology Preview)
:   As a Technology Preview, Red Hat OpenShift AI gives you more control over tenant routing, health monitoring, API key cleanup, and external model access.

    * Simplify model deployment by omitting `spec.tenantRef` when the model backend `HTTPRoute` references a `Gateway` that belongs to one `AITenant`. If the route references Gateways that belong to different `AITenant` resources, remove the ambiguous Gateway reference or set `spec.tenantRef` explicitly. MaaS validates an explicit tenant reference.
    * Monitor tenant health in each `AITenant` status condition and view aggregate health in the `TenantsHealthy` condition on the MaaS `Config` resource, available with the `MaaSConfig` short name. A `True` status means all tenants are healthy; a `False` status means one or more tenants are unhealthy. The OpenShift AI dashboard does not display individual tenant health.
    * Invalidate API keys when you delete an `AITenant` or `MaaSSubscription`. Deleting an `AITenant` invalidates all keys for that tenant; deleting a subscription invalidates only its keys. Keys issued before deletion cannot access resources after you recreate a tenant with the same name. If the key cleanup service is temporarily unavailable, MaaS waits for cleanup to complete before deleting the resource.
    * Serve external models through the default tenant's Gateway or a non-default tenant's Gateway. For a non-default tenant, set `ExternalModel.spec.gatewayRefs` to that tenant's Gateway and set `MaaSModelRef.spec.tenantRef` to the same tenant. For the default tenant, omit both fields. Users access the model with a subscription API key for that tenant; keys for other tenants cannot access the endpoint. Provider token limits on the provider API key apply to all users of the external model.

Manage external models and provider configurations in the dashboard
:   Use the Red Hat OpenShift AI dashboard to create, view, update, and delete external model registrations and provider configurations without using the CLI. Configure provider endpoints, target model identifiers, and credential references for providers such as OpenAI, Anthropic, and Amazon Bedrock. The dashboard also displays registrations created with CLI commands or YAML, so you can manage them in the same place.

MaaS Portal for self-service model access
:   Organization users sign in to the MaaS Portal with single sign-on and browse the models that their subscriptions entitle them to, view model endpoints, create and revoke their own API keys, and review their own usage. The portal does not require an OpenShift account, Kubernetes credentials, or cluster access.

    Organization administrators review subscriptions, groups, models, and limits, manage access by maintaining group membership in their identity provider, and view usage for their organization. When tenant-wide key management is enabled for their role, administrators can also view or revoke API keys for other users in their organization.

    When the provider federates model catalogs and API keys across clusters, the portal shows the available models in one catalog and a key created in the portal works with models served by any connected cluster. These capabilities depend on provider configuration.

**Embedding model serving via MaaS governance**
:   Red Hat OpenShift AI 3.6 introduces Technology Preview support for embedding model serving through Models-as-a-Service (MaaS) governance, enabling authentication, rate limiting, and quota management for embedding models.

    This feature extends the MaaS governance framework to support embedding models alongside large language models for chat completions. Key capabilities include:

    * **Endpoint-type awareness:** `MaaSModelRef` resources support a new `endpointType` field to route requests to `/v1/embeddings` endpoints in addition to `/v1/chat/completions`.
    * **Input token quota accounting:** `TokenRateLimitPolicy` resources apply rate limiting based on input tokens only, reflecting the usage pattern of embedding models that do not generate output tokens.
    * **Unified authentication and authorization:** Embedding model requests flow through the same Authorino and Limitador pipeline as chat completion requests, supporting both API key and OpenShift token authentication.
    * **Dedicated subscription support:** Embedding models can be assigned to dedicated `MaaSSubscription` resources with independent quota and rate limits.
    * **Showback dashboard integration:** Embedding model usage appears in admin and user showback dashboards with model-type distinction.

**Inference priority for Model as a Service subscriptions**
:   You can set inference priority on Model as a Service (MaaS) subscriptions to control scheduling order for inference requests on shared graphics processing unit (GPU) resources. This enables you to deliver differentiated service levels, improve resource utilization based on business priorities, and ensure critical workloads receive scheduling preference when resources are constrained.

    Set positive values for higher priority, negative values for lower priority, or leave unset for default (0). Set Inference priority when creating or editing subscriptions in the dashboard under Settings → MaaS governance.

    For details, see *Prioritize inference requests for subscriptions* in the *Configure* section of the documentation.

**Praxis ExtProc for Models-as-a-Service**
:   Praxis ExtProc is now enabled automatically when you upgrade to Red Hat OpenShift AI 3.6, replacing the legacy inference payload processing (IPP) component in Models-as-a-Service (MaaS) deployments.

    Praxis ExtProc inspects, mutates, and validates AI inference traffic through a configurable filter chain architecture. The ai-gateway-controller deploys and manages Praxis per tenant automatically. Policy enforcement and API routing continue to run on the existing MaaS and Kuadrant path.

    Key capabilities:

    * **Request routing:** Extracts model information from request bodies and promotes it to routing headers to direct inference traffic to the appropriate endpoints.
    * **Filter chains:** Applies ordered HTTP and AI filter chains to transform, validate, and enrich requests.
    * **Header manipulation:** Adds, modifies, or removes request and response headers for authentication, authorization, and request tracking.
    * **JSON body processing:** Extracts or modifies JSON request body fields, such as removing sensitive data.
    * **Health monitoring:** Exposes health, readiness, and Prometheus metrics endpoints for platform monitoring.

### Model serving

Model serving in Red Hat OpenShift AI includes the following technology preview features.

Multi-cluster model access across OpenShift AI clusters
:   Provider administrators can enroll multiple OpenShift AI clusters and expose model deployments on those clusters through one stable HTTPS entry endpoint. Requests route to an eligible cluster by geographic preference, priority, health, load, and latency, with failover when the preferred cluster is unavailable. Provider administrators also define Models-as-a-Service (MaaS) subscriptions once at the hub cluster and enforce model access and token limits across clusters, onboard organizations that sign in with their own identity provider, and query metrics and usage from all clusters. The feature does not deploy models across clusters.

    Organization administrators review the subscriptions and limits that apply to their organization and view usage aggregated across clusters.

    Organization users, who consume models as MaaS users, use their organization credentials and one API key to call models on any connected cluster and review their own usage. Token counts are best effort and are not billing or chargeback data.

Confidential model serving
:   Confidential model serving is available as a Technology Preview feature for InferenceService and LLMInferenceService deployments. You protect model intellectual property by keeping model weights encrypted at rest and in transit. Decryption occurs inside a hardware-isolated Trusted Execution Environment (TEE) after the system cryptographically attests the serving pod.

Audio watermarking for generated speech (Technology Preview)
:   You can add an inaudible, machine-readable watermark to output that vLLM-Omni models generate: AudioSeal for speech, and VideoSeal for images and video. Watermarking is off by default and applies to generated output only. Standalone Red Hat AI Inference deployments support watermarking through a runtime argument when you start the vLLM-Omni server. The default vLLM-Omni ServingRuntime in Red Hat OpenShift AI does not expose a supported setting for this argument.

    This feature is a Technology Preview. vLLM-Omni does not provide a detection or verification workflow, and a watermark is not proof of origin. For more information, see the vLLM-Omni runtime configuration reference in the Deploy multimodal models with Red Hat AI Inference guide.

Developer Preview Features
--------------------------

This section describes Developer Preview features in Red Hat OpenShift AI 3.6.

Note:

Developer Preview features are not supported by Red Hat in any way and are not functionally complete or production-ready. Do not use Developer Preview features for production or business-critical workloads. Developer Preview features provide early access to functionality in advance of possible inclusion in a Red Hat product offering. Customers can use these features to test functionality and provide feedback during the development process. Developer Preview features might not have any documentation, are subject to change or removal at any time, and have received limited testing. Red Hat might provide ways to submit feedback on Developer Preview features without an associated SLA. For more information about the support scope of Red Hat Developer Preview features, see [Developer Preview Support Scope](https://access.redhat.com/support/offerings/devpreview/).

### Gen AI Studio

Gen AI Studio in Red Hat OpenShift AI 3.6 includes the following developer preview features.

Docling performance guidance for production workloads
:   As a Developer Preview feature, comprehensive performance guidance is now available for deploying Docling document processing workloads on Red Hat OpenShift AI. The guidance covers CPU and GPU tuning, pipeline selection, operational modes, and model offloading patterns to help customers move from ad-hoc performance discovery to production-grade document processing.

    The performance guidance includes the following areas:

    * **CPU tuning:** Guidance on configuring `OMP_NUM_THREADS` as the primary CPU performance lever, including documented diminishing-returns thresholds and CPU core sizing recommendations for optimal throughput.
    * **Pipeline selection:** Decision criteria for choosing between standard conversion pipeline, VLM pipeline (granite-docling), and hybrid approaches based on document type, quality requirements, and hardware configuration.
    * **CPU vs GPU configuration:** Resource sizing guidance for CPU-only versus GPU-accelerated environments, including expected GPU utilization patterns and tradeoffs between MIG partitioning and time-slicing for model workloads that need to remain loaded in VRAM.
    * **Operational modes:** Configuration and performance characteristics for three deployment modes: synchronous (real-time single-document via docling-serve), streaming (asynchronous event-driven ingestion), and batch (high-throughput bulk processing via Ray Data and Docling on KubeRay clusters).
    * **Model offloading patterns:** Investigation into offloading Docling ML models (layout analysis, table structure recognition, OCR) to external KServe inference endpoints to enable independent scaling of GPU-intensive models from CPU-efficient models.
    * **Disconnected environment support:** Guidance for building custom Docling container images with pre-packaged models for air-gapped clusters without HuggingFace access, including configuration for model artifacts from PVC or S3 storage.

    For batch processing mode, the guidance builds on the Ray Data and Docling pattern using KubeRay to orchestrate distributed document processing across Ray cluster workers. The CodeFlare SDK provides the programmatic interface for cluster and job management from Red Hat OpenShift AI notebooks.

    The performance guidance is published as a knowledge base article and is validated against real customer workloads. Model offloading patterns to GPU-enabled KServe endpoints require GPU-enabled serving runtimes for non-LLM models.

Gen AI Studio agent configurations as callable API services
:   As a Developer Preview feature, you can now deploy an agent configuration built in the Gen AI Studio playground as a running, callable API service by using Red Hat build of Agent Sandbox. Previously, the playground was a prototyping-only environment, so you had to recreate an agent configuration manually to run it outside the playground. With this release, you can deploy a configured agent, including its model, system prompt, tools, and vector stores, directly from the playground and call it through a responses API endpoint.

    To use this feature, complete the following steps:

    * Install the Red Hat build of Agent Sandbox Operator.
    * Enable the `agentConfigManagement` and `genAiAgentDeployment` feature flags.

### Distributed inference with llm-d

llm-d in Red Hat OpenShift AI 3.6 includes the following developer preview features.

Text-to-Speech Serving Through llm-d
:   Platform Operators can deploy text-to-speech models through llm-d and serve audio output, including streaming, for multilingual voice, accessibility, and interactive voice applications. Requests route to healthy backends with configurable timeouts and documented failure behavior, and platform teams monitor TTS workloads through the same observability surface they use for text inference.

Image Generation and Editing Serving Through llm-d
:   Platform Operators can deploy image generation and editing models through llm-d alongside text inference workloads. Both modalities share the same operational surface for routing, timeout configuration, observability, and failure handling.

### OGX

OGX in Red Hat OpenShift AI 3.6 includes the following developer preview features.

OGX architecture & API entry point update using Praxis
:   In Red Hat OpenShift AI 3.6, Praxis is introduced as a Developer Preview architecture where Praxis acts as the primary application entrypoint for `/v1/responses` and `/v1/conversations`, while OGX operates as a cluster-internal backend managing Files, Vector Stores, and RAG resources. For existing deployments, migrating Responses and Conversations is an opt-in process via `spec.praxisMode.migrationJob` that requires separate PostgreSQL databases and a manual operational write freeze prior to cutover. For more information

### Serving Orchestration

Serving Orchestration in Red Hat OpenShift AI 3.6 includes the following Developer Preview features.

Multi-model serving on shared infrastructure for predictive AI models
:   Multi-model serving on shared pod infrastructure for predictive AI workloads is now available as a Developer Preview feature. This feature allows multiple small models, such as classification, regression, and forecasting models, to share pod resources, reducing the fixed overhead that comes with running a dedicated pod per model.

### Workbenches

Workbenches in Red Hat OpenShift AI 3.6 include the following developer preview feature.

Workbenches 2.0
:   Red Hat OpenShift AI 3.6 introduces Workbenches 2.0, a new workbench architecture that you can evaluate alongside existing 1.x workbenches. A cluster administrator enables it by setting `spec.dashboardConfig.workbenchesV2` to `true` in the `OdhDashboardConfig` custom resource. When the feature is enabled, each data science project displays a separate **Workbenches v2** tab, and existing workbenches continue to run unchanged. The APIs, behavior, and stored resources of Workbenches 2.0 can change without backward compatibility.

Support removals
----------------

This section describes major changes in support for user-facing features in Red Hat OpenShift AI. For information about OpenShift AI supported software platforms, components, and dependencies, see the [Supported Configurations for 3.x](https://access.redhat.com/articles/rhoai-supported-configs-3.x) Knowledgebase article.

### AI Core Platform

The following AI Core Platform functionality is deprecated or removed in Red Hat OpenShift AI 3.6.

DataScienceCluster v2 API deprecated
:   The DataScienceCluster v2 API is deprecated in OpenShift AI 3.6. You can continue to use v2 until the next end-of-support release. Red Hat recommends that you migrate to v3. Existing v2 configurations are converted automatically and keep their effective component state after upgrade.

KServe Models-as-a-Service field deprecated
:   The `spec.components.kserve.modelsAsService` field is deprecated and is not available in DataScienceCluster v3. Before you upgrade, move your configuration to `spec.components.aigateway.modelsAsAService`.

    For migration steps, see [MaaS configuration](configure-assembly_enable_mass#maas-configuration "To enable Models-as-a-Service (MaaS), you must configure the DataScienceCluster custom resource.").

Training Operator removed from DSC v3
:   The `trainingoperator` component is removed from the DataScienceCluster v3 spec and status. Instead, use Kubeflow Trainer for all new jobs. Kubeflow Trainer remains available in both DSC v2 and DSC v3. The `trainingoperator` field is still present in the DSC v2 API for compatibility.

    Existing training workloads continue to run after the upgrade. After the component is set to be removed, the admission hook blocks setting Training Operator to Managed.

Llama Stack Operator removed from DSC v3
:   The `llamastackoperator` component is removed from the DataScienceCluster v3 spec and status. Use OGX, which became generally available in OpenShift AI 3.5.

    For migration steps, see [Migrate from Llama Stack to OGX](develop-migrate_from_llama_stack_to_ogx#migrate-procedure-lls-to-ogx "In order to migrate to the newly named ogx-operator, you must remove the Llama Stack Operator and create new OGXServer custom resources (CRs).").

Workload Variant Autoscaler (`kserve.wva`) removed from DSC v3
:   Workload Variant Autoscaler (WVA) has been dropped.

### AI Safety

The following functionality is deprecated or removed in AI Safety.

**The Inference Payload Processing (IPP) plugin for NeMo Guardrails is deprecated**

The `MCPGatewayConfig` field in the `spec` block of the NeMo Guardrails custom resource is deprecated and removed in Red Hat OpenShift AI 3.6 GA. This field provided explicit gateway-coupled configuration for NeMo Guardrails.

If you want to continue to enforce guardrails on MCP Gateway inference traffic, migrate your configuration to the `MCPGateway` custom resources, which are available via OpenShift Container Platform 5 and Red Hat Connectivity Link 1.5.

For details, see [Configure guardrails for MCP Gateway](https://docs.redhat.com/en/documentation/red_hat_connectivity_link/1.5/secure-proc_mcp_gateway_configure_guardrails).

**FMS Guardrails functionality is removed**

Red Hat OpenShift AI removes the deprecated FMS Guardrails and establishes NeMo Guardrails as the sole supported guardrailing solution. This change eliminates obsolete components, improves platform security, and simplifies the guardrailing architecture. Use NeMo Guardrails for all safety evaluations and content moderation workflows across your deployed models.

### Distributed inference with llm-d

The following llm-d functionality is deprecated or removed in Red Hat OpenShift AI 3.6.

Removal of the Tech Preview feature Work Load Variant-autoscaling (WVA) from RHOAI product
:   Workload Varaint Autoscaling (WVA) is being removed. Keda autoscaling is now the path to take for autoscaling.

### Red Hat AI Inference

The following functionality is deprecated or removed in Red Hat AI Inference 3.6.

Deprecation of support for Intel Gaudi accelerators
:   Support for Intel Gaudi accelerators is deprecated in Red Hat AI 3.6. Gaudi accelerators remain supported in this release, and their functionality remains unchanged. Red Hat plans to remove support for Gaudi in Red Hat AI 3.7.

### Workbench images

The following content is being deprecated in OpenShift AI 3.6.

The following images are being deprecated with this release. You can continue using these images in 3.6, and they continue to receive security patches.

* Jupyter TrustyAI CPU (`odh-trustyai-notebook`)
* Jupyter PyTorch ROCm (`jupyter-rocm-pytorch`)
* Jupyter TensorFlow ROCm (`jupyter-rocm-tensorflow`)
* Runtime PyTorch ROCm (`runtime-rocm-pytorch`)
* Runtime TensorFlow ROCm (`runtime-rocm-tensorflow`)

Note:

The Jupyter minimal ROCm image is not deprecated in Red Hat OpenShift AI 3.6 because distributed training images depend on it as a base layer.

Status of deprecation of images OpenShift AI 3.6:

* Deprecated images remain functional, and you can launch new workbenches using them.
* Existing workbenches using deprecated images continue to run without interruption.
* Deprecated images continue to receive security patches in OpenShift AI 3.6.
* The Red Hat OpenShift AI dashboard displays deprecation badges on these images in workbench creation and management interfaces.

Replacement paths:

* Migrate to the Jupyter CPU universal minimal workbench image and install required packages at runtime using pip.
* Migrate to the Code Server CPU minimal workbench image if you prefer a code-server development environment.
* Build custom workbench images from the Jupyter CPU universal or Code Server CPU base images with your required packages pre-installed.

Note:

The minimal workbench images install packages from the Red Hat Python index, where the TensorFlow package is named `tensorflow-cpu` rather than `tensorflow`. The `tensorflow-cpu` package is built for the `x86_64` architecture only. Confirm that the packages your workloads require are available for your cluster's architecture before you migrate.

### Workbench image lifecycle stages and deprecation timeline

Red Hat OpenShift AI uses a three-stage lifecycle policy for workbench images, providing clear timelines and migration paths as images are deprecated and removed from the product.

#### Overview

The workbench image lifecycle policy defines three stages that images progress through from initial deprecation notice to final removal from the product.
This policy gives users time to migrate to supported images while reducing the maintenance overhead and security vulnerability surface of the out-of-the-box workbench image portfolio.

#### Three-stage lifecycle policy

| Stage | Name | Status and User Impact | Engineering Actions |
| --- | --- | --- | --- |
| 1 | Notice | Images marked "Deprecated" in dashboard. Fully functional and launchable. Images continue to receive security patches. Existing workbenches continue to run. | Deprecation badges added to UI. Documentation updated. No code changes to images. |
| 2 | Hiding and Offboarding | Images removed from dashboard workbench creation UI (new workbench creation blocked). Marked "Outdated" if referenced. Existing workbenches continue to run without support. | Images removed from dashboard image lists. Latest tags stopped. CI/CD build pipelines offboarded. |
| 3 | Sunset | Images removed from product manifests and container registries. Existing workbenches may fail if they attempt to pull the image. | Images removed from release manifests. Container registry cleanup. Documentation archived. |

#### Deprecation timeline for Red Hat OpenShift AI 3.6-3.8

| Image Name | 3.6 (GA) | 3.7 (Future) | 3.8 (Future) |
| --- | --- | --- | --- |
| Jupyter TrustyAI CPU | Stage 1 (Notice) | Stage 2 (Hiding) | Stage 3 (Sunset) |
| Jupyter PyTorch ROCm | Stage 1 (Notice) | Stage 2 (Hiding) | Stage 3 (Sunset) |
| Jupyter TensorFlow ROCm | Stage 1 (Notice) | Stage 2 (Hiding) | Stage 3 (Sunset) |
| Runtime PyTorch ROCm | Stage 1 (Notice) | Stage 2 (Hiding) | Stage 3 (Sunset) |
| Runtime TensorFlow ROCm | Stage 1 (Notice) | Stage 2 (Hiding) | Stage 3 (Sunset) |
| Jupyter CPU universal | Introduced (Supported) | Supported | Supported |
| Code Server CPU | Introduced (Supported) | Supported | Supported |

Red Hat OpenShift AI 3.7 deprecates 13 additional legacy images (Stage 1) while moving the 5 images listed above to Stage 2 (removed from UI).
By version 3.8, all legacy images reach Stage 3 (Sunset), leaving only 2 core images: Jupyter CPU universal and Code Server CPU.

Note:

The Jupyter minimal ROCm image is not included in the deprecation timeline because distributed training images depend on it as a base layer.

#### Portfolio consolidation benefits

| Metric | Impact |
| --- | --- |
| Build pipeline reduction | 85% reduction in CI/CD build pipelines (from 18 images to 2 core images) |
| CVE support surface reduction | 81% reduction in security vulnerability tracking and patching surface |
| Maintenance overhead | Significant reduction in image update, testing, and release coordination effort |
| User flexibility | Maintained through runtime customization (pip) and build-time customization (custom images) |

#### Migration recommendations by lifecycle stage

| Stage | Urgency | Recommended Action |
| --- | --- | --- |
| Stage 1 (Notice) | Plan migration | Existing workbenches continue to function. Plan migration to Jupyter CPU universal or Code Server CPU. Document current package requirements. Test migration on non-production workbenches. |
| Stage 2 (Hiding) | Execute migration | New workbench creation is blocked for deprecated images in the UI. Migrate existing workbenches to supported images. Build custom images if needed for specific package requirements. |
| Stage 3 (Sunset) | Complete migration | Deprecated images are removed. All workbenches must use supported images. Recreating a workbench that used a sunset image requires selecting a new image. |

Resolved issues
---------------

The following issues are resolved in Red Hat OpenShift AI 3.6 GA, 3.6 EA2, and 3.6 EA1. Security updates, bug fixes, and enhancements for OpenShift AI 3.6 GA, 3.6 EA2, and 3.6 EA1 are released as asynchronous errata. All OpenShift AI errata advisories are published on the [Red Hat Customer Portal](https://access.redhat.com/products/red-hat-openshift-ai).

### AI Safety

AI Safety has resolved the following issues in OpenShift AI 3.6.

Evaluation pods no longer fail when using model secrets with custom evaluation frameworks
:   Before this release, the `eval-hub-sdk` version 1.0.2 contained critical issues that caused evaluation pods to fail when model secrets are used with custom evaluation frameworks. This issue is now resolved.