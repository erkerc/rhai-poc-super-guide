#!/usr/bin/env python3
"""Build Module 00: Platform Foundation & Operator Installation (Pure oc CLI & Console Import YAML).

Zero external wrapper scripts — every command is directly copy-pasteable into
the CLI (`oc`) and every YAML manifest can be imported directly via OpenShift
Web Console (+ Import YAML) or `oc apply -f -`.

Generates:
  site/guides/platform-operators-runbook.html
"""
from __future__ import annotations

import sys
from pathlib import Path

GUIDE_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(GUIDE_DIR / "theme"))

import poc_theme as pt  # noqa: E402

HERE = Path(__file__).resolve().parent

GITOPS = GUIDE_DIR.parent / "gitops/operators"


def gitops_yaml(path: str) -> str:
    """Show the file that GitOps applies, so that both ways install the same thing."""
    return (GITOPS / path).read_text(encoding="utf-8").strip()


OUT_PATH = pt.SITE_DIR / "guides/platform-operators-runbook.html"


def phase_band(kicker: str, title: str, dur: str) -> str:
    return (
        f'<div class="phase-band">'
        f'<div><div class="pk">{kicker}</div><div class="pt">{title}</div></div>'
        f'<div class="pd">{dur}</div>'
        f'</div>'
    )


def sec_head(ico_placeholder: str, kicker: str, title: str, step_id: str | None = None) -> str:
    check = ""
    if step_id:
        check = (
            f'<label class="check-pill">'
            f'<input type="checkbox" aria-label="Mark {title} complete"> Done'
            f'</label>'
        )
    return (
        f'<div class="sec-head">'
        f'<div class="sec-title-box">'
        f'<div class="sec-ico"><img class="rh-ico s24" src="{ico_placeholder}" alt=""></div>'
        f'<div><div class="sec-kicker">{kicker}</div><h2>{title}</h2></div>'
        f'</div>'
        f'{check}'
        f'</div>'
    )


# ---------------------------------------------------------------------------
# Pure Direct CLI & Standalone Console-Importable YAML Snippets
# ---------------------------------------------------------------------------
CMD_PREFLIGHT = """# 1. Confirm OpenShift version (>= 4.20 for llm-d; >= 4.22 for MCP Lifecycle Operator)
oc get clusterversion version -o jsonpath='OCP {.status.desired.version} (channel={.spec.channel})\\n'

# 2. Check worker capacity (>= 2 workers with >= 8 vCPU & >= 32 GiB RAM) and GPU nodes
oc get nodes -o custom-columns=NAME:.metadata.name,TYPE:.metadata.labels.node\\.kubernetes\\.io/instance-type,GPU:.status.allocatable.nvidia\\.com/gpu

# 3. Check StorageClasses (RWO default + ODF CephFS RWX for shared model PVCs)
oc get storageclass

# 4. List already-installed Operator Subscriptions across all namespaces (never duplicate!)
oc get subscription -A -o custom-columns=NS:.metadata.namespace,NAME:.metadata.name,PKG:.spec.name,CH:.spec.channel,SRC:.spec.source

# 5. Query live available channels for multi-channel operators directly from OLM
for pkg in rhods-operator rhcl-operator openshift-cert-manager-operator loki-operator kueue-operator; do
  echo "=== $pkg (redhat-operators) ==="
  oc get packagemanifest -n openshift-marketplace -l catalog=redhat-operators \\
    -o jsonpath="{range .items[?(@.metadata.name==\\"$pkg\\")]}default={.status.defaultChannel} | {range .status.channels[*]}{.name}={.currentCSV} {end}{\\n}{end}"
done
echo "=== gpu-operator-certified (certified-operators) ==="
oc get packagemanifest -n openshift-marketplace -l catalog=certified-operators \\
  -o jsonpath='{range .items[?(@.metadata.name=="gpu-operator-certified")]}default={.status.defaultChannel} | {range .status.channels[*]}{.name}={.currentCSV} {end}{"\n"}{end}'"""

YAML_GATEWAYCLASS = """# Import directly via OpenShift Console (+ Import YAML) or: oc apply -f -
# IMPORTANT: Create BEFORE installing RHCL so OCP Ingress Operator deploys istiod + CRDs first.
apiVersion: gateway.networking.k8s.io/v1
kind: GatewayClass
metadata:
  name: openshift-default
spec:
  controllerName: openshift.io/gateway-controller/v1"""

CMD_CHECK_BEFORE_INSTALL = r"""# Check if an operator is already installed anywhere on the cluster; patch channel only if needed
check_or_patch_sub() {
  local PKG="$1" DESIRED_CH="$2" DESIRED_SRC="${3:-redhat-operators}"
  local FOUND
  FOUND=$(oc get subscription -A -o jsonpath="{range .items[?(@.spec.name==\"$PKG\")]}{.metadata.namespace}/{.metadata.name}:{.spec.channel}:{.spec.source}{'\n'}{end}" | head -n1)
  if [ -z "$FOUND" ]; then
    echo "[MISSING] $PKG — apply its Namespace + OperatorGroup + Subscription YAML below."
    return 1
  fi
  local NS="${FOUND%%/*}" REST="${FOUND#*/}"
  local NAME="${REST%%:*}"; REST="${REST#*:}"
  local CH="${REST%%:*}" SRC="${REST#*:}"
  if [ "$CH" = "$DESIRED_CH" ] && [ "$SRC" = "$DESIRED_SRC" ]; then
    echo "[SKIP] $NS/$NAME ($PKG) already present on channel=$CH source=$SRC"
  else
    echo "[PATCH] Updating $NS/$NAME ($PKG) from channel=$CH to channel=$DESIRED_CH"
    oc patch subscription "$NAME" -n "$NS" --type=merge -p "{\"spec\":{\"channel\":\"$DESIRED_CH\",\"source\":\"$DESIRED_SRC\"}}"
  fi
  return 0
}"""

YAML_CERT_MANAGER = """# Skip if `check_or_patch_sub openshift-cert-manager-operator stable-v1` reports [SKIP]
apiVersion: v1
kind: Namespace
metadata:
  name: cert-manager-operator
---
apiVersion: operators.coreos.com/v1
kind: OperatorGroup
metadata:
  name: openshift-cert-manager-operator
  namespace: cert-manager-operator
spec: {}
---
apiVersion: operators.coreos.com/v1alpha1
kind: Subscription
metadata:
  name: openshift-cert-manager-operator
  namespace: cert-manager-operator
spec:
  channel: stable-v1
  installPlanApproval: Automatic
  name: openshift-cert-manager-operator
  source: redhat-operators
  sourceNamespace: openshift-marketplace"""

YAML_LWS = """# Leader Worker Set Operator (IMPORTANT: OwnNamespace ONLY — must set targetNamespaces!)
apiVersion: v1
kind: Namespace
metadata:
  name: openshift-lws-operator
  labels:
    openshift.io/cluster-monitoring: "true"
---
apiVersion: operators.coreos.com/v1
kind: OperatorGroup
metadata:
  name: openshift-lws-operator
  namespace: openshift-lws-operator
spec:
  targetNamespaces:
    - openshift-lws-operator
---
apiVersion: operators.coreos.com/v1alpha1
kind: Subscription
metadata:
  name: leader-worker-set
  namespace: openshift-lws-operator
spec:
  channel: stable-v1.1
  installPlanApproval: Automatic
  name: leader-worker-set
  source: redhat-operators
  sourceNamespace: openshift-marketplace"""

YAML_LWS_CR = """# Apply AFTER leader-worker-set CSV reaches Succeeded:
apiVersion: operator.openshift.io/v1
kind: LeaderWorkerSetOperator
metadata:
  name: cluster
spec:
  logLevel: Normal
  managementState: Managed
  operatorLogLevel: Normal"""

