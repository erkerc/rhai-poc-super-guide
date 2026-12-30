---
type: error
products: [rhoai, rhcl, ocp]
versions: [rhoai-3.5, rhcl-1.3, rhcl-1.4, rhcl-1.5]
sources:
  - raw/rhoai/3.5/release-notes.md#L1450-1460
  - raw/rhcl/1.4/release-notes.md#L36-39
  - raw/rhcl/1.4/release-notes.md#L73-77
  - raw/rhcl/1.4/release-notes.md#L133-155
  - https://docs.redhat.com/en/documentation/red_hat_connectivity_link/1.4/html/release_notes/rhcl-release-notes (redhat-docs MCP, fetched 2026-12-09)
  - https://docs.redhat.com/en/documentation/red_hat_connectivity_link/1.5/html-single/install_connectivity_link/index#rhcl-install-disconnected (rhokp MCP, fetched 2026-12-09)
  - cluster:demo-route-10.apps.example.com/openshift-ingress/EnvoyFilter/kuadrant-openshift-ai-inference (observed 2026-12-09)
verified: 2026-12-09
confidence: documented
---

# Envoy Wasm `Plugin configured to fail closed failed to load` on inference gateway

## Symptom

An OpenShift AI / RHCL inference gateway Envoy pod (`openshift-ai-inference-*` or `maas-default-gateway-*` in `openshift-ingress`) logs repeated `critical` errors across worker threads (often many threads, e.g. `thread=19`, `thread=20`, `thread=21`, `thread=22`):

```text
critical  envoy wasm external/envoy/source/extensions/common/wasm/wasm.cc:465  Plugin configured to fail closed failed to load  thread=21
```

Because Kuadrant configures `kuadrant-wasm-shim` to fail closed (not `FAIL_OPEN`), gateway routes protected by `AuthPolicy`, `RateLimitPolicy`, or `TokenRateLimitPolicy` return HTTP `500`/`503` or the gateway proxy enters restart/OOM loops until the Wasm plugin loads cleanly.

## Components involved

- [[red-hat-connectivity-link]] / [[kuadrant-cr]] (`kuadrant-operator`, which injects `kuadrant-wasm-shim` via `EnvoyFilter` in RHCL 1.4+ or `WasmPlugin` in RHCL 1.3)
- [[kuadrant-authpolicy]], [[kuadrant-ratelimitpolicy]], [[kuadrant-tokenratelimitpolicy]]
- [[maas-gateway-patterns]] (`openshift-ai-inference` / `maas-default-gateway` Envoy pods in `openshift-ingress`)
- [[rhcl-1.4-release-notes]]

## How Kuadrant loads `kuadrant-wasm-shim` (RHCL 1.3 vs 1.4+)

- **RHCL 1.4+ / 1.5** (observed on RHOAI 3.5.2, `EnvoyFilter/kuadrant-openshift-ai-inference` in `openshift-ingress`): Kuadrant migrated from `WasmPlugin` to an `EnvoyFilter` (`kuadrant-<gateway-name>`, label `kuadrant.io/wasm=true`) that fetches `plugin.wasm` over HTTP from the in-cluster operator endpoint:
  `http://kuadrant-operator-wasm.<rhcl-operator-ns>.svc.cluster.local:8082/plugin.wasm` (`timeout: 10s`, `sha256` verified, `runtime: envoy.wasm.runtime.v8`, `failure_policy: FAIL_RELOAD`).
- **RHCL 1.3 (or orphaned `WasmPlugin` after upgrading to 1.4+):** Istio's `WasmPlugin` CR pulls the `wasm-shim` OCI image from a container registry via `istio-agent` (requiring registry reachability, mirrors, CA trust, and `imagePullSecret` in disconnected environments). Per RHCL 1.4 release notes, existing `WasmPlugin` CRs can remain as orphans after upgrade.

## Diagnostic commands (in order)

Run these against the affected inference gateway pod (`GW_POD` in `openshift-ingress`):

```bash
# 1. Read the lines IMMEDIATELY BEFORE "failed to load" — these reveal the exact cause
oc logs -n openshift-ingress <GW_POD> -c istio-proxy --tail=200 \
  | grep -B 5 -E "failed to load|wasm|remote|fetch|on_configure|out of memory|v8"

# 2. Check pod memory limits, restarts, and OOMKilled history (also note thread count = node vCPUs)
oc describe pod -n openshift-ingress <GW_POD> | grep -E "Limits:|Requests:|State:|Last State:|Reason:|Restart Count:"
oc adm top pod -n openshift-ingress <GW_POD>

# 3. Check RHCL version, kuadrant-operator health, and the :8082 wasm HTTP service
oc get csv -A | grep -iE "rhcl|kuadrant"
oc get pods,svc,endpoints -A | grep -i kuadrant-operator

# 4. Inspect injected EnvoyFilters and check for orphaned WasmPlugins
oc get envoyfilter -n openshift-ingress -l kuadrant.io/wasm=true -o yaml
oc get wasmplugin -A

# 5. Test in-cluster reachability from the gateway pod to kuadrant-operator-wasm:8082 (RHCL 1.4+)
WASM_URI=$(oc get envoyfilter -n openshift-ingress -l kuadrant.io/wasm=true \
  -o jsonpath='{.items[0].spec.configPatches[0].patch.value.typed_config.value.config.vm_config.code.remote.http_uri.uri}')
echo "WASM_URI=$WASM_URI"
oc get networkpolicy -n openshift-ingress
```

