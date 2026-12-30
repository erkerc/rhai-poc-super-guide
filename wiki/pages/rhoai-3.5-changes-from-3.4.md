---
type: version
products: [rhoai, rhaiis, rhcl]
versions: [rhoai-3.4, rhoai-3.5, rhaiis-3.5]
sources:
  - raw/rhoai/3.5/release-notes.md#L51-286
  - raw/rhoai/3.5/release-notes.md#L297-421
  - raw/rhoai/3.5/release-notes.md#L1099-1277
  - raw/rhoai/3.5/release-notes.md#L1386-1456
  - raw/rhai-inference/3.5/release-notes.md#L37-185
  - raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L1369-1391
verified: 2026-09-14
confidence: documented
---

# RHOAI 3.5 GA — what changed from 3.4

Written from the 3.5 release notes only; nothing here is cluster-tested. Scoped
to MaaS, dashboard/UI, and upgrade hazards. See [[enabling-maas-on-rhoai]],
[[managing-maas-subscriptions]], [[managing-maas-authorization-policies]].

## MaaS

- **External OIDC authentication (GA).** MaaS can authenticate against an
  external IdP; OIDC group claims map to subscriptions, and API keys are scoped
  to the caller's OIDC groups. OpenShift groups remain supported.
  See [[maas-external-oidc]].
- **Standard OpenAI routing.** `POST /v1/chat/completions` with the model name
  in the request body now works; subscription, rate-limit and authz policy are
  applied automatically. Legacy path-based routing still supported.
- **Gateway-scoped `AuthPolicy`.** One `maas-gateway-auth` per tenant gateway
  replaces the per-model AuthPolicy pattern of earlier releases.
  (raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L767-778)
- **Unified MaaS governance page.** Settings → MaaS governance merges the old
  Subscriptions and Authorization policies pages into one tabbed view with
  expandable Groups/Models rows.
- **Subscriptions tab on the API keys page** in Gen AI Studio (3.5 EA2): users
  see their own subscription assignments, models and token rate limits.
- **Loki-based showback pipeline (TP)** alongside the metrics dashboard, 30-day
  object-storage retention, plus user-scoped read-only usage dashboards.
  See [[maas-observability-and-usage-dashboard]].
- **Multi-provider API passthrough (TP).** Anthropic `/v1/messages` and OpenAI
  `/v1/responses` forwarded unchanged to external providers when the client
  format matches the provider `apiFormat`. Vertex AI strips beta headers and
  unsupported body fields.
- **External models tab (TP)** under AI hub → Models, gated by
  `spec.dashboardConfig.externalModels: true` in `OdhDashboardConfig`.
- OGX can now pass user-request headers to external providers, which is what
  makes dynamic per-user MaaS tokens work from external OGX providers.

## Dashboard / UI

- **Unified generative model deployment wizard (TP)** — a single **Deploy
  model** entry point replacing the separate legacy-single-model / llm-d /
  vLLM-on-MaaS flows.
- **Infrastructure page** — accelerator count, compute and memory utilization,
  Kueue cohort overview, hardware inventory by model, borrow/lend trends.
  Cluster-admin only; requires Kueue and NVIDIA DCGM metrics.
- **Kueue scheduling states on workbenches** — Queued/Starting/Preempted/
  Evicted/Requeued in the Status column, queue position (needs Kueue Visibility
  API RBAC), redesigned tree-view startup modal, anomaly warning for workbenches
  bypassing Kueue.
- **Custom role creation UI** — form-based RBAC role authoring on the project
  **Roles** tab with Form/YAML toggle; `roleManagement` flag on by default.
- **Guided tours** — a "Welcome to OpenShift AI 3.5" tour auto-launches on first
  visit after upgrade; relaunchable from the masthead.
- **Existing Kubernetes Secrets as workbench env vars** (`Opaque`, not
  connection-framework-managed; ConfigMaps not supported).
- **Hide default workbench images** toggle at Settings → Notebook images.
- **Feature store ↔ workbench bidirectional visibility** in the console.
- Model catalog: **Safety and Security Insights tab**, operational metrics
  (cold-start load time, min vRAM, container size, benchmark runtime command)
  with filter/sort. MCP catalog shows support-tier badges.
