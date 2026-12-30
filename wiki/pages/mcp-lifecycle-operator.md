---
type: component
products: [rhoai, ocp]
versions: [rhoai-3.5, ocp-4.22]
sources:
  - raw/rhoai/3.5/working-with-the-mcp-catalog.md#L145-158
  - raw/rhoai/3.5/working-with-the-mcp-catalog.md#L159-166
  - raw/rhoai/3.5/working-with-the-mcp-catalog.md#L167-176
  - raw/rhoai/3.5/working-with-the-mcp-catalog.md#L177-188
  - raw/rhoai/3.5/working-with-the-mcp-catalog.md#L189-196
  - raw/rhoai/3.5/working-with-the-mcp-catalog.md#L197-217
  - raw/rhoai/3.5/working-with-the-mcp-catalog.md#L364-384
verified: 2026-08-30
confidence: documented
---

# MCP Lifecycle Operator

Technology Preview in RHOAI 3.5.
(raw/rhoai/3.5/working-with-the-mcp-catalog.md#L145-158)

The RHOAI component that runs MCP servers as ordinary OpenShift workloads. It
watches `MCPServer` CRs and provisions the Deployment, Service, NetworkPolicy
and cluster-internal URL for each one — which is what lets a developer deploy a
server from the AI Hub MCP Catalog without writing manifests or hunting for a
container image.
(raw/rhoai/3.5/working-with-the-mcp-catalog.md#L145-158)

It follows the same component-controller pattern as `MLflowOperator`,
`FeastOperator` and [[ogx-server]]'s OGX: you turn it on with `managementState`
in the [[datasciencecluster]]. The component key is `mcplifecycleoperator`, and
in 3.5 it defaults to `Removed`.
(raw/rhoai/3.5/working-with-the-mcp-catalog.md#L159-166)

## Three things it is not

**Not the MCP Gateway Operator.** That is a separate RHCL install providing
routing and access control at the gateway layer. Enabling the lifecycle operator
does not install it, and not every deployment scenario needs it.
(raw/rhoai/3.5/working-with-the-mcp-catalog.md#L177-188)

**Not itself an MCP server.** It is a Kubernetes operator that runs other
people's MCP servers.
(raw/rhoai/3.5/working-with-the-mcp-catalog.md#L189-196)

**Not `rhoai-mcp`.** That is a distinct MCP server which lets MCP-capable coding
agents drive RHOAI itself — model recommendation, project management, manifest
generation. Same three letters, unrelated component.
(raw/rhoai/3.5/working-with-the-mcp-catalog.md#L189-196)

## Relationship to the catalog

The AI Hub MCP Catalog is the discovery and deploy UI — a federated plugin in
the RHOAI dashboard, pre-loaded with servers from Red Hat, partners and the
community, with metadata supplied by a separate `model-metadata-collection` data
container. This operator is its runtime backend. Without the operator, the
catalog still browses; the **Deploy MCP server** button is disabled.
(raw/rhoai/3.5/working-with-the-mcp-catalog.md#L167-176)

The catalog UI is additionally gated by the `mcpCatalog` feature flag on
`OdhDashboardConfig` — two switches, both required. See
[[enabling-the-mcp-lifecycle-operator]].

## Servers are stateful by default

The operator sets `SessionAffinity: ClientIP` on the Service it creates, on the
assumption that an MCP server holds per-client session state. That pins each
client to one pod, so **adding replicas does not spread existing connections**.
(raw/rhoai/3.5/working-with-the-mcp-catalog.md#L364-384)

Set `spec.mcp.stateless: true` to get `SessionAffinity: None` and real
load-balancing — but only if the server itself declares that it is stateless.
The operator runs the workload; it does not manage session state inside it, and
a stateful server marked stateless breaks in ways that look like intermittent
tool failures.

## Technology Preview limitations

(raw/rhoai/3.5/working-with-the-mcp-catalog.md#L197-217)

| Limitation | Detail |
|---|---|
| No CRD API compatibility | `MCPServer` is `v1alpha1`; types and fields can change in a future release with no migration path. |
| Single cluster only | Multi-cluster MCP server management is not validated. |
| No governance | No rate limiting, access control or policy enforcement. That is the [[mcp-gateway]]'s job, separately installed. |
| Dashboard needs a flag | `mcpCatalog` on `OdhDashboardConfig`. |
| Gateway not bundled | Install the MCP Gateway Operator separately if you need routing or access control. |
| Disconnected mirroring | The operator image is in the RHOAI catalog `relatedImages`, so OLM air-gapped mirroring covers it. **Individual MCP server images from the catalog may need extra mirroring** — check each server's metadata for image references. |

That last row is the one that surprises people on a disconnected cluster: the
operator mirrors for free, the servers it deploys do not. See
[[mirroring-images-for-disconnected-install]].

## See also

- [[enabling-the-mcp-lifecycle-operator]]
- [[deploying-mcp-servers-from-the-catalog]]
- [[mcp-in-rhoai-overview]]
- [[datasciencecluster]]
- [[mcp-gateway]]