## Known causes, how to tell them apart, and fixes

### 1. Gateway pod memory exhaustion on high-vCPU nodes (RHOAIENG-76586)

- **How to recognize:** High worker thread IDs in the log (`thread=19`, `thread=20`, `thread=22`, etc., because Envoy defaults to 1 worker thread per node CPU core and each worker instantiates a V8 Wasm VM), V8 allocation/compilation errors right above `wasm.cc:465`, memory near `1Gi`, or `Last State: Terminated (OOMKilled)`.
- **Why:** RHCL 1.4+ `wasm-shim` V8 compilation requires more memory than the default `1Gi` gateway pod limit (documented in RHOAI 3.5 release notes, `RHOAIENG-76586`).
- **Fix:** Increase the gateway `istio-proxy` memory limit to `2Gi` (or `4Gi` on 32+ core nodes) — and optionally cap Envoy worker `concurrency` if running on very large nodes — via a `ConfigMap` referenced by `Gateway.spec.infrastructure.parametersRef`:

```bash
oc apply -f - <<'EOF'
apiVersion: v1
kind: ConfigMap
metadata:
  name: <gateway-name>-proxy-config
  namespace: openshift-ingress
data:
  deployment: |
    spec:
      template:
        spec:
          containers:
          - name: istio-proxy
            resources:
              limits:
                memory: 2Gi
EOF

oc patch gateway <gateway-name> -n openshift-ingress --type=merge \
  -p '{"spec":{"infrastructure":{"parametersRef":{"group":"","kind":"ConfigMap","name":"<gateway-name>-proxy-config"}}}}'
```

