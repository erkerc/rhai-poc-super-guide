---
type: component
products: [rhoai, odh]
versions: []
sources:
  - observed: live RHOAI 3.5 cluster, openai provider, 2026-10-05
  - raw/maas/docs/content/reference/crds/maas-model-ref.md#L14-231
verified: 2026-10-05
confidence: documented
---

# MaaSModelRef (full schema reference)

Identifies a model for the MaaS platform — on-cluster
(`LLMInferenceService`) or external ([[externalmodel]]: OpenAI,
Anthropic, Azure OpenAI...). **Create in the same namespace as the
backend resource.** [[models-as-a-service]] summarizes this CRD; this
page is the full schema. (raw/maas/docs/content/reference/crds/maas-model-ref.md#L14-16)

## MaaSModelRefSpec

| Field | Type | Required | Description |
|---|---|---|---|
| `modelRef` | ModelReference | Yes | `{kind, name}` — `kind` one of `LLMInferenceService`, `ExternalModel` |
| `endpointOverride` | string | No | Override the auto-discovered endpoint URL |
| `tenantRef` | string | No | Explicit [[aitenant]] name; omit to auto-resolve from the backend's `Gateway`/`HTTPRoute` |

(raw/maas/docs/content/reference/crds/maas-model-ref.md#L24-29)

## Backend kinds

**`LLMInferenceService`** — on-cluster model via KServe (vLLM, TGI). The
controller sets `status.endpoint` and `status.phase` straight from the
backend's own status. (raw/maas/docs/content/reference/crds/maas-model-ref.md#L44-50)

**`ExternalModel`** — the controller fetches the [[externalmodel]] CR
(same namespace), validates the user-supplied `HTTPRoute` targets the
correct gateway, and derives `status.endpoint` from the `HTTPRoute`'s
hostnames or the gateway's address; `status.phase` tracks `HTTPRoute`
acceptance. (raw/maas/docs/content/reference/crds/maas-model-ref.md#L66-74)

## `endpointOverride` does not skip validation

Use it when the controller picks the wrong gateway/hostname, your
environment needs a specific URL, or you're pointing at a custom proxy.
**It only determines the final `status.endpoint` value after the backend
is confirmed ready** — while the backend isn't ready, `status.endpoint`
is cleared to empty and `status.phase` is `Pending`, regardless of what
the override says. The override is cosmetic on the output, not a bypass
of the readiness check. (raw/maas/docs/content/reference/crds/maas-model-ref.md#L92-100)

## Multi-tenant resolution (the 1:1 Gateway-to-Tenant rule)

Because the platform enforces exactly one [[aitenant]] per `Gateway` (the
AITenant admission webhook), the controller can unambiguously derive
which tenant owns a model from the backend's `HTTPRoute` `parentRef` —
**omit `spec.tenantRef` and let it auto-resolve.** The model sits in
`Pending` during resolution and moves to `Ready` once resolved and
governance is attached; if no matching `AITenant` exists, it goes
`Failed` with a descriptive message. (raw/maas/docs/content/reference/crds/maas-model-ref.md#L118-125)

Set `spec.tenantRef` only to **override** auto-resolution explicitly — a
validating webhook rejects values that don't match an existing
`AITenant`. Pattern `^[a-z0-9]([-a-z0-9]*[a-z0-9])?$`, max 253 chars.
Either way, the resolved tenant shows up in `status.resolvedTenantRef`.
(raw/maas/docs/content/reference/crds/maas-model-ref.md#L137-151)

## Status

| Field | Description |
|---|---|
| `phase` | `Pending`/`Ready`/`Failed` |
| `endpoint` | Discovered or overridden URL |
| `httpRouteName`/`httpRouteNamespace` | — |
| `httpRouteGatewayName`/`httpRouteGatewayNamespace` | — |
| `httpRouteHostnames` | []string |
| `resolvedTenantRef` | Auto-resolved or explicit tenant |
| `conditions` | — |

(raw/maas/docs/content/reference/crds/maas-model-ref.md#L163-174)

### Observed status progression (confidence: tested, RHOAI 3.5, 2026-10-05)

For an [[externalmodel]] backend:
- `Failed`, `Ready=False ReconcileFailed` — referenced ExternalModel not found in
  the ModelRef's namespace (typo in `spec.modelRef.name`, or wrong namespace).
  Patching the name re-triggers reconcile.
- `Pending`, `RuntimeReady=True RuntimeHealthy`, `GovernanceAttached=False
  NoPairingFound` ("No active subscription and auth policy pairing found"),
  `Ready=False BackendNotReady` ("Awaiting governance pairing") — route and
  backend are fine; needs both a [[maasauthpolicy]] and a [[maassubscription]]
  whose `modelRefs` name this ModelRef and its namespace.
- `Ready` once both exist. Status also carries `httpRouteName`,
  `httpRouteNamespace`, `httpRouteGatewayName`, `resolvedModelAlias`.

## Catalog annotations — surfaced verbatim in the MaaS API

These flow into `GET /v1/models`' `modelDetails` field; omit all of them
and `modelDetails` is simply absent from the response.

| Annotation | API field | Example |
|---|---|---|
| `openshift.io/display-name` | `modelDetails.displayName` | `"Llama 2 7B Chat"` |
| `openshift.io/description` | `modelDetails.description` | — |
| `opendatahub.io/genai-use-case` | `modelDetails.genaiUseCase` | `"chat"` |
| `opendatahub.io/context-window` | `modelDetails.contextWindow` | `"4096"` |
| `opendatahub.io/model-capabilities` | `modelDetails.modelCapabilities` | `'["text-generation","chat"]'` (JSON array string) |

(raw/maas/docs/content/reference/crds/maas-model-ref.md#L180-187, #L210-230)

## Related

- [[externalmodel]] — the external-provider backend kind this CRD can reference.
- [[maassubscription]], [[maasauthpolicy]] — both reference this CRD's `{name, namespace}` in their `modelRefs`.
- [[aitenant]] — the tenant auto-resolution this CRD depends on.
- [[models-as-a-service]] — governance-layer overview.
