---
type: procedure
products: [rhcl, ocp]
versions: [rhcl-1.4]
sources:
  - raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L313-345
  - raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L346-369
  - raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L370-388
verified: 2026-08-30
confidence: documented
---

# Creating virtual MCP servers

Curate the aggregated tool list into named subsets so a model is offered ten
relevant tools rather than a hundred. See [[mcpvirtualserver]] for what this
does and does not enforce — **it filters discovery only**, it is not access
control.

## Preconditions

- MCP gateway installed and configured.
- MCP servers registered, and you know their **prefixed** tool names. Get them
  from `tools/list` — see [[registering-mcp-servers-with-the-gateway]].
- `oc`, and `jq` for the verification below.

## Procedure

One CR per collection. Group by function.
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L313-345)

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
    - mcpserver3_debug1
---
apiVersion: mcp.kuadrant.io/v1alpha1
kind: MCPVirtualServer
metadata:
  name: data-tools
  namespace: mcp-system
spec:
  description: "Data analysis and reporting tools"
  tools:
    - mcpserver2_time
    - mcpserver1_get_stats
  prompts:
    - test2_data_summary
```

```bash
oc apply -f mcpvs-devtools.yaml
oc apply -f mcpvs-datatools.yaml
```

`prompts` is optional. The namespace can be any where you have permission to
create resources — it is only ever used as the first half of the selector
header.

## Verification

```bash
oc get mcpvirtualserver -A
```

Then prove the filtering through the protocol. Open a session first:
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L346-369)

```bash
curl -s -D /tmp/mcp_headers -X POST http://mcp.example.com:8001/mcp \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc": "2.0", "id": 1, "method": "initialize",
       "params": {"protocolVersion": "2025-11-25", "capabilities": {},
                  "clientInfo": {"name": "test-client", "version": "1.0.0"}}}'

SESSION_ID=$(grep -i "mcp-session-id:" /tmp/mcp_headers | cut -d' ' -f2 | tr -d '\r')
```

Filtered list:

```bash
curl -X POST http://mcp.example.com:8001/mcp \
  -H "Content-Type: application/json" \
  -H "mcp-session-id: $SESSION_ID" \
  -H "X-Mcp-Virtualserver: mcp-system/dev-tools" \
  -d '{"jsonrpc": "2.0", "id": 1, "method": "tools/list"}' | jq '.result.tools[].name'
```

Unfiltered, for comparison — same session, header omitted:

```bash
curl -X POST http://mcp.example.com:8001/mcp \
  -H "mcp-session-id: $SESSION_ID" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc": "2.0", "id": 1, "method": "tools/list"}' | jq '.result.tools[].name'
```

Expected: the first returns only the names in the CR; the second returns
everything from every registered server. Prompts behave identically with
`prompts/list`.

If the filtered list is **shorter** than the CR, that is not a bug — identity
filtering ran first and the user lacks roles for the missing tools. See
[[mcpvirtualserver]].

## Rollback

```bash
oc delete mcpvirtualserver dev-tools -n mcp-system
```

Clients that stop sending the header, or send one naming a deleted virtual
server, fall back to the full authorized list. Nothing about routing changes.
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L370-388)

## See also

- [[mcpvirtualserver]]
- [[registering-mcp-servers-with-the-gateway]]
- [[configuring-mcp-gateway-authorization]]
