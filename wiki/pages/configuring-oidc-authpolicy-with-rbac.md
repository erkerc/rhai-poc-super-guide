---
type: procedure
products: [rhcl]
versions: [rhcl-1.4]
sources:
  - raw/rhcl/1.4/deploy-red-hat-connectivity-link.md#L1264-1394
  - raw/rhcl/1.4/deploy-red-hat-connectivity-link.md#L222-278
verified: 2026-10-01
confidence: documented
---

# Configuring OIDC AuthPolicy with RBAC (generic Gateway API)

This is the RHCL product-docs procedure for OIDC authentication on a plain
`Gateway`/`HTTPRoute`/`GRPCRoute` — distinct from RHOAI's
[[centralized-authentication-service]], which wraps OIDC specifically
around the RHOAI dashboard/Gateway for platform login. Use this page for
"I have an arbitrary API behind Connectivity Link and want OIDC auth on
it"; use [[configuring-oidc-centralized-authentication]] for the RHOAI
platform-login case. They share the underlying
[[kuadrant-authpolicy]] `jwt` authentication rule, not a product feature.

## The default-deny baseline this builds on

Per [[kuadrant-secure-protect-connect-walkthrough]]'s "deny all" pattern:
in a zero-trust posture, **every** `HTTPRoute`/`GRPCRoute` an app developer
exposes needs an attached route-level `AuthPolicy`, on top of whatever
Gateway-level deny-all default exists. (raw/rhcl/1.4/deploy-red-hat-connectivity-link.md#L1274-1277)

## Set the OIDC AuthPolicy

```yaml
apiVersion: kuadrant.io/v1
kind: AuthPolicy
metadata:
  name: <api_oidc_auth>
  namespace: <user_apps>        # must match the HTTPRoute's namespace
spec:
  targetRef:
    group: gateway.networking.k8s.io
    kind: HTTPRoute
    name: <api_route>
  rules:
    authentication:
      "oidc-idp-auth":
        jwt:
          issuerUrl: "https://rhbk.apps.cluster.example.com/realms/realm"
```
If your OIDC server uses a self-signed or internal-CA cert, inject the
trusted CA bundle into the Connectivity Link install first (see
[[how-rhoai-handles-certificates]] for the equivalent RHOAI-side mechanism;
the RHCL mechanism is documented only at a "do this before you start"
level in this source). (raw/rhcl/1.4/deploy-red-hat-connectivity-link.md#L1280-1301)

**Verify:**
```bash
oc describe authpolicy <api_oidc_auth> -n <user_apps>   # Accepted + Enforced
curl -v -s -o /dev/null -w "%{http_code}\n" http://<route_hostname>              # 401, unauthenticated
curl -H "Authorization: Bearer <access_token>" -v -s -o /dev/null -w "%{http_code}\n" http://<route_hostname>  # 200, with token
```
(raw/rhcl/1.4/deploy-red-hat-connectivity-link.md#L1300-1308)

## Get a token (Keycloak example, in-cluster)

```bash
ACCESS_TOKEN=$(oc run token --attach --rm --restart=Never -q --image=curlimages/curl -- \
  http://keycloak.keycloak.svc.cluster.local:8080/realms/kuadrant/protocol/openid-connect/token \
  -s -d 'grant_type=password' -d 'client_id=demo' -d 'username=john' -d 'password=p' -d 'scope=openid' \
  | jq -r .access_token)
```
The `hostname` configured as the OIDC issuer in the `AuthPolicy` must match
the hostname used to request the token, and must be reachable from inside
the cluster. (raw/rhcl/1.4/deploy-red-hat-connectivity-link.md#L1309-1335)

## RBAC on top of OIDC

Add `patternMatching` patterns keyed on realm roles from the JWT, and
`authorization` rules gated on both the request path (via CEL `http.path`)
and a `patternRef` to the role check:

```yaml
spec:
  patterns:
    "member-role":
      - {selector: auth.identity.realm_access.roles, operator: incl, value: member}
    "admin-role":
      - {selector: auth.identity.realm_access.roles, operator: incl, value: admin}
  authorization:
    "rbac-resources-api":
      when: [{cel: "http.path.matches('^/resources(/.*)?$')"}]
      patternMatching: {patterns: [{patternRef: member-role}]}
    "rbac-delete-resource":
      when: [{cel: "http.path.matches('^/resources/\\d+$') && http.method == 'DELETE'"}]
      patternMatching: {patterns: [{patternRef: admin-role}]}
    "rbac-admin-api":
      when: [{cel: "http.path.matches('^/admin(/.*)?$')"}]
      patternMatching: {patterns: [{patternRef: admin-role}]}
```
Semantics: `/resources[/*]` needs `member`; `DELETE
/resources/<id>` and anything under `/admin` need `admin`.
(raw/rhcl/1.4/deploy-red-hat-connectivity-link.md#L1350-1357)

## Verifying RBAC: two users, five requests

With John (`member` only) and Jane (`member` + `admin`):

| Request | John | Jane |
|---|---|---|
| `GET /resources` | 200 | 200 |
| `DELETE /resources/123` | 403 | 200 |
| `GET /admin/settings` | 403 | 200 |

(raw/rhcl/1.4/deploy-red-hat-connectivity-link.md#L1383-1389)

## Related

- [[kuadrant-authpolicy]] — the CRD; `jwt` authentication + `patternMatching` authorization are general-purpose features used here, not RBAC-specific extensions.
- [[configuring-oidc-centralized-authentication]], [[centralized-authentication-service]] — the RHOAI-platform-specific OIDC flow; do not confuse the two.
- [[configuring-x509-client-certificate-authentication]] — the certificate-based alternative identity model in the same RHCL 1.4 guide.
- [[kuadrant-secure-protect-connect-walkthrough]] — the upstream Kuadrant walkthrough this page's "deny all + per-route override" pattern mirrors, using API keys instead of OIDC.
