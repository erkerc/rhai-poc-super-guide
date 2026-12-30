---
type: procedure
products: [rhcl, ocp]
versions: [rhcl-1.4]
sources:
  - raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L514-534
  - raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L535-561
  - raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L562-596
verified: 2026-08-30
confidence: documented
---

# Revoking MCP tool access

Revocation is a **role removal in the identity provider**, not an action on the
cluster. There is no revoke API on the gateway.
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L535-561)

## The timing you must explain to a customer

**You cannot revoke an in-flight token, and you cannot revoke instantly.**
Access is governed by JWTs that stay valid until they expire; revocation takes
effect when the token is reissued without the role. To shorten the window,
reduce the access-token lifespan in the IdP — Keycloak's **Access Token
Lifespan** — and accept the extra refresh traffic.
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L514-534)

| Case | Effect |
|---|---|
| New sessions | authenticate after revocation, token lacks the role, denied immediately |
| Existing sessions | keep access until their token expires |
| In-flight `tools/call` | completes normally; the check runs before the backend, so only new requests can be denied |

Two enforcement points, with different symptoms:

- `tools/call` — the CEL predicate checks `x-mcp-toolname` against
  `resource_access`. A revoked tool returns
  `failed to create session for mcp server: failed to create client: transport
  error: server returned 4xx for initialize POST, likely a legacy SSE server`.
  Misleading text; it is an authorization denial, not a protocol problem.
- `tools/list` — the broker filters the list using the signed
  `x-mcp-authorized` header. **This only works once you configure trusted
  headers**, below. Until then, revoked tools still appear in the list.

## Part 1 — revoke the role

Preconditions: authorization already configured per
[[configuring-mcp-gateway-authorization]], `admin` on the cluster, servers
registered.

In Red Hat build of Keycloak, remove the client-role mapping. The client is the
namespaced `MCPServerRegistration` name (`mcp-test/test-server1`); each role is
a tool name (`greet`, `headers`) or a `prompt:`-prefixed prompt name.
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L535-561)

- Group: **Groups** → the group → **Role mapping** → remove the role from the
  client.
- User: **Users** → the user → **Role mapping** → remove the role from the
  client.

### Verification

Log out of any MCP Inspector session and back in as the affected user to force a
fresh token. Connect to the gateway's `/mcp`, authenticate through the OAuth
flow, then under **Tools → List Tools** the revoked tool **is still displayed**
and calling it returns `500`. That is the expected pre-filtering behaviour, and
the reason to do part 2.

## Part 2 — hide revoked capabilities from the list

Authorino generates a wristband JWT, signed with an ECDSA key pair, carrying the
user's authorized capabilities. The broker validates it and filters `tools/list`
and `prompts/list` accordingly.
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L562-596)

Preconditions: both `mcp` and `mcps` listeners; authentication policy on `mcp`;
tool-level authorization policy on `mcps`.

### 1. Key pair

```bash
openssl ecparam -name prime256v1 -genkey -noout -out private-key.pem
openssl ec -in private-key.pem -pubout -out public-key.pem
```

Private key into the Authorino namespace, public key into the MCP gateway
namespace. Note the different data keys — `key.pem` vs `key`:

```bash
oc create secret generic trusted-headers-private-key \
  --from-file=key.pem=private-key.pem -n kuadrant-system \
  --dry-run=client -o yaml | oc apply -f -

oc create secret generic trusted-headers-public-key \
  --from-file=key=public-key.pem -n mcp-system \
  --dry-run=client -o yaml | oc apply -f -
```

The `MCPGatewayExtension` reports `SecretInvalid` if the data key is wrong.

### 2. Replace, do not patch, the mcp AuthPolicy

```bash
oc delete authpolicy mcp-jwt-auth-policy -n gateway-system --ignore-not-found
```

**Delete first.** `oc apply` merges the old and new policies, leaving both rule
sets active. This is called out explicitly in the docs and it is the step most
likely to be skipped.

Then `oc create` the replacement. Its shape, abbreviated — the OPA rule computes
`capabilities`, and the response block signs it into `x-mcp-authorized`:

```yaml
apiVersion: kuadrant.io/v1
kind: AuthPolicy
metadata:
  name: mcp-auth-policy
  namespace: gateway-system
spec:
  targetRef:
    group: gateway.networking.k8s.io
    kind: Gateway
    name: mcp-gateway
    sectionName: mcp
  when:
    - predicate: "!request.path.contains('/.well-known')"
  rules:
    authentication:
      'keycloak':
        jwt:
          issuerUrl: https://keycloak.example.com:port/realms/mcp
    authorization:
      'allow-mcp-method':
        patternMatching:
          patterns:
            - predicate: |
                !request.headers.exists(h, h == 'x-mcp-method') ||
                (request.headers['x-mcp-method'] in
                 ["tools/list","prompts/list","initialize","notifications/initialized"])
      'authorized-capabilities':
        opa:
          rego: |
            allow = true
            capabilities = {
              "tools": { server: tools |
                server := object.keys(input.auth.identity.resource_access)[_]
                tools := [substring(r, count("tool:"), -1) |
                  r := input.auth.identity.resource_access[server].roles[_]
                  startswith(r, "tool:") ] },
              "prompts": { server: prompts |
                server := object.keys(input.auth.identity.resource_access)[_]
                prompts := [substring(r, count("prompt:"), -1) |
                  r := input.auth.identity.resource_access[server].roles[_]
                  startswith(r, "prompt:") ] }
            }
          allValues: true
    response:
      success:
        headers:
          x-mcp-authorized:
            wristband:
              issuer: 'authorino'
              customClaims:
                'allowed-capabilities':
                  selector: auth.authorization.authorized-capabilities.capabilities.@tostr
              tokenDuration: 300
              signingKeyRefs:
                - name: trusted-headers-private-key
                  algorithm: ES256
```

`allow-mcp-method` restricts the public `mcp` listener to the discovery and
handshake methods; anything else is expected to arrive via `mcps`.

### 3. Point the extension at the public key

```bash
oc patch mcpgatewayextension mcp-gateway-one -n mcp-system --type='merge' \
  -p='{"spec":{"trustedHeadersKey":{"secretName":"trusted-headers-public-key"}}}'

oc rollout status deployment/mcp-gateway -n mcp-system --timeout=60s
```

If the redeployment does not start on its own:

```bash
oc rollout restart deployment/mcp-gateway -n mcp-system
```

### Verification

```bash
oc get authpolicy mcp-auth-policy -n gateway-system \
  -o jsonpath='{.status.conditions[?(@.type=="Enforced")].status}'
```

Expected `True`. Then log out and back in as the affected user and list tools:
the revoked capability should now be **absent from the list**, not merely
uncallable.

## Interaction with virtual servers

Once trusted headers are on, [[mcpvirtualserver]] filtering composes with
identity filtering — the user sees the intersection. A tool missing from a
virtual server's list has two possible causes from then on.

## Rollback

Remove `trustedHeadersKey` from the extension and restore the simpler
authentication policy (delete, then create). Revoked tools become visible again
but stay uncallable, since the `mcps` authorization policy is independent.

## See also

- [[configuring-mcp-gateway-authorization]]
- [[configuring-mcp-gateway-authentication]]
- [[mcpgatewayextension]]
- [[mcpvirtualserver]]
- [[kuadrant-authpolicy]]