YAML_COO_LOKI_OTEL = """# Cluster Observability Operator + Loki Operator (redhat-operators!) + OpenTelemetry Operator
apiVersion: v1
kind: Namespace
metadata:
  name: openshift-cluster-observability-operator
  labels:
    openshift.io/cluster-monitoring: "true"
---
apiVersion: operators.coreos.com/v1
kind: OperatorGroup
metadata:
  name: openshift-cluster-observability-operator
  namespace: openshift-cluster-observability-operator
spec: {}
---
apiVersion: operators.coreos.com/v1alpha1
kind: Subscription
metadata:
  name: cluster-observability-operator
  namespace: openshift-cluster-observability-operator
spec:
  channel: stable
  installPlanApproval: Automatic
  name: cluster-observability-operator
  source: redhat-operators
  sourceNamespace: openshift-marketplace
---
apiVersion: v1
kind: Namespace
metadata:
  name: openshift-operators-redhat
  labels:
    openshift.io/cluster-monitoring: "true"
---
apiVersion: operators.coreos.com/v1
kind: OperatorGroup
metadata:
  name: openshift-operators-redhat
  namespace: openshift-operators-redhat
spec: {}
---
apiVersion: operators.coreos.com/v1alpha1
kind: Subscription
metadata:
  name: loki-operator
  namespace: openshift-operators-redhat
spec:
  channel: stable-6.7
  installPlanApproval: Automatic
  name: loki-operator
  source: redhat-operators
  sourceNamespace: openshift-marketplace
---
apiVersion: v1
kind: Namespace
metadata:
  name: openshift-opentelemetry-operator
  labels:
    openshift.io/cluster-monitoring: "true"
---
apiVersion: operators.coreos.com/v1
kind: OperatorGroup
metadata:
  name: openshift-opentelemetry-operator
  namespace: openshift-opentelemetry-operator
spec: {}
---
apiVersion: operators.coreos.com/v1alpha1
kind: Subscription
metadata:
  name: opentelemetry-product
  namespace: openshift-opentelemetry-operator
spec:
  channel: stable
  installPlanApproval: Automatic
  name: opentelemetry-product
  source: redhat-operators
  sourceNamespace: openshift-marketplace"""

CMD_WAIT_WAVE1 = """# Wait until all Wave 1 CSVs reach Succeeded (run before Wave 2)
for ns in cert-manager-operator openshift-lws-operator openshift-cluster-observability-operator openshift-operators-redhat openshift-opentelemetry-operator; do
  echo "=== $ns ==="
  oc get csv -n "$ns" -o custom-columns=CSV:.metadata.name,PHASE:.status.phase
done
# Verify GatewayClass/openshift-default is Accepted=True (istiod deployed)
oc get gatewayclass openshift-default -o jsonpath='Accepted={.status.conditions[?(@.type=="Accepted")].status} ({.status.conditions[?(@.type=="ControllerInstalled")].message})\n'"""

YAML_RHCL = """# Red Hat Connectivity Link 1.5 (OpenShift AI 3.6 needs 1.5.1 or later)
# openshift-operators already has a global OperatorGroup. Do not add another one.
apiVersion: operators.coreos.com/v1alpha1
kind: Subscription
metadata:
  name: rhcl-operator
  namespace: openshift-operators
spec:
  channel: stable-1.5
  installPlanApproval: Automatic
  name: rhcl-operator
  source: redhat-operators
  sourceNamespace: openshift-marketplace
  config:
    resources:
      requests:
        cpu: 100m
        memory: 512Mi
      limits:
        memory: 2Gi"""

YAML_KUADRANT_CR = """# Apply AFTER the rhcl-operator CSV reaches Succeeded. Keep exactly one Kuadrant resource on the cluster.
apiVersion: v1
kind: Namespace
metadata:
  name: kuadrant-system
---
apiVersion: kuadrant.io/v1beta1
kind: Kuadrant
metadata:
  name: kuadrant
  namespace: kuadrant-system
spec:
  observability:
    enable: true"""

CMD_RHCL_VERIFY_PLUGIN = """# 1. If Kuadrant reports MissingDependency, the operator started before the GatewayClass was ready.
#    Delete its pod. OLM reverts "oc rollout restart" on operator Deployments.
if [ "$(oc get kuadrant kuadrant -n kuadrant-system -o jsonpath='{.status.conditions[?(@.type=="Ready")].reason}')" = "MissingDependency" ]; then
  oc delete pod -n openshift-operators -l app=kuadrant,control-plane=controller-manager
fi
oc wait kuadrant/kuadrant -n kuadrant-system --for=condition=Ready=true --timeout=300s

# 2. Give Authorino a serving certificate and turn on its TLS listener
oc -n kuadrant-system annotate service authorino-authorino-authorization --overwrite \\
  service.beta.openshift.io/serving-cert-secret-name=authorino-server-cert
oc -n kuadrant-system patch authorino authorino --type=merge -p '{
  "spec":{"listener":{"tls":{"enabled":true,"certSecretRef":{"name":"authorino-server-cert"}}}}
}'

# 3. Let Authorino trust the OpenShift service CA when it calls the MaaS API
oc -n kuadrant-system set env deployment/authorino \\
  SSL_CERT_FILE=/var/run/secrets/kubernetes.io/serviceaccount/service-ca.crt \\
  REQUESTS_CA_BUNDLE=/var/run/secrets/kubernetes.io/serviceaccount/service-ca.crt
oc -n kuadrant-system rollout status deployment/authorino --timeout=3m

# 4. Enable the console plugin. This keeps the plugins that are already enabled.
oc get console.operator.openshift.io cluster -o jsonpath='{.spec.plugins[*]}' | grep -qw kuadrant-console-plugin || \\
  oc patch console.operator.openshift.io cluster --type=json -p '[{"op":"add","path":"/spec/plugins/-","value":"kuadrant-console-plugin"}]'
oc -n openshift-console rollout status deployment/console --timeout=5m
# Reload the browser tab. The menu now has Connectivity Link and MCP management."""

YAML_NFD = """# OPTIONAL: Node Feature Discovery (OwnNamespace! Required prerequisite before NVIDIA GPU Operator)
apiVersion: v1
kind: Namespace
metadata:
  name: openshift-nfd
  labels:
    openshift.io/cluster-monitoring: "true"
---
apiVersion: operators.coreos.com/v1
kind: OperatorGroup
metadata:
  name: openshift-nfd
  namespace: openshift-nfd
spec:
  targetNamespaces:
    - openshift-nfd
---
apiVersion: operators.coreos.com/v1alpha1
kind: Subscription
metadata:
  name: nfd
  namespace: openshift-nfd
spec:
  channel: stable
  installPlanApproval: Automatic
  name: nfd
  source: redhat-operators
  sourceNamespace: openshift-marketplace"""

YAML_NFD_CR = """# Apply AFTER nfd CSV reaches Succeeded:
apiVersion: nfd.openshift.io/v1
kind: NodeFeatureDiscovery
metadata:
  name: nfd-instance
  namespace: openshift-nfd
spec:
  operand:
    servicePort: 12000
  workerConfig:
    configData: |
      sources:
        pci:
          deviceClassWhitelist:
            - "0200"
            - "03"
            - "12"
          deviceLabelFields:
            - vendor"""

YAML_NVIDIA_GPU = """# OPTIONAL: NVIDIA GPU Operator (certified-operators; OwnNamespace + privileged PSA; depends on NFD)
apiVersion: v1
kind: Namespace
metadata:
  name: nvidia-gpu-operator
  labels:
    openshift.io/cluster-monitoring: "true"
    pod-security.kubernetes.io/enforce: privileged
    pod-security.kubernetes.io/audit: privileged
    pod-security.kubernetes.io/warn: privileged
---
apiVersion: operators.coreos.com/v1
kind: OperatorGroup
metadata:
  name: nvidia-gpu-operator-group
  namespace: nvidia-gpu-operator
spec:
  targetNamespaces:
    - nvidia-gpu-operator
---
apiVersion: operators.coreos.com/v1alpha1
kind: Subscription
metadata:
  name: gpu-operator-certified
  namespace: nvidia-gpu-operator
spec:
  channel: v26.7
  installPlanApproval: Automatic
  name: gpu-operator-certified
  source: certified-operators
  sourceNamespace: openshift-marketplace"""

YAML_DCGM_METRICS = gitops_yaml("optional/nvidia-gpu/dcgm-metrics.yaml")

YAML_CLUSTERPOLICY = (
    "# Apply AFTER the gpu-operator-certified CSV is Succeeded and the metrics list exists.\n"
    + gitops_yaml("optional/nvidia-gpu/operand-cr.yaml")
)