- Gen AI Studio: default `pgvector` PostgreSQL vector store, multimodal
  playground (image/audio in and out), chat metrics + embedded MLflow trace UI
  (TP), global prompt registry namespaces via `spec.globalMLflowNamespace` (TP).
- Non-cluster-admins can now open Perses metrics dashboards scoped to their
  namespaces; vLLM version visible for llm-d deployments.
- Dashboard homepage **Task Shortcuts** section (3.5 EA1).

## RHAIIS / Red Hat AI Inference 3.5

The ingested `raw/rhai-inference/3.5/release-notes.md` covers only 3.5.0-ea.1
and 3.5.0-ea.2 — it contains **no GA section**. Anything below is EA-level and
must be re-checked against the GA notes before quoting to a customer.

- ea.2 packages upstream **vLLM v0.21.0**; ea.1 packaged v0.19.1. TP images
  bundle different vLLM versions (tpu 0.13.0, neuron 0.16.0, gaudi 0.19.1).
- Images published under `registry.redhat.io/rhaii-early-access/`:
  `vllm-cuda|rocm|cpu|spyre-rhel9`, `model-opt-cuda-rhel9`; TP: `tpu`,
  `neuron`, `gaudi`.
- Model Optimization Toolkit packages LLM Compressor v0.10.0.2.
- **Omni Inference Container** (Developer Preview, `quay.io/vllm/
  vllm-omni-cuda:0.22.0_rhaiv.1`): Qwen3-Omni, FLUX.2, Qwen-TTS, Voxtral-TTS,
  with tensor parallelism, CPU offload (diffusion only), Cache-DiT, CFG parallel.
- Batches API `/v1/batches` in llm-d (TP); end-to-end OTel tracing (Dev Preview
  in RHAIIS, GA-listed in the RHOAI 3.5 notes).
- **Cross-product**: RHOAI 3.5 supports deploying *RHAIIS fast release images*
  as a custom serving runtime on an unchanged RHOAI install, via a
  `ServingRuntime` plus `LLMInferenceServiceConfig` referencing the fast image.

## Upgrade hazards, 3.4 → 3.5

1. **llm-d flow control breaking changes** (was TP in 3.4, GA in 3.5):
   API group `inference.networking.x-k8s.io` → `llm-d.ai` (rewrite every
   `InferenceObjective` and `EndpointPickerConfig`); metrics prefix
   `inference_extension_` → `llm_d_epp_` (rewrite dashboards/alerts);
   `saturationDetector` moves under `flowControl.saturationDetector` with a
   plugin-reference pattern. See [[llm-d-scheduler-configuration]].
2. **Kueue / RHBoK version trap.** RHOAI 3.5 + RHBoK 1.4+ breaks Kubeflow
   Trainer v2: TrainJobs stay suspended after admission (RHOAIENG-87834/87625).
   Required workaround is RHBoK 1.3 — which is itself out of support and not
   available on OCP 4.22. Plan this before upgrading if you run Trainer v2.
