---
type: concept
products: [rhoai, rhcl, ocp]
versions: [rhoai-3.5, rhcl-1.4]
sources:
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L2133-2159
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L2212-2263
  - raw/llm-d/docs/architecture/advanced/inference-payload-processing/README.md#L15-52
  - raw/ipp/source-snapshots/91dc39e8900b150b053ab41765cf1a1be89a6b4c/pkg/controller/externalprovider/reconciler.go.md
  - raw/ipp/source-snapshots/91dc39e8900b150b053ab41765cf1a1be89a6b4c/api/inference/v1alpha1/externalprovider_types.go.md
  - raw/ipp/source-snapshots/91dc39e8900b150b053ab41765cf1a1be89a6b4c/pkg/plugins/model-provider-resolver/plugin.go.md
  - raw/envoy/v1.35.0/http_11_proxy/connect.cc.md
  - raw/envoy/v1.35.0/http_11_proxy/upstream_http_11_connect.proto.md
  - raw/envoy/v1.34.14/http_11_proxy/connect.cc.md
  - raw/envoy/v1.34.14/http_11_proxy/upstream_http_11_connect.proto.md
  - raw/community/gists/d48011aeefcce424d560b1cad816d91e/76b9ffc3af1b27b40f6f008945b970d6c8536915/README.md
  - raw/bu-maas-guide/source-snapshots/d51a9de911d4605eef85b1307020bd8defc8c73c/content/modules/ROOT/pages/08-external-models.adoc.md
verified: null
confidence: inferred
---

# Azure OpenAI and Anthropic through MaaS when outbound access requires an HTTP proxy

Scope: user reports RHOAI 3.5.1 and RHCL 1.4.2, 2026-10-22. No cluster
configuration or inference test performed. Proxy authentication and TLS inspection
remain unspecified. `verified: null` means this combination has not been verified.

## Documented configuration

RHOAI 3.5 uses `inference.opendatahub.io/v1alpha1` ExternalProvider plus
ExternalModel, then a `maas.opendatahub.io/v1alpha1` MaaSModelRef in the model
namespace. Add that ModelRef to both a subscription and an authorization policy.
External models are Technology Preview and the documented multitenant scope is
the default tenant. See [[externalmodel]], [[maasmodelref]],
[[maas-subscriptions-and-access-control]].
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L2212-2263)

For the native ExternalProvider, the documented Azure provider identifier is
`azure`, which injects `api-key`; `auth.type` is `apikey`. Store the credential
under Secret key `api-key`, in the model namespace, with label
`inference.llm-d.ai/ipp-managed: "true"`. The endpoint is an FQDN without scheme
or path. The same `azure-openai` string also appears in the BU guide's native
3.5 provider examples; the provider string alone does not distinguish a legacy
MaaS ExternalModel from a native inference ExternalProvider. See the dated
BU comparison below before choosing a profile.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L2133-2159,
#L2245-2249)

## Proxy boundary and documentation gap

IPP processes request/response mutations through Envoy ext-proc; the proxy then
applies those mutations and routes the request. Inference: setting environment
variables on IPP alone does not establish a gateway outbound CONNECT tunnel.
(raw/llm-d/docs/architecture/advanced/inference-payload-processing/README.md#L15-52)

The stored RHOAI 3.5 external-routing procedure describes provider credentials,
Service/ServiceEntry/DestinationRule generation, model routing and TLS origination.
It does **not** document a forward-proxy URL or an end-to-end CONNECT setup for
Azure. A Ready CR is insufficient proof of proxy connectivity: the procedure
requires a real inference request. Treat a custom gateway tunnel or an internal
proxy-aware adapter as a separate integration requiring validation, not as a
documented MaaS proxy setting.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L2245-2263)

## Validation order

First establish the outbound proxy/TLS path independently; then verify provider
and model readiness; then the ModelRef, subscription and authorization pairing;
finally request a completion using the user's MaaS API key and confirm usage.
This order is an inferred troubleshooting sequence composed from the external
routing verification and [[triaging-a-maas-request-failure]].
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L2250-2263)

