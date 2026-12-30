---
type: procedure
products: [rhcl, ocp]
versions: [rhcl-1.4]
sources:
  - raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L35-48
  - raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L49-74
  - raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L110-131
verified: 2026-08-30
confidence: documented
---

# Registering an in-cluster MCP server with the gateway

Two objects, in order: an `HTTPRoute` that reaches the server, then an
[[mcpserverregistration]] pointing at that route. The gateway discovers the
backend service from the route, so the route must exist first.
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L35-48)

For a server outside the cluster, use [[registering-external-mcp-servers]] —
it needs three more objects before this pair.

## Preconditions

- [[installing-the-mcp-gateway]] complete: operator, `Gateway`, listener,
  `MCPGatewayExtension` Ready.
- A `ReferenceGrant` if the Gateway is in another namespace.
- Logged in with `admin`.
- A prefix chosen. It is **immutable**, and lowercase letters, digits and
  underscores only, starting with a letter or digit.
  (raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L49-74)

## 1. HTTPRoute to the server

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: mcp-api-key-server-route
  namespace: mcp-test
  labels:
    mcp-server: 'true'
spec:
  parentRefs:
    - name: mcp-gateway
      namespace: gateway-system
  hostnames:
    - 'api-key-server.mcp.local'
  rules:
    - matches:
        - path:
            type: PathPrefix
            value: /
      backendRefs:
        - name: mcp-api-key-server
          port: 9090
```

```bash
oc apply -f mcp-api-key-server-route.yaml
```

The hostname here is the **internal** routing hostname, not what clients use —
clients only ever talk to the gateway's `/mcp`. `parentRefs` must match the
Gateway you targeted with the `MCPGatewayExtension`. The route must be in the
same namespace as the registration unless you set `targetRef.namespace`.
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L49-74)

## 2. Credential Secret, if the server needs one

Skip if the backend needs no authentication — then omit `credentialRef` in
step 3.

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: mcp-server-one-secret
  namespace: mcp-test
  labels:
    mcp.kuadrant.io/secret: "true"
type: Opaque
stringData:
  api-key: "<credential>"
```

**The `mcp.kuadrant.io/secret: "true"` label is mandatory.** Without it the
controller cannot see the Secret at all.
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L194-214)

## 3. MCPServerRegistration

```yaml
apiVersion: mcp.kuadrant.io/v1alpha1
kind: MCPServerRegistration
metadata:
  name: mcp-server-one
  namespace: mcp-test
spec:
  prefix: serverone_
  targetRef:
    group: "gateway.networking.k8s.io"
    kind: "HTTPRoute"
    name: "mcp-api-key-server-route"
    namespace: "mcp-test"
  credentialRef:
    name: mcp-server-one-secret
    key: api-key
```

```bash
oc apply -f mcp-server-one.yaml
```

Name it deliberately: `<namespace>/<name>` becomes the identity provider client
ID when you add tool-level authorization, so renaming later breaks every role
mapping. See [[configuring-mcp-gateway-authorization]].
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L476-507)

## Verification

```bash
oc get mcpsr -A
```

```
NAMESPACE  NAME            PREFIX     TARGET              PATH  READY  TOOLS  CREDENTIALS  AGE
mcp-test   mcp-server-one  serverone  mcp-api-key-server  /mcp  True   4                   14m
```

`READY True` with a non-zero `TOOLS` count is the real success signal. For the
full status block including `discoveredTools`:

```bash
oc get mcpsr -A -o yaml
```

Expected in `status.conditions`: `reason: Ready`, `status: "True"`, message
`server added successfully. Total tools added 5`.
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L49-74)

## Verification through the protocol

Prove the tools are actually federated, not just that the CR is happy. This is
a three-call sequence because MCP is session-based.
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L110-131)

```bash
curl -s -D /tmp/mcp_headers -X POST http://mcp.example.com/mcp \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc": "2.0", "id": 1, "method": "initialize",
       "params": {"protocolVersion": "2025-11-25", "capabilities": {},
                  "clientInfo": {"name": "test-client", "version": "1.0.0"}}}'

SESSION_ID=$(grep -i "mcp-session-id:" /tmp/mcp_headers | cut -d' ' -f2 | tr -d '\r')
echo "MCP Session ID: $SESSION_ID"

curl -X POST http://mcp.example.com/mcp \
  -H "Content-Type: application/json" \
  -H "mcp-session-id: $SESSION_ID" \
  -d '{"jsonrpc": "2.0", "id": 2, "method": "tools/list"}'

curl -X POST http://mcp.example.com/mcp \
  -H "Content-Type: application/json" \
  -H "mcp-session-id: $SESSION_ID" \
  -d '{"jsonrpc": "2.0", "id": 3, "method": "prompts/list"}'

rm -f /tmp/mcp_headers
```

Expected: tools and prompts listed **with your prefix applied**. Unprefixed
names mean you are talking to the backend directly rather than through the
gateway.

A prompt is fetched by its prefixed name:

```bash
curl -X POST http://mcp.example.com/mcp \
  -H "Content-Type: application/json" \
  -H "mcp-session-id: $SESSION_ID" \
  -d '{"jsonrpc":"2.0","id":4,"method":"prompts/get",
       "params":{"name":"myserver_gh_pr_review","arguments":{"pr_number":"42"}}}'
```

## Rollback

```bash
oc delete mcpserverregistration mcp-server-one -n mcp-test
```

Tools disappear from the federated list. The `HTTPRoute` and the backend are
untouched.

## Failure

`READY` false, or true with `TOOLS 0` — see
[[troubleshooting-mcp-gateway-registration]].

## See also

- [[mcpserverregistration]]
- [[registering-external-mcp-servers]]
- [[creating-virtual-mcp-servers]]
- [[configuring-mcp-gateway-authentication]]
