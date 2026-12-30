---
type: component
products: [rhcl]
versions: [rhcl-1.4]
sources:
  - raw/rhcl/1.4/deploy-red-hat-connectivity-link.md#L556-677
verified: 2026-10-01
confidence: documented
---

# GRPCRoute policy attachment

Technology Preview as of RHCL 1.4.0. Not supported under production SLAs.
(raw/rhcl/1.4/deploy-red-hat-connectivity-link.md#L562-568)

Beginning with 1.4.0, [[kuadrant-authpolicy]] and [[kuadrant-ratelimitpolicy]]
can target a `GRPCRoute` custom resource instead of (or alongside, on
different hostnames) an `HTTPRoute`. **`TokenRateLimitPolicy` does not
support `GRPCRoute`** — it is the one exception.
(raw/rhcl/1.4/deploy-red-hat-connectivity-link.md#L560-561, #L578-581)

`DNSPolicy` and `TLSPolicy` already cover attached `GRPCRoute` CRs
automatically, with no changes needed, and telemetry/tracing works
unchanged (it targets the `Gateway`, so it captures gRPC traffic matched by
`GRPCRoute` the same way it captures `HTTPRoute` traffic).
(raw/rhcl/1.4/deploy-red-hat-connectivity-link.md#L583-586)

## Why use it instead of an HTTPRoute path hack

- Native `service`/`method` matching instead of encoding gRPC routing as
  path-prefix string matching.
- Two new CEL attributes available to `AuthPolicy`/`RateLimitPolicy` rules:
  `request.grpc.service` and `request.grpc.method`.
- `GRPCMethodMatch` validates `service`/`method` structure at the API
  level, instead of accepting arbitrary path strings.

(raw/rhcl/1.4/deploy-red-hat-connectivity-link.md#L569-578)

## Create a GRPCRoute CR

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: GRPCRoute
metadata:
  name: <grpcstore>
spec:
  parentRefs:
    - name: <kuadrant_ingressgateway>
      namespace: <gateway_system>
  hostnames: ["grpc.example.com"]
  rules:
    - matches:
        - method:
            service: "talker.TalkerService"
            method: "Echo"
      backendRefs:
        - name: grpcstore
          port: 9000
```
If `spec.rules.matches.method` is present, you must specify `service`,
`method`, or both; omitting the whole block matches all gRPC traffic on
that route. (raw/rhcl/1.4/deploy-red-hat-connectivity-link.md#L613-619)

| Parameter | Notes |
|---|---|
| `spec.rules.matches.method.service` | Fully-qualified gRPC service name from your `.proto`. Omit `method` to match every function on this service. |
| `spec.rules.matches.method.method` | Narrows to one function. At least one of `service`/`method` is required if the `method` block is present at all. |
| `spec.rules.backendRefs.name`/`.port` | Your application's `Service` and port. |

(raw/rhcl/1.4/deploy-red-hat-connectivity-link.md#L634-641)

## Hard constraint: no hostname sharing with HTTPRoute

A `GRPCRoute` CR **cannot coexist with an `HTTPRoute` CR on the same
hostname**. If both HTTP and gRPC traffic need the same hostname, you must
use `HTTPRoute` for both; otherwise give gRPC its own hostname.
(raw/rhcl/1.4/deploy-red-hat-connectivity-link.md#L656-658)

## Migrating an existing HTTPRoute + policy pair

1. Delete the `HTTPRoute` (must happen before applying a `GRPCRoute` on the
   same hostname).
2. Create the `GRPCRoute`.
3. Edit the existing `AuthPolicy`/`RateLimitPolicy` CRs'
   `spec.targetRef.kind` from `HTTPRoute` to `GRPCRoute` (name/group
   otherwise unchanged).

(raw/rhcl/1.4/deploy-red-hat-connectivity-link.md#L659-671)

## Path-normalization trap shared with CEL predicates generally

Envoy hands the `wasm-shim` the **raw** request path unless
`normalize_path`/`merge_slashes` are explicitly enabled in the Envoy HTTP
Connection Manager settings — so `/admin` and `//admin` are distinct paths
to your CEL predicates. If your upstream application strips redundant
slashes or decodes URL-encoded values itself, it can see a path that
bypassed your gateway-level policy entirely. This is a general Connectivity
Link CEL-predicate hazard, not specific to `GRPCRoute`, but it is called out
in this chapter and also shows up as
[[troubleshooting-mcp-gateway-connectivity]]'s CEL troubleshooting section.
(raw/rhcl/1.4/deploy-red-hat-connectivity-link.md#L588-595)

## Related

- [[kuadrant-authpolicy]], [[kuadrant-ratelimitpolicy]] — the two policy CRDs that gained `GRPCRoute` support.
- [[kuadrant-tokenratelimitpolicy]] — explicitly does **not** support `GRPCRoute`.
- [[kuadrant-planpolicy]] — also supports targeting a `GRPCRoute`.
- [[configuring-x509-client-certificate-authentication]] — its HTTPRoute step notes a `GRPCRoute` alternative exists.
