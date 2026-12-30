---
type: component
products: [rhcl, ocp]
versions: [rhcl-1.4]
sources:
  - raw/rhcl/1.4/install-the-mcp-gateway.md#L124-144
  - raw/rhcl/1.4/install-the-mcp-gateway.md#L145-173
  - raw/rhcl/1.4/install-the-mcp-gateway.md#L174-229
  - raw/rhcl/1.4/install-the-mcp-gateway.md#L230-264
  - raw/rhcl/1.4/install-the-mcp-gateway.md#L265-282
verified: 2026-08-30
confidence: documented
---

# MCPGatewayExtension

`mcp.kuadrant.io/v1alpha1`. The CR that turns one listener on one Gateway API
`Gateway` into an MCP gateway instance. Installing the operator does nothing on
its own; this CR is what actually deploys the broker-router.
(raw/rhcl/1.4/install-the-mcp-gateway.md#L145-173)

It does three jobs: names the `Gateway` this instance owns, decides where the
config `Secret` objects are written, and provides isolation so several instances
in different namespaces can target different Gateways.
(raw/rhcl/1.4/install-the-mcp-gateway.md#L124-144)

## The one-to-one rule

**One `MCPGatewayExtension` per namespace. One per `Gateway`.** If two target the
same `Gateway`, the controller marks the newer ones conflicted and the oldest
wins. This resolves silently in favour of a CR you may have forgotten about, so
check for an existing one before debugging why a new one never goes Ready.
(raw/rhcl/1.4/install-the-mcp-gateway.md#L124-144)

## Minimal CR

```yaml
apiVersion: mcp.kuadrant.io/v1alpha1
kind: MCPGatewayExtension
metadata:
  name: mcp-gateway-one
  namespace: mcp-system
spec:
  targetRef:
    group: gateway.networking.k8s.io
    kind: Gateway
    name: mcp-gateway
    namespace: gateway-system
    sectionName: mcp
  httpRouteManagement: Enabled
```

`sectionName` must equal the `name` of a listener on the target `Gateway`. The
controller reads that listener's port and hostname to configure the instance —
so a typo here does not fail loudly, it configures the wrong endpoint.
(raw/rhcl/1.4/install-the-mcp-gateway.md#L145-173)

Cross-namespace `targetRef` requires a `ReferenceGrant` in the *Gateway's*
namespace. Without it the CR reports `ReferenceGrantRequired`.
(raw/rhcl/1.4/install-the-mcp-gateway.md#L265-282)

## The HTTPRoute it creates for you

With `httpRouteManagement: Enabled` (the default) the controller creates and
owns an `HTTPRoute` named `mcp-gateway-route` that routes `/mcp` to the
`mcp-gateway` broker service on port `8080`, using the listener's hostname —
wildcards are resolved, so `*.example.com` becomes `mcp.example.com`. It is
deleted with the controller.
(raw/rhcl/1.4/install-the-mcp-gateway.md#L124-144, raw/rhcl/1.4/install-the-mcp-gateway.md#L230-264)

Set `httpRouteManagement: Disabled` when you need a custom route (an IdP in
front, CORS headers for a browser chat UI, extra path rules). Disabling does not
delete an already-created route — you must delete `mcp-gateway-route` yourself,
or Gateway API's precedence chain picks one of the two matching routes for you.
(raw/rhcl/1.4/install-the-mcp-gateway.md#L295-319)

## Spec fields worth knowing

(raw/rhcl/1.4/install-the-mcp-gateway.md#L174-229)

| Field | Default | Why you would set it |
|---|---|---|
| `targetRef.sectionName` | — required | The listener name. See above. |
| `publicHost` | derived from the listener hostname | Listener uses a wildcard and you need a specific host. |
| `privateHost` | `<gateway>-istio.<ns>.svc.cluster.local:<port>` | Hair-pinning back through the gateway; honoured verbatim, so you can include a scheme or pin a port. |
| `backendPingIntervalSeconds` | `60` (min 10, max 7200) | How often the broker pings upstream servers. |
| `trustedHeadersKey.secretName` | — | Public key for JWT-based tool filtering; injected as `TRUSTED_HEADER_PUBLIC_KEY`. Needed to hide revoked tools — see [[revoking-mcp-tool-access]]. |
| `trustedHeadersKey.generate` | `Disabled` | `Enabled` makes the operator mint the ECDSA P-256 pair. Changing this field requires deleting both secrets first, or the keys will not match. |
| `sessionStore.secretName` | in-memory | Redis-backed sessions. The `Secret` needs a `CACHE_CONNECTION_STRING` entry, must live in the CR's namespace, and must carry the label `mcp.kuadrant.io/secret: "true"`. |
| `urlElicitation` | `Disabled` | `Enabled` adds a `/tokens` HTTPRoute and passes `--enable-url-elicitation` to the broker. |

Default in-memory session storage means broker restarts drop client sessions.
Set `sessionStore` before anyone depends on session continuity.

## Status

One condition, `Ready`, true when the broker-router deployment is up, the
EnvoyFilter is applied and any trusted headers validate. Reasons, and what each
means in practice:
(raw/rhcl/1.4/install-the-mcp-gateway.md#L174-229)

| Reason | Look at |
|---|---|
| `ValidMCPGatewayExtension` | nothing, it is fine |
| `InvalidMCPGatewayExtension` | the spec |
| `ReferenceGrantRequired` | missing `ReferenceGrant` for a cross-namespace Gateway |
| `DeploymentNotReady` | the broker-router pods |
| `SecretNotFound` | `trustedHeadersKey` or `sessionStore` secret does not exist |
| `SecretInvalid` | secret exists but lacks `key` (trusted headers) or `CACHE_CONNECTION_STRING` (session store) |

## See also

- [[mcp-gateway]]
- [[installing-the-mcp-gateway]]
- [[mcpserverregistration]]
- [[revoking-mcp-tool-access]]
