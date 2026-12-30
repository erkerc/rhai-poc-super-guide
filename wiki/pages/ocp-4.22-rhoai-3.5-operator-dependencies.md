---
type: concept
products: [rhoai, ocp, rhcl, gpu-operator]
versions: [rhoai-3.5, ocp-4.22, rhcl-1.5]
sources:
  - raw/rhoai/3.5/installing-and-uninstalling-openshift-ai-self-managed.md#L138-225
  - rhokp://documentation/en-us/red_hat_openshift_ai_self-managed/3.5/html-single/release_notes/index_chunk_21 (fetched 2026-12-07)
  - rhokp://documentation/en-us/red_hat_openshift_ai_self-managed/3.5/html-single/installing_and_uninstalling_openshift_ai_self-managed/index_chunk_5 (fetched 2026-12-07)
  - live OCP 4.22.22 OLM PackageManifest catalog (observed 2026-12-07)
verified: 2026-12-07
confidence: tested
---

# OpenShift 4.22 + RHOAI 3.5 Operator Channels, InstallModes & Dependency Matrix

Empirical operator catalog metadata and inter-operator installation traps verified directly on an OpenShift `4.22.22` cluster alongside Red Hat documentation and `rhokp` release notes. Use this alongside [[installing-the-rhoai-operator]], [[installing-connectivity-link]], [[enabling-nvidia-gpus]], and [[rhoai-operator-update-channels]].

## Verified OCP 4.22 OLM Channels & InstallModes (2026-12-07)

| Package | Catalog Source | Supported InstallMode | Recommended Channel | Other Channels Observed | Required Operand CR |
|---|---|---|---|---|---|
| `openshift-cert-manager-operator` | `redhat-operators` | `AllNamespaces` (also Own/Single) | `stable-v1` (`v1.21.0`) | `stable-v1.21`, `stable-v1.20` (`v1.20.1`), `stable-v1.19` (`v1.19.2`) | Managed automatically |
| `leader-worker-set` | `redhat-operators` | **`OwnNamespace` ONLY** | `stable-v1.0` (`v1.0.1`) | — | `LeaderWorkerSetOperator/cluster` (`operator.openshift.io/v1`) |
| `cluster-observability-operator` | `redhat-operators` | `AllNamespaces` | `stable` (`v1.5.5`) | `fast` (`v1.5.5`) | `MonitoringStack` / `Perses` as needed |
| `loki-operator` | **`redhat-operators`** (warning below) | `AllNamespaces` | `stable-6.7` (`v6.7.0`) | `stable-6.6` (`v6.6.2`), `stable-6.5` (`v6.5.4`) | `LokiStack` (`loki.grafana.com/v1`) |
| `opentelemetry-product` | `redhat-operators` | `AllNamespaces` | `stable` (`v0.158.0`) | — | `OpenTelemetryCollector` |
| `rhcl-operator` | `redhat-operators` | `AllNamespaces` | `stable-1.5` (`v1.5.0`) | `stable-1.4` (`v1.4.4`), `stable` (`v1.4.3`) | `Kuadrant/kuadrant` (`kuadrant.io/v1beta1`) |
| `rhods-operator` | `redhat-operators` | `AllNamespaces` | `stable-3.5` (`3.5.4`) | `stable-3.x` (`3.5.4`), `eus-3.5` (`3.5.4`), `stable-3.4` (`3.4.6`), `beta` (`3.6.0-ea.2`) | `DSCInitialization` + `DataScienceCluster` (`v2`) |
| `nfd` *(optional)* | `redhat-operators` | **`OwnNamespace` / `SingleNamespace` ONLY** | `stable` (`4.22.0`) | — | `NodeFeatureDiscovery/nfd-instance` (`nfd.openshift.io/v1`) |
| `gpu-operator-certified` *(optional)* | `certified-operators` | **`OwnNamespace` / `SingleNamespace` ONLY** | `v26.7` (`v26.7.3`) | `v26.3` (`v26.3.3`), `v25.10` (`v25.10.1`), `v25.3` (`v25.3.4`), `stable` | `ClusterPolicy/gpu-cluster-policy` (`nvidia.com/v1`) |
| `job-set` *(optional)* | `redhat-operators` | **`OwnNamespace` / `SingleNamespace` ONLY** | `stable-v1.0` (`v1.0.1`) | — | `JobSetOperator/cluster` (`operator.openshift.io/v1`) |
| `kueue-operator` *(optional)* | `redhat-operators` | `AllNamespaces` | `stable-v1.5` (`v1.5.1`) | `stable-v1.4` (`v1.4.4`), `stable-v1.3` (`v1.3.2`) | `Kueue/cluster` (`kueue.openshift.io/v1`) |
| `servicemeshoperator3` *(optional)* | `redhat-operators` | `AllNamespaces` | `stable-3.5` (`v3.5.1`) | `stable-3.4` (`v3.4.5`), `stable` (`v3.5.1`) | `Istio` (optional on OCP 4.19+ with `openshift-default` GatewayClass) |

## Critical Installation Traps (Observed & Documented)

1. **`rhods-operator` `stable` channel still points to `2.25.8`:** Installing RHOAI 3.5 via CLI must explicitly set `channel: stable-3.5`, `stable-3.x`, or `eus-3.5` (never `stable` or `fast`, which remain on 2.25.8).
2. **`loki-operator` dual-catalog ambiguity:** Both `community-operators` (`alpha`, `v0.12.0`) and `redhat-operators` (`stable-6.7`, `v6.7.0`) ship a package named `loki-operator`. Subscriptions must explicitly pin `source: redhat-operators`.
3. **Four operators reject `AllNamespaces` OperatorGroups:** `leader-worker-set`, `job-set`, `nfd`, and `gpu-operator-certified` only support `OwnNamespace` (and `SingleNamespace` for the latter three). Creating an empty `spec: {}` OperatorGroup leaves the CSV stuck in `UnsupportedOperatorGroup`; set `spec.targetNamespaces: [<namespace>]`.
4. **RHCL 1.5 controller CPU limit:** `rhcl-operator` defaults `kuadrant-operator-controller-manager` to `200m` CPU, causing liveness `exitCode 137` restarts under MaaS reconciliation. Patch `Subscription.spec.config.resources.limits` to `cpu: "1"`, `memory: 1Gi`.
5. **OLMv1 redirect on OCP 4.21–4.22:** Console installs for NFD / NVIDIA GPU Operator can redirect to `ClusterExtensions`. CLI/Kustomize OLMv0 `Subscription` installs bypass this cleanly.
6. **Resolved Perses dashboard bug (`RHOAIENG-80354`):** Resolved in RHOAI 3.5 GA / 3.5.4 (previously returned HTML instead of JSON from the Perses proxy when COO monitoring was enabled).
7. **NVIDIA GPU Operator PSA requirement:** `nvidia-gpu-operator` namespace must carry `pod-security.kubernetes.io/{enforce,audit,warn}=privileged` labels before operand DaemonSets launch.

## Related
- [[installing-the-rhoai-operator]]
- [[rhoai-operator-update-channels]]
- [[installing-connectivity-link]]
- [[enabling-nvidia-gpus]]
- [[configuring-kueue-workload-management]]
