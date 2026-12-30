---
type: procedure
products: [rhcl, ocp]
versions: [rhcl-1.4]
sources:
  - raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L138-155
  - raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L156-174
  - raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L175-193
  - raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L194-214
  - raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L215-237
  - raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L238-257
  - raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L258-275
verified: 2026-08-30
confidence: documented
---

# Registering an external MCP server

An MCP server outside the cluster — GitHub Copilot's, a SaaS tool server —
needs five objects before the registration, because Istio will not route to a
host it does not know about. In-cluster servers skip straight to
[[registering-mcp-servers-with-the-gateway]].

Order: `ServiceEntry` → `DestinationRule` → `HTTPRoute` → `Secret` →
(`AuthPolicy`) → `MCPServerRegistration`.

## Preconditions

- [[installing-the-mcp-gateway]] complete.
- Istio for ingress control. OCP 4.19 and newer provides Istio through the
  Gateway API.
- The external server's host, port and credential.
  (raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L138-155)

## 1. ServiceEntry — put the host in the registry

```yaml
apiVersion: networking.istio.io/v1beta1
kind: ServiceEntry
metadata:
  name: mcp-external-server
  namespace: mcp-test
spec:
  hosts:
    - api.githubcopilot.com
  ports:
    - number: 443
      name: https
      protocol: HTTPS
  location: MESH_EXTERNAL
  resolution: DNS
```

(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L138-155)

## 2. DestinationRule — TLS to the external host

```yaml
apiVersion: networking.istio.io/v1beta1
kind: DestinationRule
metadata:
  name: mcp-external-server
  namespace: mcp-test
spec:
  host: api.githubcopilot.com
  trafficPolicy:
    tls:
      mode: SIMPLE
      sni: api.githubcopilot.com
```

`SIMPLE` is the default. `MUTUAL` in high-security environments, `ISTIO_MUTUAL`
with OpenShift Service Mesh, `DISABLE` for no TLS.
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L156-174)

## 3. HTTPRoute — internal hostname, rewritten outbound

The shape differs from the in-cluster case: the route matches an internal
hostname and rewrites the Host header to the external one on the way out.
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L175-193)

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: mcp-external-server
  namespace: mcp-test
spec:
  parentRefs:
    - group: gateway.networking.k8s.io
      kind: Gateway
      name: mcp-gateway
      namespace: gateway-system
  hostnames:
    - example.mcp.local
  rules:
    - matches:
        - path:
            type: PathPrefix
            value: /mcp
      filters:
        - type: URLRewrite
          urlRewrite:
            hostname: api.externalhostname.com
      backendRefs:
        - name: api.example.com
          kind: Hostname
          group: networking.istio.io
          port: 443
```

Two details that are easy to get wrong: `spec.hostnames` must match your
`*.mcp.local` Gateway value, and `backendRefs` uses
`kind: Hostname, group: networking.istio.io` — a Hostname backend, not a
Service.

## 4. Secret — backend API key

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: mcp-backend-auth
  namespace: mcp-test
  labels:
    mcp.kuadrant.io/secret: "true"
    app.kubernetes.io/part-of: mcp-gateway
type: Opaque
stringData:
  api-key: "mcp_prod_12abC34..."
```

The `mcp.kuadrant.io/secret: "true"` label is **required** — without it the
controller cannot see the Secret. `app.kubernetes.io/part-of` is optional. The
namespace must match the `ServiceEntry`. This key is consumed by the broker for
the upstream connection.
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L194-214)

## 5. AuthPolicy — only for OAuth

**Skip this if the external server takes a simple API key**; `credentialRef` in
step 6 covers that case and no policy is needed. Required when the server uses
OAuth, where the caller's own `Authorization` header must be passed through.
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L215-237)

```yaml
apiVersion: kuadrant.io/v1
kind: AuthPolicy
metadata:
  name: mcps-auth-policy
  namespace: mcp-test
spec:
  targetRef:
    group: gateway.networking.k8s.io
    kind: HTTPRoute
    name: mcp-external-server
  rules:
    response:
      success:
        headers:
          authorization:
            plain:
              expression: 'request.headers["authorization"]'
```

Note this targets the **HTTPRoute**, unlike the gateway-wide policies in
[[configuring-mcp-gateway-authentication]] which target a Gateway listener. See
[[kuadrant-authpolicy]].

## 6. MCPServerRegistration

```yaml
apiVersion: mcp.kuadrant.io/v1alpha1
kind: MCPServerRegistration
metadata:
  name: external-mcp-server
  namespace: mcp-test
spec:
  prefix: extserver_
  targetRef:
    group: "gateway.networking.k8s.io"
    kind: "HTTPRoute"
    name: "mcp-external-server"
    namespace: "mcp-test"
  credentialRef:
    name: mcp-backend-auth
    key: api-key
```

(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L238-257)

## Verification

```bash
oc get mcpsr -A
```

```
NAMESPACE  NAME             PREFIX     TARGET               PATH  READY  TOOLS  CREDENTIALS        AGE
mcp-test   mcp-server-ext   extserver  external-mcp-server  /mcp  True   5      ext-server-secret  14m
```

The `CREDENTIALS` column being populated is the specific thing to check here —
it confirms the controller actually resolved the Secret, which is the step the
missing label breaks.
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L258-275)

Then run the `initialize` / `tools/list` sequence from
[[registering-mcp-servers-with-the-gateway]] and confirm the external server's
tools appear under your prefix.

## Rollback

Delete in reverse: registration, AuthPolicy, Secret, HTTPRoute, DestinationRule,
ServiceEntry. Leaving the `ServiceEntry` behind is harmless but keeps the
external host in the mesh registry.

## See also

- [[mcpserverregistration]]
- [[registering-mcp-servers-with-the-gateway]]
- [[using-vault-credentials-with-the-mcp-gateway]]
- [[kuadrant-authpolicy]]