Related: [[maas-disconnected-and-proxy-install]] covers installation and local
model concerns; its local-only egress discussion must not be applied to external
model inference.

## Repository investigation and native workaround candidate, 2026-10-22

User excludes LiteLLM. Inspected MaaS main at
`c1429115358285ec5f775bd21b4b6ff487e0e524` and IPP main at
`91dc39e8900b150b053ab41765cf1a1be89a6b4c`. These are source snapshots, not
confirmation of the code shipped in RHOAI 3.5.1. The native ExternalProvider schema
has no proxy field; its reconciler generates the provider network resources without
forward-proxy transport. The resolver mutates Host/model/state for Envoy rather
than sending the inference request itself.
(raw/ipp/source-snapshots/91dc39e8900b150b053ab41765cf1a1be89a6b4c/api/inference/v1alpha1/externalprovider_types.go.md;
raw/ipp/source-snapshots/91dc39e8900b150b053ab41765cf1a1be89a6b4c/pkg/controller/externalprovider/reconciler.go.md;
raw/ipp/source-snapshots/91dc39e8900b150b053ab41765cf1a1be89a6b4c/pkg/plugins/model-provider-resolver/plugin.go.md)

In this native reconciler, spec drift on ServiceEntry/DestinationRule is overwritten;
the legacy managed=false behavior described in [[externalmodel]] must not be assumed
to apply to native provider resources.
(raw/ipp/source-snapshots/91dc39e8900b150b053ab41765cf1a1be89a6b4c/pkg/controller/externalprovider/reconciler.go.md,
applyUnstructured)

Inference candidate: wrap only the Azure gateway cluster's existing TLS transport in
`envoy.transport_sockets.http_11_proxy` and supply proxy-address endpoint metadata.
Envoy v1.35.0 documents that transport, but its schema has no default_proxy_address
field; its implementation emits CONNECT to the resolved target IP without a Host
header. Thus proxy ACLs requiring hostname CONNECT can reject this approach.
The schema provides no proxy-authentication header field. Actual shipped build
support remains unverified.
(raw/envoy/v1.35.0/http_11_proxy/upstream_http_11_connect.proto.md;
raw/envoy/v1.35.0/http_11_proxy/connect.cc.md)

Candidate generator and review/run/rollback instructions:
`deliverables/maas-azure-http-proxy/README.md` and `make-connect-filter.py`.
HTTPS_PROXY is a generation-time input, not runtime Envoy environment support.
It copies the unpatched DNS cluster and replaces only that named cluster on one
gateway; regenerate after relevant mesh/provider changes. Local checks validate
TLS/endpoint preservation and rejection of unsafe inputs only. No admission, xDS,
CONNECT, Azure request, streaming or token-accounting test has been performed.

### User-provided gateway evidence, 2026-10-22 (confidence: tested for these observations only)

User's gateway server_info reports Envoy `1.34.14-dev`, Istio `1.26.8`, and
Service Mesh build marker `3.1.6`. DNS resolution of their Azure Cognitive Services
endpoint succeeds from the gateway. Their attempted CONNECT probe fails locally
with `timeout: failed to run command 'nc': No such file or directory`.
This is not a proxy rejection: no CONNECT request was sent by that command.
(Observed: user-supplied gateway command output, 2026-10-22.)

Upstream v1.34.14 also has metadata-based proxy transport with no default proxy
field, and constructs IP-address CONNECT without a Host header. This confirms the
upstream baseline behavior, not the Red Hat build's extension availability or any
vendor patches. Check extension listing and both hostname/IP CONNECT behavior before
applying a candidate filter.
(raw/envoy/v1.34.14/http_11_proxy/connect.cc.md;
raw/envoy/v1.34.14/http_11_proxy/upstream_http_11_connect.proto.md)

### Coexistence with the existing EPP ordering overlay