(raw/rhoai/3.5/release-notes.md#L1450-1460)

### 2. Cannot fetch `plugin.wasm` from `kuadrant-operator-wasm:8082` (RHCL 1.4+) — `remote_async_datasource.h:52`

- **How to recognize:** Preceding log lines show:
  ```text
  warning  envoy wasm   ... Wasm remote code fetch is unstable and may cause a crash
  warning  envoy config ... remote_async_datasource.h:52  Retry limit exceeded for fetching data from remote data source.
  critical envoy wasm   ... wasm.cc:615  Plugin kuadrant-wasm-shim failed to load
  critical envoy wasm   ... wasm.cc:465  Plugin configured to fail closed failed to load
  ```
- **Tell the sub-causes apart by elapsed time between `wasm.cc:317` and `remote_async_datasource.h:52`:**
  - **Fails in ~1–5 ms (sub-10ms, no timeout):** Not a silent firewall/NetworkPolicy drop. Almost always one of:
    1. **Initial xDS CDS/LDS race** when Kuadrant first creates `EnvoyFilter/kuadrant-<gateway>`: the same `EnvoyFilter` adds both the `HTTP_FILTER` and the `STRICT_DNS` `CLUSTER` (`kuadrant-operator-wasm`). If LDS activates the Wasm filter before CDS resolves `kuadrant-operator-wasm.openshift-operators.svc.cluster.local`, Envoy fails immediately (`no_cluster` / `no_healthy_upstream`). Check `pilot-agent request GET /clusters | grep kuadrant-operator-wasm`; if the cluster is now present and `/plugin.wasm` is reachable, `oc rollout restart deployment/<gateway>-openshift-default -n openshift-ingress` resolves it cleanly.
    2. **Cluster `kuadrant-operator-wasm` missing from Envoy CDS** (e.g., `EnvoyFilter` `CLUSTER` patch didn't match or `Sidecar` / `istio.io/rev` mismatch).
    3. **Fast HTTP/TCP rejection or `sha256` mismatch** from `kuadrant-operator-wasm:8082/plugin.wasm` (TCP `RST`, HTTP `404`/`500`, or `sha256` in `EnvoyFilter` doesn't match the served binary).
  - **Fails after `1s`–`10s` (`connect_timeout` / `http_uri.timeout`):**
    1. `kuadrant-operator` pod is CrashLooping / `OOMKilled` (`CONNLINK-1567` in RHCL < 1.4.3).
    2. A `NetworkPolicy` in `openshift-ingress` or the RHCL operator namespace (`openshift-operators` / `rh-connectivity-link` / `kuadrant-system`) silently drops TCP `8082`.
- **Diagnostic commands:**
  ```bash
  GW_POD=$(oc get pod -n openshift-ingress -l gateway.networking.k8s.io/gateway-name=<gateway> -o jsonpath='{.items[0].metadata.name}')
  # Check if Envoy CDS has kuadrant-operator-wasm and its health/stats
  oc exec -n openshift-ingress "$GW_POD" -c istio-proxy -- \
    pilot-agent request GET /clusters | grep -E "kuadrant-operator-wasm"
  # Verify /plugin.wasm HTTP status and sha256 match
  oc exec -n openshift-ingress "$GW_POD" -c istio-proxy -- \
    curl -sS -o /tmp/plugin.wasm -w "HTTP %{http_code} bytes=%{size_download}\n" \
    http://kuadrant-operator-wasm.openshift-operators.svc.cluster.local:8082/plugin.wasm
  oc exec -n openshift-ingress "$GW_POD" -c istio-proxy -- sha256sum /tmp/plugin.wasm
  oc get envoyfilter kuadrant-<gateway> -n openshift-ingress \
    -o jsonpath='{.spec.configPatches[0].patch.value.typed_config.value.config.vm_config.code.remote.sha256}{"\n"}'
  ```

### 3. Invalid `AuthPolicy` / `RateLimitPolicy` / `TokenRateLimitPolicy` config (`on_configure` failure)

- **How to recognize:** Preceding log lines show `kuadrant_wasm_shim` / `on_configure` / Rust panic / CEL parse error / JSON deserialization error right before `wasm.cc:465`.
- **Why:** `kuadrant-wasm-shim` parses the `configuration` JSON embedded in `EnvoyFilter/kuadrant-<gateway>` at startup/reload. If an attached policy generated an invalid CEL expression or config block, `on_configure()` returns `false` on every worker thread and Envoy fails closed.
- **Fix:** Inspect `oc get authpolicy,ratelimitpolicy,tokenratelimitpolicy -A` for `Accepted=False` or recently modified CEL predicates, fix the offending policy, and confirm `EnvoyFilter/kuadrant-<gateway>` reconciles cleanly.

### 4. Orphaned `WasmPlugin` CR or disconnected OCI image pull failure (RHCL 1.3 or 1.3 → 1.4 upgrade)

- **How to recognize:** Preceding log lines show `Failed to pull Wasm module`, `oci://`, `x509: certificate signed by unknown authority`, `unauthorized`, or `dial tcp ... i/o timeout`, AND `oc get wasmplugin -A` returns a `WasmPlugin` CR.
- **Why:**
  - After upgrading RHCL 1.3 → 1.4+, orphaned `WasmPlugin` CRs can remain alongside the new `EnvoyFilter` (RHCL 1.4 release notes).
  - On RHCL 1.3 in disconnected/air-gapped or private-registry clusters, `istio-agent` pulls the OCI `wasm-shim` image directly and fails if the mirror (`IDMS`), pull secret, or private registry CA is missing.
- **Fix:**
  - If on RHCL 1.4+: delete the orphaned `WasmPlugin` CR (`oc delete wasmplugin <name> -n <ns>`) so only the RHCL 1.4+ `EnvoyFilter` manages `kuadrant-wasm-shim`.
  - If still on RHCL 1.3: upgrade to RHCL `1.4.3+` / `1.5` (which serves `plugin.wasm` in-cluster from `kuadrant-operator-wasm:8082` and removes external OCI pulls at runtime), or configure mirror/CA/pull secret for the `wasm-shim` OCI image.

### 5. Deprecated RHCL 1.4.0 version

- **How to recognize:** `oc get csv -A | grep -i rhcl` shows `1.4.0`.
- **Fix:** Upgrade to RHCL `1.4.3+` (or `1.5`). RHCL 1.4.0 is explicitly deprecated due to gateway instability, memory pressure, and Wasm shim bugs. (raw/rhcl/1.4/release-notes.md#L36-39)

## Related

- [[rhcl-1.4-release-notes]] — `WasmPlugin` → `EnvoyFilter` migration, orphaned `WasmPlugin` note, RHCL 1.4.0 deprecation, and `CONNLINK-1567`.
- [[maas-http-500-errors]] — other gateway HTTP `500` signatures (including the 200ms `AUTH_SERVICE_TIMEOUT`).
- [[maas-disconnected-and-proxy-install]] — disconnected / enterprise proxy considerations for RHOAI + RHCL.
- [[triaging-a-maas-request-failure]] — end-to-end MaaS / gateway request triage flow.
