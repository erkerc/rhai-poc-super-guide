---
type: procedure
products: [rhcl, ocp]
versions: [rhcl-1.4, ocp-4.19, ocp-4.22]
sources:
  - raw/rhcl/1.4/install-connectivity-link.md#L29-421
  - raw/rhcl/1.4/install-connectivity-link.md#L423-590
verified: 2026-10-01
confidence: documented
---

# Installing Connectivity Link

This is the RHCL **operator** install — the step that must happen before
[[installing-the-mcp-gateway]] or any [[kuadrant-cr]]-dependent policy work.
[[kuadrant-cr]] and the existing MCP-gateway procedures assumed this was
already done; this page fills that gap. (raw/rhcl/1.4/install-connectivity-link.md#L29-39)

Important version note carried through every RHCL 1.4 doc: **install or
upgrade to 1.4.1 or later** — 1.4.0 is deprecated and can show authentication
failures, API key errors, gateway instability or gateway pod memory pressure.
See [[rhcl-1.4-release-notes]] and
[[troubleshooting-mcp-gateway-registration]]. (raw/rhcl/1.4/install-connectivity-link.md#L34-39)

## Preconditions

- OCP 4.18+ (see [[red-hat-connectivity-link]] for the full version matrix).
- On OCP 4.19+: a `GatewayClass` named `openshift-default` with
  `controllerName: openshift.io/gateway-controller/v1`, if you want to use
  the built-in Ingress Operator Gateway API support instead of Service Mesh.
- cert-manager Operator for Red Hat OpenShift 1.19, if you plan to use
  `TLSPolicy`.
- Optional, decide up front: a cloud or on-prem DNS provider for
  `DNSPolicy`, and a Redis-compatible datastore for multicluster
  `RateLimitPolicy` counters.

(raw/rhcl/1.4/install-connectivity-link.md#L44-90)

## Install via the web console

1. **Ecosystem → Software Catalog**, search "Connectivity", click the
   **Red Hat Connectivity Link** operator, **Install**.
2. Subscription settings: Update Channel **stable**, Version **1.4.1** (or
   later), Installation mode **All namespaces**, Installed namespace e.g.
   `kuadrant-system` (create it if it doesn't exist), Approval Strategy
   Automatic or Manual.
3. **Ecosystem → Installed Operators → Red Hat Connectivity Link → Kuadrant
   tab → Create Kuadrant** to create the [[kuadrant-cr]] instance.

**Verification.** Installed Operators should also show **Authorino
Operator**, **DNS Operator**, **Limitador Operator**.

(raw/rhcl/1.4/install-connectivity-link.md#L199-219)

## Install via CLI (default Ingress Operator as Gateway controller)

```bash
oc create ns <kuadrant_system>
```
```yaml
apiVersion: operators.coreos.com/v1alpha1
kind: Subscription
metadata:
  name: rhcl-operator
  namespace: <kuadrant_system>
spec:
  channel: stable
  installPlanApproval: Automatic
  name: rhcl-operator
  source: redhat-operators
  sourceNamespace: openshift-marketplace
---
apiVersion: operators.coreos.com/v1
kind: OperatorGroup
metadata:
  name: kuadrant
  namespace: <kuadrant_system>
spec:
  upgradeStrategy: Default
```
```bash
oc apply -f subscription.yaml
oc apply -f operatorgroup.yaml
oc wait --for=jsonpath={.status.installPlanRef.name} subscription rhcl-operator --timeout=10s
ip=$(oc get subscription rhcl-operator -o=jsonpath='{.status.installPlanRef.name}')
oc wait --for=condition=Installed installplan "${ip}" --timeout=60s
```
```yaml
apiVersion: kuadrant.io/v1beta1
kind: Kuadrant
metadata:
  name: kuadrant
  namespace: <kuadrant_system>
spec: {}
  # components:
  #   developerPortal:
  #     enabled: true   # optional, Red Hat Developer Hub plugin — see
  #                      # managing-apis-with-the-rhcl-web-console
```
```bash
oc apply -f kuadrant.yaml
oc wait kuadrant/kuadrant --for="condition=Ready=true" -n <kuadrant_system> --timeout=300s
oc get pods -n <kuadrant_system>
```
Expect `authorino-operator-controller-manager-*`,
`dns-operator-controller-manager-*`, `kuadrant-operator-controller-manager-*`,
`limitador-operator-controller-manager-*` all `2/2 Running`.

(raw/rhcl/1.4/install-connectivity-link.md#L240-258)

## Install via CLI with Istio as the Gateway controller

Same as above, but the `Subscription` adds an env var and the `Kuadrant` CR
has no `spec.components`:

```yaml
apiVersion: operators.coreos.com/v1alpha1
kind: Subscription
metadata:
  name: rhcl-operator
  namespace: kuadrant-system
spec:
  channel: stable
  installPlanApproval: Automatic
  name: rhcl-operator
  source: redhat-operators
  sourceNamespace: openshift-marketplace
  config:
    env:
      - name: ISTIO_GATEWAY_CONTROLLER_NAMES
        value: istio.io/gateway-controller
```

Prerequisite: OpenShift Service Mesh already installed and configured.
(raw/rhcl/1.4/install-connectivity-link.md#L262-285)

## Warning: do not remove `kuadrant.io/*` labels

Connectivity Link uses `kuadrant.io/*` labels to search and filter
resources on the cluster, on both install paths. Removing any label with
that prefix can degrade or break the installation. (raw/rhcl/1.4/install-connectivity-link.md#L189-233)

## DNS provider credentials (for `DNSPolicy`)

Each is a `Secret` in **the same namespace as the `Gateway` object**, typed
`kuadrant.io/<provider>`:

| Provider | Secret type | Key fields |
|---|---|---|
| AWS | `kuadrant.io/aws` | `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_REGION` |
| Google Cloud | `kuadrant.io/gcp` | `PROJECT_ID`, `GOOGLE` (service-account JSON, as a file) |
| Azure | `kuadrant.io/azure` | `azure.json` (file: `tenantId`, `subscriptionId`, `resourceGroup`, `aadClientId`, `aadClientSecret`) |

Azure additionally needs a dedicated service principal with **Reader** on
the DNS zone, **Contributor** on the DNS zone, and (for geo/weighted
routing) **Traffic Manager Contributor** + **DNS Zone Contributor** on the
resource group. (raw/rhcl/1.4/install-connectivity-link.md#L288-357)

## Redis for multicluster rate-limit counters

```bash
export REDIS_URL=rediss://user:xxxxxx@some-redis.com:10340   # rediss:// secure, redis:// standard
oc -n kuadrant-system create secret generic redis-config --from-literal=URL=$REDIS_URL
oc patch limitador limitador --type=merge -n kuadrant-system -p '
spec:
  storage:
    redis:
      configSecretRef:
        name: redis-config
'
```
Must be repeated on **each** cluster that needs shared counters.
(raw/rhcl/1.4/install-connectivity-link.md#L377-390)

## Enable the web console plugin

**Administrator perspective → Home → Overview → Status panel → Dynamic
Plugins → View all**, find `kuadrant-console-plugin` (listed Disabled),
enable it, wait for status **Loaded**, refresh the console. A new
**Connectivity Link** nav item appears. (raw/rhcl/1.4/install-connectivity-link.md#L395-418)
See [[managing-apis-with-the-rhcl-web-console]] for what you get from this.

## Disconnected install (Technology Preview)

1. **Mirror the catalog** with `oc-mirror --v2`, using an
   `ImageSetConfiguration` naming the `rhcl-operator`, `authorino-operator`,
   `limitador-operator`, `dns-operator` packages against the Red Hat
   Operator catalog matching your OCP version. On OCP 4.19+ with the Istio
   gateway controller, the underlying **Istio container images are a hard
   dependency not included in the RHCL catalog** — mirror them separately.
2. Apply the generated `IDMS`/`ITMS` and `CatalogSource` manifests, wait for
   `MachineConfigPool` to roll and the `CatalogSource` to go `Ready`.
3. Install exactly as the connected CLI path above, with `Subscription.spec.source`
   pointing at the mirrored `CatalogSource` name (`oc get catalogsource -n
   openshift-marketplace`).

(raw/rhcl/1.4/install-connectivity-link.md#L444-525)

### Disconnected troubleshooting

| Symptom | Cause | Check |
|---|---|---|
| `CatalogSource` `READY=False` | catalog image unreachable from mirror registry | `oc logs -n openshift-marketplace -l olm.catalogSource=<name>`; `oc image info <mirror>/redhat/redhat-operator-index:<ver>` |
| Only the RHCL `ClusterServiceVersion` appears, Authorino/Limitador/DNS missing | catalog missing digest refs or deps not declared | `oc get packagemanifest -n openshift-marketplace \| grep -E '(rhcl\|authorino\|limitador\|dns)-operator'`; check `InstallPlan` |
| Pods `ImagePullBackOff` | image not mirrored, or `ImageDigestMirrorSet` not applied | `oc get imagedigestmirrorset`; `oc image info <mirror>/rhcl-1/rhcl-operator@sha256:<digest>`; `oc describe pod` |

(raw/rhcl/1.4/install-connectivity-link.md#L528-578)

## Related

- [[red-hat-connectivity-link]] — product overview and the supported-config matrix this procedure's prerequisites come from.
- [[rhcl-1.4-release-notes]] — the 1.4.0 deprecation and z-stream fixes relevant to "which version do I install."
- [[kuadrant-cr]] — what the `Kuadrant` CR this procedure creates actually controls.
- [[installing-the-mcp-gateway]] — the next install step for MCP workloads, which assumes this page is done.
- [[mirroring-images-for-disconnected-install]] — the equivalent RHOAI-side procedure, same `oc-mirror` pattern.