User reports an installed ordering filter and references Bartosz Majsak's gist.
Pinned revision `76b9ffc3af1b27b40f6f008945b970d6c8536915` moves the native
EPP immediately after IPP, with priority equal to the MaaS filter plus 10, and
preserves per-route overrides. The intended request sequence is IPP-pre,
Kuadrant, IPP, EPP, router. The gist warns about older chained-ext_proc body/SSE
truncation and reports successful validation on a newer Istio/Kuadrant pair;
this is not proof of equivalent behavior on another Istio build.
(raw/community/gists/d48011aeefcce424d560b1cad816d91e/76b9ffc3af1b27b40f6f008945b970d6c8536915/README.md)

The prepared HTML candidate uses a separately named, gateway-scoped CLUSTER-only
overlay (default priority 30) and leaves the HTTP_FILTER ordering overlay intact.
Inference: these patches operate on different configuration objects; validate
their combined outcome with active HTTP filter configuration and per-route
comparisons on every Ready replica. Rollback removes only azure-http-connect.
The candidate does not fix the chained-ext_proc response defect. Full bodies,
SSE, local EPP-backed models, auth, token accounting and quotas remain acceptance
conditions. No combined live validation has been performed.

Artifact: `deliverables/maas-azure-http-proxy/guide.html`; bundle includes the
generator, read-only capture, regression verifier, optional native resource
template and unchanged gist references. This is an evaluation runbook, not a
tested recipe. Related: [[llm-d-endpoint-picker]], [[maas-gateway-patterns]].

### BU guide comparison and Anthropic addition, 2026-10-22

Pinned BU guide/manifests at `d51a9de911d4605eef85b1307020bd8defc8c73c`.
Its native Azure profile uses `azure-openai`, an explicit `modelName`, and a
deployment-specific path with `api-version`. The earlier artifact used the
product-docs `azure` string and an upstream v1-path example; the revised artifact
aligns with the BU deployment-path profile and requires an explicit API version.
This is a documented profile change, not evidence that every v1 deployment fails.
The BU namespace includes `maas.opendatahub.io/gateway-access=true`; the revised
guide checks the actual allowedRoutes selector before labelling the approved
model namespace.
(raw/bu-maas-guide/source-snapshots/d51a9de911d4605eef85b1307020bd8defc8c73c/content/modules/ROOT/pages/08-external-models.adoc.md,
Azure OpenAI and namespace sections)

The BU Anthropic 3.5 profile uses provider `anthropic`, endpoint api.anthropic.com,
`apiFormat: openai-chat`, and upstream path `/v1/messages`; clients call MaaS
`/v1/chat/completions`. It records missing token counting/rate limiting for
client-side native `/v1/messages` (RHOAIENG-93984). Keep these client and upstream
paths distinct. Use a separate `anthropic-http-connect` overlay for the exact
Anthropic upstream cluster; do not reuse the Azure overlay name or Azure IP.
(raw/bu-maas-guide/source-snapshots/d51a9de911d4605eef85b1307020bd8defc8c73c/content/modules/ROOT/pages/08-external-models.adoc.md,
Anthropic and known-issues sections; transport separation is inferred from the
existing cluster-scoped candidate design)

Response translation remains version-sensitive: newer upstream install guidance
describes response-side api-translation as opt-in, especially for Anthropic.
Inspect the installed profile and verify OpenAI-shaped bodies/usage; the artifact
does not automatically modify a shared IPP profile or assume main matches 3.5.1.
(raw/maas/docs/content/install/external-model-setup.md#L59-82)

Support-scope disagreement: the BU companion calls external-model CLI management
GA and dashboard TP; stored official RHOAI 3.5 docs call external models TP.
The guide retains the official product support statement and records both sources.
(raw/bu-maas-guide/source-snapshots/d51a9de911d4605eef85b1307020bd8defc8c73c/content/modules/ROOT/pages/08-external-models.adoc.md,
Dashboard UI section;
raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L55)

Local `oc process --local=true` rendered both provider templates and the shared
governance template; checks cover BU provider/API/path alignment, aliases, integer
quota substitution, group scope and independent overlay names. No live or
server-side validation was performed. BU does not document or validate the custom
CONNECT overlay; it remains a candidate requiring the earlier acceptance checks.
