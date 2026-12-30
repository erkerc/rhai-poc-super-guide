---
type: version
products: [rhoai, rhcl, llm-d]
versions: [rhoai-3.6]
sources:
  - https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/whats_new-red_hat_openshift_ai_3_6_release_notes
  - https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/deploy-llmd_overview
  - https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/optimize-metrics_based_autoscaling_kserve
  - https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/reference-dashboard_reference_details
  - https://access.redhat.com/support/policy/updates/rhoai-sm/lifecycle
  - https://access.redhat.com/kb/7133798
verified: 2026-12-21
confidence: documented
---

# OpenShift AI 3.6: support status by feature

Read from the 3.6 release notes and product documentation on December 21, 2026. Check the release notes again before you quote a label to a customer. GA is generally available, TP is Technology Preview, DP is Developer Preview.

## Inference and MaaS

| Capability | 3.6 status | Note |
|---|---|---|
| vLLM (Red Hat AI Inference) | GA | |
| llm-d prefix-cache-aware routing (EPP), KV-cache management | GA | |
| llm-d hierarchical KV-cache tiering (GPU → CPU → file system) | GA | New in 3.6 |
| llm-d P/D disaggregation | GA on OpenShift with NVIDIA InfiniBand, and on CKS | TP on other OpenShift and AKS setups (llm-d overview page) |
| llm-d batch inference (`/v1/batches`) | Release notes: new feature. Overview page: TP | The two pages disagree. Avoid a GA label |
| llm-d wide expert parallelism | TP on OpenShift with NVIDIA | The overview page says DP. Use "preview" |
| llm-d autoscaling | Workload Variant Autoscaler **removed**. KEDA metrics-based autoscaling is TP | |
| Priority for MaaS subscriptions | TP | The EPP scores queue depth and SLA constraints |
| Tool-calling observability through llm-d | GA | |
| Distributed tracing MaaS → EPP → vLLM | GA | One trace in Tempo |
| MaaS (API keys, subscriptions, token rate limits) | GA, configured under `aigateway.modelsAsAService` | Token limits work only on `/v1/chat/completions` (known issue) |
| MaaS guardrails enforcement | GA | Adds 50 to 500 ms per check type |
| MaaS showback (Loki usage logs) | GA | |
| External models through MaaS | GA in the release notes. The dashboard view is TP | |
| MaaS Portal, multi-tenant MaaS, embedding models through MaaS | TP | |
| Praxis ExtProc in MaaS | TP, enabled automatically, replaces IPP | |
| Multi-cluster model access | TP | |

## Agents, MCP and skills

| Capability | 3.6 status | Note |
|---|---|---|
| Gen AI studio: playground, prompt management, AI asset endpoints, inline RAG, MCP servers from a config map | GA | |
| Gen AI studio: custom endpoints, MCP Registry discovery, guardrails, tracing, image and audio, document attachments | TP | |
| Gen AI studio: external vector stores, saving and deploying agents | DP | |
| Agent configurations as callable API services | DP | Needs Red Hat build of Agent Sandbox |
| MCP Lifecycle Operator | GA | Lifecycle only |
| MCP Gateway integration, MCP Catalog | TP | The gateway ships in Red Hat Connectivity Link |
| Skill Registry | TP | |
| OpenShell (agent sandboxes) | TP | |
| Agent catalog in AI hub | DP | |
| OGX (replaces Llama Stack) | GA since 3.5 | |
| MLflow GenAI observability, agent traces | GA | |

## Safety and evaluation

| Capability | 3.6 status | Note |
|---|---|---|
| EvalHub back end | GA | LightEval and Inspect AI providers are GA |
| AI Evaluations UI, benchmark collections | TP | |
| NeMo Guardrails preconfigured configurations | GA | CPU only, work disconnected |
| NeMo Guardrails with the MCP gateway | The settings in the `NemoGuardrails` resource are removed | Configure it in Connectivity Link 1.5 |
| FMS Guardrails | Removed | Move to NeMo Guardrails, see [[migrating-from-fms-to-nemo-guardrails]] |
| Garak scans | `garak` and `garak-kfp` EvalHub providers | Risk-assessment jobs have a known issue reaching the pipelines API |

## Platform

| Capability | 3.6 status |
|---|---|
| AutoRAG, AutoML | GA (graph AutoRAG and starter kits are TP) |
| Monitoring stack (Prometheus, Tempo, Alertmanager) | GA |
| Kueue cluster-queue view in the dashboard | GA. GPU showback and DRA MIG are TP |
| DataScienceCluster v3 API | GA. v1 is no longer served |
| Data Registry | TP |

## Life cycle

GA about every three months with seven months of support. EUS releases add eleven months. Supported OpenShift versions for 3.6: 4.20, 4.21, 4.22 and 5.0.

## See also

- [[rhoai-3.6-changes-from-3.5]]
- [[rhoai-operator-update-channels]]
- [[release-management]]