YAML_JOBSET = """# OPTIONAL: JobSet Operator (OwnNamespace! Required only if enabling RHOAI Trainer v2)
apiVersion: v1
kind: Namespace
metadata:
  name: openshift-jobset-operator
  labels:
    openshift.io/cluster-monitoring: "true"
---
apiVersion: operators.coreos.com/v1
kind: OperatorGroup
metadata:
  name: openshift-jobset-operator
  namespace: openshift-jobset-operator
spec:
  targetNamespaces:
    - openshift-jobset-operator
---
apiVersion: operators.coreos.com/v1alpha1
kind: Subscription
metadata:
  name: job-set
  namespace: openshift-jobset-operator
spec:
  channel: stable-v1.0
  installPlanApproval: Automatic
  name: job-set
  source: redhat-operators
  sourceNamespace: openshift-marketplace"""

YAML_JOBSET_CR = """# Apply AFTER job-set CSV reaches Succeeded:
apiVersion: operator.openshift.io/v1
kind: JobSetOperator
metadata:
  name: cluster
spec:
  logLevel: Normal
  managementState: Managed
  operatorLogLevel: Normal"""

YAML_KUEUE = """# OPTIONAL: Red Hat build of Kueue (GPU quotas & fair sharing; check RHOAIENG-87625 before Trainer v2)
apiVersion: v1
kind: Namespace
metadata:
  name: openshift-kueue-operator
  labels:
    openshift.io/cluster-monitoring: "true"
---
apiVersion: operators.coreos.com/v1
kind: OperatorGroup
metadata:
  name: openshift-kueue-operator
  namespace: openshift-kueue-operator
spec: {}
---
apiVersion: operators.coreos.com/v1alpha1
kind: Subscription
metadata:
  name: kueue-operator
  namespace: openshift-kueue-operator
spec:
  channel: stable-v1.5
  installPlanApproval: Automatic
  name: kueue-operator
  source: redhat-operators
  sourceNamespace: openshift-marketplace"""

YAML_RHOAI_SUB = """# Red Hat OpenShift AI 3.6.0 GA (channel 'stable' still tracks 2.25.x)
apiVersion: v1
kind: Namespace
metadata:
  name: redhat-ods-operator
---
apiVersion: operators.coreos.com/v1
kind: OperatorGroup
metadata:
  name: rhods-operator
  namespace: redhat-ods-operator
spec: {}
---
apiVersion: operators.coreos.com/v1alpha1
kind: Subscription
metadata:
  name: rhods-operator
  namespace: redhat-ods-operator
spec:
  channel: stable-3.6
  installPlanApproval: Automatic
  name: rhods-operator
  source: redhat-operators
  sourceNamespace: openshift-marketplace"""

YAML_DSCI = """# The operator creates default-dsci at startup. This apply only adds metrics storage.
# oc apply --server-side --force-conflicts -f -
apiVersion: dscinitialization.opendatahub.io/v2
kind: DSCInitialization
metadata:
  name: default-dsci
spec:
  applicationsNamespace: redhat-ods-applications
  monitoring:
    managementState: Managed
    namespace: redhat-ods-monitoring
    metrics:
      replicas: 1
      storage:
        size: 10Gi
        retention: 30d
  trustedCABundle:
    managementState: Managed"""

YAML_COO_GRANTS = gitops_yaml("required/rhoai/monitoring-grants.yaml")

CMD_DASHBOARDS = """# The dashboards appear a minute after the DataScienceCluster is ready
oc -n redhat-ods-monitoring get persesdashboard

# If they are missing, let the dashboard operator try again now
oc -n redhat-ods-applications rollout restart deployment/dashboard-operator

# If they exist but the console shows none, Perses was not ready when they were created.
# A new annotation makes the Perses operator load them again.
oc -n redhat-ods-monitoring annotate persesdashboard --all poc-guide/reload="$(date +%s)" --overwrite"""

CMD_OTEL_RESTART = """# OpenShift AI grants the OpenTelemetry operator access to cert-manager after it installs.
# The operator reads that access only at startup, so restart it once.
oc wait --for=create clusterrole/odh-observability-opentelemetry-cert-manager --timeout=5m
oc -n openshift-opentelemetry-operator delete pod -l app.kubernetes.io/name=opentelemetry-operator
oc -n openshift-opentelemetry-operator wait pod -l app.kubernetes.io/name=opentelemetry-operator \\
  --for=condition=Ready --timeout=3m"""

YAML_DSC = """# DataScienceCluster v3 is the storage version in 3.6. v2 is deprecated and v1 is not served.
# Paths that changed from v2:
#   dashboard.managementState -> dashboard.standard.managementState (+ dashboard.maasPortal)
#   modelregistry             -> aiHub (instancesNamespace)
#   feastoperator             -> data.featureStore + data.dataRegistry
#   trainingoperator, llamastackoperator, kserve.wva -> removed
apiVersion: datasciencecluster.opendatahub.io/v3
kind: DataScienceCluster
metadata:
  name: default-dsc
spec:
  components:
    aiHub:
      managementState: Managed
      instancesNamespace: rhoai-model-registries
    aigateway:
      managementState: Managed
      modelsAsAService:
        managementState: Managed
    aipipelines:
      managementState: Managed
    dashboard:
      standard:
        managementState: Managed
      maasPortal:
        managementState: Removed
    data:
      featureStore:
        managementState: Removed
      dataRegistry:
        managementState: Removed
    kserve:
      managementState: Managed
      nim:
        managementState: Managed
      rawDeploymentServiceConfig: Headless
    kueue:
      autoCreateQueues: false
      managementState: Removed
    mcplifecycleoperator:
      managementState: Managed
    mlflowoperator:
      managementState: Managed
    ogx:
      managementState: Managed
    ray:
      managementState: Managed
    sparkoperator:
      managementState: Removed
    trainer:
      managementState: Removed
    trustyai:
      managementState: Managed
      eval:
        lmeval:
          permitCodeExecution: deny
          permitOnline: deny
    workbenches:
      managementState: Managed
      workbenchNamespace: rhods-notebooks
      workbenchesV2:
        managementState: Removed"""

CMD_RHAI_CLI_UPGRADE = """# Mandatory pre-upgrade check BEFORE upgrading an existing RHOAI 3.5 cluster to 3.6:
# Detects v1 DSC storage versions, active trainingoperator, and removed kserve.wva!
podman run --rm -it --entrypoint /bin/bash registry.redhat.io/rhoai/rhai-cli-rhel9:v3.6

# Inside the rhai-cli container:
export KUBECONFIG=/tmp/.kubeconfig
oc login --token="<cluster-admin-token>" --server="<api-server-url>"
/opt/rhai-cli/bin/rhai-cli lint --target-version 3.6.0
# If platform.dsc.storage-version flags v1 in storedVersions, run:
# /opt/rhai-cli/bin/rhai-cli migrate run --migration dsc.storage-version.migrate --target-version 3.6.0"""

YAML_DASHBOARD_CONFIG = """# Dashboard features for this guide. Apply it after the DataScienceCluster has created odh-dashboard-config.
# These are not the product defaults. Status of each flag:
# https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/reference-dashboard_reference_details
# New 3.6 installations reject the old keys externalModels and maasAuthPolicies.
# Note: Connection verification (formerly connectionTest) is now GA and always enabled in 3.6.
apiVersion: opendatahub.io/v1alpha
kind: OdhDashboardConfig
metadata:
  name: odh-dashboard-config
  namespace: redhat-ods-applications
spec:
  dashboardConfig:
    # General features
    observabilityDashboard: true
    disableLMEval: false
    autorag: true
    projectRBAC: true
    genAiStudio: true
    automl: true
    trainingJobs: true
    gpuaas: true
    roleManagement: true
    disableTracking: false
    # On by default. The dashboard reference lists these flags as Technology Preview.
    llmGatewayField: true
    modelAsService: true
    promptManagement: true
    # Technology Preview, off by default. This guide turns them on.
    aiAssetCustomEndpoints: true
    deploymentWizardYAMLViewer: true
    genAiTracing: true
    globalProjectPrompts: true
    guardrails: true
    llmdTemplates: true
    mcpCatalog: true
    mcpRegistry: true
    toolCalling: true
    vLLMDeploymentOnMaaS: true
    featureStoreAdmin: false
    # Developer Preview, off by default. Red Hat does not support these. Leave them out in production.
    agentConfigManagement: true
    agentOps: true
    agentsCatalog: true
    externalVectorStores: true
    genAiAgentDeployment: true
    workbenchesV2: false
  genAiStudioConfig:
    aiAssetCustomEndpoints:
      clusterDomains: []
      externalProviders: true"""

