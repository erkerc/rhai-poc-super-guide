---
type: error
products: [rhoai]
versions: [rhoai-3.5]
sources:
  - raw/rhoai/3.5/working-with-ogx.md#L131-160
  - raw/rhoai/3.5/working-with-ogx.md#L1845-1895
  - raw/rhoai/3.5/working-with-ogx.md#L306-308
  - raw/rhoai/3.5/working-with-ogx.md#L741-745
  - raw/rhoai/3.5/working-with-ogx.md#L1896-1900
verified: 2026-08-31
confidence: documented
---

# OGX does not start after setting `ogx: Managed`

Symptom: `spec.components.ogx.managementState: Managed` was applied to the
`DataScienceCluster`, the DSC saves cleanly, but no OGX server appears — no
route, no reachable API, and often no obviously failing pod. Related:
[[ogx-server]], [[configuring-ca-bundle-for-ogx-server]],
[[rhoai-3.5-changes-from-3.4]].

## Cause 1 — the DSC flag only starts the *Operator*, not a server

This is the usual one, and it is not a fault. Activating the component
deploys the OGX Operator only. The documented verification for that step is a
pod labelled `name=ogx-k8s-operator` in `redhat-ods-applications` reaching
`Running` — nothing more.
(raw/rhoai/3.5/working-with-ogx.md#L1896-1900)

A server exists only when **you** create an `OGXServer` CR; deploying one is a
separate chapter of the guide.
(raw/rhoai/3.5/working-with-ogx.md#L1902+)

```bash
oc get pods -n redhat-ods-applications -l name=ogx-k8s-operator
oc get crd ogxservers.ogx.io
oc get ogxserver -A
```

Operator `Running` + `ogxserver` list empty = working as designed. Create the
CR:

```yaml
apiVersion: ogx.io/v1beta1
kind: OGXServer
metadata:
  name: my-server
spec:
  distribution:
    name: rh-dev
  workload:
    replicas: 1
  storage:
    size: "20Gi"
```
(raw/rhoai/3.5/working-with-ogx.md#L147-150)

## Cause 2 — the old Llama Stack operator was never removed

OGX is the rename of Llama Stack. The migration is explicit: set
`lls` to `Removed` *and* `ogx` to `Managed`, then create new `OGXServer` CRs.
Leaving `lls: Managed` alongside `ogx: Managed` is not the documented path.
`LlamaStackDistribution` CRs do not become `OGXServer` CRs on their own.
(raw/rhoai/3.5/working-with-ogx.md#L131-152)

```bash
oc get datasciencecluster default-dsc \
  -o jsonpath='{.spec.components.lls}{"\n"}{.spec.components.ogx}{"\n"}'
oc get llamastackdistribution -A
```

To keep the old data and endpoints, adopt them on the new CR with the
`ogx.io/adopt-storage: "<old-llsd-name>"` and
`ogx.io/adopt-networking: "<old-llsd-name>"` annotations rather than deleting
first. (raw/rhoai/3.5/working-with-ogx.md#L153-160)

## Cause 3 — the server pod starts and exits on TLS

TLS is required by default. The server refuses to start unless `tls_certfile`
and `tls_keyfile` are configured or `--insecure` is passed, exiting with:

```plaintext
TLS required: set tls_certfile/tls_keyfile in server config or pass --insecure to disable
```

Only FIPS 140-3 approved cipher suites are permitted when TLS is on, and a
non-approved cipher is a hard error. Minimum TLS 1.2; 1.0/1.1 unsupported.
(raw/rhoai/3.5/working-with-ogx.md#L306-308)

## Cause 4 — referenced Secrets are not discoverable

Every secret referenced by `SecretKeyRef` in the `OGXServer` CR must live in
the **same namespace** as the `OGXServer` **and** carry the label
`ogx.io/watch: "true"`, or the operator will not cache or inject it.
A missing label looks like a missing credential, not a missing label.
(raw/rhoai/3.5/working-with-ogx.md#L741-745, #L789)

## Cause 5 — unmet activation prerequisites

The documented prerequisites for activating the component include OpenShift
4.19+, GPU-capable instance types, NFD Operator + `NodeFeatureDiscovery`
instance, and the NVIDIA GPU Operator + a default `ClusterPolicy`. CPU-only is
called out as fully supported on IBM Power (`ppc64le`) only.
(raw/rhoai/3.5/working-with-ogx.md#L1858-1872)

Note also that OGX needs PostgreSQL, in-cluster or external — you provision and
manage it. (raw/rhoai/3.5/working-with-ogx.md#L1902+)

## Diagnostic order

```bash
# 1. did the DSC actually take the field, and is the component reconciling?
oc get datasciencecluster default-dsc -o jsonpath='{.status.conditions}' | jq
# 2. is the operator up?
oc get pods -n redhat-ods-applications -l name=ogx-k8s-operator
# 3. is there a server at all?
oc get ogxserver -A
# 4. if there is, what does it say?
oc get ogxserver <name> -n <ns> -o jsonpath='{.status.phase}{"\n"}'
oc get ogxserver <name> -n <ns> -o jsonpath='{.status.conditions}' | jq
# 5. only then look at pod logs
oc logs -n <ns> -l app=ogx --tail=100
```
(status fields per raw/rhoai/3.5/working-with-ogx.md#L151)

## When the server exists but is unhealthy

Everything above is about a server that never appeared. Once an `OGXServer`
exists and reports a phase, the failures move to configuration and
connectivity — see [[ogx-server-runtime-errors]].