3. **RHCL 1.4.0/1.4.1 silently break MaaS rate limiting** and can OOMKill
   gateway pods at the default 1Gi limit (RHOAIENG-76586). Stay on RHCL 1.3.5
   for batch gateway deployments. There are two separate RHCL 1.4.x defects,
   and they have different fix stories:
   - *Silent auth bypass / `AUTH_FAILURE` on management endpoints* — RHCL
     **v1.4.0 only**, fixed in **v1.4.1+**.
     (raw/maas/docs/content/install/troubleshooting.md#L195-203,
     raw/maas/docs/content/install/prerequisites.md#L29-34)
   - *Rate limiting silently stops* — affects **1.4.0 and 1.4.1**; the 3.5
     release notes name **no fixed version**, and do not mention 1.4.2.
     If you are already on 1.4.x, the documented in-place workaround is to
     raise gateway pod memory to 2Gi (ConfigMap referenced from
     `infrastructure.parametersRef`) and add an `identity` filter under
     `response.success.filters` in the AuthPolicy exposing `userid`
     (`auth.identity.user.username`) and `user` (`auth.identity.user`), so the
     rate-limit counters resolve again. Apply the same filter to the
     batch-route AuthPolicy.
     (confidence: documented, docs.redhat.com RHOAI 3.5 known issues,
     checked 2026-08-29 — not present in the ingested raw snapshot)
   - Note the MaaS compatibility table's `v1.4.2+` is the **Kuadrant (ODH)**
     column, not RHCL; the RHCL column for MaaS v0.1.0+ says **v1.3**.
     (raw/maas/docs/content/install/prerequisites.md#L24-27)
   See [[maas-api-401-and-crashloop-errors]].
4. **Update channel.** If you used `support-required-upgrade-3.5` to trigger
   the migration, move to `stable-3.5` / `stable-3.x` / `eus-3.5` afterwards.
5. **RStudio removed.** `RStudio Server` and `CUDA - RStudio Server` workbench
   images are gone. Running workbenches keep running; you cannot create new
   ones or restart stopped ones. Self-build recipes exist —
   [[building-rstudio-workbench-images]].
6. **KFTOv1 training images removed** (`odh-training-cuda121-torch24-*`,
   `cuda124-torch25`, `rocm62-torch24/25`) → move to
   `odh-training-cuda128-torch29-py312-rhel9` /
   `odh-training-rocm64-torch29-py312-rhel9`.
7. **DSPO `FIPSEnabled` removed**; FIPS 140-3 is always on. External DBs, S3 and
   custom CAs must do TLS 1.2+ with FIPS-approved ciphers; CAs signed with MD5
   or RSA <2048 are rejected. Remove the field from your DSPO config.
8. **Kueue queue auto-creation flag defaults to disabled** — the Operator no
   longer creates default ClusterQueue/LocalQueue resources unless you set the
   new flag on the DSC Kueue component. GitOps-managed queues are the intended
   path.
9. **llm-d tokenizer is now a separate external service**, must land on an
   amd64 node and needs more resources than the in-EPP tokenizer of 3.4.
10. **EPP default scorers changed**: 3.4 shipped `queue-scorer` (2) and
    `prefix-cache-scorer` (3); 3.5 adds `kv-cache-utilization-scorer` and
    `no-hit-lru-scorer`. Re-benchmark if you tuned weights.
11. **vLLM access-log flag** switches from `--disable-uvicorn-access-log` to
    `--disable-access-log-for-endpoints /health,/metrics,/ping` on vLLM 0.16+;
    inference request logs reappear. Pre-0.16 images fall back, no action.
12. `tf2onnx` removed from TensorFlow workbench/runtime images.
13. **Deprecations to plan around**: FMS Guardrails Orchestrator (use NeMo
    Guardrails — see [[migrating-from-fms-to-nemo-guardrails]],
    [[fms-vs-nemo-guardrails-architecture]] and [[guardrails-orchestrator]];
    the `trustyai_guardrails_*` metrics family and `autoConfig` have no NeMo
    successor), LM-Eval and `LMEvalJob` (use EvalHub), model-registry default
    group creation, SQLite as an OGX production metadata store.
14. 2025.2 workbench and pipeline runtime images are retained on 3.5 (marked
    outdated in the picker) so you can validate before moving to the Red Hat
    Python index images.
15. **Not a 3.4→3.5 concern**: the MaaS tier→subscription migration
    ([[preparing-for-maas-tier-to-subscription-migration]],
    [[migrating-maas-tiers-to-subscriptions]]) applies to clusters coming from
    3.3. If you are already on 3.4 you are on subscriptions.
16. Other 3.5 GA known issues: MCP Lifecycle Operator can OOM on clusters with
    many cluster-wide Secrets/ConfigMaps (no workaround); llm-d dashboard deploys
    pick the CUDA image for AMD hardware profiles (RHOAIENG-66855); the
    "Legacy deployment" label on `InferenceService`+`ServingRuntime` generative
    deployments is cosmetic wording only.

## vLLM baseline comparison with 3.6 (query, 2026-10-30)

Red Hat AI Inference **3.5.0** packages upstream **vLLM 0.24.0**. Its
Neuron Technology Preview image instead bundles **0.16.0**. These are
product/image-specific versions, not a statement that arbitrary upstream
vLLM builds are supported. (raw/rhai-inference/3.5/release-notes.md#L43-89)

For the 3.6 comparison and the distinction between fast container support
and EA feature support, see [[rhoai-3.6-early-access]]. The live 3.5 release
notes navigation now lists 3.5.1, but its page could not be retrieved during
this query; no 3.5.1 vLLM version is asserted here. Live reference:
https://docs.redhat.com/en/documentation/red_hat_ai_inference/3.5/html/release_notes/rhaii-350-ga-release-notes_release-notes