YAML_PROJECTS = (GUIDE_DIR / "manifests/00-projects.yaml").read_text(encoding="utf-8").strip()

YAML_UWM = """# User workload monitoring collects metrics from your model servers
apiVersion: v1
kind: ConfigMap
metadata:
  name: cluster-monitoring-config
  namespace: openshift-monitoring
data:
  config.yaml: |
    enableUserWorkload: true"""

CMD_VERIFY_DIRECT = """# 1. Verify all Operator CSVs are Succeeded
oc get csv -A -o custom-columns=NS:.metadata.namespace,CSV:.metadata.name,PHASE:.status.phase \\
  | grep -E '(cert-manager|leader-worker-set|cluster-observability|loki-operator|opentelemetry|rhcl-operator|rhods-operator|nfd|gpu-operator|jobset|kueue)'

# 2. Verify RHCL 1.5 bundled controllers, Kuadrant CR, GatewayClass & ConsolePlugin
oc get deploy -n openshift-operators
oc get kuadrantcontrolplane default
oc get kuadrant kuadrant -n kuadrant-system -o jsonpath='Kuadrant Ready={.status.conditions[?(@.type=="Ready")].status}\\n'
oc get gatewayclass openshift-default -o jsonpath='GatewayClass Accepted={.status.conditions[?(@.type=="Accepted")].status}\\n'
oc get console.operator.openshift.io cluster -o jsonpath='Console plugins={.spec.plugins[*]}\\n'

# 3. Verify LWS, optional JobSet, NFD & NVIDIA GPU ClusterPolicy
oc get leaderworkersetoperator cluster -o jsonpath='LWS Available={.status.conditions[?(@.type=="Available")].status}\\n'
oc get jobsetoperator cluster -o jsonpath='JobSet Available={.status.conditions[?(@.type=="Available")].status}\\n' 2>/dev/null || true
oc get nodefeaturediscovery nfd-instance -n openshift-nfd -o jsonpath='NFD Available={.status.conditions[?(@.type=="Available")].status}\\n' 2>/dev/null || true
oc get clusterpolicy gpu-cluster-policy -o jsonpath='ClusterPolicy state={.status.state}\\n' 2>/dev/null || true

# 4. Verify RHOAI DSCI, DSC & OdhDashboardConfig UI features
oc get dscinitialization default-dsci -o jsonpath='DSCI Ready={.status.conditions[?(@.type=="Ready")].status}\\n'
oc get datasciencecluster default-dsc -o jsonpath='DSC Ready={.status.conditions[?(@.type=="Ready")].status}\\n'
oc wait datasciencecluster/default-dsc --for=condition=KserveReady --timeout=10m
oc get llminferenceserviceconfig -n redhat-ods-applications
oc get odhdashboardconfig odh-dashboard-config -n redhat-ods-applications \\
  -o jsonpath='UI genAiStudio={.spec.dashboardConfig.genAiStudio} MaaS={.spec.dashboardConfig.modelAsService} MCP={.spec.dashboardConfig.mcpCatalog} Guardrails={.spec.dashboardConfig.guardrails}\\n'

# 5. Verify CephFS RWX StorageClass & allocatable GPU nodes
oc get storageclass ocs-storagecluster-cephfs
oc get nodes -l nvidia.com/gpu.present=true -o custom-columns=NODE:.metadata.name,TYPE:.metadata.labels.node\\.kubernetes\\.io/instance-type,GPU:.status.allocatable.nvidia\\.com/gpu"""

# ---------------------------------------------------------------------------
# Interactive Channel Selector Widget (Generates Pure Direct oc Commands!)
# ---------------------------------------------------------------------------
WIDGET_HTML = """
<div style="background:var(--bg);border:1px solid var(--line);border-left:4px solid var(--red);border-radius:8px;padding:16px 18px;margin:12px 0 16px" id="opPicker">
  <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px;margin-bottom:12px">
    <strong style="font:700 14px var(--font-display);color:var(--ink)">Interactive Operator Channel Selector (Direct oc Commands)</strong>
    <span class="chip d">OCP 4.22 Live Catalog Channels</span>
  </div>
  <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:10px;margin-bottom:12px">
    <label style="display:flex;flex-direction:column;gap:4px;font:600 12px var(--font-display);color:var(--muted)">
      RHOAI Channel (rhods-operator)
      <select id="selRhoai" style="padding:6px 8px;border:1px solid var(--line-strong);border-radius:5px;background:var(--surface);color:var(--ink);font:500 12.5px var(--font-mono)">
        <option value="stable-3.6" selected>stable-3.6 (3.6.0 GA · Recommended)</option>
        <option value="stable-3.x">stable-3.x (Rolling 3.x)</option>
      </select>
    </label>
    <label style="display:flex;flex-direction:column;gap:4px;font:600 12px var(--font-display);color:var(--muted)">
      Connectivity Link (rhcl-operator)
      <select id="selRhcl" style="padding:6px 8px;border:1px solid var(--line-strong);border-radius:5px;background:var(--surface);color:var(--ink);font:500 12.5px var(--font-mono)">
        <option value="stable-1.5" selected>stable-1.5 (v1.5.1+ · Required for 3.6)</option>
        <option value="stable-1.4">stable-1.4 (v1.4.4)</option>
      </select>
    </label>
    <label style="display:flex;flex-direction:column;gap:4px;font:600 12px var(--font-display);color:var(--muted)">
      Loki Operator (redhat-operators)
      <select id="selLoki" style="padding:6px 8px;border:1px solid var(--line-strong);border-radius:5px;background:var(--surface);color:var(--ink);font:500 12.5px var(--font-mono)">
        <option value="stable-6.7" selected>stable-6.7 (v6.7.2)</option>
        <option value="stable-6.6">stable-6.6 (v6.6.2)</option>
        <option value="stable-6.5">stable-6.5 (v6.5.4)</option>
      </select>
    </label>
    <label style="display:flex;flex-direction:column;gap:4px;font:600 12px var(--font-display);color:var(--muted)">
      cert-manager Channel
      <select id="selCert" style="padding:6px 8px;border:1px solid var(--line-strong);border-radius:5px;background:var(--surface);color:var(--ink);font:500 12.5px var(--font-mono)">
        <option value="stable-v1" selected>stable-v1 (v1.21.1)</option>
        <option value="stable-v1.21">stable-v1.21 (v1.21.1)</option>
        <option value="stable-v1.20">stable-v1.20 (v1.20.1)</option>
        <option value="stable-v1.19">stable-v1.19 (v1.19.2)</option>
      </select>
    </label>
    <label style="display:flex;flex-direction:column;gap:4px;font:600 12px var(--font-display);color:var(--muted)">
      NVIDIA GPU Operator (if enabled)
      <select id="selGpu" style="padding:6px 8px;border:1px solid var(--line-strong);border-radius:5px;background:var(--surface);color:var(--ink);font:500 12.5px var(--font-mono)">
        <option value="v26.7" selected>v26.7 (v26.7.3 · Default)</option>
        <option value="v26.3">v26.3 (v26.3.3)</option>
        <option value="v25.10">v25.10 (v25.10.1)</option>
        <option value="v25.3">v25.3 (v25.3.4)</option>
        <option value="stable">stable (v26.7.3)</option>
      </select>
    </label>
    <label style="display:flex;flex-direction:column;gap:4px;font:600 12px var(--font-display);color:var(--muted)">
      InstallPlan Approval
      <select id="selAppr" style="padding:6px 8px;border:1px solid var(--line-strong);border-radius:5px;background:var(--surface);color:var(--ink);font:500 12.5px var(--font-mono)">
        <option value="Automatic" selected>Automatic (PoC default)</option>
        <option value="Manual">Manual (strict prod gate)</option>
      </select>
    </label>
  </div>
  <div style="display:flex;flex-wrap:wrap;gap:12px;align-items:center;padding:8px 0 12px;border-top:1px solid var(--line);font:600 12.5px var(--font-display)">
    <span style="color:var(--muted)">Optional Operators:</span>
    <label style="cursor:pointer"><input type="checkbox" id="optNfd" checked> NFD</label>
    <label style="cursor:pointer"><input type="checkbox" id="optGpu" checked> NVIDIA GPU (auto-enables NFD)</label>
    <label style="cursor:pointer"><input type="checkbox" id="optJobset" checked> JobSet</label>
    <label style="cursor:pointer"><input type="checkbox" id="optKueue"> Kueue (RHBoK)</label>
  </div>
  <div class="code lang-bash" style="margin:0">
    <div class="code-head">
      <span class="s-left"><span class="lang-badge bash">BASH / OC</span><span class="code-label">Direct shell exports for Steps 03–06 (paste into terminal)</span></span>
      <button type="button" class="copy-btn" id="copyPickerBtn">Copy</button>
    </div>
    <pre><code id="pickerOut" class="lang-bash"></code></pre>
  </div>
</div>
<script>
(function(){
  var ids=['selRhoai','selRhcl','selLoki','selCert','selGpu','selAppr','optNfd','optGpu','optJobset','optKueue'];
  var out=document.getElementById('pickerOut');
  if(!out) return;
  function render(){
    var gpu=document.getElementById('optGpu').checked;
    var nfdEl=document.getElementById('optNfd');
    if(gpu && !nfdEl.checked) nfdEl.checked=true;
    var lines=[
      '# Export your chosen channels & approval mode before running Steps 03–06:',
      'export RHOAI_CHANNEL="' + document.getElementById('selRhoai').value + '"',
      'export RHCL_CHANNEL="' + document.getElementById('selRhcl').value + '"',
      'export LOKI_CHANNEL="' + document.getElementById('selLoki').value + '"',
      'export CERT_MANAGER_CHANNEL="' + document.getElementById('selCert').value + '"',
      'export NVIDIA_GPU_CHANNEL="' + document.getElementById('selGpu').value + '"',
      'export INSTALL_PLAN_APPROVAL="' + document.getElementById('selAppr').value + '"',
      '# Selected optional steps: ' + [
        nfdEl.checked ? 'NFD' : null,
        gpu ? 'NVIDIA-GPU' : null,
        document.getElementById('optJobset').checked ? 'JobSet' : null,
        document.getElementById('optKueue').checked ? 'Kueue' : null
      ].filter(Boolean).join(', ')
    ];
    var raw=lines.join('\\n');
    if(window.rhHighlightBash){ out.innerHTML=window.rhHighlightBash(raw); } else { out.textContent=raw; }
  }
  ids.forEach(function(id){
    var el=document.getElementById(id);
    if(el) el.addEventListener('change', render);
  });
  var btn=document.getElementById('copyPickerBtn');
  if(btn) btn.addEventListener('click', function(){
    navigator.clipboard.writeText(out.textContent).then(function(){
      btn.textContent='Copied'; setTimeout(function(){ btn.textContent='Copy'; }, 1400);
    });
  });
  render();
  window.addEventListener('DOMContentLoaded', render);
})();
</script>
"""

