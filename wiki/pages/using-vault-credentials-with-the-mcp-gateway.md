---
type: procedure
products: [rhcl, ocp]
versions: [rhcl-1.4]
sources:
  - raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L603-615
  - raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L616-638
  - raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L639-659
  - raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L660-681
  - raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L682-701
  - raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L702-730
verified: 2026-08-30
confidence: documented
---

# Using Vault credentials with the MCP gateway

`credentialRef` on an [[mcpserverregistration]] gives every caller the same
upstream credential. When the upstream API needs a **per-user** token — a
personal access token, a user-scoped API key — fetch it from HashiCorp Vault at
request time instead, keyed on the caller's identity.
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L603-615)

Who does what: the gateway is the entry point; Authorino, driven by an
`AuthPolicy`, validates the identity, logs in to Vault, retrieves that user's
secret and injects it as a header; Vault is the source of truth.

## 1. Trust between Authorino and Vault

Preconditions: MCP gateway installed, a `Gateway`, a Vault instance, and a
namespace for the MCP server secrets.
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L616-638)

Enable JWT authentication in Vault, then create a policy and a role:

```bash
curl -H "X-Vault-Token: $VAULT_TOKEN" -H 'Content-Type: application/json' -X POST \
  --data '{"policy": "path \"secret/data/mcp_gateway/*\" {\n capabilities = [\"read\", \"list\"]\n}"}' \
  <vault_service_hostname:port>/v1/sys/policies/acl/authorino

curl -H "X-Vault-Token: $VAULT_TOKEN" -H 'Content-Type: application/json' -X POST \
  --data '{"role_type": "jwt", "bound_audiences": ["authorino"],
           "user_claim": "sub", "policies": ["authorino"], "ttl": "1h"}' \
  <vault_service_url:port>/v1/auth/jwt/role/authorino-role
```

Read and list only — Authorino never writes. The docs recommend managing these
with Terraform or GitOps so the policies are recreated automatically if the
cluster is rebuilt.

## 2. AuthPolicy scoped to one server

Scoping per MCP server keeps secret paths and role logic separate for each
backend. This policy targets the server's `HTTPRoute`, not a Gateway listener.
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L639-659)

The metadata chain runs in three priority stages — get an OAuth token, exchange
it for a Vault client token, read the secret — each gated on the previous one
having produced what the next needs:

```yaml
apiVersion: kuadrant.io/v1
kind: AuthPolicy
metadata:
  name: vault-policy-mcpserver1
  namespace: mcpserver1
spec:
  targetRef:
    group: gateway.networking.k8s.io
    kind: HTTPRoute
    name: mcp-server-route
  rules:
    authentication:
      "mcp-clients":
        jwt:
          issuerUrl: <issuer_URL>
    metadata:
      "oauth-token":
        priority: 0
        http:
          url: <oauth_token_issuer_endpoint>
          method: POST
          credentials:
            authorizationHeader:
              prefix: Basic
          sharedSecretRef:
            name: authorino-oauth-client
            key: client_secret
          bodyParameters:
            grant_type: {value: client_credentials}
            scope: {value: openid}
        cache:
          key: {value: 'singleton'}
          ttl: 1800
      "vault-login":
        priority: 1
        when:
          - predicate: auth.metadata.exists(p, p == "oauth-token") && has(auth.metadata["oauth-token"].access_token)
        http:
          url: https://vault.vault.svc.cluster.local:8200/v1/auth/jwt/login
          method: POST
          body:
            expression: |
              "{\"role\": \"authorino\", \"jwt\": \"" + auth.metadata["oauth-token"].access_token + "\"}"
        cache:
          key: {value: 'singleton'}
          ttl: 3600
      "vault":
        priority: 2
        when:
          - predicate: auth.metadata.exists(p, p == "vault-login") && has(auth.metadata["vault-login"].auth) && has(auth.metadata["vault-login"].auth.client_token)
        http:
          urlExpression: |
            "https://vault.vault.svc.cluster.local:8200/v1/secret/data/mcp-gateway/" + auth.identity.sub
          method: GET
          headers:
            "X-Vault-Token":
              expression: auth.metadata["vault-login"].auth.client_token
    authorization:
      "found-vault-secret":
        patternMatching:
          patterns:
            - predicate: |
                has(auth.metadata.vault.data) && has(auth.metadata.vault.data.data) &&
                has(auth.metadata.vault.data.data.test_server2_pat) &&
                type(auth.metadata.vault.data.data.test_server2_pat) == string
    response:
      success:
        headers:
          "Authorization":
            plain:
              expression: |
                "Bearer " + auth.metadata.vault.data.data.test_server2_pat
---
apiVersion: v1
kind: Secret
metadata:
  name: authorino-oauth-client
  namespace: kuadrant-system
stringData:
  client_secret: <secret_value>
type: Opaque
```

Three things to get right:
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L660-681)

- The `authorino-oauth-client` Secret must be in the **Connectivity Link**
  namespace, not the MCP server's.
- `auth.identity.sub` is the per-user path segment. Change it if your claims
  identify a gateway user differently. The path must match your KV Secrets
  Engine version.
- The secret key — `test_server2_pat` in this example — is hardcoded in **two**
  places, the `found-vault-secret` predicate and the `response.headers`
  expression. Rename it in Vault and change both, or the PAT silently stops
  being injected.

`found-vault-secret` is a safety check, not access control: it fails the request
rather than injecting an empty header when the secret is absent.

Cache TTLs are the usual trade: 30 minutes on the OAuth token and 60 on the
Vault client token are reasonable when permissions rarely change; shorten or
disable per-rule when quota or usage shifts often.

## Verification

(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L682-701)

```bash
# store a secret for the user
curl -s -H "X-Vault-Token: $VAULT_TOKEN" -H 'Content-Type: application/json' -X POST \
  --data '{"data":{"test_server2_pat":"s3cr3t"}}' \
  <vault_service_url:port>/v1/secret/data/mcp_gateway/<sub>

# get an access token
ACCESS_TOKEN=$(curl <issuer_url> -s -d 'grant_type=client_credentials' \
  -d 'client_id=<mcp_client_id>' -d 'client_secret=<mcp_client_secret>' \
  -d 'scope=openid profile groups roles' | jq -r .access_token)

# open a session
curl -N -s -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H "Content-Type: application/json" -X POST -d '{"capabilities": {}}' \
  https://mcp-gateway-mcp-system.apps.example.com/v1/mcp/initialize
```

Then call a tool that echoes headers. Expected:

```json
{"jsonrpc":"2.0","id":1,"result":{"content":[
  {"type":"text","text":"Authorization: [Bearer s3cr3t]"}]}}
```

Seeing the stored value come back proves the whole chain — identity, Vault
login, secret read, header injection.

## Root token: bootstrap only

A root-token variant exists, replacing the three-stage chain with a single
`X-Vault-Token` from a Secret. It gives Authorino read and write on **every**
secret in Vault.
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L702-730)

Legitimate uses are narrow: first deploying Vault, bootstrapping the Kubernetes
and JWT auth methods once, and disaster recovery when every admin account is
locked out. The docs warn it is not for production.

## Rollback

```bash
oc delete authpolicy vault-policy-mcpserver1 -n mcpserver1
```

Requests stop carrying the injected `Authorization` header. Revoke the Vault
role and policy separately if Authorino should lose access entirely.

## See also

- [[registering-external-mcp-servers]]
- [[mcpserverregistration]]
- [[kuadrant-authpolicy]]
- [[kuadrant-auth-overview]]
