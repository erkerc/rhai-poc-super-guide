---
type: procedure
products: [rhoai, odh, rhcl]
versions: [rhoai-3.5]
sources:
  - raw/maas/docs/content/advanced-administration/external-oidc.md#L14-175
  - raw/maas/docs/content/reference/crds/ai-tenant.md#L14-122
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L1883-1995
verified: 2026-08-26
confidence: documented
---

# External OIDC for MaaS

Authenticate MaaS users against a corporate identity provider — Keycloak, Entra
ID — so they can use models without an OpenShift account. Technology Preview.
(raw/maas/docs/content/advanced-administration/external-oidc.md#L14-24)

## What it changes and what it does not

It adds a JWT authenticator at the gateway. It does not replace API keys. The
normal flow stays: authenticate at `maas-api` with whatever identity you have,
mint an API key, then use that key for model discovery and inference.
(raw/maas/docs/content/advanced-administration/external-oidc.md#L18-24)

The practical consequence: **OIDC users mint keys through the MaaS API with
`curl` or an HTTP client, not through the dashboard.** The dashboard path goes
through OpenShift OAuth. If your reason for wanting external OIDC is "so
contractors can use the dashboard", this is not that feature.
(raw/maas/docs/content/advanced-administration/external-oidc.md#L20-24)

## Configuration

On the `AITenant`, in the `ai-tenants` namespace — including for the default
tenant, which is named `models-as-a-service`. Not by patching route-level auth
policies; the controller propagates this to the gateway-level `maas-gateway-auth`
AuthPolicy itself.
(raw/maas/docs/content/advanced-administration/external-oidc.md#L24-52)

Template `manifests/templates/14-aitenant-oidc-template.yaml`:

```bash
oc process -f manifests/templates/14-aitenant-oidc-template.yaml \
  -p TENANT_NAME=models-as-a-service \
  -p OIDC_ISSUER_URL=https://keycloak.example.com/realms/maas \
  -p OIDC_CLIENT_ID=maas-api \
  -p OIDC_JWKS_TTL=300 | oc apply -f -
```

| Field | Required | |
|---|---|---|
| `issuerUrl` | yes | must be HTTPS, must serve `/.well-known/openid-configuration` |
| `clientId` | yes | incoming tokens must carry a matching `azp` claim |
| `ttl` | no | JWKS cache seconds; default 300, minimum 30 |

Legacy unmanaged tenants use `Tenant.spec.externalOIDC` with the same semantics;
on upgrade those values migrate to `AITenant.spec.oidc` automatically.
(raw/maas/docs/content/advanced-administration/external-oidc.md#L46-52)

## Authenticator order, and why OIDC comes before TokenReview

(raw/maas/docs/content/advanced-administration/external-oidc.md#L76-88)

| Priority | Authenticator | Token |
|---|---|---|
| 0 | API keys | `Bearer sk-oai-*` |
| 1 | OIDC JWT | a `Bearer` JWT, when OIDC is configured |
| 2 | OpenShift TokenReview | any other `Bearer` token |

OIDC is evaluated before TokenReview deliberately. Send a Keycloak token to the
Kubernetes TokenReview endpoint and it fails; the ordering keeps IdP tokens on
the JWKS path where they can succeed.

## Two things that will reject valid-looking tokens

**The `azp` claim must equal `clientId`.** The generated AuthPolicy carries an
`oidc-client-bound` rule that checks this, and rejects with 403 a token issued to
a different OAuth client even when the issuer matches. A `has(auth.identity.azp)`
guard means OpenShift TokenReview identities, which carry no `azp`, are
unaffected.
(raw/maas/docs/content/advanced-administration/external-oidc.md#L152-160)

**Group claims are character-restricted.** An `oidc-groups-safe` rule rejects
tokens whose `groups` claim contains anything outside `[A-Za-z0-9:._/-]`. An IdP
emitting group names with spaces or `@` fails here, before subscription selection
runs. Group names in `MaaSSubscription` and `MaaSAuthPolicy` must match the claim
exactly, and must satisfy the same pattern.
(raw/maas/docs/content/advanced-administration/external-oidc.md#L160-165)

## JWKS cache and IdP outages

`ttl` controls how often Authorino re-fetches the key set, not how long it keeps
one. On an IdP outage Authorino keeps using the last successfully cached JWKS
indefinitely, so existing tokens keep validating. What fails is a token signed
with a key added to the IdP after the last successful fetch.
(raw/maas/docs/content/advanced-administration/external-oidc.md#L103-126)

30–60s propagates key rotation fast at the cost of more fetches; 600–3600s spares
a slow IdP at the cost of slower rotation. 300 is the default and is fine for
most.

## Client credentials are not supported

The OAuth2 client credentials grant (`grant_type=client_credentials`) is out of
scope for this release. Machine-to-machine callers should use API keys, or a
broker IdP that exchanges client credentials for a compatible bearer token.
(raw/maas/docs/content/advanced-administration/external-oidc.md#L166-170)

No client secret is used or stored at runtime either way — MaaS does JWT bearer
validation against the public JWKS, and `clientId` is configuration, not a
credential.
(raw/maas/docs/content/advanced-administration/external-oidc.md#L152-158)

## Multi-tenant OIDC

Each `AITenant` references its own Gateway and its own issuer. A token from
tenant A's IdP must not authenticate on tenant B's gateway, and does not: the
controller applies each tenant's OIDC config to that tenant's own gateway-level
AuthPolicy.
(raw/maas/docs/content/advanced-administration/external-oidc.md#L53-75)

## Verification

Get a **user** access token from the IdP — authorization code, device, or
password grant in a lab. Not client credentials.
(raw/maas/docs/content/advanced-administration/external-oidc.md#L88-102)

```bash
curl -H "Authorization: Bearer <user-access-token>" \
  https://maas.<cluster-domain>/maas-api/v1/models
```

A model list means authentication worked. An **empty** list means the token was
valid but no subscription matches the groups in it — which is a subscription
problem, not an authentication one, and is the single most common
misinterpretation here.

## Monitoring

Two PrometheusRule alerts, deployed by the upstream observability install script
rather than the kustomize base:
(raw/maas/docs/content/advanced-administration/external-oidc.md#L127-151)

| Alert | Fires when |
|---|---|
| `MaaSAuthorinoAuthenticationHighFailureRate` | >10% `UNAUTHENTICATED` over 5m |
| `MaaSAuthorinoAuthenticationHighLatency` | P95 auth latency >2s over 5m |

Both cover all auth methods together, because Authorino's
`auth_server_authconfig_response_status` carries no evaluator-level label. A
spike tells you authentication is failing; it does not tell you which
authenticator.

Usual causes of the first: IdP down, JWKS endpoint unreachable (network policy or
DNS), expired tokens, wrong `clientId`, `azp` mismatch.

## Egress note

Authorino must reach the issuer's JWKS endpoint. Behind an enterprise proxy that
means proxy variables on the RHCL operator subscription and the issuer host
outside `NO_PROXY`; in a restricted environment it means a network policy that
permits that egress specifically. The CRD blocks plain HTTP issuer URLs, but
blocking private-IP and loopback JWKS fetches is Authorino's HTTP client's
responsibility, outside MaaS.
(raw/maas/docs/content/advanced-administration/external-oidc.md#L160-165)

See [[maas-disconnected-and-proxy-install]].

## See also

- [[maas-subscriptions-and-access-control]]
- [[models-as-a-service]]
- [[configuring-oidc-centralized-authentication]] — the separate, OpenShift-level OIDC path
- [[kuadrant-authpolicy]]
