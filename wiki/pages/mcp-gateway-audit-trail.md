---
type: procedure
products: [rhcl, rhoai]
versions: [rhcl-1.4]
sources:
  - raw/rhcl/1.4/observability.md#L437-763
verified: 2026-10-01
confidence: documented
---

# MCP gateway observability and audit trail

New in RHCL 1.4 docs. Extends [[mcp-gateway]] and
[[troubleshooting-mcp-gateway-connectivity]] with OpenTelemetry
instrumentation and a compliance-grade audit log, both specific to MCP
protocol traffic (as opposed to [[configuring-rhcl-observability]], which
is the general RHCL/Gateway-API-wide observability surface from the same
source guide's Chapter 1).

## OpenTelemetry for the MCP gateway

Goals: identify which component produced an error (Envoy vs. an MCP
gateway component vs. a backend MCP server), see which tools were called
and by which backend server, and get metrics on tool-call success/error
rates. (raw/rhcl/1.4/observability.md#L443-455)

Setup is an `OpenTelemetryCollector` CR in the MCP gateway's namespace,
plus env vars on the `mcp-gateway` Deployment:
```bash
oc set env deployment/mcp-gateway \
  OTEL_EXPORTER_OTLP_ENDPOINT="http://<collector>-collector.<ns>.svc.cluster.local:4318" \
  OTEL_EXPORTER_OTLP_INSECURE="true" \
  OTEL_SERVICE_NAME="mcp-gateway"
```
Traces and logs can be routed to separate collectors via
`OTEL_EXPORTER_OTLP_TRACES_ENDPOINT` / `OTEL_EXPORTER_OTLP_LOGS_ENDPOINT`.
In the OCP console, filter **Observe → Traces** by `service.name="mcp-gateway"`;
for Loki-backed logs, filter the **Structured** view by `mcp.session.id`,
or jump from a trace's **Trace timeline** view straight to its logs.
**If you see no traces**, check the `NetworkPolicy` in your namespace
allows MCP-gateway → collector traffic first — this is the documented #1
cause. (raw/rhcl/1.4/observability.md#L463-480)

### Router spans

The `ext_proc` router emits one root span per request
(`mcp-router.process`), with children for the routing decision
(`mcp-router.route-decision`), pass-through to the broker
(`mcp-router.broker-passthrough` — `initialize`/`tools/list`/notifications,
**no further child spans**, the broker itself is not instrumented), or a
full tool-call chain (`mcp-router.tool-call` →
`mcp-router.broker.get-server-info` →
`mcp-router.session-cache.get` → on cache miss,
`mcp-router.session-init` → `mcp-router.session-cache.store`).
(raw/rhcl/1.4/observability.md#L490-508)

Key attributes (OpenTelemetry MCP semantic conventions): `mcp.method.name`,
`gen_ai.tool.name` (tools/call only), `mcp.session.id`,
`jsonrpc.request.id`. On error: `error.type` (`tool_not_found`,
`missing_tool_name`, `invalid_session`, `session_cache_error`,
`session_init_error`, `marshal_error`, `path_parse_error`) and
`error_source`. (raw/rhcl/1.4/observability.md#L505-536)

## The audit trail

Purpose: compliance/accountability — who called what tool, on what
server, in what session, when. The router already sets `x-mcp-method`,
`x-mcp-toolname`, `x-mcp-servername`, `mcp-session-id` on every request
(these are the same headers [[mcp-gateway]] documents the authorization
CEL rules reading); the audit trail just adds a `x-auth-identity` header
(via `AuthPolicy`) and an Istio `Telemetry` JSON access-log config that
captures all of them together. (raw/rhcl/1.4/observability.md#L544-560)

### 1. Identity injection on both listeners

You need **two** `AuthPolicy` CRs, one per listener — the same two-listener
split [[mcp-gateway]] documents for authn/authz:

- `mcp` listener (client-facing: `initialize`, `tools/list`)
- `mcps` listener (backend-facing: `tools/call` routing)

Both validate a JWT and inject `preferred_username` (or whichever claim
you choose) as `x-auth-identity`, **trustworthy because Authorino strips
any client-supplied value first**:
```yaml
apiVersion: kuadrant.io/v1
kind: AuthPolicy
metadata: {name: <audit_auth_client_listener>, namespace: <gateway_namespace>}
spec:
  targetRef: {group: gateway.networking.k8s.io, kind: Gateway, name: <mcp_gateway>, sectionName: mcp}
  defaults:
    when: [{predicate: "!request.path.contains('/.well-known')"}]   # same auth-loop guard as installing-the-mcp-gateway
    rules:
      authentication:
        keycloak: {jwt: {issuerUrl: https://keycloak.example.com:8002/realms/mcp}}
      response:
        success: {headers: {"x-auth-identity": {plain: {selector: auth.identity.preferred_username}}}}
      unauthenticated: {code: 401, headers: {WWW-Authenticate: {value: Bearer resource_metadata=...}}}
```
Repeat for `sectionName: mcps`. (raw/rhcl/1.4/observability.md#L583-589)

### 2. Custom JSON access-log provider (OpenShift Service Mesh only)

This step **does not work** if you're using the default Ingress Operator
Gateway controller instead of OpenShift Service Mesh — changes to the
`MeshConfig` get reconciled away. (raw/rhcl/1.4/observability.md#L616-619)

Add an `envoyFileAccessLog` extension provider to the `Istio` CR's
`spec.meshConfig.extensionProviders`, mapping each field to a
`%REQ(...)%`/`%RESPONSE_CODE%`-style Envoy format string:

| Field | Source |
|---|---|
| `mcp_method` | `%REQ(X-MCP-METHOD)%` |
| `mcp_tool_name` | `%REQ(X-MCP-TOOLNAME)%` (post prefix-stripping) |
| `mcp_server_name` | `%REQ(X-MCP-SERVERNAME)%` |
| `mcp_session_id` | `%REQ(MCP-SESSION-ID)%` |
| `mcp_user_id` | `%REQ(X-AUTH-IDENTITY)%` |
| `duration_ms`, `upstream_host`, `bytes_sent`/`bytes_received`, `traceparent`, `request_id` | standard Envoy variables |

(raw/rhcl/1.4/observability.md#L633-651)
**Important:** if other extension providers already exist (e.g. the
OTel tracing one above), you must include them all in the same array —
the merge **replaces**, it does not append. (raw/rhcl/1.4/observability.md#L633)

### 3. Scope the access log to the Gateway's own pods

```yaml
apiVersion: telemetry.istio.io/v1
kind: Telemetry
metadata: {name: <mcp_audit_logging>, namespace: <gateway_namespace>}
spec:
  selector: {matchLabels: {gateway.networking.k8s.io/gateway-name: <mcp_gateway>}}
  accessLogging: [{providers: [{name: mcp-json-access-log}]}]
```
Scoped by `selector` so other mesh workloads are unaffected.
(raw/rhcl/1.4/observability.md#L660-676)

### Result

```json
{
  "timestamp": "2026-05-21T14:23:01.123Z", "method": "POST", "path": "/mcp",
  "response_code": 200, "request_id": "abc-111",
  "mcp_method": "tools/call", "mcp_tool_name": "greet",
  "mcp_server_name": "mcp-test/test-server1", "mcp_session_id": "sess-7a3b",
  "mcp_user_id": "mcp", "duration_ms": 342,
  "upstream_host": "10.0.1.5:8080", "bytes_sent": 1024, "bytes_received": 512
}
```
(raw/rhcl/1.4/observability.md#L705)

## Audit trail without authentication

Without an `AuthPolicy`, `mcp_user_id` is just `-`, but every other field
(tool, server, session, timing) is still present — useful context even
unauthenticated. Swapping identity sources per IdP: Keycloak →
`auth.identity.preferred_username` or `.email`; generic OIDC →
`auth.identity.sub`; any custom JWT claim → `auth.identity.<claim_name>`.
**If you change the header name, update the `mcp_user_id` field's
`%REQ(<HEADER_NAME>)%` mapping in the access-log provider to match.**
(raw/rhcl/1.4/observability.md#L709-731)

## Related

- [[mcp-gateway]] — the router/broker/discovery-controller architecture and the two-listener (`mcp`/`mcps`) split this audit setup is built on top of.
- [[configuring-rhcl-observability]] — the general (non-MCP) RHCL observability chapter from the same source guide.
- [[configuring-mcp-gateway-authentication]] — the `AuthPolicy` + `/.well-known` predicate pattern reused here for identity injection.
- [[troubleshooting-mcp-gateway-connectivity]], [[troubleshooting-mcp-gateway-registration]] — where to look when the traces/logs this page sets up show an error.