LIVE_LOG_HTML = """<p><strong>Run on a new OpenShift 4.22.27 cluster in December 2026:</strong></p>
<pre><code>cert-manager 1.21 (already installed) · Leader Worker Set 1.1.1
Cluster Observability Operator 1.5.8 · Loki 6.7.2 · OpenTelemetry 0.158.0
Connectivity Link 1.5.3 · OpenShift AI 3.6.0
Node Feature Discovery · NVIDIA GPU Operator 26.7.3
DSCInitialization Ready=True · DataScienceCluster Ready=True
ClusterPolicy ready on one L40S GPU node</code></pre>
<p>JobSet and Kueue were not installed in this run.</p>"""


CMD_CATALOG = """# Only when the status shows DataImageInitializationFailed
NS=rhoai-model-registries
oc -n $NS get catalog.aihub.opendatahub.io catalog -o yaml   # the status names both release images

# Set both data images by hand once. Use the sha256 digests from the status.
oc -n $NS patch catalog.aihub.opendatahub.io catalog --type=merge -p '{"spec":{
  "catalogDataImageStream":"sha256:<catalog digest>",
  "benchmarkDataImageStream":"sha256:<benchmark digest>"}}'
oc -n $NS rollout status deploy/model-catalog --timeout=5m

# Then remove the fields, so that upgrades set the images again
oc -n $NS patch catalog.aihub.opendatahub.io catalog --type=merge \\
  -p '{"spec":{"catalogDataImageStream":null,"benchmarkDataImageStream":null}}'"""


