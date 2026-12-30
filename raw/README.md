# Source snapshots

Copies of public sources that the wiki cites, so that a citation still works when the page behind it changes. Cite a snapshot as `raw/<path>#L10-20`.

- Never edit a snapshot. Add a new file or version folder instead.
- Start a new snapshot with frontmatter: `source`, `url`, `version` or `commit`, and the date you fetched it.
- Only public sources belong here. No customer files, internal decks, or Knowledgebase text.
- Snapshots are for finding a topic and for history. Before you state a product fact, check the current documentation with the MCP server.

| Folder | Files | Source | Commit |
| --- | --- | --- | --- |
| `bu-maas-guide/source-snapshots` | 1 | https://github.com/rh-aiservices-bu/rhoai-maas-guide | `d51a9de911` |
| `envoy/v1.34.14` | 2 | https://github.com/envoyproxy/envoy |  |
| `envoy/v1.35.0` | 2 | https://github.com/envoyproxy/envoy |  |
| `gpu-operator/deployments` | 2 | https://github.com/NVIDIA/gpu-operator | `75210df` |
| `ipp/source-snapshots` | 3 | https://github.com/opendatahub-io/ai-gateway-payload-processing | `91dc39e890` |
| `kserve/config` | 1 | https://github.com/kserve/kserve | `ee3d9e5` |
| `kserve/docs` | 1 | https://github.com/kserve/kserve | `ee3d9e5` |
| `kuadrant-operator/doc` | 9 | https://github.com/Kuadrant/kuadrant-operator | `b150b26` |
| `kuadrant-operator/examples` | 8 | https://github.com/Kuadrant/kuadrant-operator | `b150b26` |
| `llm-d/docs` | 3 | https://github.com/llm-d/llm-d | `4cd4ed4` |
| `maas/docs` | 31 | https://github.com/opendatahub-io/models-as-a-service | `07a5185` |
| `maas/source-snapshots` | 1 | https://github.com/opendatahub-io/models-as-a-service | `c142911535` |
| `rhai-inference/3.5` | 3 | https://docs.redhat.com/en/documentation/red_hat_ai_inference/3.5 |  |
| `rhcl/1.4` | 10 | https://docs.redhat.com/en/documentation/red_hat_connectivity_link/1.4 |  |
| `rhoai/3.5` | 39 | https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.5 |  |
| `rhoai/3.6` | 3 | https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6 |  |
| `vllm/docs` | 5 | https://github.com/vllm-project/vllm | `ab52667` |

Each source keeps its own license. Red Hat documentation is published under a Creative Commons license that asks for attribution; the notice is in each guide on docs.redhat.com. The upstream projects have their license in their repository.

## What was copied on December 30, 2026

The wiki and these snapshots come from two workspaces: a technical wiki for OpenShift AI, and a presales wiki. Copied were the technical pages on OpenShift AI, Connectivity Link, the MCP gateway, llm-d, the NVIDIA GPU Operator and the Red Hat documentation tools, plus only those snapshots that a page or module cites. The two pages on 3.6 feature status and Navigator were rewritten from the presales wiki.

Left out on purpose: subscription and sizing pages, brand assets, presentations, roadmap statements, model-specific incident notes, and evidence from live environments.
