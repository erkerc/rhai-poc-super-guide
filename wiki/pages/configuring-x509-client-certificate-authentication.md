---
type: procedure
products: [rhcl]
versions: [rhcl-1.4]
sources:
  - raw/rhcl/1.4/deploy-red-hat-connectivity-link.md#L1042-1263
verified: 2026-10-01
confidence: documented
---

# Configuring X.509 client certificate authentication

New in RHCL 1.4 GA. Two-layer cryptographic identity verification for
zero-trust, PCI-DSS/HIPAA/FedRAMP-style mTLS-mandate environments,
machine-to-machine auth with long-lived PKI certs, multi-CA trust, or
simply avoiding API-key/token rotation and distribution.
(raw/rhcl/1.4/deploy-red-hat-connectivity-link.md#L1048-1060)

## The two-layer model

Both layers must succeed for a request to authenticate:
(raw/rhcl/1.4/deploy-red-hat-connectivity-link.md#L1062-1068)

1. **Layer 1 — cryptographic proof, at the TLS handshake.** The `Gateway`
   object validates the client certificate against trusted CAs and rejects
   invalid/expired/untrusted certs **before the request reaches the
   application**. The `Gateway` then sets the `x-forwarded-client-cert`
   (XFCC) header with the certificate details, sanitizing any
   client-supplied XFCC value first.
2. **Layer 2 — context-aware validation, in Authorino.** Authorino
   re-validates the certificate extracted from the XFCC header against
   label-selected trusted CAs, and lets you build fine-grained
   authorization rules (and pass certificate attributes to the backend as
   headers) from the certificate's own attributes (CN, Organization, etc).

This means Layer 1 can succeed (the handshake completes, a trusted CA
signed the cert) while Layer 2 still rejects the request because the
certificate's attributes don't satisfy your `AuthPolicy` — see the
verification section below for exactly that scenario.

## Prepare CAs and client certificates

```bash
# CA
openssl req -x509 -sha512 -nodes -days 365 -newkey rsa:4096 \
  -subj "/CN=Test CA/O=Example Org/C=US" \
  -addext basicConstraints=CA:TRUE -addext keyUsage=digitalSignature,keyCertSign \
  -keyout /tmp/ca.key -out /tmp/ca.crt

# Client cert
openssl genrsa -out /tmp/client.key 4096
openssl req -new -subj "/CN=test-client/O=Example Org/C=US" \
  -key /tmp/client.key -out /tmp/client.csr
openssl x509 -req -sha512 -days 365 -CA /tmp/ca.crt -CAkey /tmp/ca.key \
  -CAcreateserial -extfile /tmp/x509v3.ext -in /tmp/client.csr -out /tmp/client.crt
```
Client certs need `extendedKeyUsage=clientAuth`. The root CA must be
mounted into the `Gateway` pods (network-level verification) **and** stored
as a labeled `Secret` for Authorino (policy-level verification) — these are
two separate trust stores, both required:
```bash
oc create configmap gateway-client-ca -n <gateway_system> --from-file=ca.crt=/tmp/ca.crt
oc create secret generic authorino-ca-validation -n kuadrant-system --from-file=ca.crt=/tmp/ca.crt
oc label secret authorino-ca-validation -n kuadrant-system \
  authorino.kuadrant.io/managed-by=authorino app.kubernetes.io/name=trusted-client
```
(raw/rhcl/1.4/deploy-red-hat-connectivity-link.md#L1082-1118)

## Gateway object (no front-end TLS validation — X.509 handles it instead)

Three objects: a `cert-manager` `Issuer` (self-signed is fine for testing), a
`TLSPolicy` to manage the server cert, and an infra-customization
`ConfigMap` to mount the client CA into the Istio proxy pods:

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: mtls-gateway-config
  namespace: <gateway_system>
data:
  deployment: |
    spec:
      template:
        spec:
          volumes:
            - name: client-ca
              configMap: {name: gateway-client-ca}
          containers:
            - name: istio-proxy
              volumeMounts:
                - name: client-ca
                  mountPath: /etc/certs
                  readOnly: true
```
```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: mtls-gateway
  namespace: <gateway_system>
spec:
  gatewayClassName: openshift-default
  infrastructure:
    parametersRef: {group: "", kind: ConfigMap, name: mtls-gateway-config}
  listeners:
    - name: https
      protocol: HTTPS
      port: 443
      hostname: "<gateway_hostname>"
      allowedRoutes: {namespaces: {from: All}}
      tls:
        mode: Terminate
        certificateRefs: [{name: <gateway_name>-<listener_name>-tls, kind: Secret}]
```
Then an `EnvoyFilter` CR performs the actual mTLS enforcement
(`requireClientCertificate: true`, `trustedCa` pointing at the mounted
`/etc/certs/ca.crt`). (raw/rhcl/1.4/deploy-red-hat-connectivity-link.md#L1093-1127)

Requires **Istio as the Gateway controller** — this procedure is not
documented for the default Ingress Operator Gateway controller path. See
[[installing-connectivity-link]].

## HTTPRoute and AuthPolicy

Standard `HTTPRoute` pointing at the `mtls-gateway` (a `GRPCRoute`
alternative exists for gRPC backends — see
[[kuadrant-grpcroute-policy-attachment]]). The `AuthPolicy` is where Layer 2
lives:

```yaml
apiVersion: kuadrant.io/v1
kind: AuthPolicy
metadata:
  name: x509-auth-policy
  namespace: default
spec:
  targetRef: {group: gateway.networking.k8s.io, kind: HTTPRoute, name: httpbin-route}
  rules:
    authentication:
      "x509-client-cert":
        x509:
          source: {xfccHeader: "x-forwarded-client-cert"}
          selector: {matchLabels: {app.kubernetes.io/name: trusted-client}}
    authorization:
      "certificate-attributes":
        patternMatching:
          patterns:
            - predicate: "size(auth.identity.Organization) > 0 && auth.identity.Organization[0] == 'Example Org'"
    response:
      success:
        headers:
          "x-client-common-name": {plain: {expression: auth.identity.CommonName}}
          "x-client-org": {plain: {expression: auth.identity.Organization[0]}}
```
`selector.matchLabels` is the same label you put on the
`authorino-ca-validation` Secret — this is how multi-CA trust scoping
works: different trusted-CA secrets, different labels, different
`AuthPolicy` selectors. (raw/rhcl/1.4/deploy-red-hat-connectivity-link.md#L1186)

## Verification — three outcomes, same gateway

```bash
export GATEWAY_HOSTNAME=$(oc get gateway mtls-gateway -n <gateway_system> -o jsonpath='{.status.addresses[0].value}')

# Valid cert, correct attributes -> 200
curl -ik https://httpbin.${GATEWAY_HOSTNAME}/get --cert /tmp/client.crt --key /tmp/client.key

# No cert -> TLS handshake itself fails
curl -ik https://httpbin.${GATEWAY_HOSTNAME}/get
# curl: (56) ... tlsv13 alert certificate required

# Cert signed by an untrusted CA -> TLS handshake fails
curl -ik https://httpbin.${GATEWAY_HOSTNAME}/get --cert /tmp/untrusted-client.crt --key /tmp/untrusted-client.key
# curl: (56) ... tlsv1 alert unknown ca

# Cert signed by the TRUSTED CA but wrong Organization -> handshake succeeds, Authorino denies -> 403
curl -ik https://httpbin.${GATEWAY_HOSTNAME}/get --cert /tmp/unauthorized-client.crt --key /tmp/unauthorized-client.key
# HTTP 403
```
That last case is the one worth demoing: Envoy accepts the connection
(Layer 1, legitimate CA), then Authorino rejects it (Layer 2, wrong
`O=` attribute) — proving the two layers are independent checks, not one
pass/fail gate. (raw/rhcl/1.4/deploy-red-hat-connectivity-link.md#L1203-1236)

## Troubleshooting

| Symptom | Cause | Check |
|---|---|---|
| TLS handshake succeeds with no client cert at all | `EnvoyFilter` not applied / wrong `targetRef` | `oc get envoyfilter mtls-validation -n <ns>`; `oc exec ... curl localhost:15000/config_dump?include_eds \| grep -A 20 validation_context` |
| Gateway logs `failed to load trusted CA` | CA ConfigMap not mounted | `oc get configmap gateway-client-ca`; `oc describe pod ... \| grep -A5 Mounts`; `oc exec ... cat /etc/certs/ca.crt` |
| Authorino `certificate not found` | XFCC header not forwarded correctly | check `forward_client_cert_details` in the Envoy config dump; grep Envoy access logs for `XFCC` |

(raw/rhcl/1.4/deploy-red-hat-connectivity-link.md#L1250-1258)

## Related

- [[kuadrant-authpolicy]] — the `x509` authentication rule type used here is one authentication method among several this CRD supports.
- [[configuring-oidc-authpolicy-with-rbac]] — the other identity model documented for RHCL 1.4, token-based rather than certificate-based.
- [[kuadrant-grpcroute-policy-attachment]] — alternative route type for the HTTPRoute step.
- [[installing-connectivity-link]] — Istio-as-controller prerequisite.
