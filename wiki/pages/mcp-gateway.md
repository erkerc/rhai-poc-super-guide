---
type: component
products: [rhcl, rhoai, ocp]
versions: [rhcl-1.4, rhcl-1.5, rhoai-3.5]
sources:
  - "https://docs.redhat.com/en/documentation/red_hat_connectivity_link/1.5/html/register_mcp_servers_and_create_policies/mcp-gateway-register-on-prem-mcp-servers (fetched 2026-12-02)"
  - raw/rhcl/1.4/mcp-gateway.md#L41-54
  - raw/rhcl/1.4/mcp-gateway.md#L55-68
  - raw/rhcl/1.4/mcp-gateway.md#L69-102
  - raw/rhoai/3.5/working-with-the-mcp-catalog.md#L45-62
  - raw/rhoai/3.5/working-with-the-mcp-catalog.md#L72-83
  - raw/rhoai/3.5/working-with-the-mcp-catalog.md#L84-98
verified: 2026-08-30
confidence: documented
---

# MCP gateway

**Connectivity Link 1.5.** The Red Hat registration chapter uses `mcp.kuadrant.io/v1`. For the installed 1.5.0 APIs and the strict dry runs of all three resource kinds, See the guide modules. The 1.4 material below retains its original version scope. [RHCL 1.5 registration procedure](https://docs.redhat.com/en/documentation/red_hat_connectivity_link/1.5/html/register_mcp_servers_and_create_policies/mcp-gateway-register-on-prem-mcp-servers)

Technology Preview in RHCL 1.4. Not supported under production SLAs.
(raw/rhcl/1.4/mcp-gateway.md#L29-40)

An Envoy extension that puts one governed endpoint in front of many backend MCP
servers, so agentic clients hold one URL and one credential instead of N of
each. It aggregates tools and prompts from every registered server, and it is
where authentication, authorization and tool-level access control are enforced.
(raw/rhcl/1.4/mcp-gateway.md#L41-54)

It ships as part of **Red Hat Connectivity Link**, not as part of RHOAI. RHOAI
neither installs nor upgrades it — a cluster administrator owns its whole
lifecycle, out of band from the RHOAI operator.
(raw/rhoai/3.5/working-with-the-mcp-catalog.md#L84-98)

## Not the same gateway as the other two

RHOAI clusters end up with several Gateway API gateways. Getting these confused
is the most common orientation error.
(raw/rhoai/3.5/working-with-the-mcp-catalog.md#L72-83)

| Gateway | Carries | Resources | Managed by |
|---|---|---|---|
| MCP gateway | MCP protocol traffic from agents to tool servers | `MCPGatewayExtension`, `MCPServerRegistration`, `MCPVirtualServer` (`mcp.kuadrant.io/v1alpha1`) | you, via RHCL |
| `data-science-gateway` | HTTP/gRPC inference to model endpoints | Gateway API `Gateway` | the RHOAI operator |
| `maas-default-gateway` | inference through Models as a Service | Gateway API `Gateway` | the RHOAI operator |

See [[models-as-a-service]] and [[maas-gateway-patterns]] for the third row.

## Three moving parts

The gateway is not one process. Knowing which of the three is misbehaving is
most of the diagnostic work.
(raw/rhcl/1.4/mcp-gateway.md#L69-102)

**Router** — an Envoy `ext_proc` filter that speaks MCP. It parses and validates
the JSON-RPC body and, from it, sets the headers everything downstream keys off:
`:authority`, `:path`, `x-mcp-method`, `x-mcp-servername`, `x-mcp-toolname`,
`mcp-session-id`. It also watches for `404` from a backend and invalidates the
session store when it sees one. Those `x-mcp-*` headers are what the
authorization CEL expressions read — see
[[configuring-mcp-gateway-authorization]].

**Broker** — a backend service that acts as the default MCP server on `/mcp`. It
handles `initialize`, discovers tools from every connected server and presents
one federated list, validates that a discovered server meets the minimum
protocol version and capabilities before including its tools, and proxies
`notifications/tools/list_changed` in both directions.

**Discovery controller** — a Kubernetes controller watching `MCPServerRegistration`
CRs and the `HTTPRoute`s they target, and writing the resulting configuration
into the broker and router config secret. It is what reports
`MCPServerRegistration` status.

## Design commitments

Routing is Gateway API; the implementation is Envoy, with Istio as the control
plane on OpenShift; policy is Connectivity Link (`AuthPolicy`, rate limiting).
The MCP gateway itself only concerns itself with the MCP protocol layer.
(raw/rhcl/1.4/mcp-gateway.md#L55-68)

Practical consequence: everything you already know about
[[kuadrant-authpolicy]] applies here unchanged. There is no MCP-specific policy
CRD.

## The two listeners

A working deployment needs **two** listeners on the `Gateway`, not one, and they
carry different policies:

- `mcp` — public traffic. Authentication-only `AuthPolicy`.
- `mcps` — internal `tools/call` routing. This is where the tool- and
  prompt-level authorization `AuthPolicy` must target.

Attaching the authorization policy to `mcp` instead of `mcps` is a silent
misconfiguration: authentication still works, tool-level access control simply
never runs.
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L476-507)

## What in RHOAI needs it

Two RHOAI features require this operator to be present:
(raw/rhoai/3.5/working-with-the-mcp-catalog.md#L63-71)

- **NeMo Guardrails MCP gateway integration** — a `NemoGuardrails` CR with an
  `mcpGateway` field makes the TrustyAI operator look for `MCPGatewayExtension`
  resources and auto-provision an `mcp-sse-strip` EnvoyFilter for SSE-to-JSON
  conversion.
- **Agentic Starter Kits** configured to route agent MCP traffic through the
  gateway rather than through a ConfigMap of MCP server definitions.

Deploying MCP servers from the AI Hub catalog does **not** require it — see
[[mcp-in-rhoai-overview]] for what needs what.

## See also

- [[mcpgatewayextension]]
- [[mcpserverregistration]]
- [[mcpvirtualserver]]
- [[installing-the-mcp-gateway]]
- [[mcp-in-rhoai-overview]]
- [[kuadrant-cr]]
