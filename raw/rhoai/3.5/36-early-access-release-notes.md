---
source: rhoai
kind: product-docs
product: Red Hat OpenShift AI Self-Managed
version: 3.5
title: 3.6 Early Access release notes
url: "https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.5/html-single/3.6_early_access_release_notes/index"
tokens: 9325
---

# 3.6 Early Access release notes

---

Red Hat OpenShift AI Self-Managed 3.5

## Early Access features, enhancements, resolved issues, and known issues

Legal Notice

**Abstract**

These Early Access release notes provide an overview of new features, enhancements, resolved issues, and known issues in the 3.5 Early Access release of Red Hat OpenShift AI.

---

## PrefaceCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

The Early Access release notes describe new features and enhancements, Technology Preview and Developer Preview features, support removals, known issues, and resolved issues in the Red Hat OpenShift AI 3.6 Early Access release.

## Chapter 1. OpenShift AI 3.6 Early Access release notesCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

Red Hat OpenShift AI 3.6 Early Access includes new features, enhancements, Technology Preview features, Developer Preview features, support removals, resolved issues, and known issues.

### 1.1. OpenShift AICopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

Red Hat OpenShift AI is a platform for data scientists and developers of artificial intelligence and machine learning (AI/ML) applications.

OpenShift AI provides an environment to develop, train, serve, test, and monitor AI/ML models and applications on-premise or in the cloud.

For data scientists, OpenShift AI includes Jupyter and a collection of default workbench images optimized with the tools and libraries required for model development, and the TensorFlow and PyTorch frameworks. Deploy and host your models, integrate models into external applications, and export models to host them in any hybrid cloud environment. You can enhance your projects on OpenShift AI by building portable machine learning (ML) workflows with AI pipelines by using Docker containers. You can also accelerate your data science experiments through the use of graphics processing units (GPUs) and Intel Gaudi AI accelerators.

For administrators, OpenShift AI enables data science workloads in an existing Red Hat OpenShift or ROSA environment. Manage users with your existing OpenShift identity provider, and manage the resources available to workbenches to ensure data scientists have what they require to create, train, and host models. Use accelerators to reduce costs and allow your data scientists to enhance the performance of their end-to-end data science workflows using graphics processing units (GPUs) and Intel Gaudi AI accelerators.

OpenShift AI has a **Self-managed software** deployment option that you can install on-premise or in the cloud. You can install OpenShift AI Self-Managed in a self-managed environment such as OpenShift Container Platform, or in Red Hat-managed cloud environments such as Red Hat OpenShift Dedicated (with a Customer Cloud Subscription for AWS or GCP), Red Hat OpenShift Service on Amazon Web Services (ROSA classic or ROSA HCP), or Microsoft Azure Red Hat OpenShift.

For information about OpenShift AI supported software platforms, components, and dependencies, see the Supported Configurations Knowledgebase article.

For a detailed view of the 3.5 release lifecycle, including the full support phase window, see the Life Cycle Knowledgebase article.

**Additional resources**