def build_sections() -> str:
    parts: list[str] = []

    parts.append(
        '<section id="arch">'
        + sec_head("__ICO_STD_ARCHITECT__", "Architecture &amp; Dependencies", "Operator Waves &amp; Idempotent CLI / YAML Flow")
        + '<p class="lede">Direct <code>oc</code> commands and Console-importable YAML. Prefer GitOps? Use <a href="gitops-kustomize-runbook.html"><strong>Guide G0 (GitOps)</strong></a>.</p>'
        + pt.slide(HERE / "waves.yaml")
        + pt.slide(HERE / "check-first.yaml")
        + '</section>'
    )

    parts.append(phase_band("Phase 1 · Discovery &amp; Channel Selection", "Pre-Flight Checks &amp; Operator Version Selection", "~5 min"))

    parts.append(
        '<section id="step1" data-step="s1">'
        + sec_head("__ICO_STD_CHECKLIST__", "Step 01 · Pre-Flight", "Verify Cluster Floor, Existing Subscriptions &amp; Live OLM Channels", "s1")
        + '<p class="lede">Check cluster version, existing subscriptions, RWX storage, and OLM channels.</p>'
        + pt.fold_code("Direct oc pre-flight &amp; live OLM PackageManifest channel discovery", CMD_PREFLIGHT, "Bash / oc")
        + pt.fold_note(
            "OCP 4.21–4.22 OLMv1 Console Redirect Advisory",
            "<p>On OpenShift 4.21+, <strong>Ecosystem → Software Catalog</strong> may redirect NFD and NVIDIA GPU Operator installs to a <code>ClusterExtensions</code> page. Importing the OLMv0 YAML manifests below (via <code>oc apply -f -</code> or Console <strong>+ Import YAML</strong>) bypasses this redirect cleanly.</p>",
            kind="warn",
            hint="OLMv1 note",
        )
        + '</section>'
    )

    parts.append(
        '<section id="step2" data-step="s2">'
        + sec_head("__ICO_STD_CONTROL_PANEL__", "Step 02 · Version Selection", "Select Operator Channels &amp; Check Existing Installs", "s2")
        + '<p class="lede">Pick channels and copy the check-or-patch helper to avoid duplicate installs.</p>'
        + WIDGET_HTML
        + pt.fold_code("Inline oc check-before-install / patch-channel helper (copy to shell)", CMD_CHECK_BEFORE_INSTALL, "Bash / oc")
        + pt.fold_note(
            "OCP 4.22 Verified Channel &amp; InstallMode Reference Matrix",
            """<table class="tbl">
              <thead><tr><th>Package</th><th>Catalog</th><th>InstallMode</th><th>Recommended</th><th>Other Channels</th><th>Scope</th></tr></thead>
              <tbody>
                <tr><td><code>openshift-cert-manager-operator</code></td><td><code>redhat-operators</code></td><td>AllNamespaces</td><td><code>stable-v1</code> (v1.21.1)</td><td><code>stable-v1.21/1.20/1.19</code></td><td><span class="chip v">Required</span></td></tr>
                <tr><td><code>leader-worker-set</code></td><td><code>redhat-operators</code></td><td><strong>OwnNamespace</strong></td><td><code>stable-v1.1</code> (v1.1.1)</td><td><code>stable-v1.0</code></td><td><span class="chip v">Required</span></td></tr>
                <tr><td><code>cluster-observability-operator</code></td><td><code>redhat-operators</code></td><td>AllNamespaces</td><td><code>stable</code> (v1.5.8)</td><td><code>fast</code></td><td><span class="chip v">Required</span></td></tr>
                <tr><td><code>loki-operator</code></td><td><strong><code>redhat-operators</code></strong></td><td>AllNamespaces</td><td><code>stable-6.7</code> (v6.7.2)</td><td><code>stable-6.6</code>, <code>stable-6.5</code></td><td><span class="chip v">Required</span></td></tr>
                <tr><td><code>opentelemetry-product</code></td><td><code>redhat-operators</code></td><td>AllNamespaces</td><td><code>stable</code> (v0.158.0)</td><td>—</td><td><span class="chip v">Required</span></td></tr>
                <tr><td><code>rhcl-operator</code></td><td><code>redhat-operators</code></td><td>AllNamespaces</td><td><code>stable-1.5</code> (<strong>v1.5.3</strong>)</td><td><code>stable-1.4</code> (v1.4.4)</td><td><span class="chip v">Required</span></td></tr>
                <tr><td><code>rhods-operator</code></td><td><code>redhat-operators</code></td><td>AllNamespaces</td><td><code>stable-3.6</code> (<strong>3.6.0 GA</strong>)</td><td><code>stable-3.x</code></td><td><span class="chip v">Required</span></td></tr>
                <tr><td><code>nfd</code></td><td><code>redhat-operators</code></td><td><strong>OwnNamespace</strong></td><td><code>stable</code> (4.22.0)</td><td>—</td><td><span class="chip d">Optional (GPU)</span></td></tr>
                <tr><td><code>gpu-operator-certified</code></td><td><code>certified-operators</code></td><td><strong>OwnNamespace</strong></td><td><code>v26.7</code> (v26.7.3)</td><td><code>v26.3</code>, <code>v25.10</code>, <code>v25.3</code></td><td><span class="chip d">Optional (GPU)</span></td></tr>
                <tr><td><code>job-set</code></td><td><code>redhat-operators</code></td><td><strong>OwnNamespace</strong></td><td><code>stable-v1.0</code> (v1.0.1)</td><td>—</td><td><span class="chip d">Optional (Trainer)</span></td></tr>
                <tr><td><code>kueue-operator</code></td><td><code>redhat-operators</code></td><td>AllNamespaces</td><td><code>stable-v1.5</code> (v1.5.1)</td><td><code>stable-v1.4</code>, <code>stable-v1.3</code></td><td><span class="chip d">Optional (Quotas)</span></td></tr>
              </tbody>
            </table>""",
            kind="info",
            hint="11 operators cataloged",
        )
        + '</section>'
    )

    parts.append(phase_band("Phase 2 · Direct CLI &amp; Console YAML Install", "Wave-Ordered Standalone YAML Manifests &amp; oc Commands", "~15 min"))

    parts.append(
        '<section id="step3" data-step="s3">'
        + sec_head("__ICO_COMP_OPERATOR__", "Step 03 · Wave 1", "Foundation Operators &amp; Built-in GatewayClass", "s3")
        + '<p class="lede">Create <code>GatewayClass/openshift-default</code> first, then apply missing Wave 1 operators.</p>'
        + pt.fold_code("YAML 1A: GatewayClass/openshift-default (Import YAML or oc apply -f -)", YAML_GATEWAYCLASS, "YAML · Importable")
        + pt.fold_code("YAML 1B: cert-manager Operator (skip if already installed)", YAML_CERT_MANAGER, "YAML · Importable")
        + pt.fold_code("YAML 1C: Leader Worker Set Operator (OwnNamespace OperatorGroup)", YAML_LWS, "YAML · Importable")
        + pt.fold_code("YAML 1D: COO + Loki (redhat-operators) + OpenTelemetry Operators", YAML_COO_LOKI_OTEL, "YAML · Importable")
        + pt.fold_code("Wait for Wave 1 CSVs Succeeded &amp; GatewayClass Accepted", CMD_WAIT_WAVE1, "Bash / oc")
        + pt.fold_code("YAML 1E: LeaderWorkerSetOperator/cluster Operand CR (after LWS CSV Succeeded)", YAML_LWS_CR, "YAML · Importable")
        + '</section>'
    )

    parts.append(
        '<section id="step4" data-step="s4">'
        + sec_head("__ICO_RH_CONNECTIVITY_LINK__", "Step 04 · Wave 2", "Red Hat Connectivity Link (RHCL 1.5), Kuadrant CR &amp; Console Plugin", "s4")
        + '<p class="lede">Install Connectivity Link in <code>openshift-operators</code>, create Kuadrant, then turn on Authorino TLS.</p>'
        + pt.fold_code("YAML 2A: RHCL 1.5 Subscription (openshift-operators)", YAML_RHCL, "YAML · Importable")
        + pt.fold_code("YAML 2B: Kuadrant/kuadrant Operand CR (apply after rhcl-operator CSV Succeeded)", YAML_KUADRANT_CR, "YAML · Importable")
        + pt.fold_code("Wait for Kuadrant, enable Authorino TLS &amp; the Console Plugin", CMD_RHCL_VERIFY_PLUGIN, "Bash / oc")
        + pt.shot("connectivity-link-overview", "Connectivity Link overview with four healthy gateways",
                  "The console plugin adds the menu <strong>Connectivity Link</strong>: gateways with their traffic and errors, policies, and a map of all of them. The gateways appear after modules 01 and 03.")
        + '</section>'
    )

    parts.append(
        '<section id="step5" data-step="s5">'
        + sec_head("__ICO_STD_GPU__", "Step 05 · Optional Operators", "Optional NFD, NVIDIA GPU Operator, JobSet &amp; Kueue", "s5")
        + '<p class="lede">Apply only needed optional operators (NFD before NVIDIA GPU).</p>'
        + pt.fold_code("OPTIONAL YAML 3A-1: Node Feature Discovery Operator (OwnNamespace)", YAML_NFD, "YAML · Importable")
        + pt.fold_code("OPTIONAL YAML 3A-2: NodeFeatureDiscovery CR (apply after nfd CSV Succeeded)", YAML_NFD_CR, "YAML · Importable")
        + pt.fold_code("OPTIONAL YAML 3B: NVIDIA GPU Operator (certified-operators, privileged PSA, OwnNamespace)", YAML_NVIDIA_GPU, "YAML · Importable")
        + pt.fold_code("OPTIONAL YAML 3C-1: GPU metrics list for the OpenShift AI dashboards", YAML_DCGM_METRICS, "YAML · Importable")
        + pt.fold_code("OPTIONAL YAML 3C-2: NVIDIA ClusterPolicy/gpu-cluster-policy (v26.7.3 with spec.daemonsets)", YAML_CLUSTERPOLICY, "YAML · Importable")
        + pt.fold_code("OPTIONAL YAML 3D-1: JobSet Operator (OwnNamespace)", YAML_JOBSET, "YAML · Importable")
        + pt.fold_code("OPTIONAL YAML 3D-2: JobSetOperator/cluster CR (apply after job-set CSV Succeeded)", YAML_JOBSET_CR, "YAML · Importable")
        + pt.fold_code("OPTIONAL YAML 3E: Red Hat build of Kueue Operator (optional GPU quotas)", YAML_KUEUE, "YAML · Importable")
        + '</section>'
    )

    parts.append(
        '<section id="step6" data-step="s6">'
        + sec_head("__ICO_RH_AI__", "Step 06 · Wave 3 &amp; 4", "Red Hat OpenShift AI 3.6.0 GA, DataScienceCluster v3 &amp; Dashboard UI", "s6")
        + '<p class="lede">Install OpenShift AI 3.6.0, add the monitoring permissions, then create the DataScienceCluster. Apply the blocks in order.</p>'
        + pt.fold_code("Pre-Upgrade Check (3.5 → 3.6 only): rhai-cli lint &amp; DSC storage-version migration", CMD_RHAI_CLI_UPGRADE, "Bash / podman")
        + pt.fold_code("YAML 4A: RHOAI 3.6.0 GA Operator Subscription (channel: stable-3.6)", YAML_RHOAI_SUB, "YAML · Importable")
        + pt.fold_code("YAML 4B: DSCInitialization metrics storage (apply after rhods-operator CSV Succeeded)", YAML_DSCI, "YAML · Importable")
        + pt.fold_code("YAML 4C: Monitoring permissions for Cluster Observability Operator 1.5.8", YAML_COO_GRANTS, "YAML · Importable")
        + pt.fold_code("Restart the OpenTelemetry operator once", CMD_OTEL_RESTART, "Bash / oc")
        + pt.fold_code("YAML 4D: User workload monitoring", YAML_UWM, "YAML · Importable")
        + pt.fold_code("YAML 4E: DataScienceCluster v3", YAML_DSC, "YAML · Importable")
        + pt.fold_code("YAML 4F: Dashboard features, with Technology Preview and Developer Preview", YAML_DASHBOARD_CONFIG, "YAML · Importable")
        + pt.fold_code("Check the observability dashboards", CMD_DASHBOARDS, "Bash / oc")
        + pt.shot("cluster-metrics", "Observability metrics, Cluster tab",
                  "<strong>Observe &amp; monitor → Metrics</strong> when monitoring works. The LLM tabs fill after modules 01 and 02.")
        + pt.fold_code("YAML 4G: Projects for the other modules", YAML_PROJECTS, "YAML · Importable")
        + pt.fold_note(
            "One main project",
            "<p>All modules use the project <code>llm</code> for models, Playground, agents, guardrails, workbenches, evaluations and MLflow. MCP servers run in <code>mcp-server</code>. The other projects hold gateways and the EvalHub service.</p>",
            kind="info",
            hint="Used by every module",
        )
        + pt.fold_note(
            "MaaS needs its database next",
            '<p>MaaS waits for the <code>maas-db-config</code> Secret. <a href="../maas-guide/maas-poc-runbook.html">Module 01</a> creates the database and the Secret.</p>',
            kind="info",
            hint="Next module",
        )
        + pt.fold_note(
            "RHOAI 3.6 Platform Architecture Changes (DSC v3, NetworkPolicies, TLS &amp; Python Index)",
            (
                "<ul>"
                "<li><strong>DSC v3 (<code>datasciencecluster.opendatahub.io/v3</code>):</strong> Recommended storage version in 3.6 (v2 deprecated via conversion webhook; v1 retired). Renamed paths: <code>dashboard.standard</code> / <code>dashboard.maasPortal</code>, <code>aiHub</code> (<code>instancesNamespace</code>), <code>data.featureStore</code> / <code>data.dataRegistry</code>. Removed: <code>trainingoperator</code>, <code>llamastackoperator</code>, <code>kserve.wva</code>.</li>"
                "<li><strong>Operator-Managed NetworkPolicies (GA):</strong> All RHOAI 3.6 operands automatically reconcile least-privilege NetworkPolicies (CIS 5.3.2 / OCP 5.0 compliance) with zero manual setup.</li>"
                "<li><strong>Central TLS Profile Consistency (GA):</strong> Supported RHOAI 3.6 components inherit the cluster TLS security profile (including post-quantum ML-KEM where supported) and restart if the profile cannot be read.</li>"
                "<li><strong>Red Hat AI Monitoring Stack (GA):</strong> Prometheus + Tempo + Alertmanager + DSCI external export now GA; Loki-based MaaS showback replaces Prometheus metrics dashboard.</li>"
                "<li><strong>Red Hat AI Python Index (3.6 path):</strong> Update custom pip/mirror URLs to <code>https://packages.redhat.com/api/pypi/public-rhai/rhoai/3.6/&lt;variant&gt;/simple/</code> (e.g. <code>cuda12.9-ubi9</code>).</li>"
                "<li><strong>Server-Side Apply:</strong> Apply YAML 4F with <code>oc apply --server-side --force-conflicts -f -</code> so existing <code>notebookController</code> and <code>hardwareProfileOrder</code> settings stay intact.</li>"
                "</ul>"
            ),
            kind="info",
            hint="RHOAI 3.6 platform notes",
        )
        + '</section>'
    )

    parts.append(phase_band("Phase 3 · Dependency Verification Gate", "Direct oc Verification Commands &amp; Live Evidence", "~3 min"))

    parts.append(
        '<section id="step7" data-step="s7">'
        + sec_head("__ICO_COMP_OBSERVABILITY__", "Step 07 · Verify All Dependencies", "Confirm CSVs, CRDs, RHCL, DSC, Dashboard Flags, CephFS &amp; GPU", "s7")
        + '<p class="lede">Verify all CSVs, CRDs, RHCL, DSC, CephFS RWX, and GPU nodes.</p>'
        + pt.fold_code("Direct oc dependency verification commands (copy &amp; run)", CMD_VERIFY_DIRECT, "Bash / oc")
        + pt.shot("installed-operators", "Installed Operators page in the OpenShift console",
                  "OpenShift console: <strong>Ecosystem → Installed Operators</strong>, with the project <strong>All Projects</strong>.")
        + pt.fold_note(
            "Results on a new OpenShift 4.22.27 cluster",
            LIVE_LOG_HTML,
            kind="ok",
            hint="Expand live results",
        )
        + '</section>'
    )

    parts.append(
        '<section id="troubleshooting">'
        + sec_head("__ICO_STD_ALERT__", "Troubleshooting &amp; KB", "Operator Installation &amp; Dependency Troubleshooting")
        + '<p class="lede">Filter common OCP 4.22, RHOAI 3.6, RHCL, and GPU installation errors.</p>'
        + '<div class="fbar">'
        + '<input id="tSearch" type="search" placeholder="Filter errors (e.g. OwnNamespace, 2.25, Loki, OOM, daemonsets)...">'
        + '<button class="fpill active" data-cat="all" type="button">All</button>'
        + '<button class="fpill" data-cat="olm" type="button">OLM / Channels</button>'
        + '<button class="fpill" data-cat="rhcl" type="button">RHCL / Gateway</button>'
        + '<button class="fpill" data-cat="gpu" type="button">NFD / GPU</button>'
        + '<button class="fpill" data-cat="rhoai" type="button">RHOAI / DSC</button>'
        + '</div>'
        + '<table class="tbl" id="tTable"><thead><tr><th>Symptom / Error</th><th>Cause</th><th>Fix</th></tr></thead><tbody>'
        + '<tr data-cat="olm"><td><code>rhods-operator</code> installs 2.25.x instead of 3.6.0</td><td>Used channel <code>stable</code> (still tracks 2.25)</td><td>Patch the channel to <code>stable-3.6</code>.</td></tr>'
        + '<tr data-cat="olm"><td><code>loki-operator</code> installs v0.12.0 alpha</td><td>Resolved from <code>community-operators</code></td><td>Pin <code>source: redhat-operators</code> and <code>channel: stable-6.7</code>.</td></tr>'
        + '<tr data-cat="olm"><td>CSV stuck <code>UnsupportedOperatorGroup</code></td><td>AllNamespaces OperatorGroup on OwnNamespace-only operator (LWS/JobSet/NFD/GPU)</td><td>Recreate OperatorGroup with <code>spec.targetNamespaces: [&lt;ns&gt;]</code>.</td></tr>'
        + '<tr data-cat="olm"><td>Console redirects NFD/GPU to <code>ClusterExtensions</code></td><td>OCP 4.21–4.22 OLMv1 catalog Technology Preview</td><td>Apply the OLMv0 YAML manifests via <code>oc apply -f -</code> or Console <strong>+ Import YAML</strong>.</td></tr>'
        + '<tr data-cat="rhcl"><td><code>Kuadrant</code> stuck <code>MissingDependency</code> (policies fail open!)</td><td>RHCL started before Istio/GatewayClass CRDs existed — operator caches missing deps at startup and never retries</td><td>Ensure <code>GatewayClass/openshift-default</code> is Accepted, then <code>oc delete pod -n openshift-operators -l app=kuadrant,control-plane=controller-manager</code> (include <code>app=kuadrant</code> so Limitador is not restarted).</td></tr>'
        + '<tr data-cat="rhcl"><td>Long-running MaaS streams cut off after 45–50s on RHOAI 3.6</td><td>RHOAI 3.6 enables <code>maas-telemetry</code> by default; RHCL <code>1.5.0</code> rewrites wasm EnvoyFilter repeatedly, draining Envoy listeners</td><td>Upgrade Red Hat Connectivity Link to <strong><code>1.5.1</code> or later</strong> on channel <code>stable-1.5</code>.</td></tr>'
        + '<tr data-cat="rhcl"><td><code>kuadrant-operator-controller-manager</code> crash-loops (exit 137)</td><td>Too little CPU or memory for the number of gateways</td><td>Set <code>spec.config.resources</code> on <code>Subscription/rhcl-operator</code> as in YAML 2A.</td></tr>'
        + '<tr data-cat="rhoai"><td><code>aiHub</code> resets to <code>Removed</code> after 3.5 → 3.6 upgrade</td><td>OLM briefly serves DSC v3 with conversion=None while 3.5 operator writes v2</td><td>Run <code>rhai-cli lint --target-version 3.6.0</code> pre-upgrade and restore <code>spec.components.aiHub.managementState: Managed</code> in DSC v3 if reset.</td></tr>'
        + '<tr data-cat="gpu"><td><code>ClusterPolicy</code> invalid: <code>spec.daemonsets: Required value</code></td><td>NVIDIA GPU Operator <code>v26.7.3</code> requires <code>spec.daemonsets</code></td><td>Include <code>daemonsets.updateStrategy: RollingUpdate</code> (see YAML 3C above).</td></tr>'
        + '<tr data-cat="gpu"><td>GPU Operator pods blocked by PodSecurity Admission</td><td>Namespace lacks <code>privileged</code> PSA labels</td><td>Label <code>nvidia-gpu-operator</code> with enforce/audit/warn=<code>privileged</code>.</td></tr>'
        + '<tr data-cat="rhoai"><td>EvalHub fails with <code>mlflow_required_for_experiment</code></td><td>RHOAIENG-67534: EvalHub created before MLflow CR</td><td>Create <code>MLflow/mlflow</code> before <code>EvalHub/evalhub</code> and set <code>MLFLOW_TRACKING_URI</code>.</td></tr>'
        + '<tr data-cat="rhoai"><td><code>ValidatingAdmissionPolicy authorize-cr-writes.observability.openshift.io denied request</code></td><td>Cluster Observability Operator 1.5.8 requires explicit write permission</td><td>Apply YAML 4C. The message names any other permission that is missing.</td></tr>'
        + '<tr data-cat="rhoai"><td>DSCI reports <code>mTLS is enabled with useCertManager but cert-manager is not available</code></td><td>The OpenTelemetry operator started before OpenShift AI granted it access to cert-manager</td><td>Delete the operator pods in <code>openshift-opentelemetry-operator</code>. OLM reverts a rollout restart.</td></tr>'
        + '<tr data-cat="rhoai"><td><strong>Observe &amp; monitor → Metrics</strong> says that no dashboards were found</td><td>The dashboard operator had no permission to create them, or Perses was not ready when they were created</td><td>Apply YAML 4C, then run the block <strong>Check the observability dashboards</strong> in step 06.</td></tr>'
        + '<tr data-cat="rhoai"><td><strong>Observe &amp; monitor → Infrastructure → Quota usage</strong> shows <code>404 page not found</code></td><td>Kueue is not installed. YAML 4E sets it to <code>Removed</code></td><td>Nothing to fix. Step 06 of module 02 sets up Kueue if you want quotas.</td></tr>'
        + '<tr data-cat="rhoai"><td>The <strong>Workloads</strong> tab warns that training jobs could not be loaded</td><td>Trainer is set to <code>Removed</code>, so the cluster has no training job API</td><td>Nothing to fix. The other workloads in the list are complete.</td></tr>'
        + '<tr data-cat="rhcl"><td>The OpenShift console has no menu <strong>Connectivity Link</strong> or <strong>MCP management</strong></td><td>The operator installs its console plugin, but leaves it disabled</td><td>Run part 4 of the last block in step 04, wait for the console rollout and reload the browser tab.</td></tr>'
        + '<tr data-cat="gpu"><td><strong>GPU utilization</strong> is empty or shows an error</td><td>GPU Operator 26.7 renamed its metrics. OpenShift AI 3.6 collects the old names</td><td>Apply YAML 3C-1 and set <code>dcgmExporter.config.name</code> in the ClusterPolicy. Data appears after about a minute.</td></tr>'
        + '<tr data-cat="gpu"><td><strong>LLM Utilization → GPU utilization</strong> shows <code>Bad Request</code> when you open the page</td><td>In 3.6.0 the first query can start before the project list is loaded</td><td>Select <strong>Refresh</strong> at the top right.</td></tr>'
        + '<tr data-cat="rhoai"><td>The model, MCP and agent catalogs show an error after the cluster was stopped and started</td><td><code>Catalog/catalog</code> reports <code>DataImageInitializationFailed</code> and keeps <code>model-catalog</code> at 0 replicas</td><td>Run <strong>Restart the catalog</strong> below.</td></tr>'
        + '</tbody></table>'
        + pt.shot("infrastructure-quota-usage", "Quota usage tab with the message 404 page not found",
                  "<strong>Quota usage</strong> without Kueue. This is expected.")
        + pt.shot("llm-utilization-error", "GPU utilization panel with the message Bad Request",
                  "<strong>LLM Utilization</strong> right after you open the page. Select <strong>Refresh</strong>.")
        + pt.fold_code("Restart the catalog", CMD_CATALOG, "Bash / oc")
        + '</section>'
    )

    return "\n".join(parts)


