---
type: procedure
products: [rhcl, ocp]
versions: [rhcl-1.4]
sources:
  - raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L454-475
  - raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L476-507
verified: 2026-08-30
confidence: documented
---

# Configuring MCP gateway authorization

Per-tool and per-prompt access control: which authenticated user may call which
tool on which server. Authentication must already be in place —
[[configuring-mcp-gateway-authentication]].

## How a decision gets made

(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L454-475)

1. User authenticates, receives a JWT carrying permissions.
2. Client issues `tools/call`.
3. The `AuthPolicy` verifies the JWT and extracts claims.
4. A CEL expression compares the requested tool against those claims.
5. Allow or deny.

The comparison is possible because the [[mcp-gateway]] router has already put
`x-mcp-toolname`, `x-mcp-promptname` and `x-mcp-servername` on the request.

## Two conventions you must honour

**The policy targets the `mcps` listener, not `mcp`.** `mcp` handles public
traffic and carries the authentication-only policy; `mcps` is the internal
listener for `tools/call` routing, and it is the only place tool-level
authorization runs. Target the wrong one and everything appears configured while
nothing is enforced.

**The IdP client ID must equal `<namespace>/<name>` of the
[[mcpserverregistration]].** A CR named `arithmetic-mcp-server` in namespace
`mcp-ns` requires a Keycloak client called exactly `mcp-ns/arithmetic-mcp-server`,
because that is the string the router puts in `x-mcp-servername` and the CEL
expression looks up in `resource_access`.

(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L476-507)

## Preconditions

- MCP gateway and Connectivity Link installed.
- A `Gateway` with **both** `mcp` and `mcps` listeners.
- Authentication `AuthPolicy` on the `mcp` listener.
- The IdP issuing `group` and `role` claims, with client IDs matching the
  namespaced registration names.

## 1. Claims in the token

Roles carry the allowed capability names. Tools are bare names; prompts are
prefixed `prompt:`.

```json
{
  "resource_access": {
    "mcp-ns/arithmetic-mcp-server": {
      "roles": ["add", "sum", "multiply", "divide", "prompt:math_tutor"]
    },
    "mcp-ns/geometry-mcp-server": {
      "roles": ["area", "distance", "volume", "prompt:calculate_area"]
    }
  }
}
```

## 2. AuthPolicy on the mcps listener

```yaml
apiVersion: kuadrant.io/v1
kind: AuthPolicy
metadata:
  name: mcp-tool-auth-policy
  namespace: gateway-system
spec:
  targetRef:
    group: gateway.networking.k8s.io
    kind: Gateway
    name: mcp-gateway
    sectionName: mcps
  rules:
    authentication:
      'sso-server':
        jwt:
          issuerUrl: https://keycloak.example.com/realms/mcp
    authorization:
      'tool-access-check':
        when:
          - predicate: "request.headers.exists(h, h == 'x-mcp-toolname')"
        patternMatching:
          patterns:
            - predicate: |
                ('tool:' + request.headers['x-mcp-toolname']) in
                (has(auth.identity.resource_access) &&
                 auth.identity.resource_access.exists(p, p == request.headers['x-mcp-servername'])
                 ? auth.identity.resource_access[request.headers['x-mcp-servername']].roles : [])
      'prompt-access-check':
        when:
          - predicate: "request.headers.exists(h, h == 'x-mcp-promptname')"
        patternMatching:
          patterns:
            - predicate: |
                ('prompt:' + request.headers['x-mcp-promptname']) in
                (has(auth.identity.resource_access) &&
                 auth.identity.resource_access.exists(p, p == request.headers['x-mcp-servername'])
                 ? auth.identity.resource_access[request.headers['x-mcp-servername']].roles : [])
    response:
      unauthenticated:
        headers:
          'WWW-Authenticate':
            value: Bearer resource_metadata=http://mcp.example.com:8001/.well-known/oauth-protected-resource
        body:
          value: |
            {"error": "Unauthorized", "message": "MCP Access denied: Authentication required."}
      unauthorized:
        body:
          value: |
            {"error": "Forbidden", "message": "MCP Access denied: Insufficient permissions."}
```

```bash
oc apply -f mcp-tool-auth-policy.yaml
```

Each check is gated by a `when` predicate on the presence of the relevant
header, so a tool call runs the tool check and a prompt fetch runs the prompt
check. The ternary with `has(...)` and `exists(...)` is what makes a token with
no `resource_access` for that server evaluate to an empty list — a deny —
rather than erroring.

Note the token role is `add` but the predicate builds `tool:add`. The `tool:`
prefix is added by the expression, not stored in the claim, in this example.

(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L476-507)

## Alternative: OPA

Where CEL gets unwieldy, the same decision can be expressed as a Rego rule that
extracts allowed capabilities per server from `resource_access`:

```yaml
      authorization:
        'authorized-capabilities':
          opa:
            rego: |
              allow = true
              capabilities = {
                "tools": { server: tools |
                  server := object.keys(input.auth.identity.resource_access)[]
                  tools := [substring(r, count("tool:"), -1) |
                    r := input.auth.identity.resource_access[server].roles[]
                    startswith(r, "tool:") ] },
                "prompts": { server: prompts |
                  server := object.keys(input.auth.identity.resource_access)[]
                  prompts := [substring(r, count("prompt:"), -1) |
                    r := input.auth.identity.resource_access[server].roles[]
                    startswith(r, "prompt:") ] }
              }
            allValues: true
```

This same `capabilities` object is reused as the source for the signed
`x-mcp-authorized` header in [[revoking-mcp-tool-access]] — worth adopting the
OPA form now if you intend to hide revoked tools later.

## Verification

```bash
oc get authpolicy mcp-tool-auth-policy -n gateway-system \
  -o jsonpath='{.status.conditions[?(@.type=="Enforced")].status}'
```

Expected: `True`.

```bash
oc logs -n mcp-system -l app.kubernetes.io/name=mcp-gateway
```

The logs carry the authorization decisions. A call to a tool the user does not
hold should produce the `Forbidden` body above.

## Known limit

Authorization blocks the **call**, but the tool still appears in `tools/list`
until you configure trusted-header filtering. Users see tools they cannot use.
Fixing that is [[revoking-mcp-tool-access]].
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L514-534)

## Rollback

```bash
oc delete authpolicy mcp-tool-auth-policy -n gateway-system
```

Authentication on the `mcp` listener is unaffected; only tool-level enforcement
stops.

## See also

- [[revoking-mcp-tool-access]]
- [[mcpserverregistration]]
- [[kuadrant-authpolicy]]
- [[kuadrant-auth-overview]]
- [[mcpvirtualserver]]