- [Supported Configurations for 3.x](https://access.redhat.com/articles/rhoai-supported-configs-3.x)
- [Red Hat OpenShift AI Self-Managed Life Cycle](https://access.redhat.com/support/policy/updates/rhoai-sm/lifecycle)

### 1.2. New features and enhancements in 3.6 Early AccessCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

Red Hat OpenShift AI 3.6 Early Access includes the following new features and enhancements.

#### 1.2.1. 3.6 EA2 new featuresCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

Distributed Inference with llm-d on IBM Power and IBM Z This release supports distributed LLM inferencing with intelligent request routing across multiple model-serving replicas on the IBM Power `ppc64le` and IBM Z `s390x` architectures. Workarounds for the two known issues that affect these architectures are documented in the Known issues section.

You can configure event-driven autoscaling for Distributed Inference with llm-d model deployments by using Kubernetes Event-Driven Autoscaling (KEDA) with user-defined triggers.

KEDA automatically adjusts replica counts based on real-time metrics such as Prometheus queries, cron schedules, or EndpointPicker (EPP) queue depth, helping you optimize infrastructure usage while maintaining inference performance. You can configure scale-to-zero to release GPU resources during idle periods and reduce costs. For more information, see [KEDA Autoscaling for Distributed Inference with llm-d](https://access.redhat.com/articles/7149099).

You can use CPU inference with Distributed Inference with llm-d in your cluster. CPU inference is suitable for smaller models, cost-sensitive workloads, and developer or test environments where lower throughput is not a concern.

To configure CPU inference, select the CPU `LLMInferenceServiceConfig` for your release and add it to `spec.baseRefs` in your `LLMInferenceService` custom resource. The config supplies CPU serving settings for the model pods, which can run on CPU-only nodes when the cluster has enough capacity. The Endpoint Picker (EPP) routes requests to the CPU-backed model server.

To list the available `LLMInferenceServiceConfig` resources in the cluster, run the following command:

```shell
$ oc get llminferenceserviceconfigs -A
```

Add the relevant entry to the `LLMInferenceService` custom resource, for example:

```yaml
spec:
  baseRefs:
    - name: v3-6-0-kserve-config-llm-template-cpu
```

Per-pod and per-model panels in the Distributed Inference with llm-d observability dashboards New panels in the Distributed Inference with llm-d observability dashboards replace the previous drill-down queries with built-in per-pod views of request distribution, queue depth, cache hit rates, and preemption counts, and per-model views of latency, errors, and token usage. Separate prefill and decode latency panels help operators investigate performance issues directly in the dashboards.

OpenShift AI now provides flexible deployment options for platform observability, allowing you to choose how telemetry is collected, stored, and viewed based on your infrastructure and enterprise requirements.

Platform observability dependencies can be installed and configured by using the Helm chart, `oci://registry.redhat.io/rhai/rhai-on-openshift-chart`, which automates the deployment of required Operators and streamlines initial setup. Alternatively, you can configure observability by editing the `DataScienceClusterInitialization` (DSCI) resource directly.

Run custom logic with KServe transformers You can use KServe transformers to run custom preprocessing and postprocessing logic with your model deployments. Transformers apply custom transformations to inference requests before the requests reach the model predictor, and to responses before the responses return to the client. Transformers run in separate pods from model predictors, so you can optimize resource allocation independently based on workload demands. Authentication tokens are automatically forwarded from the client through the transformer to the model predictor. This release supports transformers that are deployed as separate deployments by using the HTTP protocol.

OpenShift AI workbench images support both the `x86_64` and ARM64 `aarch64` architectures, enabling you to run workbenches on ARM-based platforms such as AWS Graviton and NVIDIA Grace Hopper. Supported workbench images include Jupyter Data Science, Jupyter Data Science with PyTorch, Jupyter Data Science with TensorFlow, and their CUDA-accelerated variants. Code-server and TrustyAI workbench images also support ARM64 when an administrator adds them to your cluster. When you create a workbench, the platform automatically selects the appropriate architecture based on the node architecture of your cluster. For custom workbench images, you can import multi-architecture container images and verify the architecture by using `skopeo inspect`. ROCm workbench images are not supported on ARM64.

For information about which workbench images support the ARM64 architecture and platform-specific considerations, see [Multi-architecture workbench support](https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.6/html/working_with_connected_applications/working-with-jupyter-notebooks_notebooks#multi-architecture-workbench-support_notebooks).

Process additional document formats in AutoRAG AutoRAG can discover, extract, and process additional non-tabular document formats in optimization and indexing workflows. You can include these files in your data corpus without converting them first. Supported formats include OpenDocument Text `.odt`, OpenDocument Presentation `.odp`, AsciiDoc `.adoc`, LaTeX `.tex`, EPUB `.epub`, EML `.eml`, MSG `.msg`, Quarto Markdown `.qmd`, R Markdown `.Rmd`, and XHTML `.xhtml`.

Preconfigured guardrail configurations in NeMo Guardrails NeMo Guardrails provides preconfigured guardrail configurations for common safety use cases, such as jailbreak detection, prompt injection detection, and sensitive data filtering. Before this update, you had to manually author custom guardrail configurations from scratch to set up basic safety protections. With this release, you can activate ready-to-use guardrails through the custom resource to secure model interactions without developing custom rules. These preconfigured profiles do not require network access, are supported on disconnected clusters, and are optimized for CPU-only nodes without requiring a GPU.

Bundled Hugging Face models for NeMo Guardrails NeMo Guardrails includes two preinstalled Hugging Face models for prompt injection and content filtering. Before this update, the `hf classifier` guardrail required the service to download models from the internet during startup, which blocked the use of Hugging Face classifier guardrails in disconnected environments. With this release, you can use the two prebundled models to access Hugging Face classifier guardrails for injection and content filtering in disconnected environments without external network access.

Configurable external route creation for NeMo Guardrails You can configure whether an external OpenShift route is created for NeMo Guardrails deployments by using the `spec.exposeRoute` field in the `NemoGuardrails` custom resource. Valid values are `true` and `false`. If you do not specify a value, the default is `true`. Before this update, NeMo Guardrails automatically created an external route for every deployment, which exposed unused endpoints when guardrails were accessed through internal gateways. With this release, you can disable external route creation when you deploy behind internal gateways.

Hugging Face Hub datasets in EvalHub EvalHub supports Hugging Face Hub as a storage source for evaluation datasets and benchmark artifacts. Before this update, you had to manually download and transfer external datasets to object storage before running evaluations. With this release, you can directly reference public and gated Hugging Face repositories in your evaluation job configurations to run model evaluations.

You can monitor Kueue accelerator quota usage from the **Quota usage** tab on the **Infrastructure** page. The view organizes accelerator-enabled `ClusterQueue` resources by cohort and shows nominal quota, accelerator models, workload counts, utilization, and current borrowing details. Data is refreshed manually or periodically.

When you select a `ClusterQueue`, workload details open, including active and pending workloads, consumed accelerators, priorities, hardware profiles, and the projects that use the queue.

#### 1.2.2. 3.6 EA2 enhancementsCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

Red Hat OpenShift AI introduces a modular architecture that transitions the central platform Operator into a dedicated Platform Orchestrator, decoupling core platform management from individual component logic. Platform components such as KServe, Ray, TrustyAI, and Observability are now managed by independent module Operators. The central OpenShift AI Operator continues to orchestrate overall lifecycle, readiness, configuration, upgrades, and cleanup through the existing `DataScienceCluster` API, while component lifecycle logic is isolated within its respective module. Existing deployment resources are migrated automatically and no action is required.

The modular architecture provides the following benefits:

- Granular, deterministic upgrades: Upgrades use component-level lifecycle logic with explicit gating for breaking changes. Component-specific health gates prevent failures from cascading across unrelated platform features.
- Zero-downtime migration: Existing `DataScienceCluster` configurations migrate automatically to the modular architecture without requiring manual operational changes or disrupting running workloads. The platform continues to ship as a unified release, and the underlying architecture enforces a clear platform contract for status reporting, API conventions, and upgrade gating across independent modules.

Red Hat OpenShift AI components honor the cluster-wide TLS profile and TLS adherence policy configured in OpenShift. When you configure a TLS security profile at the cluster level, OpenShift AI applies those settings across all components without requiring manual configuration. The supported profiles are `Old`, `Intermediate`, `Modern`, and `Custom`. The adherence policy determines whether components apply the profile or preserve their previously shipped TLS behavior.

This enhancement simplifies TLS management and helps maintain a consistent security posture across your AI platform. Components that support profile watching automatically restart when you update the cluster TLS configuration.

Important

ALPN and `HTTP/2` behavior is component-specific and is not controlled by the cluster TLS profile. Components that support `HTTP/2` continue to advertise it, while components that do not require it use `HTTP/1.1`. The `enableHTTP2` workaround flags are deprecated.

Custom cipher suite settings apply only to TLS 1.2 connections. TLS 1.3 uses the secure cipher suites supported by the TLS implementation.

Strict TLS settings, including the Modern profile or a TLS 1.3-only configuration, might not be supported by OpenShift AI versions earlier than 3.6 and can cause connectivity issues after a rollback.

You can configure your NVIDIA API key directly in your data science project, enabling each project to use a distinct NVIDIA API key. After you configure the key, you can deploy NVIDIA-optimized models by using the model deployment wizard and selecting from the models available in the NVIDIA catalog based on your key and entitlements. You can create new cluster storage or reuse existing persistent volume claims to cache NVIDIA NIM models.

All deployed models, including NVIDIA NIM, KServe, and Distributed Inference with llm-d deployments, appear together in a unified deployments table on the **Models** → **Deployments** page. This unified view makes it easier to monitor status, manage resources, and access endpoints across all your model deployments.

Important

If you previously enabled NVIDIA NIM at the cluster level through **Applications** → **Explore**, you must reconfigure NVIDIA NIM at the project level. Cluster-level configuration is deprecated. Existing NVIDIA NIM deployments that were created with the cluster-level configuration continue to function, but you must configure NVIDIA NIM at the project level to create new deployments.

### 1.3. Technology Preview features in 3.6 Early AccessCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

Red Hat OpenShift AI 3.6 Early Access includes the following Technology Preview features.

Important

Technology Preview features are not supported with Red Hat production service level agreements (SLAs) and might not be functionally complete. Red Hat does not recommend using them in production. These features provide early access to upcoming product features, enabling customers to test functionality and provide feedback during the development process.

For more information about the support scope of Red Hat Technology Preview features, see [Technology Preview Features Support Scope](https://access.redhat.com/support/offerings/techpreview/).

#### 1.3.1. 3.6 EA2 Technology Preview featuresCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

Models-as-a-Service can automatically derive the tenant reference for a model deployment from the gateway associated with its `HTTPRoute`. To use this automation, omit `spec.tenantRef` when you create a `MaaSModelRef` resource. This removes the need to manually specify a tenant reference and prevents deployment failures caused by mismatched tenant references.

For multi-tenant deployments, the system resolves the tenant that owns the referenced gateway and records the result in `status.resolvedTenantRef`. If no tenant owns the gateway, the `MaaSModelRef` resource reports a descriptive failure condition. Set `spec.tenantRef` explicitly only when you need to override the automatic tenant resolution.

Red Hat OpenShift AI supports embedding model serving through Models-as-a-Service governance, enabling authentication, rate limiting, and quota management for embedding models. This feature extends the Models-as-a-Service governance framework to support embedding models alongside large language models for chat completions. The feature provides the following capabilities:

- Endpoint-type awareness: `MaaSModelRef` resources support an `endpointType` field that routes requests to `/v1/embeddings` endpoints in addition to `/v1/chat/completions`.
- Input token quota accounting: `TokenRateLimitPolicy` resources apply rate limiting based on input tokens only, reflecting the usage pattern of embedding models, which do not generate output tokens.
- Unified authentication and authorization: Embedding model requests flow through the same Authorino and Limitador pipeline as chat completion requests, supporting both API key and OpenShift token authentication.
- Dedicated subscription support: You can assign embedding models to dedicated `MaaSSubscription` resources with independent quota and rate limits.
- Showback dashboard integration: Embedding model usage appears in administrator and user showback dashboards with model-type distinction.

Role-based access control for Project Workflow Navigator actions Project Workflow Navigator enforces role-based access control for Model Context Protocol (MCP) tool operations by using the Kubernetes authorization model for the calling user. For example, users with read permissions on `InferenceService` or `LLMInferenceService` resources can browse deployed models, run capacity planning queries, and receive deployment recommendations. Resource-modifying tools, such as tools that create or delete serving runtimes, are hidden from the tool list of users who lack the relevant authorization. Users with `create` and `delete` permissions retain full operational access. Organizations manage access through standard Kubernetes `RoleBindings`, and no Project Workflow Navigator-specific roles are required.

Deployment optimization assistant Red Hat OpenShift AI adds a Deployment Optimization Assistant to the Project Workflow Navigator. You can describe your model and workload priorities, such as latency, cost, or throughput. The assistant then generates multiple candidate deployment configurations with varying GPU type, GPU count, and tensor parallelism. Each configuration is evaluated by using benchmark data from the OpenShift AI Model Catalog. The evaluation includes key performance metrics such as time-to-first-token, tail latency, and throughput. Configurations are ranked by your stated priority, with a justification linking the recommendation to the relevant metrics. After you select a configuration, you receive a deployable KServe manifest.

Intelligent model recommendation engine Red Hat OpenShift AI adds the Intelligent Model Recommendation Engine to the Project Workflow Navigator experience. You can describe your use case, such as chat, code generation, or summarization, and optionally specify constraints such as license type or model size preference. The recommendation engine filters candidate models based on the determined service-level objective constraints and returns at least three ranked options. Each recommendation includes a justification that links model strengths to the stated use case, relevant benchmark highlights, and a recommended allocation of hardware resources.

MCP endpoints in AI asset endpoints The **AI asset endpoints** page in Gen AI Studio displays Model Context Protocol (MCP) servers from the MCP Registry alongside servers configured through ConfigMaps. The server list identifies each source as **Registered** or **Manual** and shows version information when available. A warning and retry option appear when the registry is unavailable, while available manually configured servers remain listed.

MCP Registry in Gen AI Studio In the Gen AI Studio playground, you can view Model Context Protocol (MCP) servers from the MCP Registry, view their metadata and available tools, and connect them to your agent workflows without editing a ConfigMap. Existing servers configured through ConfigMaps remain available alongside registry entries.

Model-prompt associations in the prompt registry The embedded prompt registry shows the model that was used to validate each prompt. When you browse the **Prompts** page or the **Load Prompt** dialog, you can see the associated model, if the prompt has one. You can use this information to identify the correct model for a prompt before you load it. This visibility reduces the guesswork when you share prompts across a project.

Run AutoML time-series experiments on standard datasets You can run AutoML time-series experiments on standard single-item datasets with a timestamp column and a numeric target column. AutoML generates the item ID it needs during pipeline processing, so you do not need to add one to your source data. The generated ID is not written back to the source data.

Evaluate AutoRAG configurations with RAGAS-based metrics You can use RAGAS-based LLM-as-a-Judge metrics to evaluate answer faithfulness, answer correctness, answer relevancy, and context precision in AutoRAG. You can use these metrics as optimization objectives or as standalone evaluation results to compare RAG configurations. You can select a RAGAS metric as the optimization metric when you select the `Better quality` run preset.

OpenTelemetry execution traces for the EvalHub adapter framework You can view distributed traces for evaluation jobs that are run through the EvalHub Python SDK adapter framework. Before this update, multi-hour evaluation jobs that consumed significant GPU resources provided no visibility into which pipeline phase, such as dataset loading, inference, scoring, or result logging, caused slowdowns or failures. With this update, you can use OpenTelemetry-compatible tools to inspect per-phase latency spans, such as `evalhub.evaluation.inference` or `evalhub.evaluation.dataset_load`, correlate GPU usage with specific execution phases, and identify bottlenecks in long-running evaluation jobs.

Model capabilities selection in the deployment wizard and deployments table You can enable model capabilities selection in the deployment wizard, view capabilities in the **Capabilities** column on the deployments table, and view capabilities information on the **AI asset endpoints** page. Model capabilities help you identify which models support specific features such as tool calling, vision, or streaming. To enable this feature, set the `modelCapabilities` dashboard configuration option to `true` in the `OdhDashboardConfig` custom resource. The feature is disabled by default.

MLflow as a data source in Feast You can configure MLflow as a data source in Feast to use tabular artifacts, including Parquet and CSV files, tracked in MLflow experiments and runs as data sources for Feast feature views. You can retrieve historical features and create saved dataset snapshots by using standard Feast APIs for model training and evaluation workflows. The Feast Operator automatically discovers MLflow instances deployed in the cluster and injects the necessary tracking configurations into `FeatureStore` resources, while preserving MLflow access controls and user permissions.

Model checkpointing with Kubeflow Trainer v2 on IBM Power Checkpoint-based recovery for distributed PyTorch training workloads is available on the IBM Power `ppc64le` architecture, through multi-architecture training images and shared storage. If a worker is interrupted, the training job resumes from the last saved checkpoint instead of restarting from the beginning. Distributed training across workers on IBM Power uses the Gloo backend.

Evaluation-domain metrics in EvalHub EvalHub provides evaluation-domain metrics through Prometheus and OpenTelemetry. Before this update, EvalHub emitted only basic HTTP-level metrics, which prevented you from monitoring evaluation workloads and identifying operational issues. With this release, you can track job lifecycles, queue depth, error rates, and benchmark durations to monitor system health and configure capacity alerts.

### 1.4. Developer Preview features in 3.6 Early AccessCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

Red Hat OpenShift AI 3.6 Early Access includes the following Developer Preview features.

Important

Developer Preview features are not supported by Red Hat in any way and are not functionally complete or production-ready. Do not use Developer Preview features for production or business-critical workloads. Developer Preview features provide early access to functionality in advance of possible inclusion in a Red Hat product offering. Customers can use these features to test functionality and provide feedback during the development process. Developer Preview features might not have any documentation, are subject to change or removal at any time, and have received limited testing. Red Hat might provide ways to submit feedback on Developer Preview features without an associated SLA.

For more information about the support scope of Red Hat Developer Preview features, see [Developer Preview Support Scope](https://access.redhat.com/support/offerings/devpreview/).

#### 1.4.1. 3.6 EA2 Developer Preview featuresCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

Data Connect Hub is available as a Developer Preview for use with Red Hat OpenShift AI. Data Connect Hub reduces duplication, strengthens security, and accelerates the integration of enterprise data by giving consuming services a single integration point for heterogeneous data sources. You can register connections, test credentials, audit readiness, and read data by using a REST API, Python SDK, or Apache Arrow Flight endpoint. Connection credentials remain in same-project Kubernetes secrets and are referenced directly without being copied, while the Flight endpoint supports Flight SQL schema discovery, parameterized queries, and streaming batch reads.

A cluster administrator installs Data Connect Hub separately by using Helm into an existing OpenShift AI cluster running OpenShift 4.20 or later, and provides a PostgreSQL database for connection metadata. By default, Data Connect Hub enables the PostgreSQL connector for SQL queries and the S3 connector, which supports the Parquet, CSV, and JSONL formats. Data Connect Hub also includes Elasticsearch, Milvus, Neo4j, PGVector, URI, and SQLite connectors, but disables them by default. You can enable these connectors in the `DataConnectService` custom resource.

Note

This release does not include a Data Connect Hub dashboard user interface. Data Connect Hub is limited to a single shared cluster instance where each tenant operates within a separate project. Cross-namespace credential references and write access to data sources are not supported.

Confidential model serving is available for `InferenceService` and `LLMInferenceService` deployments. You protect model intellectual property by keeping model weights encrypted at rest and in transit. Decryption occurs inside a hardware-based Trusted Execution Environment (TEE) after the system cryptographically attests the serving pod.

Before you configure the confidential specification in your deployment, ensure that you meet the following requirements:

- Your cluster nodes can run confidential workloads by using supported TEE platforms, such as Intel TDX or AMD SEV-SNP.
- OpenShift sandboxed containers and Red Hat build of Trustee are installed.
- Your model artifacts are encrypted in JSON Web Encryption (JWE) format.
- The decryption key is registered in Red Hat build of Trustee. For detailed configuration steps, see [Confidential model serving in Red Hat OpenShift AI](https://access.redhat.com/articles/7149016).

In the generative AI playground, you can add or remove inferencing models without restarting the OGX server. Inference on the models that you already use continues while the change applies, so you can iterate on model selection during an experimentation session without planning for downtime.

A newly added model does not become available for inference immediately. The timing depends on whether the OGX server uses periodic model refresh or per-request resolution. Changing a vector-store embedding model, and changing OGX server settings such as the port, image, storage, TLS, or network configuration, still restart the OGX server.

Updated Docling container image OpenShift AI provides an updated Docling container image with Docling 2.126.0, rebased on RHEL 9.8 with CUDA 13.0. The image bundles the following models for disconnected operation: layout, tableformer, picture_classifier, granitedocling, granite_chart_extraction_v4, rapidocr, and all-MiniLM-L6-v2. For larger vision models, such as granite-vision-4.1-4b for chart extraction or picture description, you can serve the model externally by using vLLM.

### 1.5. Support removals in 3.6 Early AccessCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

Red Hat OpenShift AI 3.6 Early Access removes or deprecates some features and capabilities.

#### 1.5.1. 3.6 EA2 deprecated functionalityCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

The `/v1/guardrail/checks` endpoint in NeMo Guardrails is deprecated Starting in OpenShift AI 3.6 EA2, NeMo Guardrails deprecates the `/v1/guardrail/checks` endpoint in favor of the upstream `/v1/checks` endpoint. This change aligns OpenShift AI with the upstream NeMo Guardrails specification and ensures consistent API behavior across deployments. Transition your API calls to `/v1/checks` as soon as possible. Existing applications that call `/v1/guardrail/checks` continue to function during the deprecation period.

Cluster-level NVIDIA NIM configuration is deprecated Configuring NVIDIA NIM at the cluster level through **Applications** → **Explore** is deprecated. Existing NVIDIA NIM deployments that were created with the cluster-level configuration continue to function, but you must configure NVIDIA NIM at the project level to create new deployments.

### 1.6. Resolved issues in 3.6 Early AccessCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

The following issues were resolved in Red Hat OpenShift AI 3.6 Early Access.

#### 1.6.1. Issues resolved at version 3.6 EA2Copy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

### 1.7. Known issues in 3.6 Early AccessCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

These known issues exist in Red Hat OpenShift AI 3.6 Early Access at the time of release.

#### 1.7.1. Issues discovered at version 3.6 EA2Copy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

**[RHOAIENG-100518](https://redhat.atlassian.net/browse/RHOAIENG-100518) - LMEval jobs fail when loading Hugging Face Parquet datasets on IBM Z**

On the IBM Z `s390x` architecture, LMEval evaluation jobs can fail while loading some Hugging Face datasets that use the Parquet format. The LMEval pod reports `OSError: Unexpected end of stream` during dataset split generation, so the job never reaches model evaluation. This issue has been seen with datasets such as ARC-Easy `allenai/ai2_arc`, WNLI `nyu-mll/glue`, and AGIEval SAT English `hails/agieval-sat-en`. Hugging Face model weights still download and load, and not every dataset is affected.

Workaround None.

**[RHOAIENG-95537](https://redhat.atlassian.net/browse/RHOAIENG-95537) - The default Red Hat AI Inference vLLM CPU image for the tokenizer configuration is unavailable on IBM Power and IBM Z**

The default Red Hat AI Inference vLLM CPU image that is used for the tokenizer configuration is not available for the IBM Power `ppc64le` and IBM Z `s390x` architectures. As a consequence, the tokenizer component cannot pull the container image or start when you create an `LLMInferenceService` on IBM Power or IBM Z.

Workaround When you create an `LLMInferenceService`, override the tokenizer image to use the OpenShift AI vLLM CPU image, `registry.redhat.io/rhoai/odh-vllm-cpu-rhel9:v3.5.0-1786557544`. As a result, the tokenizer pod can pull the image and start on IBM Power and IBM Z.

**[RHOAIENG-95536](https://redhat.atlassian.net/browse/RHOAIENG-95536) - Authentication cannot be enabled for `LLMInferenceService` on IBM Power and IBM Z**

The Red Hat Connectivity Link Operator is not supported on the IBM Power `ppc64le` and IBM Z `s390x` architectures. As a consequence, you cannot enable authentication for `LLMInferenceService`.

Workaround In the `LLMInferenceService` metadata, add the following annotation: `security.opendatahub.io/enable-auth: 'false'`. This annotation bypasses the authentication requirement and the missing CRDs from the Red Hat Connectivity Link Operator, and allows the creation of the `LLMInferenceService`.

**[RHOAIENG-96447](https://redhat.atlassian.net/browse/RHOAIENG-96447) - The `LLMInferenceService` tokenizer preset omits the served model name, disabling prefix-cache-aware routing**

The tokenizer template used by `LLMInferenceService` starts the tokenizer service without the `--served-model-name` option, so the tokenizer registers the model only under its local storage path, `/mnt/models/base`. The endpoint picker requests tokenization by the model name taken from the client request, which the tokenizer does not recognize. This issue is architecture independent.

Every tokenization request fails with an `HTTP 404` error and prefix-cache-aware routing has no effect. The endpoint picker scores all model server replicas equally for prefix matching and does not prefer the replica that already holds the matching prefix. Because the failure is non-fatal, requests continue to return successfully and traffic is still distributed across replicas by the remaining scoring plugins, so the problem is not visible from client responses or from request metrics. To confirm whether a deployment is affected, check the endpoint picker log for `failed to prepare per request data` messages.

Workaround Override the tokenizer configuration so that the tokenizer service is started with the model name registered explicitly, for example `vllm launch render /mnt/models/base --served-model-name <model-name> /mnt/models/base`. Keep the storage path in the list so that the startup probe of the endpoint picker continues to work. As a result, tokenization requests succeed, and requests that share a prompt prefix are routed to the replica that already holds that prefix.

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
