# GitOps

Installs OpenShift AI 3.6 and the PoC from Git. The full steps are in module G0 of the guide: run `make build` and open `site/guides/gitops-kustomize-runbook.html`.

```bash
./scripts/configure.sh --interactive     # choose operators, writes overlays/custom
./scripts/apply-idempotent.sh            # operators, OpenShift AI, settings
./scripts/verify-deps.sh                 # must end with 0 FAIL(s)
```

Then create the Secrets and apply the packages in `submodules/`. See [submodules/README.md](submodules/README.md).

The overlays install operators only. `poc-minimal` has the seven required ones, `poc-gpu-full` adds Node Feature Discovery, the GPU Operator and JobSet, and `custom` comes from `versions.env`.

## Operator channels

Versions seen on OpenShift 4.22.27 in December 2026.

| Operator Package | Catalog | InstallMode | Recommended Channel | Alternative Channels | Dependencies |
|---|---|---|---|---|---|
| `openshift-cert-manager-operator` | `redhat-operators` | AllNamespaces | `stable-v1` (v1.21.1) | `stable-v1.21`, `stable-v1.20`, `stable-v1.19` | None |
| `leader-worker-set` | `redhat-operators` | **OwnNamespace** | `stable-v1.1` (v1.1.1) | — | None |
| `cluster-observability-operator` | `redhat-operators` | AllNamespaces | `stable` (v1.5.8) | `fast` | None |
| `loki-operator` | **`redhat-operators`** | AllNamespaces | `stable-6.7` (v6.7.2) | `stable-6.6`, `stable-6.5` | S3 bucket (ODF/NooBaa) |
| `opentelemetry-product` | `redhat-operators` | AllNamespaces | `stable` (v0.158.0) | — | None |
| `rhcl-operator` | `redhat-operators` | AllNamespaces | `stable-1.5` (v1.5.3; 3.6 needs v1.5.1 or later) | `stable-1.4` (v1.4.4) | `cert-manager`, GatewayClass `openshift-default` |
| `rhods-operator` | `redhat-operators` | AllNamespaces | `stable-3.6` (3.6.0) | `stable-3.x` | `cert-manager`, `rhcl >= 1.5.1`, `lws`, `coo` |
| `nfd` *(optional)* | `redhat-operators` | **OwnNamespace** | `stable` (4.22.0) | — | None |
| `gpu-operator-certified` *(optional)* | `certified-operators` | **OwnNamespace** | `v26.7` (v26.7.3) | `v26.3`, `v25.10`, `v25.3`, `stable` | **`nfd`** + `NodeFeatureDiscovery` CR |
| `job-set` *(optional)* | `redhat-operators` | **OwnNamespace** | `stable-v1.0` (v1.0.1) | — | Required for RHOAI `trainer: Managed` (v2.3) |
| `kueue-operator` *(optional)* | `redhat-operators` | AllNamespaces | `stable-v1.5` (v1.5.1) | `stable-v1.4`, `stable-v1.3` | `cert-manager` (RHBoK 1.4+ for Trainer v2.3) |
| `servicemeshoperator3` *(optional)* | `redhat-operators` | AllNamespaces | `stable-3.5` (v3.5.2) | `stable-3.4`, `stable` | Optional on OCP 4.19+ |

## Good to know

- Connectivity Link must be 1.5.1 or later. 1.5.0 cuts long streams with OpenShift AI 3.6.
- For OpenShift AI, `stable` is still version 2.25. Use `stable-3.6`.
- `loki-operator` exists in two catalogs. All files use `redhat-operators`.
- `leader-worker-set`, `job-set`, `nfd` and `gpu-operator-certified` need an operator group with their own namespace as the target.
- If Connectivity Link starts before the GatewayClass exists, its policies stay inactive. The script restarts it once.
- Apply `05-mlflow` before `06-evalhub`.
- To change a dashboard setting, put the fields in a file, set `DASHBOARD_CONFIG_OVERRIDE` in `versions.env` and run the script again.
- Upgrading from 3.5? Run `rhai-cli lint --target-version 3.6.0` first. The DataScienceCluster changes to v3.
