---
type: component
products: [rhcl]
versions: [rhcl-1.4]
sources:
  - raw/rhcl/1.4/deploy-red-hat-connectivity-link.md#L1395-1551
  - raw/rhcl/1.4/deploy-red-hat-connectivity-link.md#L1553-1723
verified: 2026-10-01
confidence: documented
---

# PlanPolicy (Kuadrant extension)

Technology Preview in RHCL 1.4. Not supported under production SLAs.
(raw/rhcl/1.4/deploy-red-hat-connectivity-link.md#L1401-1405)

`PlanPolicy` (`extensions.kuadrant.io/v1alpha1`) implements **tiered service
offerings**: different authenticated users/groups get different rate limits
based on a plan tier (gold/silver/bronze, or whatever you name them),
determined automatically rather than by hand-writing one
[[kuadrant-ratelimitpolicy]] per user. This is the missing piece for
"freemium/pro/enterprise API tiers" that neither `AuthPolicy` nor
`RateLimitPolicy` alone solve cleanly. (raw/rhcl/1.4/deploy-red-hat-connectivity-link.md#L1395-1411)

## How it composes with AuthPolicy and RateLimitPolicy

1. An [[kuadrant-authpolicy]] authenticates the request and attaches
   identity metadata (e.g. an annotation on the API-key `Secret`, or a JWT
   claim) to `auth.identity`.
2. `PlanPolicy` evaluates its ordered list of CEL **predicates** against
   that identity to pick a plan tier — first match wins.
3. Connectivity Link enforces the rate limits defined for that plan tier.

(raw/rhcl/1.4/deploy-red-hat-connectivity-link.md#L1416-1422)

## Known limitations

- Can only target an `HTTPRoute`, `GRPCRoute`, or `Gateway` **in the same
  namespace** as the `PlanPolicy` object itself.
- Predicates are evaluated **in order** — more specific predicates must
  come before more general ones, or the general one wins first.
- Requires an `AuthPolicy` already in place; plan identification has no
  meaning without authenticated identity.

(raw/rhcl/1.4/deploy-red-hat-connectivity-link.md#L1423-1427)

## Spec shape

```yaml
apiVersion: extensions.kuadrant.io/v1alpha1
kind: PlanPolicy
metadata:
  name: <sample_app>
  namespace: <namespace>        # must match targetRef's namespace
spec:
  targetRef:
    group: gateway.networking.k8s.io
    kind: HTTPRoute              # or GRPCRoute, or Gateway
    name: <sample_app>
  plans:
    - tier: gold
      predicate: |
        has(auth.identity) && auth.identity.metadata.annotations["secret.kuadrant.io/plan-id"] == "gold"
      limits:
        daily: 1000
        weekly: 5000
    - tier: silver
      predicate: |
        has(auth.identity) && auth.identity.metadata.annotations["secret.kuadrant.io/plan-id"] == "silver"
      limits:
        daily: 500
    - tier: bronze
      predicate: |
        has(auth.identity) && auth.identity.metadata.annotations["secret.kuadrant.io/plan-id"] == "bronze"
      limits:
        daily: 100
```
(raw/rhcl/1.4/deploy-red-hat-connectivity-link.md#L1560-1591)

| Field | Description |
|---|---|
| `spec.targetRef` | `Gateway`, `HTTPRoute`, or `GRPCRoute`, **same namespace as the `PlanPolicy`**. |
| `spec.plans` | Ordered list; first predicate that evaluates `true` wins. |
| `spec.plans.tier` | Free-text identifier, e.g. `gold`. |
| `spec.plans.predicate` | CEL expression against the authenticated request context. |
| `spec.plans.limits` | Rate limits for this tier. |

(raw/rhcl/1.4/deploy-red-hat-connectivity-link.md#L1544-1551)

## Plan limits: `daily`/`weekly`/`monthly`/`yearly`/`custom`

All optional, specify only what you need:

```yaml
limits:
  daily: 1000
  weekly: 5000
  monthly: 20000
  yearly: 200000
  custom:
    - limit: 100
      window: "1h"
```
`custom` entries take a `limit` (integer) + `window` (Gateway API duration
string, e.g. `"1m"`, `"1h"`). (raw/rhcl/1.4/deploy-red-hat-connectivity-link.md#L1700-1723)

## Predicate pattern note

Every documented predicate starts with `has(auth.identity) && ...` — this
guards against evaluating plan logic on an unauthenticated request. You are
not limited to the `secret.kuadrant.io/plan-id` annotation pattern; any CEL
expression against `auth.identity` works, e.g. `auth.identity.sub ==
"premium-user"` or combining an annotation with a label check.
(raw/rhcl/1.4/deploy-red-hat-connectivity-link.md#L1669-1693)

## Worked path: API-key plans

1. `AuthPolicy` with `apiKey` authentication, `selector.matchLabels` on the
   app label, `allNamespaces: true` so keys from any namespace match.
2. One `Secret` per tier, each labeled `authorino.kuadrant.io/managed-by:
   authorino` and annotated `secret.kuadrant.io/plan-id: gold|silver|bronze`
   — this annotation is exactly what the plan predicates above read.
3. The `PlanPolicy` itself.
4. Verify: `oc get planpolicy <name> -n <ns> -o jsonpath='{.status.conditions[?(@.type=="Accepted")].message}{"\n"}{.status.conditions[?(@.type=="Enforced")].message}'`,
   and check that `oc get authconfig -n <kuadrant_system> -o yaml` shows the
   plan data merged into the `AuthConfig`.
5. A request with no key → `401`. A request with the bronze key → `200`
   until its `daily` limit, then `429`.

(raw/rhcl/1.4/deploy-red-hat-connectivity-link.md#L1429-1537)

Note the web console plugin can also create a `PlanPolicy` object directly
— see [[managing-apis-with-the-rhcl-web-console]].
(raw/rhcl/1.4/deploy-red-hat-connectivity-link.md#L1496-1499)

## Related

- [[kuadrant-cr]] — must exist first.
- [[kuadrant-authpolicy]] — supplies the identity the plan predicates key off of; this is the dependency chain, same shape as [[kuadrant-tokenratelimitpolicy]]'s AuthPolicy integration.
- [[kuadrant-ratelimitpolicy]] — the plain per-route/per-Gateway rate-limiting CRD `PlanPolicy` sits on top of; use `RateLimitPolicy` directly when you don't need tiering.
- [[kuadrant-grpcroute-policy-attachment]] — `PlanPolicy` can target `GRPCRoute`, same TP feature set landing in 1.4.
- red hat ai supportability matrix — this is a plausible mechanism for a future RHOAI/MaaS tiered-subscription billing model; no such integration is documented yet.
