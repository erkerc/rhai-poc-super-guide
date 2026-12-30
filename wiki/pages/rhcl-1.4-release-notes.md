---
type: version
products: [rhcl]
versions: [rhcl-1.3, rhcl-1.4]
sources:
  - raw/rhcl/1.4/release-notes.md#L29-178
verified: 2026-10-01
confidence: documented
---

# RHCL 1.4 release notes — what changed, and a breaking rename

Connectivity Link 1.4 bundles **MCP gateway 0.7.0** as a Technology Preview
feature. (raw/rhcl/1.4/release-notes.md#L48-54)

**Use 1.4.1 or later.** 1.4.0 is deprecated: clusters running it can see
authentication failures, API key management errors, gateway instability, or
gateway pod memory pressure from integration changes that aren't fully
compatible across all supported OCP/Service Mesh combinations. See
[[troubleshooting-mcp-gateway-registration]] and
[[maas-api-401-and-crashloop-errors]] for the matching symptom entries.
(raw/rhcl/1.4/release-notes.md#L36-39)

**Support lifecycle change:** starting with 1.4, full support ends at the
next minor release and maintenance support ends one minor release after
that — 1.3's maintenance window was shortened to end at 1.5 (previously
announced as ending at 1.6). (raw/rhcl/1.4/release-notes.md#L54-58)

## Breaking change: `toolPrefix` → `prefix`

`MCPServerRegistration.spec.toolPrefix` is renamed `prefix` — the field was
always a server-level namespace, not tool-specific, and the rename aligns
the API with its real semantics now that it covers both tools and prompts.
**Existing CRs must be deleted and recreated, not patched in-place.**
(raw/rhcl/1.4/release-notes.md#L86-89)

This wiki's [[mcpserverregistration]] page already documents the field as
`prefix` — written after this rename landed — so no correction was needed
there; this is recorded here as the version-page home for the change.

## New features and enhancements (1.4 GA)

- **X.509 cryptographic identity verification** — two-layer client
  certificate authentication. See [[configuring-x509-client-certificate-authentication]].
- **MCP prompt federation, now GA** — query a single `Gateway` for a
  unified, prefixed list of prompt templates across every registered
  upstream MCP server, instead of managing separate connections per server.
- **MCP gateway: HashiCorp Vault docs** — see [[using-vault-credentials-with-the-mcp-gateway]].
- **MCP gateway audit trail docs** — see [[mcp-gateway-audit-trail]].
- **Gateway integration migrated from Istio `WasmPlugin` to `EnvoyFilter`
  CRs** — internal change, no user action required, but existing
  `WasmPlugin` CRs may remain as orphans in your cluster.
- **`Kuadrant` CR lookup now cached** in the reconciliation state — fewer
  redundant API server `get`s, faster policy reconciliation, lower control-plane
  resource usage.

(raw/rhcl/1.4/release-notes.md#L61-89)

## Technology Preview features (1.4)

- **`GRPCRoute` policy attachment** — `AuthPolicy`/`RateLimitPolicy` can
  target `GRPCRoute` CRs. See [[kuadrant-grpcroute-policy-attachment]].
- **Disconnected installation** — see [[installing-connectivity-link]].
- **API management in the web console plugin** — API catalog, RBAC,
  policy-topology graph view. See [[managing-apis-with-the-rhcl-web-console]].
- **`PlanPolicy` extension** (introduced within the 1.4 line) — tiered
  service offerings. See [[kuadrant-planpolicy]].

(raw/rhcl/1.4/release-notes.md#L94-111)

## Known issue (1.4)

When `Limitador`'s storage is `Redis` or `RedisCached` and the `limitador`
pod restarts for any reason, **the first request to the gateway after
restart is never rate-limited**; every request after that one is correctly
rate-limited. ([CONNLINK-856](https://issues.redhat.com/browse/CONNLINK-856))
(raw/rhcl/1.4/release-notes.md#L117-120)

## Z-stream fixes

**1.4.3** (2026-09-08, [RHBA-2026:65470](https://access.redhat.com/errata/RHBA-2026:65470)):
- `wasm-shim` hostname matching is now case-insensitive (previously
  `Host: API.Example.COM` could bypass policy enforcement that matched on
  lowercase/wildcard rules). ([CONNLINK-1448](https://redhat.atlassian.net/browse/CONNLINK-1448))
- On Istio 1.26.x, policy `targetRef` no longer leaks across unrelated
  `Gateway` objects in the same namespace — `EnvoyFilter` generation now uses
  a `workloadSelector` scoped to the specific `Gateway` name/namespace.
  ([CONNLINK-1510](https://redhat.atlassian.net/browse/CONNLINK-1510))
- Fixed a Kuadrant Operator memory leak: non-deterministic `EnvoyFilter`
  serialization caused ~24 spurious reconciliations/minute, `OOMKilled` at
  the 300Mi limit, intermittent `503`s on restart. ([CONNLINK-1567](https://redhat.atlassian.net/browse/CONNLINK-1567))

**1.4.2** (2026-07-23, [RHBA-2026:44389](https://access.redhat.com/errata/RHBA-2026:44389)):
- Fixed intermittent request-body corruption (40-80% of large, >1MB requests)
  when a WASM filter paused an Envoy stream mid-chain. ([CONNLINK-1311](https://redhat.atlassian.net/browse/CONNLINK-1311))

**1.4.1** (2026-07-01, [RHBA-2026:34242](https://access.redhat.com/errata/RHBA-2026:34242)):
- Fixed an OLM upgrade blocker: `AuthConfig` CRs with CEL predicate
  conditions were rejected by the deprecated `v1beta2` schema during
  upgrade validation; `v1beta3` is now the standard served version and
  `v1beta2` is removed. ([CONNLINK-1131](https://redhat.atlassian.net/browse/CONNLINK-1131))

(raw/rhcl/1.4/release-notes.md#L133-176)

## Related

- [[red-hat-connectivity-link]], [[installing-connectivity-link]] — what
  this version applies to and how to get it onto a cluster.
- [[mcpserverregistration]] — the CRD affected by the `prefix` rename.
- [[kuadrant-planpolicy]], [[kuadrant-grpcroute-policy-attachment]],
  [[configuring-x509-client-certificate-authentication]],
  [[mcp-gateway-audit-trail]], [[managing-apis-with-the-rhcl-web-console]]
  — the new-in-1.4 features with their own pages.
