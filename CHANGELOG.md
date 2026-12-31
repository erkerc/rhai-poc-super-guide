# Changelog

One section per release tag, newest first. Day-to-day changes are in [wiki/log](wiki/log/).

## rhoai-3.6-r1 (unreleased)

Target: OpenShift AI 3.6.0 on OpenShift 4.22.

- Hub with 12 modules in the order of their dependencies, run on one OpenShift AI 3.6.0 cluster. Each module lists what was tested.
- One project for models, agents and evaluations (`llm`), and one for MCP servers (`mcp-server`).
- Qwen3.8 27B INT4 on one L40S, and an external model behind the same gateway.
- One or two GPUs for Qwen, with measurements for both.
- Search tools for agents: Red Hat documentation in the cluster, and web search.
- Files for GPT-6 Luna and Gemini Hydrogen behind the MaaS gateway.
- Diagrams in the style of our slides, drawn from YAML files.
- Dashboard screenshots and traces of tool calls in the modules, taken on the same cluster.
- GitOps packages are copies of the guide manifests.
- Module 09, GPU sharing, comes from documentation and was not run.
- Preview features are labeled in the text, under the banner of each module and on the hub.
- Known gaps: see the verification backlog in the wiki.