def main() -> None:
    rail_items = [
        ("arch", "AR", "Dependency Graph"),
        ("step1", "01", "Pre-Flight & Catalog"),
        ("step2", "02", "Version Selector"),
        ("step3", "03", "Wave 1 Foundation"),
        ("step4", "04", "Wave 2 RHCL 1.5"),
        ("step5", "05", "Optional Operators"),
        ("step6", "06", "RHOAI 3.6 & DSC v3"),
        ("step7", "07", "Verify Dependencies"),
        ("troubleshooting", "TS", "Troubleshooting"),
    ]

    badges_html = (
        '<span class="chip v">Live-Tested (RHOAI 3.6.0 · OCP 4.22)</span>'
        '<span class="chip d">DSC v3 · RHCL 1.5.1+</span>'
        '<span class="chip d">Zero Wrapper Scripts</span>'
        '<span class="chip dark">Module 00 · Foundation</span>'
    )

    verified_html = pt.fold_note(
        "Execution Style: Direct oc CLI &amp; OpenShift Console (+ Import YAML)",
        (
            "<ul>"
            "<li><strong>No hidden scripts:</strong> Every command is direct <code>oc</code> and every YAML block is complete &amp; standalone for Console <strong>+ Import YAML</strong> or <code>oc apply -f -</code>.</li>"
            "<li><strong>RHOAI 3.6.0 GA Ready:</strong> Updated for <code>DataScienceCluster</code> v3 (<code>datasciencecluster.opendatahub.io/v3</code>), <code>rhai-cli</code> pre-upgrade lint, RHCL <code>1.5.1+</code>, Operator-managed NetworkPolicies, and 3.6 Dashboard UI flags.</li>"
            "<li><strong>Prefer declarative GitOps / Kustomize?</strong> Open the dedicated <a href=\"gitops-kustomize-runbook.html\"><strong>G0 · GitOps &amp; Kustomize Automation Guide</strong></a> covering <code>gitops/</code> and one package per module.</li>"
            "</ul>"
        ),
        kind="ok",
        hint="Direct CLI / YAML vs GitOps",
    )

    pt.render_subguide(
        module_id="operators",
        page_title="Platform Foundation & Operator Installation (Direct oc CLI & YAML)",
        eyebrow="Red Hat OpenShift AI 3.6 · Module 00 Direct CLI & Console YAML Runbook",
        h1="Platform Foundation & Operator Installation (CLI & YAML)",
        subtitle="Direct oc commands and Console-importable YAML for RHOAI 3.6 (DSC v3), RHCL 1.5.1+, optional GPU, and Dashboard UI.",
        badges_html=badges_html,
        skus=[
            ("ICO_RH_OPENSHIFT", "OpenShift 4.22"),
            ("ICO_RH_AI", "OpenShift AI 3.6.0"),
            ("ICO_RH_CONNECTIVITY_LINK", "Connectivity Link 1.5.3"),
        ],
        comps=[
            ("ICO_COMP_OPERATOR", "LWS · Loki · OTel"),
            ("ICO_COMP_OBSERVABILITY", "COO 1.5.8"),
            ("ICO_STD_GPU", "Optional NFD &amp; GPU"),
            ("ICO_STD_CLI", "Direct oc &amp; YAML"),
        ],
        verified_html=verified_html,
        sections_html=build_sections(),
        rail_items=rail_items,
        out_path=OUT_PATH,
    )

    res = pt.verify_html(OUT_PATH)
    print("VERIFY RESULT:", res)
    if res.get("status") != "PASS":
        sys.exit(1)


if __name__ == "__main__":
    main()
