---
type: process
products: [rhoai]
versions: [rhoai-3.6]
sources:
  - guide/modules/
  - https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6
verified: 2026-12-31
confidence: tested
---

# Verification backlog

What is still open after the first run of the guide on OpenShift AI 3.6.0 and OpenShift 4.22.27 on December 31, 2026. Move items to issues, and delete them here when they are done.

## Open tasks

- [ ] Add a license, and check the brand rules for the logos and icons.
- [ ] A person other than the author reviews each module and sets its status.
- [ ] Follow the guide once from an empty cluster with `oc`. The 3.6 run used the Kubernetes API, so a few shell scripts were not run as written.

## Not run on 3.6

| Module | Open |
| --- | --- |
| G0 GitOps | The three scripts from start to end, and Argo CD. All packages build |
| 01 MaaS | Redis persistence |
| 02 GPU | KEDA, prefill and decode, Kueue, node cache, DRA. They need more GPUs |
| 03 MCP | Steps with an external identity provider. Web search with an own key, for example Tavily |
| 04 Agents | Document upload (RAG) and saved agents in the Playground, OpenShell, `run_demo.py`, `check_mcp.py` and `check_ogx_mcp.py` as files |
| 05 MLflow | PostgreSQL and high availability |
| 06 EvalHub | Full collections, a run started in the dashboard, the GuideLLM results page |
| 07 Workbenches | code-server, GitHub Copilot, a custom image |
| 08 External models | Requests to GPT-6 Luna and Gemini Hydrogen (no key yet), Anthropic, Azure |
| 09 GPU sharing | All of it. It is a draft and not in the release |
| 10 Navigator | Group token limit, laptop clients |
| 11 Gateway guardrails | `guardrail.py` against a cluster, checks on answers, a policy for a tenant, several replicas |

## Problems in the product or its documentation

- **Usage dashboard fails after `/v1/messages` without streaming (3.6.0).** The usage log has `-` instead of a number, and `unwrap` fails for the whole panel. Report it, and remove the workaround in module 01 when it is fixed. See [[maas-observability-and-usage-dashboard]].
- `ExternalModel` refuses the documented format `openai-responses` with `APIFormatUnsupported`. See [[externalmodel]].
- The Playground has no setting for the default model. It opens the first one by name.
- One gateway pod handles 8 requests at a time. See [[maas-http-500-errors]].
- vLLM 0.31.0 returns broken text for repeated long prompts when prefix caching and the draft model are on. See [[prefix-caching-with-hybrid-models]]. Report it to the vLLM team with that test.
- The **Agent traces** page needs a role binding that the product doesn't create. See [[enabling-playground-tracing]].
- After a cluster stop and start, `Catalog/catalog` stayed at `DataImageInitializationFailed`, and all catalog pages failed. Module 00 has the fix.
- **LLM Utilization** shows `Bad Request` for the GPU panel on the first load. **Refresh** fixes it.
- One gateway guardrail makes all external models return 401 in 3.6.0. Module 11 uses guardrails for models on the cluster only. An unsupported lab workaround is kept apart: [[gateway-guardrails-per-model]]. Report it to Red Hat support with the order of the filters.
- With a gateway guardrail, `/v1/responses`, `/v1/completions` and messages with a list of parts fail. The same page.
- NVIDIA's GPU dashboard is empty with our metrics list, because the exporter returns one name per unit: [[openshift-console-gpu-and-gateway-views]].
- The internal addresses of the Model Registry and EvalHub are closed for workbenches. Use the routes.
- The documentation says both that pip packages survive a workbench restart and that they don't. In our test they didn't.
- The EvalHub API needs `benchmarks[].id`. The documentation shows `benchmark_id`, which returns 400.
- The Red Hat blog calls Navigator a developer preview, and the 3.6 release notes don't mention it. Confirm the status before anyone shows it outside the team. See [[navigator]].
- The lab cluster still has test objects, and its GPU nodes have no taint. Clean it up, or use an empty cluster, before a full run. See T14 in the first test report.

## Images

- Module 02 mentions a personal image for Qwen4. Move it to a team registry or drop it when the product can serve that model.
- Module 10 uses a build of an open pull request from a personal registry. Replace it when the tools are in a product image.

## Wiki

- Most pages describe 3.5, and `verified` shows when each was checked. Start with [[rhoai-3.6-changes-from-3.5]].
- Six pages still name files under `deliverables/`, which are not in this repository.
