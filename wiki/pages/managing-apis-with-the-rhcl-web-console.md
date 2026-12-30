---
type: procedure
products: [rhcl, ocp]
versions: [rhcl-1.4, ocp-4.19, ocp-4.20]
sources:
  - raw/rhcl/1.4/develop-apis-with-the-web-console.md#L29-291
verified: 2026-10-01
confidence: documented
---

# Managing APIs with the Connectivity Link web console

Technology Preview (API management specifically; the plugin itself for
viewing Gateway/policy status is GA). Not supported under production SLAs.
(raw/rhcl/1.4/develop-apis-with-the-web-console.md#L124-128)

Version-gated: on OCP 4.19 the plugin only shows `Gateway`/route/policy
*status* — you can view, and also create/manage `Gateway`/route/policy
objects, but cannot manage APIs. Full API management (API Products, API
Key Approvals, My API Keys) needs **OCP 4.20+**.
(raw/rhcl/1.4/develop-apis-with-the-web-console.md#L39-44)

## Enable the plugin

If not enabled at install time (see [[installing-connectivity-link]]):
**Administration → Cluster Settings → Configuration →
`console.operator.openshift.io` → Console plugins → `kuadrant-console-plugin`
→ enable.** Console reloads automatically.
(raw/rhcl/1.4/develop-apis-with-the-web-console.md#L76-88)

## What you get, by role

RBAC-gated: cluster admins see everything cluster-scoped; developers/API
owners are namespace-scoped and need explicit roles for each workflow
(browsing the catalog, requesting keys, approving requests).
(raw/rhcl/1.4/develop-apis-with-the-web-console.md#L44-48)

| Page | Section | What it's for |
|---|---|---|
| **Overview** | Connectivity Link | Dashboard: `Gateway` objects, policies + status, `HTTPRoute`/`GRPCRoute` across the cluster; create/edit/delete CRs if permitted |
| **Policies** | Connectivity Link | Tabbed list of `AuthPolicy`/`RateLimitPolicy`/`DNSPolicy`/`TLSPolicy` CRs |
| **API Products** | Connectivity Link | Search/create/edit `APIProduct` CRs (4.20+) |
| **Policy Topology** | Connectivity Link | Visual graph: `Gateway` ↔ `HTTPRoute` ↔ attached policies |
| **API Key Approvals** | Connectivity Link API Catalog | Pending `APIKeyRequest`s, approve/reject, bulk actions, revoke (4.20+) |
| **My API Keys** | Connectivity Link API Catalog | Your own key requests + approved credentials (4.20+) |

(raw/rhcl/1.4/develop-apis-with-the-web-console.md#L49-64)

## The four API-management CRDs

| CRD | Role |
|---|---|
| `APIProduct` | Wraps an existing `HTTPRoute` with business context (name, docs links, contact, access policy). Setting `publishStatus: Published` makes it catalog-discoverable. |
| `APIKey` | The actual credential, in the **consumer's** namespace. Controller-created on approval. |
| `APIKeyRequest` | Shadow resource in the **owner's** namespace enabling discovery without exposing key values. **Never create/edit manually** — controller-managed. |
| `APIKeyApproval` | An approve/reject action record against an `APIKeyRequest`. |

(raw/rhcl/1.4/develop-apis-with-the-web-console.md#L175-179)

## Two authentication methods, auto-discovered from your AuthPolicy

The Connectivity Link controller inspects your [[kuadrant-authpolicy]]
and figures out which flow applies — there's no separate API-management
auth config.

- **API key** — suited to internal APIs / dev environments / fine-grained
  per-consumer control. Flow: consumer requests → `Automatic` approval
  grants immediately, or `Manual` sits `Pending` until the owner approves
  in-console → consumer retrieves the key from **My API Keys** → the
  `AuthPolicy` validates it on each request. (raw/rhcl/1.4/develop-apis-with-the-web-console.md#L187-200)
- **OIDC/JWT** — delegates to an external IdP; no `APIKey` resources are
  created at all, access control lives entirely at the IdP. The console
  still surfaces the discovered issuer URL and token endpoint (via OIDC
  discovery) on the `APIProduct` status so a consumer knows where to get a
  token, but there's no request/approval workflow for this method.
  **Caution:** the console also offers an `OIDCPolicy` object — this is
  **experimental and unsupported**; use a plain `AuthPolicy` with `jwt`
  authentication instead (see [[configuring-oidc-authpolicy-with-rbac]]).
  (raw/rhcl/1.4/develop-apis-with-the-web-console.md#L202-227)

## Publish an API (owner workflow)

Prerequisites: plugin enabled, `HTTPRoute` already routing to the service,
an `AuthPolicy` already protecting it, and the `api-owner` role bound in
your namespace. **API Products → Create API Product**, fill in product
info, link the `HTTPRoute`, choose **Published**/**Draft** visibility and
**Automatic**/**Manual** key approval. Authentication method is
auto-detected from the `AuthPolicy`, not configured here.
(raw/rhcl/1.4/develop-apis-with-the-web-console.md#L236-249)

## Consume a published API (consumer workflow)

Prerequisites: `api-consumer` role bound, API already published.
**Connectivity Link API Catalog → My API Keys → Request**, pick the
product and tier, name the key, describe your use case. API-key auth:
retrieve the key from **My API Keys** once **Active**, then
`curl -H "Authorization: Bearer <api_key>" https://<host>/<path>`. OIDC/JWT
auth: no key request at all — instead pull the issuer URL and token
endpoint from the `APIProduct`'s **Edit → YAML view**
(`status.discoveredAuthScheme`, `status.oidcDiscovery.tokenEndpoint`),
get a token from your IdP directly, then
`curl -H "Authorization: Bearer <jwt_token>" ...`.
(raw/rhcl/1.4/develop-apis-with-the-web-console.md#L262-288)

## Governance and Red Hat Developer Hub

A separate, elevated-permission **API Key Approvals** view gives
cross-team oversight: approve/reject any request, bulk actions, revoke
granted access, enforce consistency across products.
(raw/rhcl/1.4/develop-apis-with-the-web-console.md#L166-171)

If you hold a Red Hat Developer Hub subscription, the same catalog can be
surfaced as an RHDH plugin instead of (or alongside) the OCP console —
enabled via `Kuadrant.spec.components.developerPortal.enabled: true` (set
either at install time, see [[installing-connectivity-link]], or after the
fact by patching the `Kuadrant` CR and re-applying). RBAC policies for the
RHDH integration are separately customizable. This is documented only at
the heading level in this ingest pass (Chapter 3 of the source guide) —
revisit if you actually plan to deploy RHDH, since the full RBAC-policy
procedure and API-catalog-integration steps were not reproduced here.
(raw/rhcl/1.4/develop-apis-with-the-web-console.md#L91-116, headings at
L604-836)

## Related

- [[installing-connectivity-link]] — enabling the console plugin (and the RHDH plugin) at install time.
- [[kuadrant-authpolicy]] — both API-management auth flows are thin UI over this CRD; there's no separate API-management auth config.
- [[configuring-oidc-authpolicy-with-rbac]] — the supported way to do OIDC, if you were tempted by the unsupported `OIDCPolicy` object.
- [[kuadrant-planpolicy]] — can also be created from this same console plugin.
- [[red-hat-connectivity-link]] — product overview; this page is one of the "what it's for, concretely" bullets there.
