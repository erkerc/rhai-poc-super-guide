---
type: procedure
products: [ocp, rhcl, rhoai]
versions: [rhoai-3.6]
sources:
  - https://docs.redhat.com/en/documentation/red_hat_connectivity_link/1.5/install-proc_enable_openshift_dynamic_plugin
  - https://docs.nvidia.com/datacenter/cloud-native/openshift/latest/enable-gpu-monitoring-dashboard.html
  - https://github.com/NVIDIA/dcgm-exporter/blob/4.9.0/grafana/dcgm-exporter-dashboard.json
  - observed:2026-12-31 OpenShift 4.22.27, Connectivity Link 1.5.3, GPU Operator 26.7
verified: 2026-12-31
confidence: tested
---

# GPU and gateway views in the OpenShift console

Two views that aren't there after the operators are installed.

## Connectivity Link and MCP management

The operator brings the plugin `kuadrant-console-plugin`, but it is disabled. Enable it under **Home → Overview → Status → Dynamic Plugins → View all**, or with the command in module 00, step 04. Keep the plugins that are already in the list. The console restarts, and the browser tab needs a reload.

New menus (observed): **Connectivity Link** (Overview, Policies, API Products, Policy Topology), **Connectivity Link API Catalog** and **MCP management**.

## NVIDIA GPU dashboard

NVIDIA's procedure puts a Grafana file into a ConfigMap in `openshift-config-managed`. The console shows it under **Observe → Dashboards**. Choose **All Projects**.

With GPU Operator 26.7 and OpenShift AI 3.6, the original file stays empty ("No datapoints found"):

- GPU Operator 26.7 renamed its metrics, and the dashboard uses the new names.
- OpenShift AI 3.6 needs the old names, so our list `dcgm-metrics-rhoai` exports both.
- When the old and the new name have the same unit, the exporter returns only the old one (observed). This affects temperature, power and the graphics engine. The filters of the dashboard use the temperature, so every panel is empty.

Module 02 changes the two names in the file. The file in `gitops/operators/optional/nvidia-gpu/gpu-dashboard.yaml` has the same changes.

The label for the node is `hostname` in this version, not `Hostname`.

## See also

- [[configuring-rhcl-observability]]
- [[mcp-gateway]]
