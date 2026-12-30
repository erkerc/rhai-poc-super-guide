---
type: version
products: [rhoai]
versions: [rhoai-3.5, rhoai-3.6-ea1]
sources:
  - raw/rhoai/3.5/36-early-access-release-notes.md#L39-61
  - raw/rhoai/3.5/36-early-access-release-notes.md#L68-105
  - raw/rhoai/3.5/36-early-access-release-notes.md#L106-143
  - raw/rhoai/3.5/36-early-access-release-notes.md#L156-210
  - raw/rhoai/3.5/36-early-access-release-notes.md#L223-236
  - raw/rhoai/3.5/36-early-access-release-notes.md#L243-252
  - raw/rhoai/3.5/36-early-access-release-notes.md#L253-260
  - raw/rhoai/3.5/36-early-access-release-notes.md#L267-294
  - raw/rhoai/3.5/36-early-access-release-notes.md#L301-346
verified: 2026-09-30
confidence: documented
---

# RHOAI 3.6 Early Access (EA1) — what changes from 3.5

Despite living under `raw/rhoai/3.5/`, this guide's own title and body
describe **OpenShift AI 3.6 Early Access, EA1 build** — a version beyond the
3.5 GA covered by [[rhoai-3.5-changes-from-3.4]]. It is **not** part of the
3.4→3.5 transition and is kept on its own page per the wiki's version-page
convention. The guide documents only EA1; there is no GA section yet, and
nothing here should be quoted to a customer as final GA behavior.
(raw/rhoai/3.5/36-early-access-release-notes.md#L39-61)

## New features (3.6 EA1)

- **Agent failure-mode evaluation material** — enablement notebooks/docs in
  the `red-hat-ai-examples` repo, built on standard MLflow APIs (`@scorer`,
  `make_judge()`, OTLP trace ingestion) covering nine common agent failure
  modes, plus a LangGraph sample agent and an OpenCode agent sample.
- **Bulk API key revocation for Models-as-a-Service** — administrators can
  bulk-revoke MaaS API keys by username or by subscription via the MaaS API,
  with a dry-run preview and an audit trail. See [[models-as-a-service]],
  [[managing-maas-subscriptions]].
- **MLServer on IBM Power (`ppc64le`)** — deploy scikit-learn/XGBoost/
  LightGBM/ONNX Runtime models via the KServe V2 protocol (REST/gRPC) from
  the dashboard on IBM Power.
- **Validated MCP servers on IBM Power** in the Gen AI Studio playground,
  images hosted under `quay.io/powercloud`. See [[gen-ai-playground]],
  [[mcp-gateway]].
- **Inspect MaaS resources in admin settings** — read-only YAML view (with
  copy/download) for Subscription and Authorization Policy CRs, a model
  coverage matrix on the Overview tab, and status badges on Subscription/
  Authorization Policy/Model resources. See [[managing-maas-subscriptions]],
  [[managing-maas-authorization-policies]].
- **Prometheus metrics for inference components** — vLLM, Distributed
  Inference with llm-d, MaaS, and KServe deployments now get automatic
  ServiceMonitor/PodMonitor configuration and cross-namespace NetworkPolicy
  rules for scraping; metrics include request histograms, rejection
  counters, model-level status gauges, and endpoint-picker health
  indicators. See [[llm-d-endpoint-picker]], [[models-as-a-service]].
- **Kubeflow Trainer rebased to upstream v2.3 — breaking changes.** Run
  `rhai-cli` to assess impact before upgrading (see
  [[migrating-from-openshift-ai-2.25-to-3.5]] for the `rhai-cli` tool
  itself, used there for a different, earlier migration). Breaking changes:
  `TrainJob.spec.podTemplateOverrides` removed, replaced by
  `TrainJob.spec.runtimePatches` (existing TrainJobs keep running but
  cannot be suspended/resumed until updated); `TrainJob.spec.trainer.
  numProcPerNode` no longer accepts the string `auto` (use `nil`); Kueue
  integration for TrainJobs requires Red Hat build of Kueue (RHBoK) 1.4+.
  See [[installing-distributed-workloads-components]],
  [[migrating-to-red-hat-build-of-kueue-operator]].
  (raw/rhoai/3.5/36-early-access-release-notes.md#L68-105)

## Enhancements (3.6 EA1)

- **Unified `TrainingHubCallback` interface** across InstructLab,
  Mini-Trainer, and Unsloth, submitted through the Kubeflow SDK
  (`TrainingHubTrainer(callbacks=[...])`), working across SFT, OSFT, LoRA
  SFT, and LoRA GRPO without rewrites.
- **Kueue scheduling status on the Model Deployments Overview page** —
  pre-admission badges (Queued, Preempted, Evicted, Inadmissible, Requeued,
  Admission check, Blocked on preemption) for `InferenceService` and
  single-node `LLMInferenceService`, with a status modal showing queue
  position and admission progress. Hidden when Kueue is disabled or the
  viewer lacks RBAC. See [[kueue-workload-management]].
- **Single settings page for model-serving configuration** — serving
  runtimes, router configs, topology configs, and vLLM accelerator configs
  consolidated into one tabbed admin page.
- **Accelerator images rebased to RHEL 9.8** across NVIDIA CUDA, AMD ROCm,
  Intel Gaudi, IBM Spyre, and CPU inference image families. See
  [[accelerator-serving-runtimes]].
- **Updated accelerator software stacks**: AMD ROCm 7.14 / Python 3.12 /
  PyTorch 2.11 / vLLM 0.26.0 / TensorFlow 2.20.0 / Triton 3.6.0 / GCC 14;
  IBM Spyre Python 3.12 / PyTorch 2.11.0 / vLLM 0.25.1 / sendnn-inference
  2.5.2 / GCC 14; NVIDIA CUDA 12.9 with PyTorch 2.11 / TensorFlow 2.21.0 /
  vLLM 0.26.0 for `x86_64` and `aarch64`. These are version-qualified,
  moving values — do not restate on version-agnostic accelerator pages; see
  [[enabling-nvidia-gpus]], [[enabling-amd-gpus]],
  [[enabling-intel-gaudi-accelerators]].
- **Automated upgrade validation for OGX** — `odh-cli` preflight checks
  detect existing Llama Stack resources and validate migration paths to
  OGXServer during major/minor upgrades; active inference/vector-store
  workloads stay operational. See [[ogx-server]].
- **EvalHub**: Git repositories as a test-data source (alongside S3/PVC),
  Kubernetes-native lifecycle events/labels on evaluation Jobs, and a
  `metrics_schema` array on job results (`result_type`: numeric,
  categorical, array_ordered, array_unordered, time_series; defaults to
  `numeric` for pre-existing results). No EvalHub page exists yet in this
  wiki to cross-link.
- **NeMo Guardrails `/v1/guardrail/checks` gains a `rail_type` parameter**
  (`input`, `output`, or `both`) — output rails can now be evaluated
  without a full LLM generation call. See [[nemo-guardrails]],
  [[checking-content-against-guardrails]].
- **TrustyAI service reimplemented as fully Python-native**, replacing the
  Java-based core; a drop-in replacement retaining KServe payload parsing,
  bias/drift metrics, Prometheus integration, and improved streaming
  Kolmogorov-Smirnov / Maximum Mean Discrepancy drift detection.
  (raw/rhoai/3.5/36-early-access-release-notes.md#L106-143)

## Technology Preview features (3.6 EA1)

- **Eagle3 speculator models** from `RedHatAI/speculator-models` in the
  Model Catalog, deployable via vLLM for speculative decoding. See
  [[configuring-speculative-decoding-and-multimodal-inferencing]].
- **Codex CLI coding-agent deployment** — TUI (`oc exec -it`) and headless
  (`codex exec`) modes in a persistent pod with a workspace PVC; connects to
  OpenAI-Responses-API-compatible endpoints (incl. KServe
  InferenceService); MLflow tracing via an `@mlflow/codex` notify hook
  (interactive mode only).
- **Train custom draft models for speculative decoding** via Kubeflow
  Trainer, with a Python SDK for dataset prep, hidden-state extraction, and
  checkpoint-resumable training.
- **Feature Store dashboard management** — guided-form wizard for
  create/monitor/manage, gated by the `featureStoreAdmin` flag in
  `OdhDashboardConfig` (disabled by default).
- **Kale enabled by default** in workbench images for notebook-to-pipeline
  authoring; the Elyra "Run as Pipeline" button is removed.
- **MCP Catalog + Registry discovery/deploy workflow** — register a catalog
  server and deploy it in one action; the registry tracks versions,
  provenance, ownership, workspace scope, and lifecycle state, with
  RBAC-limited operations. See [[mcp-lifecycle-operator]],
  [[deploying-mcp-servers-from-the-catalog]].
- **GenAI/RAG validation on IBM Power** — MilvusDB
  (`icr.io/ppc64le-oss/milvus-ppc64le:v2.6.5`) and PostgreSQL
  (`registry.redhat.io/rhel9/postgresql-16`) images; full config guidance
  not included in EA1.
- **Go SDK for OpenShell** (mTLS/OIDC bearer-token auth) — OpenShell
  integration itself remains Developer Preview.
- **Midstream OpenShell images/CLI** — gateway/supervisor/base sandbox
  images on UBI 9-minimal, upstream telemetry disabled, weekly tagged
  drops decoupled from the RHOAI release calendar.
- **Feast feature server as an OpenLineage consumer** — ingestion/query
  endpoints when `spec.openlineage.consumer.enabled: true` on the
  FeatureStore CR; RBAC namespace filtering, API-key/OIDC auth, event
  retention, SQL-backed persistence.
- **vLLM-Omni multimodal serving** — voice/image modalities
  (`/v1/audio/speech`, `/v1/realtime`, `/v1/images/generations`); validated
  models Qwen3-Omni, Qwen3-TTS, Voxtral-TTS, OmniVoice, FLUX.2; NVIDIA CUDA
  ServingRuntime template only; English-only in this TP.
- **Updated Intel Gaudi stack**: Gaudi Software 1.24.1, Python 3.11, PyTorch
  2.11, vLLM 0.26.0 (version-qualified — see
  [[enabling-intel-gaudi-accelerators]]).
- **EvalHub**: failed-job diagnosis in the UI (failure origin/category,
  inline logs, per-benchmark `partially_failed` handling), real-time job
  progress ("Benchmarks: 2/5 complete"), controller OTel metrics/traces for
  reconciliation observability, inline score-interpretation guidance per
  provider.
- **AutoML/AutoRAG**: task-specific pipeline-step icons; deploying
  AutoRAG index-building pipelines as repeatable Kubeflow Pipelines
  preconfigured from a leaderboard pattern; anonymized usage telemetry for
  both AutoML and AutoRAG when usage-data collection is enabled.
  (raw/rhoai/3.5/36-early-access-release-notes.md#L156-210)

## Developer Preview features (3.6 EA1)

- **Telecommunications evaluation collection** — a preconfigured EvalHub
  collection for telecom use cases (docs, network protocols,
  troubleshooting) via a single API call.
- **Workbenches 2.0** — a separate "Workbenches v2" tab per project;
  existing 1.x workbenches are unaffected and not migrated. Enable via
  `workbenches.managementState` and
  `workbenches.workbenchesV2.managementState: Managed` on the
  [[datasciencecluster]], plus the `workbenchesV2` flag on
  `OdhDashboardConfig`; storage classes need the
  `notebooks.kubeflow.org/can-use=true` label to appear. APIs/behavior and
  stored resources can change without backward compatibility; feature
  parity with 1.x is incomplete. See [[rhoai-workbench]],
  [[creating-a-workbench]].
  (raw/rhoai/3.5/36-early-access-release-notes.md#L223-236)

## Support removals (3.6 EA1)

- **Kubeflow Training Operator v1 and `PyTorchJob` CR removed** — migrate
  distributed training workloads to Kubeflow Trainer v2. See
  [[installing-distributed-workloads-components]].
- **`kubeflow-training` package removed** from prebuilt workbench image
  environments.
- **EvalHub drops `MLFLOW_INSECURE_SKIP_VERIFY=true`** — use
  `MLFLOW_CA_CERT_PATH` to configure a CA bundle for MLflow routes with
  custom/external certificates instead.
  (raw/rhoai/3.5/36-early-access-release-notes.md#L243-252)

## Breaking changes (3.6 EA1)

Kubeflow Trainer 2.3 breaking changes — the same three items listed under
New features above (`runtimePatches` replacing `podTemplateOverrides`,
`numProcPerNode` no longer accepting `auto`, RHBoK 1.4+ required for Kueue
integration). Run `rhai-cli` to assess impact before upgrading.
(raw/rhoai/3.5/36-early-access-release-notes.md#L253-260)

## Resolved issues (3.6 EA1)

- **RHAIENG-7281** — Gen AI Studio Playground failed to start with the
  `remote::passthrough` inference provider (present in 3.5, removed from
  the OGX version initially shipped in 3.6 EA1); fixed by updating OGX to
  1.3.1. See [[gen-ai-playground]].
- **RHOAIENG-42316** — Trainer/ClusterTrainingRuntime resources could get
  stuck deleting when the Trainer component was disabled with TrainJobs
  still present (Operator removed the Trainer pod before finalizers
  resolved); now cleaned up correctly.
- **RHOAIENG-66855** — llm-d dashboard deployments on AMD hardware profiles
  (e.g. `mi300x`) selected the CUDA runtime image instead of ROCm because
  the `LLMInferenceService` controller didn't detect AMD GPU resources;
  fixed to select the ROCm image. (Listed as a known issue on
  [[rhoai-3.5-changes-from-3.4]] — resolved as of 3.6 EA1.)
- **RHOAIENG-87874** — EvalHub-to-external-MLflow TLS verification against
  custom CA certs could fail with `mlflow_request_failed`/HTTP 400; fixed
  alongside the `MLFLOW_INSECURE_SKIP_VERIFY` removal above.
  (raw/rhoai/3.5/36-early-access-release-notes.md#L267-294)

## Known issues (3.6 EA1)

- **RHOAIENG-66068** — dashboard BFF looks for the MLflow multitenant
  instance only in `redhat-ods-applications`; deploy it there as a
  workaround.
- **RHOAIENG-90396** — MLflow CR has no native field for a custom
  PostgreSQL schema when multiple MLflow instances share a database; pass
  `search_path` in the `backend-store-uri` secret's connection URI instead.
- **RHOAIENG-95279** — `eval-hub-sdk` 1.0.2 can crash evaluation pods when
  model secrets are used with custom evaluation frameworks (only affects
  users who `pip install eval-hub-sdk[adapter]==1.0.2` directly; prebuilt
  adapters unaffected); pin to 1.0.1 instead.
- **RHAISTRAT-1736** (five related items) — Codex CLI supports only the
  OpenAI Responses API (not Chat Completions or Anthropic Messages;
  Harmony/gpt-oss models unsupported — use Qwen3 or Llama instead); MLflow
  tracing needs a separate image built from `Containerfile.mlflow`
  (upstream `@mlflow/codex` lacks the required `X-MLFLOW-WORKSPACE`
  header); traces are not captured in headless `codex exec` mode (use
  interactive `oc exec -it` instead); the provided Codex deployment
  manifests use inline secret literals and need Sealed Secrets / External
  Secrets Operator / Secrets Store CSI Driver for production.
  (raw/rhoai/3.5/36-early-access-release-notes.md#L301-346)

## See also

[[rhoai-3.5-changes-from-3.4]] — the prior version page, for the 3.4→3.5
GA transition this EA build follows.

## Inference container versions and support clarification (2026-10-30)

The AI Inference guide distinguishes **3.6.0-fast.1 container images** from
**3.6.0-ea.1 llm-d/MaaS features**. Fast-build image support is determined
by `com.redhat.component.support-status` (Supported, Technology Preview,
or Developer Preview). Early Access itself is unsupported and unsuitable
for production. Do not infer production support from the vLLM version
alone. (raw/rhai-inference/3.5/36-early-access-release-notes.md#L47-79,
raw/rhai-inference/3.5/36-early-access-release-notes.md#L141-149)

The fast.1 baseline is **vLLM 0.26.0**; the guide explicitly lists Spyre
**0.25.1** and Neuron **0.16.0** exceptions. The OpenShift AI EA1 guide
also lists CUDA and ROCm **0.26.0**, Spyre **0.25.1**, and Intel Gaudi
**0.26.0** (Gaudi update listed under Technology Preview).
(raw/rhai-inference/3.5/36-early-access-release-notes.md#L97-110;
raw/rhoai/3.5/36-early-access-release-notes.md#L118-134;
raw/rhoai/3.5/36-early-access-release-notes.md#L156-210)

Compare the **3.5.0 / vLLM 0.24.0** baseline in
[[rhoai-3.5-changes-from-3.4]]. Live release-note reference:
https://docs.redhat.com/fr/documentation/red_hat_ai_inference/3.5/html/3.6_early_access_release_notes/rhaii-360-ea1-release-notes_release-notes-360
