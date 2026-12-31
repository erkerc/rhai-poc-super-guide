---
type: component
products: [rhoai, rhokp]
versions: [rhoai-3.6]
sources:
  - observed:2026-12-31 OpenShift AI 3.6.0 lab cluster on AWS
  - https://docs.redhat.com/en/documentation/red_hat_offline_knowledge_portal/1/integrate-rhokp_mcp_server_overview
  - https://docs.tavily.com/documentation/keyless
  - https://docs.parallel.ai/integrations/mcp/search-mcp
  - https://github.com/ihor-sokoliuk/mcp-searxng
verified: 2026-12-31
confidence: tested
---

# Search tools for agents

MCP servers that let a model look things up, for the Playground and for agents. The manifests are `guide/manifests/17-search-mcp.yaml` and `17-search-mcp-catalog.yaml`, and module 03 explains them in step 11.

## Red Hat documentation

| Server | Use it for | Limits |
| --- | --- | --- |
| Offline Knowledge Portal in the cluster (Developer Preview) | Playground, shared agents, disconnected clusters | The image has 11 GB. Its content is as old as the image: on December 31, 2026 it had OpenShift AI 3.5 and an early 3.6 version |
| `https://docs-mcp.api.redhat.com/mcp` | Coding agents of one person ([[docs-mcp-setup]]) | Every user signs in with a Red Hat account in a browser. From the cluster it answers 401 |

Documentation, errata and CVEs work without a key. A personal access key adds Knowledgebase solutions and articles; the license doesn't allow sharing them in public. See [[red-hat-offline-knowledge-portal]].

## Web search

| Service | Key | In our test |
| --- | --- | --- |
| Tavily | Free key with 1,000 credits a month; a limited mode without a key | Not run. First choice for a PoC: one account, search and page text |
| Brave Search | Needed. Paid, with a monthly credit | Not run. It has its own search index, and its MCP server runs in your cluster |
| Parallel | Not needed for light use | Works. `web_search` and `web_fetch`, under a second |
| SearXNG | None. You run it yourself | Not run. It asks other search engines, and they can block the cluster too |
| DuckDuckGo (`mcp/duckduckgo`) | None | Reads pages. Search returned nothing from AWS, probably because of bot detection |

With every one of them, the query leaves the cluster, and a query can contain what the user typed. Clear it with the customer. Text from the web can also contain instructions for the model: keep guardrails on, and don't give the same agent tools that change things.

Don't use the browser imitation of the DuckDuckGo server to get around its bot detection.

## Traps in 3.6

- **405:** the Playground opens a `GET` stream on `/mcp` and leaves out servers that refuse it. The portal, Parallel and others do. The small bridge in `17-search-mcp.yaml` keeps the stream open and passes every `POST` on. It can also add an API key from a Secret.
- **421 `Invalid Host header`:** servers built with the Python MCP SDK accept only `localhost` unless they are told otherwise. Add the name of the Service.
- **No start command:** `mcp/duckduckgo` needs its command as the first item in `spec.config.arguments`.
- **`oc apply` on `gen-ai-aa-mcp-servers`:** use `--server-side` with an own field manager, so that the entries of other modules stay.

## See also

- [[mcp-lifecycle-operator]]
- [[troubleshooting-the-genai-playground]]
