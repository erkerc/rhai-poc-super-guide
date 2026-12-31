# Changelog

One section per release tag, newest first. Day-to-day changes are in [wiki/log](wiki/log/).

## rhoai-3.6-r3

Fixes from the first test round. Same test environment as `rhoai-3.6-r1`.

### Changes

- Module 00 says which dashboard features are Technology Preview or Developer Preview. They are not the product defaults.
- Module 02 no longer uses Kueue cohorts, which Red Hat does not support in 3.6. If you applied the old queues, apply the new ones.
- Prefill and decode, the llm-d batch API and two dashboard flags have a preview label.
- GitOps: Authorino trusts the service CA, and Connectivity Link has the same memory settings as in module 00.
- Module 01 keeps existing database passwords when you run a step again.
- Eight new dashboard pictures, a module switcher in module 01, and a better layout on small screens.

### Known gaps

- Nobody has run the GitOps scripts from start to end on an empty cluster yet.
- All known gaps of `rhoai-3.6-r2` are still open.

## rhoai-3.6-r2

Corrections for OpenShift AI 3.6.0. Same test environment as `rhoai-3.6-r1`.

### Changes

- Module 01 explains the Loki error in the **Usage** dashboard, how to get the numbers back with the **Model** filter, and an unsupported workaround for labs.
- New pictures of the dashboards: My Usage, Models, LLM Traffic and LLM Performance.
- Agents have roles: a developer changes the guide, a tester writes reports in `wiki/test-reports/`.

### Known gaps

- Usage dashboard: a request to `/v1/messages` without streaming has no token count (3.6.0). It breaks the token panels while the Model filter is on All, and is missing from the total.
- All known gaps of `rhoai-3.6-r1` are still open.

## rhoai-3.6-r1

First release. Target: OpenShift AI 3.6.0 on OpenShift 4.22.

**Tested with:** OpenShift 4.22.27, OpenShift AI 3.6.0, Connectivity Link 1.5.3 and one or two NVIDIA L40S, on one cluster on AWS, December 30 and 31, 2026. An agent ran the modules. No person has run them from start to end yet, so every module has the status `partial`.

### Content

- 12 modules in the order of their dependencies. Each one lists what was tested.
- One project for models, agents and evaluations (`llm`), and one for MCP servers (`mcp-server`).
- Qwen3.8 27B INT4 on one or two GPUs, with measurements for both, and an external model behind the same gateway.
- Files for GPT-6 Luna and Gemini Hydrogen behind the MaaS gateway.
- Guardrails in the MaaS gateway with a switch for each model on the cluster.
- OpenShift console: Connectivity Link and MCP management menus, and NVIDIA's GPU dashboard.
- Search tools for agents: Red Hat documentation in the cluster, and web search.
- Playground, agents, guardrails, MLflow, Model Registry, EvalHub and workbenches in one project.
- GitOps packages are copies of the guide manifests.
- Diagrams in the style of our slides, dashboard screenshots, and traces of tool calls.
- Preview features are labeled in the text, under the banner of each module and on the hub.

### Known gaps

- GPT-6 Luna and Gemini Hydrogen: the objects became ready, but no request reached the providers yet.
- Gateway guardrails: external models return 401 while one is on (3.6.0), and long prompts are slow. Checks on answers were not run. A lab workaround for external models is in its own package. It is not officially supported.
- GitOps: the scripts and Argo CD were not run from start to end.
- Not run: identity provider for the MCP gateway, KEDA, prefill and decode, Kueue, and the upgrade from 3.5.
- GPU sharing (MIG and time-slicing) isn't in this release. It comes from documentation and was never run.
- `knownGaps` in each `module.json` and the [verification backlog](https://github.com/erkerc/rhai-poc-super-guide/blob/main/wiki/pages/verification-backlog.md) have the full list.
