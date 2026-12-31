# 2026-12-31: slide diagrams, search tools, second GPU

By claude@erkerc, asked for by erkerc.

## Changed

- All diagrams are now drawn from YAML in the style of our slides (`guide/theme/diagram.py`). The hand-drawn SVGs are gone. The rule is in [[diagram-style]], and `make check` enforces it.
- The banner has the light that runs around the product tile, as on the title slide.
- Module 03, step 11: Red Hat documentation and web search as MCP servers. New page [[search-tools-for-agents]].
- Module 08: files for GPT-6 Luna and Gemini Hydrogen with fixed names. The Responses API part is gone, because 3.6.0 refuses the format. Key prompts now work in zsh and bash.
- Module 02: `qwen38-ha.yaml` changes the same service to two replicas. Measured with two L40S.
- Modules 03, 04 and 10 show the trace after a tool call, and module 10 a whole session.

## Observed on OpenShift AI 3.6.0

- Two replicas: 990 tokens/s for 32 unrelated prompts, 16 on each GPU. Prompts with the same start go mostly to one replica.
- Qwen answered with two tool calls in the Playground, one to the web and one to the documentation.
- DuckDuckGo search returned nothing from the cluster. Reading pages worked.
- The Offline Knowledge Portal searches documentation, errata and CVEs without an access key.
- GPT-6 Luna and Gemini Hydrogen: objects ready, requests 503, because the keys on the cluster were empty.

## Sources

- https://docs.redhat.com/en/documentation/red_hat_offline_knowledge_portal/1/integrate-rhokp_mcp_server_overview
- https://ai.google.dev/gemini-api/docs/models/gemini-4-hydrogen
- https://docs.tavily.com/documentation/keyless
- https://docs.parallel.ai/integrations/mcp/search-mcp
