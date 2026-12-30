---
type: component
products: [rhoai, llm-d]
versions: [rhoai-3.6]
sources:
  - https://github.com/opendatahub-io/rhoai-mcp
  - https://github.com/opendatahub-io/rhoai-mcp/pull/112
  - https://github.com/opendatahub-io/rhoai-mcp/blob/main/docs/client-compatibility.md
  - https://www.redhat.com/en/blog/stop-burning-your-ai-budget-optimize-gpu-usage-and-model-deployment-workflow-navigator
  - https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/configure-route_inference_traffic_to_external_model_providers
  - https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.5/html-single/govern_llm_access_with_models-as-a-service/index
verified: 2026-12-29
confidence: tested
---

# Navigator and the OpenShift AI MCP server

An agentic guide for OpenShift AI: a sentence in, ranked model options and a deployment plan out. It works through any MCP client. Module 10 of the guide is the demo.

Tested with RHOAI 3.6.0, `rhoai-mcp` main at 46cbc9e, pull request 112 at d52aece and llm-d-planner 0.3.3.

**Support label:** the Red Hat blog of August 7, 2026 calls Navigator a developer preview. A search of the 3.6 release notes on December 29, 2026 did not find it. Confirm the label before a customer meeting.

## How it works

1. Maps the request to one of 9 use cases, each with token sizes, activity and p95 targets.
2. Matches validated-model benchmarks from the model catalog to a GPU type: L4, A100-40, A100-80, H100, H200 or B200.
3. Ranks four ways: Balanced, Cost, Performance, Quality.
4. Writes a KServe InferenceService, autoscaler and monitoring files. Cost comes from the planner's own price list (H100 at $4.50 per GPU-hour, 730 hours).

The planner is embedded in `rhoai-mcp`. A separate backend (`RHOAI_MCP_PLANNER_MODE=remote`) is optional. Its llm-d output is upstream Helm and kustomize, not an LLMInferenceService.

## Known gaps

| Gap | Seen in | Workaround |
|---|---|---|
| "L40S" matches "L4" in the skill's GPU table; the catalog has no L40S benchmarks | Skill source; catalog query | Name a supported GPU type in the prompt |
| With no benchmark for the GPU, the planner widens to other GPUs, and the server drops the warning | Live run and source | Check the GPU column in every row |
| "Available" GPUs are installed GPUs, not idle ones | Live run | Check running workloads |
| `get_expected_rps` fails without a remote planner | Shipped 3.6.0 image | Use a newer build |
| Without a catalog URL, benchmarks are bundled synthetic data | Source and local run | Set `RHOAI_MCP_PLANNER_MODEL_CATALOG_URL` |
| The generated plan hard-codes `vllm/vllm-openai:latest` | Planner 0.3.3 template and live run | Override the template, see `start.py` in `guide/manifests/navigator/navigator-demo.yaml` |
| The generated plan mounts a modelcar but starts vLLM with the Hugging Face model name | Generated manifest, not run | Set `--model=/mnt/models` |
| The generated plan uses 8,192 tokens of context for coding | Live run | Raise it and size again |
| `plan_deployment` takes the first runtime whose name contains "vllm" | Live run and source | Create the official `vllm-cuda-runtime` in the target namespace |
| `recommend_model` returns one winner per category and can't be asked about a named model | Source | Explain close calls from the scores below |
| With OIDC on, tool filtering checks cluster-wide rights, so namespace-scoped users lose the deploy tools | Source | Run the server with a namespace-scoped service account and no route |
| The MaaS tools look up DataScienceCluster `v1`; RHOAI 3.6.0 serves only `v2` and `v3` | Live run, build d52aece | Set `CRDs.DATA_SCIENCE_CLUSTER.version = "v2"` at start |
| The deploy tool suggests the short model name; the gateway publishes `publishers/<namespace>/models/<model>` | Live run | Use the id from `/maas-api/v1/models` |
| `deploy_maas_model` has no GPU setting and no llm-d scheduler, and uses a simulator by default | Pull request source | Apply a manifest for real models; let an administrator write the MaaS policy |

## How the balanced score works

Quality ×4, price ×4, latency ×1, each on 0 to 100. Quality is a weighted mix of benchmark percentiles (fetched August 29, 2026 in this build), with models scored without reasoning. A missing category is filled with 0.8 × the overall score.

Example: 300 developers, `code_generation_detailed`, one H100 each, read on December 29, 2026:

| | Gemma 4 26B A4B FP8 | Qwen3.8 27B NVFP4 |
|---|---|---|
| Cost per month | $3,285 | $3,285 |
| End-to-end p95 | 15.4 s | 19.1 s |
| Coding, overall, agentic | 75.0, 69.2, no data | 70.4, 77.5, 60.1 |
| Quality, balanced | 76.31, 78.7 | 74.70, 77.5 |

A 1.2-point gap is a close call. Present both as candidates.

## Other scenarios

Planner estimates for H100 on December 29, 2026. Run them again before you quote them.

| Scenario | Use case, users | Balanced | Quality |
|---|---|---|---|
| Private coding assistant (module 10) | `code_generation_detailed`, 300 | Gemma 4 26B A4B FP8, 1× H100, $3,285 a month | GLM 5.3 Flash, 8× H100, $26,280 a month |
| Call-center assistant | `chatbot_conversational`, 2,000 | Gemma 4 26B A4B NVFP4, 1× H100, $3,285 a month | GLM 5.3 Flash, 8× H100, $52,560 a month |
| Policy and document Q&A | `document_analysis_rag`, 500 | Gemma 4 26B A4B FP8, 1× H100 per replica, $6,570 a month | GLM 5.3 Flash NVFP4, 8× H100 per replica, $78,840 a month |

## Client notes

- Claude Code loads the skills from a clone of `rhoai-mcp`. The server must be named `rhoai-mcp`.
- Codex and Antigravity read skills from `.agents/skills`. Connect Codex directly: through the MCP Gateway it sees no Navigator tools (project note, December 8, 2026).
- The project lists Claude Code, Claude Desktop and Codex as verified clients.
- The OpenShift AI playground can use the MCP tools but not the skills. Put the steps in the system prompt.

## MaaS facts from the test

- Token limits count OpenAI Chat Completions requests only, not `/v1/messages` or `/v1/responses`.
- External provider secrets need the data key `api-key` and the label `inference.llm-d.ai/ipp-managed=true`.
- A model namespace needs `maas.opendatahub.io/gateway-access=true`, or calls return 404. A wrong model name also returns 404.
- MaaSModelRef phase `Pending` with "Awaiting governance pairing" means that no policy and subscription cover the model yet. The model itself can be Ready.
- Give each MaaSSubscription its own priority; duplicates raise a `SharedPriority` condition.
- A policy without a subscription returns 429. A subscription without a policy returns 403.

## See also

- [[models-as-a-service]]
- [[externalmodel]]
- [[rhoai-3.6-feature-status]]
