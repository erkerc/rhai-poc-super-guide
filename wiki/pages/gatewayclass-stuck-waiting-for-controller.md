---
type: error
products: [rhoai, odh, ocp]
versions: [ocp-4.19, ocp-4.20, ocp-4.21]
sources:
  - raw/maas/docs/content/install/platform-setup.md#L212-260
  - raw/maas/docs/content/install/troubleshooting.md#L114-152
verified: 2026-08-26
confidence: documented
---

# GatewayClass stuck `Accepted: Unknown` ("Waiting for controller")

## Symptom

```
$ oc get gatewayclass openshift-default
NAME                CONTROLLER                           ACCEPTED   AGE
openshift-default   openshift.io/gateway-controller/v1   Unknown    14m
```

The condition message reads *Waiting for controller*. All Gateway API traffic is
dead, including `maas-default-gateway`, so every MaaS symptom downstream —
`maas-api` unreachable, models 503, the dashboard's MaaS area empty — traces back
here. Fix this first; nothing downstream is diagnosable while it holds.

`clusteroperator/ingress` may additionally report `GatewayAPIOSSMConflict`.

## Which components can produce it

- the `openshift-ingress` ClusterOperator, which owns Gateway API on OpenShift
- an OpenShift Service Mesh subscription, v2 or v3
- OLM, which can pull an unwanted OSSM upgrade into an unrelated InstallPlan

## Affected versions

The ingress operator is migrating from OLM to the Sail Library for OSSM
management. Only the OLM path conflicts.
(raw/maas/docs/content/install/platform-setup.md#L218-231)

| OCP | OSSM managed via | Conflicts? |
|---|---|---|
| 4.19 | OLM | yes |
| 4.20 | OLM | yes |
| 4.21 before 4.21.22 | OLM | yes |
| 4.21.22+ | Sail Library | no |
| 4.22+ | Sail Library | no |

## Diagnosis

```bash
# 1. Confirm the GatewayClass state
oc get gatewayclass openshift-default -o jsonpath='{.status.conditions}' | jq

# 2. Look for a conflicting Service Mesh subscription
oc get subscription -A \
  -o custom-columns='NAMESPACE:.metadata.namespace,NAME:.metadata.name' \
  | grep -i servicemesh

# 3. Check the ingress ClusterOperator for the conflict condition
oc get clusteroperator ingress -o jsonpath='{.status.conditions}' | jq \
  '.[] | select(.type|test("OSSM|Degraded"))'
```

(raw/maas/docs/content/install/troubleshooting.md#L114-152)

## Causes and how to tell them apart

**An OSSM v2 subscription exists** (`servicemeshoperator`). v2 and v3 cannot
coexist, so the ingress operator cannot install v3 at all. Step 2 shows
`servicemeshoperator`, and the ingress ClusterOperator reports
`GatewayAPIOSSMConflict`.
(raw/maas/docs/content/install/platform-setup.md#L233-237)

**OSSM v3 was installed manually** (`servicemeshoperator3`, typically from the
OperatorHub stable channel). This pins a version that may differ from what the
ingress operator expects, preventing it from managing the OSSM lifecycle. Step 2
shows `servicemeshoperator3`; the ClusterOperator may not report a conflict
condition, which is what makes this variant harder to spot.
(raw/maas/docs/content/install/platform-setup.md#L238-241)

**Neither subscription is present but the problem recurs after a fix.** Any
operator installed into `openshift-operators` can pull an OSSM upgrade into its
InstallPlan — an OLM v0 limitation — re-breaking the gateway after the
conflicting subscription was removed.
(raw/maas/docs/content/install/platform-setup.md#L243-252)

## Fix

Delete the conflicting Subscription and its CSV. The `openshift-ingress`
operator then installs OSSM at the correct pinned version by itself.
(raw/maas/docs/content/install/troubleshooting.md#L131-152)

```bash
oc delete subscription <operator-name> -n <namespace>
oc delete csv -n <namespace> -l operators.coreos.com/<operator-name>.<namespace>

oc wait --for=condition=Available clusteroperator/ingress --timeout=300s
oc get gatewayclass openshift-default -w
```

**Do not approve the upgrade InstallPlan that appears afterwards.** That is the
OLM v0 behaviour above trying to re-break it.
(raw/maas/docs/content/install/platform-setup.md#L243-252)

## Prevention

Do not install OpenShift Service Mesh manually on an affected version. The MaaS
platform-setup procedure creates only the `GatewayClass`; the ingress operator
supplies the controller.
(raw/maas/docs/content/install/platform-setup.md#L212-217)

Where change control allows it, `INSTALL_PLAN_APPROVAL=Manual` on operators
installed into `openshift-operators` turns the silent re-break into a decision
someone has to make.

## See also

- [[maas-gateway-patterns]]
- [[enabling-maas-on-rhoai]]
- [[models-as-a-service]]
