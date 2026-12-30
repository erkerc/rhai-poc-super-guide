---
type: component
products: [rhcl, ocp]
versions: [rhcl-1.4]
sources:
  - raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L35-48
  - raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L49-74
  - raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L75-109
verified: 2026-08-30
confidence: documented
---

# MCPServerRegistration

`mcp.kuadrant.io/v1alpha1`. Tells the [[mcp-gateway]] that a backend MCP server
exists, where to reach it, and what to call its tools.
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L35-48)

It does not point at a `Service`. It points at an `HTTPRoute`, and the discovery
controller reads the backend out of that route. So registering a server is
always two objects, in order: the `HTTPRoute` first, then this.
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L49-74)

```yaml
apiVersion: mcp.kuadrant.io/v1alpha1
kind: MCPServerRegistration
metadata:
  name: mcp-server-one
  namespace: mcp-test
spec:
  prefix: serverone_
  targetRef:
    group: gateway.networking.k8s.io
    kind: HTTPRoute
    name: mcp-api-key-server-route
    namespace: mcp-test
  credentialRef:
    name: mcp-server-one-secret
    key: api-key
```

## The prefix is load-bearing

Every tool and prompt from this server is federated into one list under
`spec.prefix`. That is how name collisions between servers are avoided
(`server1_search` vs `server2_search`), and it is how the router identifies the
target server on a call: it matches the prefix, strips it, and routes.
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L35-48)

Two constraints that bite:

- **Immutable.** Set once, at creation.
- **Lowercase letters, digits and underscores only**, starting with a letter or
  digit — enforced at the CRD schema level. An existing CR with a
  non-conforming prefix keeps working but can no longer be updated; the only fix
  is delete and re-create.

(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L49-74)

## Spec

(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L75-109)

| Field | Required | Notes |
|---|---|---|
| `targetRef` | yes | An `HTTPRoute`. `group` defaults to `gateway.networking.k8s.io`, `kind` to `HTTPRoute`, `namespace` to the CR's own. |
| `prefix` | no | See above. |
| `path` | no | Endpoint path on the backend. Default `/mcp`. |
| `credentialRef` | no | `Secret` with the upstream credential. `key` defaults to `token`. Omit entirely for a server that needs no auth. |

**The `Secret` must carry the label `mcp.kuadrant.io/secret: "true"`.** Without
it the controller cannot see the secret at all, and the failure looks like a
credential problem on the backend rather than a labelling problem in your YAML.
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L194-214)

The `HTTPRoute` must be in the same namespace as this CR unless
`targetRef.namespace` is set.
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L49-74)

## Status

`status.discoveredTools` is an integer, and it is the number that tells you the
registration actually worked. `Ready: True` with `discoveredTools: 0` means the
gateway reached the server but got no usable tools out of it — usually a
protocol-version or capability mismatch, which the broker checks before
federating anything.
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L75-109, raw/rhcl/1.4/mcp-gateway.md#L69-102)

```bash
oc get mcpsr -A
```

```
NAMESPACE  NAME            PREFIX     TARGET                  PATH  READY  TOOLS  CREDENTIALS  AGE
mcp-test   mcp-server-one  serverone  mcp-api-key-server      /mcp  True   4                   14m
mcp-prod   analytics-tools stats      analytics-route         /mcp  True   3                   5h
```

`mcpsr` is the short name.

## It is also an identity

When you configure tool-level authorization, the identity provider's client ID
must be the **namespaced name** of this CR — `<namespace>/<name>`, e.g.
`mcp-ns/arithmetic-mcp-server`. The router puts that string in
`x-mcp-servername` and the CEL expression looks it up in the token's
`resource_access` claim. Rename the CR and every role mapping breaks.
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L476-507)

## See also

- [[registering-mcp-servers-with-the-gateway]]
- [[registering-external-mcp-servers]]
- [[configuring-mcp-gateway-authorization]]
- [[mcp-gateway]]
- [[mcpvirtualserver]]
