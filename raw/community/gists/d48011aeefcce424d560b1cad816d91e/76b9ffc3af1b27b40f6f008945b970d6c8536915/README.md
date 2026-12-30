---
source: community-gist
kind: repo
ref: 76b9ffc3af1b27b40f6f008945b970d6c8536915
fetched: 2026-10-22
url: https://gist.github.com/bartoszmajsak/d48011aeefcce424d560b1cad816d91e/76b9ffc3af1b27b40f6f008945b970d6c8536915
---

# MaaS / Kuadrant / Istio EPP ordering workaround

Moves the native `envoy.filters.http.ext_proc` (EPP) immediately after
`envoy.filters.http.ext_proc.ipp` using a separate gateway-scoped EnvoyFilter.
It copies the live EPP filter configuration and leaves per-route overrides intact.

Relevant request order:

```text
Original: EPP -> ipp-pre -> Kuadrant authentication/token rate limiting -> ipp -> router
Fixed:    ipp-pre -> Kuadrant authentication/token rate limiting -> ipp -> EPP -> router
```

In the reproducer, original ordering bypassed EPP. Moving only `ipp-pre`
engaged EPP but exposed empty HTTP 200 bodies and incomplete SSE with token
rate limiting enabled. That's an Envoy bug in chained ext_proc processing,
fixed by [envoyproxy/envoy#45355](https://github.com/envoyproxy/envoy/pull/45355)
(Envoy 1.37.6, 1.38.4 and 1.39.1; Istio proxyv2 1.29.8). OSSM 1.26.8 doesn't
have the fix. The final order above passed routing, body, SSE, authentication,
token-accounting, and quota checks on Istio 1.29.2 / Kuadrant 1.5.3.
Compatibility with other releases needs validation.

## Permanent fix

[opendatahub-io/models-as-a-service#1534](https://github.com/opendatahub-io/models-as-a-service/pull/1534)
makes maas-controller render this order itself. It's merged to `main`, and the
RHOAI 3.5 backport is in progress.

You can upgrade with the overlay still applied - it runs after the MaaS
EnvoyFilter and replaces the controller's copy of the EPP, so there's still
exactly one. Once upgraded, remove it:

```bash
bash reorder-epp.sh revert
```

## Usage

Requires Bash, jq, and `oc` or `kubectl`. Uses your current context and honors
`KUBECONFIG`. Set the namespace explicitly for your gateway:

```bash
export GATEWAY_NAMESPACE=openshift-ingress
export GATEWAY_NAME=maas-default-gateway
bash reorder-epp.sh status
bash reorder-epp.sh render > epp-order.json   # inspect without applying
bash reorder-epp.sh apply                    # apply and wait for order
bash reorder-epp.sh revert                   # delete only this overlay
bash reorder-epp.sh status                   # inspect after convergence
```

Inspect a saved full Envoy dump without cluster access:

```bash
DUMP_FILE=~/Downloads/dump.txt bash reorder-epp.sh status
```

Optional environment variables: `KUBECTL` (executable path), `CONTEXT`,
`MAAS_EF_NAME` (default `payload-processing`), `EF_NAME` (default
`maas-epp-after-ipp-workaround`). The patch priority is the MaaS EnvoyFilter's
priority plus 10. It affects the whole selected gateway. The script checks all
Ready gateway replicas and refuses inconsistent EPP configurations or missing
anchors. A correct filter order alone does not prove successful inference;
verify responses and EPP-selected upstreams on the target cluster.

Revert removes this script's overlay; other installed ordering patches remain
in effect. Apply failures leave the overlay available for inspection/revert.

