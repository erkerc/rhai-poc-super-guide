---
type: procedure
products: [rhcl, rhoai, ocp]
versions: [rhcl-1.4, rhoai-3.5, ocp-4.22]
sources:
  - raw/rhcl/1.4/install-the-mcp-gateway.md#L29-46
  - raw/rhcl/1.4/install-the-mcp-gateway.md#L47-76
  - raw/rhcl/1.4/install-the-mcp-gateway.md#L77-97
  - raw/rhcl/1.4/install-the-mcp-gateway.md#L98-123
  - raw/rhcl/1.4/install-the-mcp-gateway.md#L145-173
  - raw/rhcl/1.4/install-the-mcp-gateway.md#L265-282
  - raw/rhcl/1.4/install-the-mcp-gateway.md#L283-294
  - raw/rhcl/1.4/install-the-mcp-gateway.md#L295-319
  - raw/rhcl/1.4/install-the-mcp-gateway.md#L320-333
  - raw/rhoai/3.5/working-with-the-mcp-catalog.md#L99-132
verified: 2026-08-30
confidence: documented
---

# Installing the MCP gateway

Technology Preview. Installs from the OpenShift software catalog via OLM; the
required RHCL version comes in automatically as a dependency.
(raw/rhoai/3.5/working-with-the-mcp-catalog.md#L99-132)

**Install RHCL 1.4.1 or later.** 1.4.0 is deprecated and clusters running it can
see authentication failures, API key management errors, gateway instability and
gateway pod memory pressure, from integration changes that are not compatible
across all supported OCP and OpenShift Service Mesh combinations.
(raw/rhcl/1.4/install-the-mcp-gateway.md#L29-46)

## Preconditions

- Cluster admin on OCP **4.19 to 4.22**, RHOAI 3.5 installed, `oc` available.
  (raw/rhoai/3.5/working-with-the-mcp-catalog.md#L99-132)
- A Gateway API provider. On OCP 4.19+ Istio is provided through the Gateway API.
  (raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L138-155)
- Decide the two namespaces up front: one for the operator (`mcp-system` below)
  and one for the `Gateway` (`gateway-system`). Same namespace is simpler; split
  namespaces need a `ReferenceGrant` in step 5.

## 1. Install the operator

```bash
oc create ns mcp-system
```

```yaml
apiVersion: operators.coreos.com/v1alpha1
kind: Subscription
metadata:
  name: mcp-gateway
spec:
  source: redhat-operators
  sourceNamespace: openshift-marketplace
  name: mcp-gateway
  channel: preview
---
apiVersion: operators.coreos.com/v1
kind: OperatorGroup
metadata:
  name: mcp-gateway
spec:
  targetNamespaces:
    - mcp-system
```

```bash
oc apply -n mcp-system -f mcp-gateway.yaml
oc wait --for=jsonpath={.status.installPlanRef.name} subscription mcp-gateway \
  -n mcp-system --timeout=10s
ip=$(oc get subscription mcp-gateway -n mcp-system \
  -o=jsonpath={.status.installPlanRef.name})
oc wait --for=condition=Installed installplan -n mcp-system ${ip} --timeout=60s
oc wait csv -n mcp-system -l operators.coreos.com/mcp-gateway.mcp-system="" \
  --for=jsonpath='{.status.phase}'=Succeeded --timeout=5m
```

(raw/rhcl/1.4/install-the-mcp-gateway.md#L47-76)

Verify the CRDs landed and the CSV succeeded:
(raw/rhoai/3.5/working-with-the-mcp-catalog.md#L99-132)

```bash
oc get crd | grep mcp.kuadrant.io
oc get csv -A | grep mcp-gateway
```

Expected: `mcpgatewayextensions.mcp.kuadrant.io` and
`mcpserverregistrations.mcp.kuadrant.io`; CSV phase `Succeeded`.

## 2. Create the Gateway with both listeners

This is the step people get half-right. You need an `mcp` listener for public
traffic **and** an `mcps` listener for internal `tools/call` routing — the
authorization policy in
[[configuring-mcp-gateway-authorization]] must target `mcps`, and it cannot if
the listener does not exist. Adding it later means editing the Gateway and
re-running the extension.
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L476-507)

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: mcp-gateway
  namespace: gateway-system
spec:
  gatewayClassName: openshift-default
  listeners:
    - name: mcp
      hostname: mcp.example.com
      port: 8001
      protocol: HTTP
      allowedRoutes:
        namespaces:
          from: All
    - name: mcps
      hostname: mcp.example.com
      port: 8080
      protocol: HTTP
      allowedRoutes:
        namespaces:
          from: All
    - name: https
      hostname: mcp.apps.openshift.example.com
      port: 443
      protocol: HTTPS
      allowedRoutes:
        namespaces:
          from: All
      tls:
        certificateRefs:
          - group: ''
            kind: Secret
            name: default-ingress-cert
        mode: Terminate
```

On OpenShift, `certificateRefs` can point at the Secret holding the default
wildcard certificate for the Ingress controller. For a `Terminate` HTTPS
listener you must set `hostname`, or the wrong certificate is presented.
(raw/rhcl/1.4/install-the-mcp-gateway.md#L77-97, raw/rhcl/1.4/install-the-mcp-gateway.md#L98-123)

### The sources disagree on listener names and ports

The RHCL 1.4 install guide's own example `Gateway` defines listeners named
`http` (port 80), `mcps` (`mcp.example.com`, port 8080) and `https` (port 443) —
**no `mcp` listener at all** — while section 1.5's `MCPGatewayExtension` example
targets `sectionName: mcp`, and the authorization chapter requires both an `mcp`
and an `mcps` listener. The authentication chapter meanwhile uses
`mcp.example.com:8001` as the MCP endpoint.
(raw/rhcl/1.4/install-the-mcp-gateway.md#L77-97, raw/rhcl/1.4/install-the-mcp-gateway.md#L145-173, raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L476-507)

The names and ports above are therefore a **synthesis** chosen to satisfy every
chapter at once, not a configuration quoted from one place. What is actually
load-bearing, and is consistent across all of them:

- two listeners exist, one public and one internal;
- `MCPGatewayExtension.spec.targetRef.sectionName` matches the public one;
- the authorization `AuthPolicy` targets the internal one;
- the broker is reached on port `8080`.

Pick your own names and ports if you prefer — just keep those four facts true.

Listeners can also be appended to an existing Gateway:

```bash
oc patch gateway mcp-gateway -n gateway-system --type='json' -p='[
  {"op":"add","path":"/spec/listeners/-","value":{
    "name":"mcps","hostname":"mcp.example.com","port":8080,"protocol":"HTTP",
    "allowedRoutes":{"namespaces":{"from":"All"}}}}]'
```

`listeners[].name` must be unique within the Gateway.

Verify:

```bash
oc get gateway mcp-gateway -n gateway-system -o yaml
oc get gateway mcp-gateway -n gateway-system \
  -o jsonpath='{.status.listeners[?(@.name=="https")]}'
oc describe gateway mcp-gateway -n gateway-system
```

Expected: `Accepted: True` and `Programmed: True` in status. The `Events`
section is where port conflicts, a bad `gatewayClassName`, missing routes and
secret-read permission failures show up.
(raw/rhcl/1.4/install-the-mcp-gateway.md#L98-123)

A GatewayClass stuck at `Accepted: Unknown` is an OSSM conflict, not an MCP
problem — see [[gatewayclass-stuck-waiting-for-controller]].

## 3. DNS

If the hostname falls inside the DNS zone defined by
`dns.config.openshift.io/cluster`, the Cluster Ingress Operator can register the
Gateway's IP with the cloud DNS provider — but only if the `Gateway` is created
in the namespace where the `IngressController` lives.

Off-cloud, you supply the exposure yourself: MetalLB to advertise the IP, then
manual DNS registration or the ExternalDNS Operator.
(raw/rhcl/1.4/install-the-mcp-gateway.md#L283-294)

An RHCL `DNSPolicy` targeting the Gateway by name automates the mapping, and
must live in the Gateway's namespace:

```bash
oc get dnspolicy <mcp_dns_policy> -n gateway-system -o wide   # ACCEPTED: True
```

(raw/rhcl/1.4/install-the-mcp-gateway.md#L77-97)

## 4. Apply the MCPGatewayExtension

Nothing is actually deployed until this exists. See [[mcpgatewayextension]] for
the full field reference.
(raw/rhcl/1.4/install-the-mcp-gateway.md#L145-173)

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

```bash
oc apply -f mcp-gateway-extension.yaml
oc wait --for=condition=Ready mcpgatewayextension/mcp-gateway-one -n mcp-system
```

Expected: `mcpgatewayextension.mcp.kuadrant.io/mcp-gateway-one condition met`.
A timeout here is a status-reason lookup, not a retry — the reasons table in
[[mcpgatewayextension]] maps each one to what to look at.

Verify what it created:

```bash
oc get httproute mcp-gateway-route -n mcp-system
oc get envoyfilter -n gateway-system \
  -l app.kubernetes.io/managed-by=mcp-gateway-controller
```

Expected: the route with your hostname, and an EnvoyFilter **in the Gateway's
namespace**, not the extension's.
(raw/rhcl/1.4/install-the-mcp-gateway.md#L145-173)

## 5. ReferenceGrant, if namespaces are split

Required whenever the `MCPGatewayExtension` is in a different namespace from the
`Gateway`. It goes in the **Gateway's** namespace. This is also the mechanism
for giving several teams their own extension against one shared Gateway.
(raw/rhcl/1.4/install-the-mcp-gateway.md#L265-282)

```yaml
apiVersion: gateway.networking.k8s.io/v1beta1
kind: ReferenceGrant
metadata:
  name: allow-team-a
  namespace: gateway-system
spec:
  from:
    - group: mcp.kuadrant.io
      kind: MCPGatewayExtension
      namespace: team-a
  to:
    - group: gateway.networking.k8s.io
      kind: Gateway
```

## 6. Custom HTTPRoute, if needed

Reach for one when an identity provider fronts the gateway, when a browser chat
UI needs CORS headers, or when you need extra path rules for versioning, health
checks or a tool dashboard.
(raw/rhcl/1.4/install-the-mcp-gateway.md#L295-319)

```bash
oc patch mcpgatewayextension -n mcp-system mcp-gateway-one \
  --type merge -p '{"spec":{"httpRouteManagement":"Disabled"}}'
oc apply -f mcp-route-custom.yaml
oc delete httproute mcp-gateway-route -n mcp-system --ignore-not-found
```

**Do the delete.** Disabling management does not remove an existing route, and
two matching routes leave Gateway API's precedence chain to pick one.

A custom route typically adds a `ResponseHeaderModifier` filter for the
`Access-Control-Allow-*` headers, and a second rule sending
`/.well-known/oauth_protected_resource` to the same backend on port 8080.

## Verification

```bash
curl -X POST http://mcp.example.com:8001/mcp \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc": "2.0", "id": 1, "method": "initialize"}'
```

Expected:

```json
{"jsonrpc":"2.0","id":1,"result":{"protocolVersion":"2025-11-25",
 "capabilities":{"tools":{"listChanged":true}},
 "serverInfo":{"name":"Kuadrant MCP Gateway","version":"0.6.0"}}}
```

`serverInfo.name` being the Kuadrant MCP Gateway is the proof that traffic
reached the broker rather than something else on that hostname.
(raw/rhcl/1.4/install-the-mcp-gateway.md#L320-333)

## Rollback

```bash
oc delete mcpgatewayextension mcp-gateway-one -n mcp-system
```

The controller cleans up the `HTTPRoute` it owns and the EnvoyFilter. A custom
route you created is yours to delete. Removing the Subscription and CSV removes
the operator; the `Gateway` and its listeners survive.

## Next

- [[configuring-mcp-gateway-authentication]]
- [[registering-mcp-servers-with-the-gateway]]

## See also

- [[installing-connectivity-link]] — the operator/`Kuadrant`-CR prerequisite this page assumes is already done.
- [[mcp-gateway]]
- [[mcpgatewayextension]]
- [[mcp-in-rhoai-overview]]
- [[gatewayclass-stuck-waiting-for-controller]]
