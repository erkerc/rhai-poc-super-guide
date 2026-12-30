---
type: procedure
products: [rhcl, ocp]
versions: [rhcl-1.4]
sources:
  - raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L395-413
  - raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L414-447
verified: 2026-08-30
confidence: documented
---

# Configuring MCP gateway authentication

Authentication goes on the **`mcp` listener** — the public one. Authorization is
a separate policy on the `mcps` listener; see
[[configuring-mcp-gateway-authorization]]. Doing only this one gets you "who are
you", not "may you call this tool".

Once enabled, the broker exposes OAuth 2.0 Protected Resource Metadata, so MCP
clients can discover the authorization server and complete the flow themselves
rather than being pre-configured. Unauthenticated requests get a `401` carrying
the discovery pointer.
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L395-413)

The example below uses Red Hat build of Keycloak, but the gateway accepts any
Istio- or Gateway API-compatible mechanism.

## Preconditions

- MCP gateway installed, Connectivity Link installed.
- A `Gateway` with an `mcp` listener.
- An OAuth 2.0/2.1 identity provider, ready.
  (raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L414-447)

## 1. Listener for the identity provider

If the IdP is reached through the same Gateway:

```bash
oc patch gateway mcp-gateway -n gateway-system --type json -p '[
  {"op":"add","path":"/spec/listeners/-","value":{
    "name":"keycloak","hostname":"keycloak.example.com","port":8002,
    "protocol":"HTTP","allowedRoutes":{"namespaces":{"from":"Selector",
      "selector":{"matchLabels":{"kubernetes.io/metadata.name":"keycloak"}}}}}}]'
```

## 2. Tell the broker what to advertise

These environment variables are what the broker serves at
`/.well-known/oauth-protected-resource`:

```bash
oc set env deployment/mcp-gateway \
  OAUTH_RESOURCE_NAME="MCP Server" \
  OAUTH_RESOURCE="http://mcp.example.com:8001/mcp" \
  OAUTH_AUTHORIZATION_SERVERS="http://keycloak.example.com:8002/realms/mcp" \
  OAUTH_BEARER_METHODS_SUPPORTED="header" \
  OAUTH_SCOPES_SUPPORTED="basic,groups,roles,profile" \
  -n mcp-system
```

| Variable | Is |
|---|---|
| `OAUTH_RESOURCE_NAME` | human-readable name for the MCP server |
| `OAUTH_RESOURCE` | canonical URI, used for token **audience validation** |
| `OAUTH_AUTHORIZATION_SERVERS` | authorization server URL for client discovery |
| `OAUTH_BEARER_METHODS_SUPPORTED` | usually `header`; also `body`, `query` |
| `OAUTH_SCOPES_SUPPORTED` | scopes this server supports |

`OAUTH_RESOURCE` must be the URI clients actually call, since it is what tokens
are audience-checked against.

## 3. AuthPolicy on the mcp listener

```yaml
apiVersion: kuadrant.io/v1
kind: AuthPolicy
metadata:
  name: mcp-jwt-auth-policy
  namespace: gateway-system
spec:
  targetRef:
    group: gateway.networking.k8s.io
    kind: Gateway
    name: mcp-gateway
    sectionName: mcp
  defaults:
    when:
      - predicate: "!request.path.contains('/.well-known')"
    rules:
      authentication:
        'keycloak':
          jwt:
            issuerUrl: http://keycloak.example.com:8002/realms/mcp
      response:
        unauthenticated:
          code: 401
          headers:
            'WWW-Authenticate':
              value: Bearer resource_metadata=http://mcp.example.com:8001/.well-known/oauth-protected-resource
          body:
            value: |
              {
                "error": "Unauthorized",
                "message": "Authentication required."
              }
```

```bash
oc apply -f mcp-jwt-auth-policy.yaml
```

The policy lives in the **Gateway's** namespace, and `sectionName` selects the
listener. The `when` predicate is what keeps `/.well-known` reachable
unauthenticated — remove it and clients can never discover the authorization
server, which presents as an authentication loop rather than as a policy error.
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L414-447)

Using `defaults:` here follows the Kuadrant defaults/overrides model — see
[[kuadrant-auth-overview]].

## Verification

Discovery must be reachable without a token:

```bash
curl http://mcp.example.com:8001/.well-known/oauth-protected-resource
```

```json
{ "resource_name": "MCP Server",
  "resource": "http://example.com:8001/mcp",
  "authorization_servers": ["http://keycloak.example.com:8002/realms/mcp"],
  "bearer_methods_supported": ["header"],
  "scopes_supported": ["basic","groups","roles","profile"] }
```

Protected endpoints must not be:

```bash
curl -v http://mcp.example.com:8001/mcp \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc": "2.0", "id": 1, "method": "tools/list"}'
```

Expected: `401` with a `WWW-Authenticate` header and the JSON error body. A
`200` here means the policy is not enforced — check
`oc get authpolicy -n gateway-system` for the `Enforced` condition, and confirm
`sectionName` names a listener that exists.

## Rollback

```bash
oc delete authpolicy mcp-jwt-auth-policy -n gateway-system
```

The gateway returns to unauthenticated. Note for the next step: when you later
replace this policy for trusted-header filtering, you must **delete and
re-create** rather than `oc apply` — apply merges old and new rules. See
[[revoking-mcp-tool-access]].
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L562-596)

## Next

- [[configuring-mcp-gateway-authorization]] — per-tool access control.

## See also

- [[kuadrant-authpolicy]]
- [[kuadrant-auth-overview]]
- [[mcp-gateway]]
- [[installing-the-mcp-gateway]]
