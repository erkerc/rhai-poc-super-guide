---
type: procedure
products: [rhoai, odh, ocp]
versions: [rhoai-3.5, rhoai-3.6, rhai-3.6, ocp-4.19]
sources:
  - raw/rhoai/3.6/ai-enterprise-components.md
  - raw/rhoai/3.6/maas-deployment.md
  - raw/maas/docs/content/install/maas-setup.md#L86-129
  - raw/maas/docs/content/install/platform-setup.md#L212-260
  - raw/maas/docs/samples/gateway-patterns/clusterip-route-reencrypt/gateway.yaml.md#L14-51
  - raw/maas/docs/samples/gateway-patterns/clusterip-route-reencrypt/gateway-options-configmap.yaml.md#L14-32
  - raw/maas/docs/samples/gateway-patterns/clusterip-route-reencrypt/openshift-route.yaml.md#L14-46
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L138-159
verified: 2026-09-13
confidence: documented    # except the listener-hostname section, which is tested
---

# MaaS gateway patterns

MaaS needs a Gateway API Gateway named `maas-default-gateway` in
`openshift-ingress`, and it needs it to exist **before** `modelsAsAService` goes
`Managed`. The operator attaches its auth and rate-limit policies to an existing
Gateway; with none, it has nothing to attach to and the failure surfaces much
later as unauthenticated traffic or missing routes.
(raw/maas/docs/content/install/maas-setup.md#L86-100)

Two patterns, and the choice is made by your infrastructure, not by preference.

## Which one

| | ClusterIP + Route | LoadBalancer |
|---|---|---|
| Where | on-premise, bare metal, disconnected | ROSA, OSD, cloud |
| External IP | none — the OpenShift Router fronts it | a cloud load balancer |
| TLS | Route terminates, re-encrypts to the Gateway | Gateway terminates |
| Certificate | service-ca mints it automatically | you supply one for the hostname |
| Template | `04-gateway-clusterip-route-template.yaml` | `05-gateway-loadbalancer-template.yaml` |

(raw/maas/docs/content/install/maas-setup.md#L86-99)

## ClusterIP + Route (re-encrypt)

Three objects plus a Route. The ConfigMap is the part that is easy to miss: the
Gateway's `infrastructure.parametersRef` points at it, and it is what tells the
Istio gateway controller to create a ClusterIP Service instead of a LoadBalancer
and to have service-ca populate the listener certificate.
(raw/maas/docs/samples/gateway-patterns/clusterip-route-reencrypt/gateway-options-configmap.yaml.md#L14-32)

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: gw-options
  namespace: openshift-ingress
data:
  service: |
    metadata:
      annotations:
        service.beta.openshift.io/serving-cert-secret-name: "maas-gw-service-tls"
    spec:
      type: ClusterIP
```

The Secret name in that annotation **must** match `certificateRefs` on the
Gateway listener. They are two independent strings that have to agree, and a
mismatch leaves the Gateway un-Programmed with no obvious message.
(raw/maas/docs/samples/gateway-patterns/clusterip-route-reencrypt/gateway.yaml.md#L14-51)

The Route's backend Service is named `<gateway-name>-<gatewayclass-name>` — for
the defaults, `maas-default-gateway-openshift-default`. Confirm rather than
assume:

```bash
oc get svc -n openshift-ingress | grep maas-default-gateway
```

`destinationCACertificate` on the Route is not optional on bare metal or
disconnected clusters. The router there does not implicitly trust service-ca, and
without the bundle the re-encrypt handshake fails in a way that reads as a
Gateway certificate problem rather than a Route one.
(raw/maas/docs/samples/gateway-patterns/clusterip-route-reencrypt/openshift-route.yaml.md#L30-46)

```bash
oc get cm signing-cabundle -n openshift-service-ca \
  -o jsonpath='{.data.ca-bundle\.crt}'
```

## The two required annotations

Both go on the Gateway, on either pattern.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L138-159)

`opendatahub.io/managed: "false"` — stops the ODH model controller from
overwriting MaaS-managed authorization policies. Without it, MaaS installs its
policies and something else removes them, intermittently.

`security.opendatahub.io/authorino-tls-bootstrap: "true"` — makes the MaaS
controller create the EnvoyFilter that puts TLS on the Envoy-to-Authorino hop.
Documented as interim, pending CONNLINK-528.
(raw/maas/docs/content/install/maas-setup.md#L119-127)

## No hostname on the listener — documented, and contradicted on a cluster

The upstream install guide says not to add `hostname` to a Gateway listener for
MaaS, because hostname-based routing causes TLS/SNI problems, and that this
applies to additional tenant gateways too.
(raw/maas/docs/content/install/maas-setup.md#L304-305)

**On the ClusterIP + Route pattern the opposite is required.** Observed on an
RHOAI 3.5.0 self-managed cluster, 2026-08-30 (`confidence: tested`, and it beats
the documented claim here): with no listener hostname and no LoadBalancer
address, `maas-api` can only resolve the tenant endpoint to the internal service
name, rejects it, and returns 500 from `GET /v1/tenants` — which the dashboard
shows as "error loading API Keys". Setting the listener hostname to the Route
host fixes it, and SNI still matches because the two strings are identical.

```bash
ROUTE_HOST=$(oc get route maas-gateway-route -n openshift-ingress -o jsonpath='{.spec.host}')
oc patch gateway maas-default-gateway -n openshift-ingress --type=json \
  -p "[{\"op\":\"add\",\"path\":\"/spec/listeners/0/hostname\",\"value\":\"${ROUTE_HOST}\"}]"
```

Safe only while the controller-generated HTTPRoutes carry no hostnames of their
own — a route with no hostname attaches to any listener hostname. Check first
with `oc get httproute -A -o jsonpath='{range .items[*]}{.spec.hostnames}{"\n"}{end}'`.

The documented warning stands for the **LoadBalancer** pattern, where the
Gateway Service address supplies the hostname and a listener filter adds nothing
but SNI risk. Full reasoning and the code path in [[maas-http-500-errors]].

## Namespace access is by label, not by name

The listener's `allowedRoutes` selects namespaces on
`maas.opendatahub.io/gateway-access: "true"`. A model namespace without that
label cannot attach an HTTPRoute, and the symptom is a 404 through the gateway
while the model, the ModelRef and the policies all report healthy.

```bash
oc label namespace llm maas.opendatahub.io/gateway-access=true
```

## Verification

```bash
oc get gatewayclass openshift-default
oc wait --for=condition=Programmed gateway/maas-default-gateway \
  -n openshift-ingress --timeout=120s
oc get route maas-gateway-route -n openshift-ingress   # ClusterIP pattern only
```

Expected: GatewayClass `ACCEPTED True`; the Gateway condition met; the Route
showing `reencrypt` termination.
(raw/maas/docs/content/install/maas-setup.md#L100-118)

## Failure

### Gateway replica count grows to the HPA ceiling

**Observed, `confidence: tested`, 2026-10-27, RHOAI 3.6.0-ea.2 / RHCL
1.5.0, a lab cluster:** `maas-default-gateway-openshift-default` had ten
replicas. Its Gateway-owned HPA had min=2/max=10, CPU utilization target=80%,
and measured 437m CPU against a 100m container request (437%). The HPA
reported `ScalingLimited=True`, reason `TooManyReplicas`. The Gateway
referenced `ConfigMap/maas-gateway-options` in `openshift-ingress` through
`spec.infrastructure.parametersRef`; that ConfigMap only overrode deployment
resources. Source: live `oc get gateway,hpa,deployment,configmap` results.

The documented customization is a string at
`data.horizontalPodAutoscaler` in the referenced ConfigMap, containing
`spec.minReplicas` and `spec.maxReplicas`. Setting both to 1 proposes a
one-replica bound. This override was **not applied or runtime-tested** in this
query. Source: https://istio.io/latest/docs/tasks/traffic-management/ingress/gateway-api/#automated-deployment

See [[triaging-a-maas-request-failure]] when investigating the gateway's
traffic and policy behavior alongside its resource usage.

A GatewayClass stuck at `Accepted: Unknown` is almost always an OSSM conflict —
see [[gatewayclass-stuck-waiting-for-controller]].

## See also

- [[maas-http-500-errors]]
- [[triaging-a-maas-request-failure]]
- [[enabling-maas-on-rhoai]]
- [[gatewayclass-stuck-waiting-for-controller]]
- [[models-as-a-service]]


## Red Hat AI Enterprise and MaaS in 3.6

The [AI Enterprise 3.6 component guide](https://docs.redhat.com/en/documentation/red_hat_ai_enterprise/3.6/discover-red_hat_ai_enterprise_components) lists Red Hat AI Gateway (formerly Red Hat Connectivity Link) as part of the bundle. Models-as-a-Service uses the gateway for authentication, authorization, rate limits and usage metering.

The [3.6 MaaS deployment guide](https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/configure-assembly_prerequisites_mass) still uses the Connectivity Link Operator name. It specifies version 1.5.1 or later, a ready Kuadrant resource, and llm-d with authentication enabled for LLM Inference Service. The standalone vLLM runtime option for MaaS is Technology Preview. This designation applies specifically to that integration.

Documentation review on 2026-12-21 via redhat-docs MCP. The 3.5 procedure above was not retested against 3.6. See [[maas-subscriptions-and-access-control]] for policy configuration.
