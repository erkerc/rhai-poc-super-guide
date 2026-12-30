---
type: error
products: [rhcl]
versions: [rhcl-1.4]
sources:
  - raw/rhcl/1.4/troubleshoot.md#L29-511
verified: 2026-10-01
confidence: documented
---

# Troubleshooting MCP gateway connectivity, routing and auth

Sibling to [[troubleshooting-mcp-gateway-registration]] (which covers
`MCPGatewayExtension`/`MCPServerRegistration` status reasons and the
install guide's symptoms). This page covers RHCL's own dedicated
troubleshoot guide, Chapter 1: pod health, the gateway/route/policy layer
breakdown, external-server connectivity, and MCP-specific auth/authz
failures not already covered there (empty 401s, valid-tokens-rejected,
CEL evaluation). Chapter 2 of the same guide (isolated-deployment status
reasons: `ReferenceGrantRequired`, `InvalidMCPGatewayExtension`, `NotReady`,
empty config secret) duplicates what
[[troubleshooting-mcp-gateway-registration]] already documents in its
reason table — see that page instead for those four.

## Pod states, at a glance

| State | Action |
|---|---|
| `ImagePullBackOff` | image repo access/credentials |
| `CrashLoopBackOff` | pod logs for application errors |
| `Pending` | resource availability, node capacity |
| `Init Container Failure` | RBAC permissions |

`oc get pods -n <mcp_system>` → `oc describe pod` → `oc logs`.
(raw/rhcl/1.4/troubleshoot.md#L40-58)

## Triage by error class: which layer broke

| Client sees | Layer to check first |
|---|---|
| Connection refused/timeout | the **listener** — port not open, no LB IP yet, or TLS handshake failing |
| `404` | the **HTTPRoute** — exists but `Gateway` rejected it, or route lookup failed |
| `503`, or traffic bypasses the router entirely | **policy/Envoy filter layer** — route is recognized, backend connection failed or wasn't authorized |

If the `EnvoyFilter` CR is simply absent: `Gateway` not `Programmed`, a
label mismatch preventing injection, or the MCP controller crashing/stuck.
(raw/rhcl/1.4/troubleshoot.md#L65-80)

### Listener

```bash
oc get gateway -A                                     # Ready/Programmed/Pending, IP/hostname
oc describe gateway <gw> -n <ns>                       # full status history if stuck Pending
oc get gateway <gw> -n <ns> -o yaml | grep -A10 listeners
oc get pods -n <ns> -l gateway.istio.io/managed=istio.io-gateway-controller   # Envoy pods up?
oc get gateway -A -o yaml | grep "port:"               # port collisions
```
(raw/rhcl/1.4/troubleshoot.md#L100-117)

### HTTPRoute not reaching the backend (client sees 401/403/404)

```bash
oc get httproute -A
oc describe httproute <route> -n <ns>
```
- `Accepted: False` → the `Gateway` isn't using this route at all — check
  `parentRefs` matches the `Gateway` name/namespace exactly, and that the
  `Gateway`'s `allowedRoutes.namespaces` permits this route's namespace:
  `oc get gateway <gw> -n <ns> -o jsonpath='{range .spec.listeners[*]}{.name}{": "}{.allowedRoutes.namespaces.from}{"\n"}{end}'`
- `ResolvedRefs: False` → route is accepted, but the backend Service
  can't be found — a `metadata.name` typo, or the service lives in a
  namespace the `Gateway` can't reach.

(raw/rhcl/1.4/troubleshoot.md#L130-139)

### Requests failing or bypassing the router (EnvoyFilter layer)

The `EnvoyFilter` is auto-created in the **`Gateway`'s** namespace by the
MCP controller once `MCPGatewayExtension` is `Ready` — **never edit or
delete it manually** while debugging. (raw/rhcl/1.4/troubleshoot.md#L146-152)

```bash
oc get mcpgatewayextension -A                                          # Ready?
oc get referencegrant <name> -n <gateway_system> -o yaml                # if cross-namespace
oc describe httproute <route> -n <ns>                                  # Accepted+Programmed both True?
oc logs -n <mcp_system> deployment/mcp-gateway-controller               # EnvoyFilter creation errors
oc get envoyfilter -n <gw_ns> -l app.kubernetes.io/managed-by=mcp-gateway-controller
oc describe envoyfilter -n <gw_ns> -l app.kubernetes.io/managed-by=mcp-gateway-controller
  # workloadSelector labels MUST match the Gateway pod's own labels, or the policy is silently bypassed
oc get pods -n <gw_ns> --show-labels                                    # compare against workloadSelector
oc port-forward deploy/<gw_deployment> -n <gw_ns> 15000:15000 &
curl -s localhost:15000/listeners                                       # empty = EnvoyFilter not active on this pod
oc rollout restart deployment/<gw_name>-istio -n <gw_ns>                 # force config reload
```
(raw/rhcl/1.4/troubleshoot.md#L160-171)

## External MCP server connectivity (ServiceEntry/DestinationRule layer)

`502 Bad Gateway` / `403 Forbidden` on an external (off-cluster) server:

```bash
oc get serviceentry -n <ns>          # empty = no egress allowed, create one
oc describe serviceentry <se> -n <ns>  # hosts must exactly match the external hostname
oc get destinationrule -n <ns>       # empty = create one; check TLS config, host must match ServiceEntry host
oc describe destinationrule <dr> -n <ns>
oc run -it --rm debug --image=<img> --restart=Never -- nslookup <external_hostname>
oc run -it --rm debug --image=<img> --restart=Never -- curl -v https://<external_hostname_url>
```
Also check the `HTTPRoute`'s `backendRef` points at the external hostname
and has a `URLRewrite` filter if the path needs rewriting.
(raw/rhcl/1.4/troubleshoot.md#L313-327)

External server **auth** failures (`401`/`403`):
```bash
oc get secret <secret> -n <ns> --show-labels   # mcp.kuadrant.io/secret: "true" required
oc get secret <secret> -n <ns> -o yaml
oc get mcpsr <name> -n <ns> -o yaml | grep -A3 credentialRef   # key name must match Secret's data key
oc logs -n <mcp_system> deployment/mcp-gateway | grep -i auth
```
(raw/rhcl/1.4/troubleshoot.md#L343-351)

## MCP gateway auth: OAuth discovery, empty 401s, valid tokens rejected

**OAuth discovery not working:**
```bash
curl https://<mcp_hostname>/.well-known/oauth-protected-resource
oc get httproute <route> -n <mcp_system> -o json | jq -r '.spec.rules[].matches[].path.value | select(. == "/.well-known/oauth-protected-resource")'
curl -o /dev/null -s -w "%{http_code}\n" https://<mcp_hostname>/.well-known/oauth-protected-resource
```
Response to the last call: `200` = the `/.well-known` exclusion exists and
works; `401` = the `AuthPolicy` is still demanding a token for that path
(exclusion missing or broken — see
[[troubleshooting-mcp-gateway-registration]]'s "Authentication loop"
entry); `404` = exclusion is fine but the `HTTPRoute` doesn't actually
route that path to a valid backend. (raw/rhcl/1.4/troubleshoot.md#L372-378)

**`401` with no `WWW-Authenticate` header (OAuth discovery info missing):**
check `AuthPolicy.spec.response.unauthenticated.headers` includes
`WWW-Authenticate` with the correct `resource_metadata` value, and that
the policy targets the right `Gateway`/listener.
(raw/rhcl/1.4/troubleshoot.md#L382-404)

**Valid-looking tokens rejected with `401` (JWT validation failing):**
```bash
oc describe authpolicy <authn> -n <ns>                    # issuerUrl matches your IdP realm?
oc logs -n <kuadrant_system> -l authorino-resource=authorino
echo "<token>" | cut -d. -f2 | base64 -d | jq              # decode and check exp/aud/claims
oc exec -n <kuadrant_system> deployment/authorino -- curl -s https://<issuer>/.well-known/openid-configuration
```
(raw/rhcl/1.4/troubleshoot.md#L420-429)

## Authorization and CEL

```bash
oc get authpolicy <policy> -n <ns> -o yaml | grep -A20 authorization
oc get authpolicy -n <mcp_system> -o jsonpath='{range .items[*]}{.metadata.name}{"\t targets -> \t"}{.spec.targetRef.kind}{"/"}{.spec.targetRef.name}{"\n"}{end}'
oc get gateway -n <mcp_system> -o custom-columns=NAME:.metadata.name
oc describe authpolicy <policy> -n <mcp_system>            # check sectionName in Status block
```
Confirm `targetRef` matches the `Gateway` exactly, and `sectionName`
matches the intended listener — a wrong `sectionName` still shows
`Accepted`, it just never affects the traffic path (same silent-misconfig
class as [[mcp-gateway]]'s `mcp`-vs-`mcps` listener trap).
(raw/rhcl/1.4/troubleshoot.md#L450-457)

**CEL evaluation errors:** check for the same path-normalization hazard
documented on [[kuadrant-grpcroute-policy-attachment]] (`/admin` vs
`//admin` treated as distinct paths unless Envoy's `normalize_path`/
`merge_slashes` are set); verify JWT claims actually contain
`resource_access[server-name].roles`; verify referenced fields like
`auth.identity.groups` exist in the token at all.
(raw/rhcl/1.4/troubleshoot.md#L463-490)

## Is the Kuadrant Operator itself healthy?

```bash
oc get pods -n <kuadrant_system>
```
`authorino-*` in `CrashLoopBackOff` → can't reach the OIDC issuer, or bad
config. `kuadrant-operator-controller-manager-*` down → **no `AuthPolicy`
changes reconcile to the `Gateway` at all** until it's back — this is
usually the actual root cause when "nothing I change to my AuthPolicy
takes effect." (raw/rhcl/1.4/troubleshoot.md#L510-517)

## Related

- [[troubleshooting-mcp-gateway-registration]] — `MCPGatewayExtension`/`MCPServerRegistration` status-reason table; also covers the four isolated-deployment reasons from this same guide's Chapter 2.
- [[mcp-gateway]] — the router/broker/discovery-controller split and the two-listener (`mcp`/`mcps`) rule this page's diagnostics repeatedly reference.
- [[mcp-gateway-audit-trail]], [[configuring-rhcl-observability]] — once routing/auth are confirmed healthy, these are where to look for ongoing visibility.
- [[gatewayclass-stuck-waiting-for-controller]] — a `GatewayClass` stuck `Accepted: Unknown` is an OSSM subscription conflict, not anything in this page.
