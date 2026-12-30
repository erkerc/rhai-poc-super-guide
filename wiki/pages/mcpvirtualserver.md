---
type: component
products: [rhcl, ocp]
versions: [rhcl-1.4]
sources:
  - raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L282-297
  - raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L298-312
  - raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L313-345
verified: 2026-08-30
confidence: documented
---

# MCPVirtualServer

`mcp.kuadrant.io/v1alpha1`. A named subset of the aggregated tool and prompt
list. Aggregating twenty MCP servers behind one endpoint solves auth and
configuration, and then hands the model a tool list too long to choose from
well; this CR is the answer to that second problem.
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L282-297)

## It filters discovery, nothing else

**A virtual server changes what `tools/list` and `prompts/list` return. It does
not change routing and it does not change authorization.** A client that knows a
tool's name can still call it whether or not the virtual server lists it — the
`AuthPolicy` is what stops that, not this.
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L282-297)

Treat it as ergonomics for the model, and keep security in
[[configuring-mcp-gateway-authorization]].

```yaml
apiVersion: mcp.kuadrant.io/v1alpha1
kind: MCPVirtualServer
metadata:
  name: dev-tools
  namespace: mcp-system
spec:
  description: "Development and debugging tools"
  tools:
    - mcpserver1_devtool1
    - mcpserver2_headers1
  prompts:
    - test2_data_summary
```

Tool and prompt names are the **prefixed** names, as federated — see
[[mcpserverregistration]]. `prompts` is optional.
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L313-345)

## Selected by header

Clients pick a virtual server with the `X-Mcp-Virtualserver` header, value
`namespace/name`:

```
X-Mcp-Virtualserver: mcp-system/dev-tools
```

Omit the header and the client sees everything it is authorized to see.
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L313-345)

## What a user actually sees is the intersection

The broker applies two filters in order on a list request, and the result is the
overlap, not the union:
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L298-312)

1. **Identity filtering** — the `x-mcp-authorized` header injected by the
   `AuthPolicy` cuts the list to capabilities the user has `resource_access`
   roles for.
2. **Virtual server filtering** — `X-Mcp-Virtualserver` then cuts it further to
   the names in the CR.

Worked example from the docs: the `accounting` virtual server lists `test1_greet`
and `test3_add`; a user holding only the `greet` role on
`mcp-test/test-server1` sees just `test1_greet`.

Consequence for debugging: "my tool disappeared from the list" has two possible
causes and you need both to be right. Check the CR *and* the user's roles.

Note that step 1 only happens once trusted-header filtering is configured — see
[[revoking-mcp-tool-access]]. Without it, identity filtering does not reduce the
displayed list at all.

## See also

- [[creating-virtual-mcp-servers]]
- [[mcpserverregistration]]
- [[mcp-gateway]]
- [[configuring-mcp-gateway-authorization]]
