---
type: concept
products: [rhoai, rhcl, ocp]
versions: [rhoai-3.5, rhcl-1.4, ocp-4.22]
sources:
  - raw/rhoai/3.5/working-with-the-mcp-catalog.md#L33-44
  - raw/rhoai/3.5/working-with-the-mcp-catalog.md#L45-62
  - raw/rhoai/3.5/working-with-the-mcp-catalog.md#L63-71
  - raw/rhoai/3.5/working-with-the-mcp-catalog.md#L84-98
  - raw/rhoai/3.5/working-with-the-mcp-catalog.md#L167-176
  - raw/rhoai/3.5/working-with-the-mcp-catalog.md#L177-188
  - raw/rhoai/3.5/working-with-the-mcp-catalog.md#L189-196
verified: 2026-08-30
confidence: documented
---

# MCP in RHOAI: which piece does what

Four differently-named things in RHOAI 3.5 have "MCP" in the name and they are
not layers of one product. Read this before installing anything.

| Thing | Ships in | Job |
|---|---|---|
| [[mcp-lifecycle-operator]] | RHOAI, DSC component `mcplifecycleoperator` | runs MCP servers as workloads from `MCPServer` CRs |
| AI Hub MCP Catalog | RHOAI dashboard plugin, flag `mcpCatalog` | browse and deploy servers; the UI for the above |
| [[mcp-gateway]] | Red Hat Connectivity Link 1.4 | one governed endpoint in front of many servers; auth, authz, aggregation |
| `rhoai-mcp` | an MCP server, not infrastructure | lets coding agents drive RHOAI itself |

(raw/rhoai/3.5/working-with-the-mcp-catalog.md#L167-176, raw/rhoai/3.5/working-with-the-mcp-catalog.md#L189-196)

## The split that matters

**The gateway is not part of RHOAI.** It is an RHCL operator. RHOAI does not
auto-install it, does not manage it, and does not upgrade it with the rest of
the platform — a cluster administrator installs it, configures its auth policies
and secrets, and upgrades it on its own cycle.
(raw/rhoai/3.5/working-with-the-mcp-catalog.md#L84-98)

**Enabling the lifecycle operator does not install the gateway**, and the docs
are explicit that not every scenario needs it.
(raw/rhoai/3.5/working-with-the-mcp-catalog.md#L177-188)

So the honest dependency picture is two mostly-independent tracks that meet only
where you choose to route through the gateway:

```
                 deploy a server           govern access to servers
                        |                             |
        MCP Lifecycle Operator (RHOAI)     MCP gateway Operator (RHCL)
                        |                             |
                 MCPServer CR                MCPGatewayExtension
                 Deployment/Service          MCPServerRegistration -> HTTPRoute
                        |                    MCPVirtualServer
                        +----------- optional ------- +
```

## Do I need the gateway?

You need it if any of these is true:
(raw/rhoai/3.5/working-with-the-mcp-catalog.md#L63-71, raw/rhoai/3.5/working-with-the-mcp-catalog.md#L45-62)

- You are configuring a `NemoGuardrails` CR with an `mcpGateway` field. The
  TrustyAI operator searches for `MCPGatewayExtension` resources and provisions
  an `mcp-sse-strip` EnvoyFilter for SSE-to-JSON conversion.
- You are using Agentic Starter Kits routed through the gateway rather than
  through a ConfigMap of server definitions.
- You want more than one server behind one endpoint and one credential.
- You want per-user, per-tool access control. The lifecycle operator has
  **none** — no rate limiting, no access control, no policy enforcement.
  (raw/rhoai/3.5/working-with-the-mcp-catalog.md#L197-217)

You do not need it to deploy a server from the catalog and point a playground at
it.

## Everything here is Technology Preview

The gateway operator, the lifecycle operator and the catalog are all Technology
Preview in this release: no production SLA, possibly incomplete, not recommended
for production, and `v1alpha1` CRDs with no backwards-compatibility commitment.
Saved playground agents are Developer *Preview*, which is weaker still — not
supported in any way, may vanish without a migration path.
(raw/rhoai/3.5/working-with-the-mcp-catalog.md#L33-44, raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L1055-1070)

Worth stating plainly to a customer before they build on it. See
red hat ai supportability matrix.

## Version floors

They differ, and the tighter one wins:
(raw/rhoai/3.5/working-with-the-mcp-catalog.md#L99-132, raw/rhoai/3.5/working-with-the-mcp-catalog.md#L218-251)

| Component | Requires |
|---|---|
| MCP gateway Operator | OCP 4.19–4.22, RHOAI 3.5 |
| MCP Lifecycle Operator | OCP **4.22 or later**, RHOAI 3.5 |
| Gen AI playground | OCP 4.19 or later |

The gateway operator pulls in the required RHCL version automatically as an OLM
dependency. Install RHCL 1.4.1 or later — **1.4.0 is deprecated** and can cause
authentication failures, API key errors, gateway instability and gateway pod
memory pressure.
(raw/rhcl/1.4/install-the-mcp-gateway.md#L29-46)

That RHCL 1.4.0 hazard is the same one recorded for MaaS in
[[maas-api-401-and-crashloop-errors]].

## Suggested order

1. [[installing-the-mcp-gateway]] — operator, Gateway, `mcp` **and** `mcps`
   listeners, `MCPGatewayExtension`.
2. [[configuring-mcp-gateway-authentication]] on the `mcp` listener.
3. [[registering-mcp-servers-with-the-gateway]] or
   [[registering-external-mcp-servers]].
4. [[configuring-mcp-gateway-authorization]] on the `mcps` listener.
5. [[enabling-the-mcp-lifecycle-operator]] and
   [[deploying-mcp-servers-from-the-catalog]], if you want catalog-driven
   deployment.
6. [[configuring-a-genai-playground]] to exercise it all.

[[demo-mcp-tools-end-to-end]] walks the whole thing as one sitting.

## See also

- [[mcp-gateway]]
- [[mcp-lifecycle-operator]]
- [[gen-ai-playground]]
- [[models-as-a-service]]
