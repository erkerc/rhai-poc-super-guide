---
type: concept
products: [rhcl]
versions: [rhcl-1.4]
sources:
  - raw/rhcl/1.4/red-hat-connectivity-link.md#L29-120
  - raw/rhcl/1.4/install-connectivity-link.md#L29-39
verified: 2026-10-01
confidence: documented
---

# Red Hat Connectivity Link

Connectivity Link is a control plane for configuring the Gateway API data
plane on OpenShift — authentication, rate limiting, and DNS policies applied
to `Gateway` objects, built on the upstream [Kuadrant](https://kuadrant.io/)
project. (raw/rhcl/1.4/red-hat-connectivity-link.md#L29-40)

Until now this wiki only had pages for the individual Kuadrant CRDs
([[kuadrant-cr]], [[kuadrant-authpolicy]], [[kuadrant-ratelimitpolicy]],
[[kuadrant-tokenratelimitpolicy]]) and the MCP gateway that ships inside RHCL
([[mcp-gateway]] and friends) — there was no page for the product itself, its
four bundled Operators, or its supported-configuration matrix. This page is
that missing orientation page. [[kuadrant-cr]] explicitly flagged this gap
("DNS/TLS/x509/observability are documented elsewhere upstream but out of
scope") — this ingest batch (RHCL 1.4 product docs) is that "elsewhere."

## The gateway API provider choice

Connectivity Link needs a Gateway API controller underneath it. Two options:

- **OpenShift Service Mesh 3.4** (Istio-based) — required if you want mTLS
  with full control over your own `Istio`/`IstioCNI` CRs, or if you're on OCP
  4.18 or older.
- **The OpenShift `istio` controller** (the Ingress Operator's own Gateway
  API support, `openshift.io/gateway-controller/v1`) — available on OCP 4.19+,
  no separate Service Mesh install required.

(raw/rhcl/1.4/red-hat-connectivity-link.md#L42-48)

## The four bundled Operators

Connectivity Link ships as a single OLM catalog bundling four Operators, with
the Connectivity Link Operator declaring the other three as OLM dependencies
— so updates to all four are automatic once you approve an update to the main
one: (raw/rhcl/1.4/red-hat-connectivity-link.md#L56-64)

| Operator | Role |
|---|---|
| **Connectivity Link Operator** (`rhcl-operator`) | Policy attachment and Gateway API integration; owns the [[kuadrant-cr]] |
| **Authorino Operator** | Authentication/authorization — backs [[kuadrant-authpolicy]] |
| **Limitador Operator** | Rate limiting — backs [[kuadrant-ratelimitpolicy]] and [[kuadrant-tokenratelimitpolicy]] |
| **DNS Operator** | Multi-cluster DNS (`DNSPolicy`) |

See [[installing-connectivity-link]] for how these get onto a cluster.

## Supported configurations (1.4)

| RHCL | OCP / ROSA / Dedicated | Azure Red Hat OpenShift | Service Mesh | cert-manager Operator | Keycloak |
|---|---|---|---|---|---|
| 1.4 | 4.19–4.22 | 4.19–4.20 | 3.3, 3.4 | 1.19 | 26.6 |
| 1.3 | 4.18–4.21 | 4.19 | 3.2 | 1.18 | 26.4 |
| 1.2 | 4.18–4.20 | 4.17 | 3.1 | 1.17 | 26.4 |

(raw/rhcl/1.4/red-hat-connectivity-link.md#L108-184)

Architectures: x86_64 and AArch64 (ARM). Cloud providers: AWS, GCP, Azure
(both as the OpenShift backing infra and as DNS providers for `DNSPolicy`).
On-premise DNS: CoreDNS. Redis-compatible stores for multicluster
rate-limit counters: Redis Enterprise/Cloud 8.6.2, AWS ElastiCache, Dragonfly
1.39.0+, Valkey 9.x. (raw/rhcl/1.4/red-hat-connectivity-link.md#L144-172)

## What it's for, concretely

- Apply policies to standard [Gateway API](https://gateway-api.sigs.k8s.io/)
  resources instead of embedding networking/auth/rate-limit code in
  applications — an infrastructure-as-code approach to ingress traffic
  management. (raw/rhcl/1.4/red-hat-connectivity-link.md#L40-44)
- Role-based responsibilities matching the [Gateway API personas
  model](https://gateway-api.sigs.k8s.io/concepts/roles-and-personas/):
  platform/infra providers, cluster admins, and application
  developers/API managers each get their own slice of the policy surface —
  see [[kuadrant-secure-protect-connect-walkthrough]] for the platform-vs-app-dev
  procedure this maps to.
- TLS certificate management, authentication, authorization and rate
  limiting via policy CRs attached to `Gateway`/`HTTPRoute`/`GRPCRoute`.
- Multicluster DNS: load balancing, health checks, remediation.
- Observability: dashboards, metrics, tracing, alerts combining
  state metrics, component metrics and Envoy metrics — see
  [[configuring-rhcl-observability]].
- An OpenShift web console plugin for managing APIs, governance and
  access — see [[managing-apis-with-the-rhcl-web-console]].

## Related

- [[installing-connectivity-link]] — getting the four Operators and the
  `Kuadrant` CR onto a cluster, including disconnected and Istio-controller
  variants.
- [[rhcl-1.4-release-notes]] — what's new/changed/known-broken in this
  version, including a breaking API rename.
- [[kuadrant-cr]], [[kuadrant-authpolicy]], [[kuadrant-ratelimitpolicy]],
  [[kuadrant-tokenratelimitpolicy]] — the core policy CRDs this product
  configures.
- [[kuadrant-planpolicy]], [[kuadrant-grpcroute-policy-attachment]] — newer
  (1.4, Technology Preview) policy surface.
- [[mcp-gateway]] — the separate MCP-protocol-specific gateway that also
  ships inside RHCL.
- [[configuring-x509-client-certificate-authentication]],
  [[configuring-oidc-authpolicy-with-rbac]] — the two AuthPolicy-based
  identity models documented for RHCL specifically.
