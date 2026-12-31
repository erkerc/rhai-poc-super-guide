#!/usr/bin/env python3
"""Build Module 02: GPU Management, Hardware Profiles & Distributed Serving (OpenShift AI 3.6).

Generates:
  site/guides/gpu-management-runbook.html
"""
from __future__ import annotations

import sys
from pathlib import Path

GUIDE_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(GUIDE_DIR / "theme"))

import poc_theme as pt  # noqa: E402

HERE = Path(__file__).resolve().parent

OUT_PATH = pt.SITE_DIR / "guides/gpu-management-runbook.html"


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
# Code / YAML Snippets
# ---------------------------------------------------------------------------
CMD_VERIFY_GPU = """oc get clusterpolicy -o wide
oc get nodes -l nvidia.com/gpu.present=true \\
  -o custom-columns=NAME:.metadata.name,GPU:.status.allocatable.'nvidia\\.com/gpu',PRODUCT:.metadata.labels.'nvidia\\.com/gpu\\.product'"""

CMD_RHOAI_DASHBOARD_RESET = """# Run after NFD + NVIDIA GPU Operator reach Ready so RHOAI discovers GPUs cleanly
oc delete configmap migration-gpu-status -n redhat-ods-applications --ignore-not-found
oc rollout restart deployment/rhods-dashboard -n redhat-ods-applications
oc rollout status deployment/rhods-dashboard -n redhat-ods-applications"""

YAML_TIME_SLICING = """# 1. Create time-slicing ConfigMap in nvidia-gpu-operator namespace
apiVersion: v1
kind: ConfigMap
metadata:
  name: time-slicing-config
  namespace: nvidia-gpu-operator
data:
  l40s-4x: |-
    version: v1
    flags:
      migStrategy: none
    sharing:
      timeSlicing:
        renameByDefault: false
        failRequestsGreaterThanOne: false
        resources:
          - name: nvidia.com/gpu
            replicas: 4
---
# 2. Patch ClusterPolicy to reference the ConfigMap
# oc patch clusterpolicy gpu-cluster-policy --type merge -p \\
#   '{"spec":{"devicePlugin":{"config":{"name":"time-slicing-config","default":"l40s-4x"}}}}'
#
# 3. Label target GPU nodes or MachineSet template metadata:
# oc label nodes -l nvidia.com/gpu.product=NVIDIA-L40S nvidia.com/device-plugin.config=l40s-4x --overwrite"""

CMD_TAINT_LIVE = """oc adm taint nodes -l nvidia.com/gpu.present=true \\
  nvidia.com/gpu=present:NoSchedule --overwrite
oc get nodes -l nvidia.com/gpu.present=true \\
  -o custom-columns=NAME:.metadata.name,TAINTS:.spec.taints"""

YAML_MACHINESET_TAINT = """# Persist the GPU taint on newly provisioned or auto-scaled GPU machines
# Usage:
#   oc -n openshift-machine-api patch machineset <gpu-machineset-name> \\
#     --type merge --patch-file 02-machineset-taint.yaml
spec:
  template:
    spec:
      taints:
        - key: nvidia.com/gpu
          value: present
          effect: NoSchedule"""

CMD_CHECK_HP = """oc get hardwareprofiles -n redhat-ods-applications
oc get hardwareprofile nvidia-gpu-l40s-48gb -n redhat-ods-applications -o yaml"""

YAML_HP_L40S = (GUIDE_DIR / "manifests/qwen38-hardware-profile.yaml").read_text().rstrip()

YAML_HP_BLACKWELL = """# Tested on another OpenShift AI 3.6 cluster: HardwareProfile for AWS g7e.2xlarge (NVIDIA RTX PRO 6000 Blackwell 96GB)
apiVersion: infrastructure.opendatahub.io/v1
kind: HardwareProfile
metadata:
  name: nvidia-gpu-rtx-pro-6000-96gb
  namespace: redhat-ods-applications
  annotations:
    opendatahub.io/display-name: "NVIDIA RTX PRO 6000 96GB (g7e.2xlarge)"
    opendatahub.io/description: "Dedicated NVIDIA RTX PRO 6000 Blackwell Server Edition 96GB GPU on g7e.2xlarge (CUDA 13.2, SM120)"
    opendatahub.io/disabled: "false"
spec:
  identifiers:
    - displayName: CPU
      identifier: cpu
      resourceType: CPU
      minCount: 1
      defaultCount: 2
      maxCount: 7
    - displayName: Memory
      identifier: memory
      resourceType: Memory
      minCount: 8Gi
      defaultCount: 16Gi
      maxCount: 48Gi
    - displayName: NVIDIA GPU
      identifier: nvidia.com/gpu
      resourceType: Accelerator
      minCount: 1
      defaultCount: 1
      maxCount: 1
  scheduling:
    type: Node
    node:
      nodeSelector:
        node.kubernetes.io/instance-type: g7e.2xlarge
      tolerations:
        - key: nvidia.com/gpu
          operator: Exists
          effect: NoSchedule"""

YAML_LLMD_QWEN4_CONFIG = """# Tested on another OpenShift AI 3.6 cluster: Single-Node Topology Config for Qwen4-35B-A3B-NVFP4 on Blackwell 96GB
# Note: RHAIIS built-in vLLM 0.31.0+rhaiv.9.cuda lacks qwen4_moe & --tool-call-parser=qwen4;
#       use quay.io/eercan/vllm-openai-ocp:qwen4 via baseRefs.
apiVersion: serving.kserve.io/v1alpha2
kind: LLMInferenceServiceConfig
metadata:
  name: llmd-single-node-qwen4-ocp
  namespace: redhat-ods-applications
  labels:
    opendatahub.io/config-type: workload-single-node
    opendatahub.io/dashboard: "true"
  annotations:
    openshift.io/display-name: "Single-Node · Qwen4 OCP (vLLM Qwen4 · Blackwell 96GB)"
    openshift.io/description: "Single-node llm-d workload using quay.io/eercan/vllm-openai-ocp:qwen4 with native Qwen4 tool-calling, reasoning parser, and prefix caching on g7e.2xlarge."
spec:
  model:
    uri: ""
  replicas: 1
  template:
    containers:
    - name: main
      image: quay.io/eercan/vllm-openai-ocp:qwen4
      imagePullPolicy: IfNotPresent
      env:
      - name: PYTORCH_CUDA_ALLOC_CONF
        value: expandable_segments:True
      - name: XDG_CACHE_HOME
        value: /tmp/.cache
      - name: TRITON_CACHE_DIR
        value: /tmp/triton
      - name: FLASHINFER_WORKSPACE_DIR
        value: /tmp/flashinfer
      - name: NUMBA_CACHE_DIR
        value: /tmp/numba
      - name: VLLM_ADDITIONAL_ARGS
        value: >-
          --max-model-len 32768 --max-num-seqs 32 --gpu-memory-utilization 0.90
          --language-model-only --trust-remote-code --enable-prefix-caching
          --enable-auto-tool-choice --tool-call-parser=qwen4 --reasoning-parser=qwen4
      resources:
        requests: { cpu: "2", memory: 16Gi, nvidia.com/gpu: "1" }
        limits:   { cpu: "7", memory: 48Gi, nvidia.com/gpu: "1" }
    nodeSelector:
      node.kubernetes.io/instance-type: g7e.2xlarge
    tolerations:
    - key: nvidia.com/gpu
      operator: Exists
      effect: NoSchedule"""

YAML_HP_KUEUE = """# HardwareProfile using Kueue scheduling (mutually exclusive with scheduling.node)
apiVersion: infrastructure.opendatahub.io/v1
kind: HardwareProfile
metadata:
  name: nvidia-gpu-l40s-queued
  namespace: redhat-ods-applications
  annotations:
    opendatahub.io/display-name: "NVIDIA L40S 48GB (Kueue Managed)"
    opendatahub.io/description: "Routes workloads through team-gpu-local-queue for quota enforcement"
    opendatahub.io/disabled: "false"
spec:
  identifiers:
    - displayName: CPU
      identifier: cpu
      resourceType: CPU
      minCount: 2
      defaultCount: 4
      maxCount: 8
    - displayName: Memory
      identifier: memory
      resourceType: Memory
      minCount: 8Gi
      defaultCount: 16Gi
      maxCount: 32Gi
    - displayName: NVIDIA GPU
      identifier: nvidia.com/gpu
      resourceType: Accelerator
      minCount: 1
      defaultCount: 1
      maxCount: 1
  scheduling:
    type: Queue
    kueue:
      localQueueName: team-gpu-local-queue
      priorityClass: medium-priority"""

CMD_CHECK_PVC = """oc get storageclass ocs-storagecluster-cephfs
oc get pvc qwen3-8-27b-int4-pvc -n llm
oc get jobs -n llm -l app=hf-model-sync"""

YAML_RWX_PVC = (GUIDE_DIR / "manifests/qwen38-cache.yaml").read_text().rstrip()

YAML_HF_DOWNLOAD_JOB = (GUIDE_DIR / "manifests/qwen38-download.yaml").read_text().rstrip()

YAML_LLMISVC_PVC = (GUIDE_DIR / "manifests/qwen38-single-gpu.yaml").read_text().rstrip()

YAML_QWEN_MAAS = (GUIDE_DIR / "manifests/qwen38-maas.yaml").read_text().rstrip()

CMD_KUEUE_VERIFY = """oc get kueue -A
oc get clusterqueues,localqueues -A
oc get workloads -n gpu-team-a"""

CMD_KUEUE_ACTIVATE = """# 1. Install the Red Hat build of Kueue Operator first, then connect it
oc patch datasciencecluster default-dsc --type=merge \\
  -p '{"spec":{"components":{"kueue":{"managementState":"Unmanaged","autoCreateQueues":false}}}}'

# 2. Show queue-based hardware profiles in the dashboard (Developer Preview flag, not for production)
oc patch odhdashboardconfig odh-dashboard-config -n redhat-ods-applications --type=merge \\
  -p '{"spec":{"dashboardConfig":{"disableKueue":false}}}'

# 3. Create a project for queued work. Do not label the llm project:
#    the webhook would then reject every workload without a queue name.
oc create namespace gpu-team-a
oc label namespace gpu-team-a opendatahub.io/dashboard=true kueue.openshift.io/managed=true --overwrite"""

YAML_KUEUE_QUEUES = """apiVersion: kueue.x-k8s.io/v1beta1
kind: ResourceFlavor
metadata:
  name: nvidia-l40s-flavor
spec:
  nodeLabels:
    node.kubernetes.io/instance-type: g6e.2xlarge
  tolerations:
    - key: nvidia.com/gpu
      operator: Exists
      effect: NoSchedule
---
# Queue for workbenches and model servers. It never stops a running workload.
apiVersion: kueue.x-k8s.io/v1beta1
kind: ClusterQueue
metadata:
  name: gpu-serving-wb-cq
spec:
  namespaceSelector: {}
  preemption:
    withinClusterQueue: Never
  resourceGroups:
    - coveredResources: ["cpu", "memory", "nvidia.com/gpu"]
      flavors:
        - name: nvidia-l40s-flavor
          resources:
            - name: "cpu"
              nominalQuota: "32"
            - name: "memory"
              nominalQuota: "128Gi"
            - name: "nvidia.com/gpu"
              nominalQuota: "4"
---
# Queue for batch and training jobs, with its own quota.
# There is no cohort: Red Hat does not support shared cohorts in OpenShift AI 3.6.
apiVersion: kueue.x-k8s.io/v1beta1
kind: ClusterQueue
metadata:
  name: gpu-batch-cq
spec:
  namespaceSelector: {}
  preemption:
    withinClusterQueue: LowerPriority
  resourceGroups:
    - coveredResources: ["cpu", "memory", "nvidia.com/gpu"]
      flavors:
        - name: nvidia-l40s-flavor
          resources:
            - name: "cpu"
              nominalQuota: "16"
            - name: "memory"
              nominalQuota: "64Gi"
            - name: "nvidia.com/gpu"
              nominalQuota: "2"
---
apiVersion: kueue.x-k8s.io/v1beta1
kind: LocalQueue
metadata:
  name: team-gpu-local-queue
  namespace: gpu-team-a
spec:
  clusterQueue: gpu-serving-wb-cq"""

YAML_KUEUE_SMOKE_JOB = """# Prove Kueue admits and unsuspends a GPU batch job before scaling to teams
apiVersion: batch/v1
kind: Job
metadata:
  name: kueue-gpu-smoke
  namespace: gpu-team-a
  labels:
    kueue.x-k8s.io/queue-name: team-gpu-local-queue
spec:
  suspend: true
  template:
    spec:
      restartPolicy: Never
      containers:
        - name: check-gpu
          image: nvcr.io/nvidia/cuda:12.4.1-base-ubi9
          command: ["nvidia-smi", "-L"]
          resources:
            requests:
              cpu: "1"
              memory: 2Gi
              nvidia.com/gpu: "1"
            limits:
              cpu: "2"
              memory: 4Gi
              nvidia.com/gpu: "1" """

CMD_TWO_REPLICAS = """oc get nodes -l nvidia.com/gpu.present=true          # two nodes, each with a free GPU
oc diff -f manifests/qwen38-ha.yaml
oc apply -f manifests/qwen38-ha.yaml
oc -n llm get pods -l app.kubernetes.io/name=qwen3-8-27b-int4 -o wide -w"""

TWO_REPLICAS_NOTE = """<p>Add a second GPU node, then replace the service with the version for two replicas. The model name, the subscription and the keys stay the same. The old pod answers until a new one is ready.</p>
<div class="tw"><table><thead><tr><th>Through MaaS, 400 output tokens, no draft model</th><th>One replica</th><th>Two replicas</th></tr></thead><tbody>
<tr><td>1 request</td><td>43 tokens/s</td><td>43 tokens/s</td></tr>
<tr><td>16 parallel</td><td>519 tokens/s</td><td>516 tokens/s</td></tr>
<tr><td>32 parallel, unrelated prompts</td><td>–</td><td><strong>990 tokens/s</strong>, 16 requests on each GPU</td></tr>
<tr><td>32 parallel, prompts with the same start</td><td>–</td><td>554 tokens/s, most requests on one GPU</td></tr>
</tbody></table></div>
<div class="mini-note info"><h5>When the second GPU helps</h5>
It adds room, not speed for one user. Each replica takes 16 requests at a time, so one is enough for 16 parallel requests. The scheduler also prefers the replica that knows the start of a prompt. That saves time for agents with a long system prompt, but a load test that repeats one sentence shows little gain. One run each on December 31, 2026.</div>"""

YAML_LLMD_EPP = (GUIDE_DIR / "manifests/qwen38-ha.yaml").read_text().rstrip()

YAML_LLMD_PD = (GUIDE_DIR / "manifests/llmd-prefill-decode.yaml").read_text().rstrip()

YAML_KEDA = (GUIDE_DIR / "manifests/qwen38-keda.yaml").read_text().rstrip()

CMD_LLMD_VERIFY = """oc -n llm get llminferenceservice
oc -n llm get pods -l app.kubernetes.io/part-of=llminferenceservice

# The scheduler runs only when spec.router.scheduler is set
oc -n llm get pods -l app.kubernetes.io/component=llminferenceservice-router-scheduler

# The routing defaults of this release
oc -n redhat-ods-applications get llminferenceserviceconfig | grep eppconfig"""

CMD_TELEMETRY_CHECK = """oc -n nvidia-gpu-operator get pods -l app=nvidia-dcgm-exporter
oc -n nvidia-gpu-operator get configmap dcgm-metrics-rhoai
oc get clusterpolicy gpu-cluster-policy -o jsonpath='{.spec.dcgmExporter.config.name}{"\\n"}'"""

CMD_GPU_DASHBOARD = """# NVIDIA's dashboard for the OpenShift console, with two changes for this guide:
# - Our metrics list keeps the old names for temperature and power, which OpenShift AI 3.6 needs.
#   The exporter then drops the new names, and the original dashboard stays empty.
# - The legend shows the node. Otherwise the first GPU of every node is called "GPU 0".
curl -fsSL https://raw.githubusercontent.com/NVIDIA/dcgm-exporter/4.9.0/grafana/dcgm-exporter-dashboard.json |
  sed -e 's/DCGM_FI_DEV_GPU_TEMP_CELSIUS/DCGM_FI_DEV_GPU_TEMP/g' \\
      -e 's/DCGM_FI_DEV_BOARD_POWER_WATTS/DCGM_FI_DEV_POWER_USAGE/g' \\
      -e 's/GPU {{gpu}}/{{hostname}} GPU {{gpu}}/g' > dcgm-exporter-dashboard.json

oc -n openshift-config-managed create configmap nvidia-dcgm-exporter-dashboard \\
  --from-file=dcgm-exporter-dashboard.json --dry-run=client -o yaml | oc apply -f -
oc -n openshift-config-managed label configmap nvidia-dcgm-exporter-dashboard --overwrite \\
  console.openshift.io/dashboard=true console.openshift.io/odc-dashboard=true"""

PROMQL_QUERIES = """# GPU use in percent, per node and model
avg by (hostname, modelName) (DCGM_FI_DEV_GPU_UTIL)

# GPU memory in use, in GiB
DCGM_FI_DEV_FB_USED / 1024

# KV cache in use, from 0 to 1. Add a replica when it stays above 0.8
vllm:kv_cache_usage_perc

# Requests that wait and requests that run
vllm:num_requests_waiting
vllm:num_requests_running

# Admitted and waiting workloads in Kueue
kueue_admitted_active_workloads
kueue_pending_workloads"""

CMD_E2E_SMOKE = """#!/usr/bin/env bash
set -euo pipefail
echo "=== 1. GPU Operator & Allocatable GPUs ==="
oc get clusterpolicy -o custom-columns=NAME:.metadata.name,STATE:.status.state
oc get nodes -l nvidia.com/gpu.present=true \\
  -o custom-columns=NODE:.metadata.name,GPUS:.status.allocatable.'nvidia\\.com/gpu',MODEL:.metadata.labels.'nvidia\\.com/gpu\\.product',TAINTS:.spec.taints

echo "=== 2. OpenShift AI 3.6 Hardware Profiles ==="
oc get hardwareprofiles -n redhat-ods-applications

echo "=== 3. RWX Model Cache PVC ==="
oc get pvc qwen3-8-27b-int4-pvc -n llm

echo "=== 4. Kueue Queues ==="
oc get clusterqueues,localqueues -A

echo "=== 5. LLMInferenceService Readiness ==="
oc get llminferenceservice -n llm"""


QWEN_CACHE_NOTE = """<div class="mini-note warn"><h5>Draft model or prefix caching, not both</h5>
Qwen3.8 mixes linear and full attention. With both options on, a repeated prompt of more than about 8,000 tokens came back broken in vLLM 0.31.0. The guide uses the draft model. For many parallel agents with a long shared prompt, remove the three <code>--speculative-config</code> options and set <code>--enable-prefix-caching</code>.</div>
<div class="tw"><table><thead><tr><th>One L40S, 400 output tokens</th><th>Draft model (guide)</th><th>Prefix caching</th></tr></thead><tbody>
<tr><td>Short prompt, 1 request</td><td><strong>140 tokens/s</strong></td><td>43 tokens/s</td></tr>
<tr><td>Short prompt, 8 parallel</td><td><strong>739 tokens/s</strong></td><td>295 tokens/s</td></tr>
<tr><td>9,500 shared prompt tokens, 1 request</td><td><strong>6.0 s</strong></td><td>9.4 s</td></tr>
<tr><td>9,500 shared prompt tokens, 8 parallel</td><td>31.7 s</td><td><strong>11.5 s</strong></td></tr>
</tbody></table></div>
<p>One run each, inside the vLLM pod, without MaaS. Repeat it with your own prompts.</p>
"""


def build_sections() -> str:
    parts: list[str] = []

    # -----------------------------------------------------------------------
    # OVERVIEW + DIAGRAM 1
    # -----------------------------------------------------------------------
    parts.append(f"""
<section id="overview">
  {sec_head("__ICO_STD_GPU__", "Module 02 · Architecture", "GPU Platform Stack on OpenShift AI 3.6")}
  <p class="lede">Follow the GPU from node discovery to model serving.</p>

  <div class="map-grid">
    <a class="map-tile" href="#step1"><span class="mn">01</span><span>GPU Operator &amp; NFD</span></a>
    <a class="map-tile" href="#step2"><span class="mn">02</span><span>Node Isolation &amp; Taints</span></a>
    <a class="map-tile" href="#step3"><span class="mn">03</span><span>Hardware Profiles (v1)</span></a>
    <a class="map-tile" href="#step4"><span class="mn">04</span><span>RWX CephFS Cache</span></a>
    <a class="map-tile" href="#step5"><span class="mn">05</span><span>Quantization &amp; VRAM</span></a>
    <a class="map-tile" href="#step6"><span class="mn">06</span><span>RHBoK / Kueue Quotas</span></a>
    <a class="map-tile" href="#step7"><span class="mn">07</span><span>llm-d Distributed Serving</span></a>
    <a class="map-tile" href="#step8"><span class="mn">08</span><span>DCGM &amp; GPUaaS Telemetry</span></a>
  </div>

  {pt.slide(HERE / 'stack.yaml')}
</section>
""")

    # -----------------------------------------------------------------------
    # PHASE 1: INFRASTRUCTURE & ISOLATION
    # -----------------------------------------------------------------------
    parts.append(phase_band("Phase 1 · Cluster GPU Foundation", "Hardware Discovery, Sharing Modes &amp; Node Isolation", "~20 min"))

    # STEP 01
    gpu_sharing_table = """
<div class="tw">
<table>
  <thead><tr><th>Mode</th><th>Isolation</th><th>Supported GPUs</th><th>Best PoC Use Case</th><th>Key Caveat</th></tr></thead>
  <tbody>
    <tr><td><strong>Dedicated GPU</strong></td><td>Full SM + VRAM + Fault</td><td>All NVIDIA GPUs (L4, L40S, A100, H100, B200)</td><td>Production LLM serving (<code>vLLM</code>/<code>llm-d</code>), large fine-tuning</td><td>1 pod per physical GPU (unless using tensor parallelism across multiple GPUs)</td></tr>
    <tr><td><strong>Time-Slicing</strong></td><td>Compute slots only (shared VRAM)</td><td>All NVIDIA GPUs (including L40S, T4, L4)</td><td>Dev workbenches, lightweight embeddings, demo concurrency</td><td>No VRAM or fault isolation — one OOM kills sibling pods on the GPU</td></tr>
    <tr><td><strong>MIG Partitioning</strong></td><td>Hardware SM + HBM + Fault</td><td>A100, H100, H200, B200 only</td><td>Multi-tenant small LLMs / strict SLA isolation on 80GB+ GPUs</td><td><strong>Not supported on L40S (Ada SM89)</strong>; fixed slice profiles</td></tr>
  </tbody>
</table>
</div>
<div class="mini-note warn"><h5>OLMv1 Catalog Note on OpenShift 4.21+</h5>
On OCP 4.21+, the Technology Preview OLMv1 catalog may redirect installs for NFD in <strong>Ecosystem → Software Catalog</strong> or NVIDIA GPU Operator to <code>ClusterExtensions</code>. Disable the OLMv1 catalog before installing via the standard OLM flow.</div>
"""
    parts.append(f"""
<section id="step1" data-step="s1">
  {sec_head("__ICO_STD_GPU__", "Step 01 · Discovery", "Enable NVIDIA GPU Operator &amp; Node Feature Discovery", "s1")}
  <p class="lede">Install NFD, KMM and the NVIDIA GPU Operator. Check that the node advertises <code>nvidia.com/gpu</code>.</p>
  {pt.inline_code("Verify ClusterPolicy & GPU node discovery", CMD_VERIFY_GPU)}
  {pt.fold_note("GPU Sharing Matrix (Dedicated vs Time-Slicing vs MIG) &amp; OCP 4.21+ Note", gpu_sharing_table, kind="info", hint="Expand comparison")}
  {pt.fold_code("Post-install OpenShift AI 3.6 dashboard GPU refresh (migration-gpu-status)", CMD_RHOAI_DASHBOARD_RESET, "CLI")}
  {pt.fold_code("Optional: Enable GPU Time-Slicing (time-slicing-config + ClusterPolicy)", YAML_TIME_SLICING, "YAML / CLI")}
</section>
""")

    # STEP 02
    isolation_notes = """
<ul>
  <li><strong>Immediate vs Persistent:</strong> <code>oc adm taint nodes</code> protects running GPU nodes right away, while patching the GPU <code>MachineSet</code> ensures auto-scaled or replaced GPU nodes inherit the taint at boot.</li>
  <li><strong>Operator Pods Stay Healthy:</strong> GPU Operator DaemonSets (<code>nvidia-driver</code>, <code>dcgm-exporter</code>, <code>device-plugin</code>) ship with built-in tolerations for <code>nvidia.com/gpu</code> taints.</li>
  <li><strong>Toleration Compatibility:</strong> Using <code>operator: Exists</code> on workloads and HardwareProfiles matches both <code>nvidia.com/gpu:NoSchedule</code> and <code>nvidia.com/gpu=present:NoSchedule</code>.</li>
</ul>
"""
    parts.append(f"""
<section id="step2" data-step="s2">
  {sec_head("__ICO_STD_CLUSTER__", "Step 02 · Node Isolation", "Isolate GPU Nodes with Taints &amp; Persistent MachineSets", "s2")}
  <p class="lede">Taint the GPU node and its MachineSet so replacement nodes keep the same scheduling rule.</p>
  {pt.inline_code("Apply immediate NoSchedule taint to discovered GPU nodes", CMD_TAINT_LIVE)}
  {pt.fold_note("Why both live tainting and MachineSet patching are required", isolation_notes, kind="ok", hint="Expand details")}
  {pt.fold_code("Persistent GPU MachineSet taint patch (02-machineset-taint.yaml)", YAML_MACHINESET_TAINT, "YAML")}
</section>
""")

    # -----------------------------------------------------------------------
    # PHASE 2: HARDWARE PROFILES & RWX MODEL CACHE
    # -----------------------------------------------------------------------
    parts.append(phase_band("Phase 2 · Hardware Profiles &amp; Shared Model Storage", "OpenShift AI 3.6 HardwareProfiles &amp; Zero-Redownload RWX Caching", "~20 min"))

    # STEP 03
    hp_notes = """
<div class="mini-note ok"><h5>GA Replacement for AcceleratorProfile</h5>
<code>AcceleratorProfile</code> and <code>OdhDashboardConfig.spec.modelServerSizes</code> / <code>notebookSizes</code> are deprecated as of RHOAI 3.0. In OpenShift AI 3.6, <code>HardwareProfile</code> (<code>infrastructure.opendatahub.io/v1</code>) in <code>redhat-ods-applications</code> is the single source of truth for CPU, Memory, Accelerator bounds, and placement.</div>
<ul>
  <li><strong>Dashboard path:</strong> <strong>Settings &rarr; Environment setup &rarr; Hardware profiles</strong>.</li>
  <li><strong>Two mutually exclusive scheduling modes:</strong>
    <ul>
      <li><code>scheduling.type: Node</code> — applies explicit <code>nodeSelector</code> and <code>tolerations</code> (used for direct isolated GPU placement).</li>
      <li><code>scheduling.type: Queue</code> — assigns a Kueue <code>localQueueName</code> and optional <code>priorityClass</code>; node placement is delegated to the Queue&rsquo;s <code>ResourceFlavor</code>.</li>
    </ul>
  </li>
  <li><strong>Serving Runtime tags:</strong> Annotate custom runtimes with <code>opendatahub.io/recommended-accelerators: '["nvidia.com/gpu"]'</code> so the deployment wizard surfaces recommended GPU badges.</li>
</ul>
"""
    parts.append(f"""
<section id="step3" data-step="s3">
  {sec_head("__ICO_STD_CONTROL_PANEL__", "Step 03 · Hardware Profiles", "Create OpenShift AI 3.6 Hardware Profiles (L40S 48GB)", "s3")}
  <p class="lede">Set CPU, memory, GPU limits and placement in a <code>HardwareProfile</code>.</p>
  {pt.inline_code("Inspect installed HardwareProfiles in redhat-ods-applications", CMD_CHECK_HP)}
  {pt.fold_note("HardwareProfile Scheduling Modes &amp; Migration from AcceleratorProfile", hp_notes, kind="info", hint="Expand details")}
  {pt.fold_code("Hardware profile: NVIDIA L40S 48GB (g6e.2xlarge)", YAML_HP_L40S, "YAML")}
  {pt.fold_code("Hardware profile: NVIDIA RTX PRO 6000 Blackwell 96GB (g7e.2xlarge)", YAML_HP_BLACKWELL, "YAML · Other cluster")}
  {pt.fold_code("Alternative HardwareProfile: Kueue-Managed Queue Scheduling", YAML_HP_KUEUE, "YAML")}
</section>
""")

    # STEP 04
    rwx_notes = """
<ul>
  <li><strong>Why RWX CephFS?</strong> OpenShift Data Foundation&rsquo;s <code>ocs-storagecluster-cephfs</code> supports <code>ReadWriteMany</code>, allowing one CPU-only download Job to stage multi-gigabyte checkpoints once while <em>N</em> vLLM replicas mount the volume concurrently.</li>
  <li><strong>Zero-Redownload Restarts:</strong> When a GPU pod restarts, upgrades, or scales horizontally, vLLM loads weights directly over CephFS instead of re-fetching 15&ndash;70 GB from HuggingFace.</li>
  <li><strong>Model URI Format:</strong> <code>LLMInferenceService</code> supports <code>pvc://&lt;claim-name&gt;/&lt;path&gt;</code> alongside <code>s3://</code>, <code>oci://</code>, and <code>hf://</code>.</li>
</ul>
"""
    parts.append(f"""
<section id="step4" data-step="s4">
  {sec_head("__ICO_STD_AUTOMATION__", "Step 04 · Model Storage", "Provision RWX CephFS Model Cache &amp; Pre-Download Weights", "s4")}
  <p class="lede">Download Qwen onto a shared CephFS volume and mount it in the inference service.</p>
  {pt.inline_code("Verify CephFS StorageClass, RWX PVC, and download Job", CMD_CHECK_PVC)}
  {pt.fold_note("Why RWX Shared Caching Matters for Large LLM Rollouts", rwx_notes, kind="ok", hint="Expand benefits")}
  {pt.fold_code("RWX CephFS PersistentVolumeClaim (ocs-storagecluster-cephfs)", YAML_RWX_PVC, "YAML")}
  {pt.fold_code("UBI9 Python Pre-Download Job (RedHatAI/Qwen3.8-27B-INT4)", YAML_HF_DOWNLOAD_JOB, "YAML")}
  {pt.fold_code("LLMInferenceService Mounting Cached Weights (pvc://)", YAML_LLMISVC_PVC, "YAML")}
  {pt.fold_note("Draft model or prefix caching", QWEN_CACHE_NOTE, kind="warn", hint="Choose one")}
  {pt.fold_code("Publish Qwen through MaaS", YAML_QWEN_MAAS, "YAML")}
  {pt.shot("deployments", "Deployments page with three ready models", "<strong>AI hub → Models → Deployments</strong>. Qwen uses the L40S. The other two are simulators on CPU from modules 01 and 10.")}
</section>
""")

    # -----------------------------------------------------------------------
    # PHASE 3: QUANTIZATION & VRAM SIZING
    # -----------------------------------------------------------------------
    parts.append(phase_band("Phase 3 · Precision &amp; Capacity Planning", "Quantization Compatibility &amp; GPU Architecture Matrix", "~10 min"))

    # STEP 05
    quant_deep = """
<div class="mini-note info"><h5>What we measured</h5>
<code>Qwen3.8-27B-INT4</code> with its draft model runs on one L40S with a 32K context, 16 parallel requests and <code>--gpu-memory-utilization 0.90</code>. One request reached about 129 tokens per second. The first start took 7 to 11 minutes.</div>

<div class="mini-note warn"><h5>4-bit floating point needs Blackwell</h5>
Only Blackwell GPUs run FP4 in hardware. On an L40S or H100, vLLM runs an FP4 model with a software kernel. We use an INT4 checkpoint here.</div>

<div class="mini-note info"><h5>VRAM Sizing Formula (Single-Replica Rule of Thumb)</h5>
<code>Total VRAM &approx; (Params_B &times; Bytes_per_Param &times; 1.15) + KV_Cache_GB + 2.5 GB (CUDA graphs &amp; runtime)</code><br>
<ul>
  <li><strong>Example — <code>Qwen3.8-27B-INT4</code> (~0.55 B/param incl. scales) on 1&times; L40S 48 GB:</strong> Weights &approx; 16.5 GB + Overhead 2.5 GB = ~19 GB baseline, leaving <strong>~24&ndash;25 GB for KV cache</strong> (at <code>--gpu-memory-utilization=0.90</code> &rarr; 43.2 GB budget).</li>
  <li><strong>Same 27B model in FP16 (~2 B/param):</strong> Weights &approx; 54 GB &rarr; <strong>OOM on 1&times; L40S 48 GB</strong> (requires 2&times; L40S TP=2 or 1&times; H100 80 GB).</li>
  <li><strong>Same 27B model in FP8 (~1 B/param):</strong> Weights &approx; 27&ndash;29 GB + Overhead 2.5 GB &rarr; fits on 1&times; L40S 48 GB with ~11&ndash;12 GB KV cache (native SM89 Tensor Cores).</li>
</ul>
</div>
"""
    parts.append(f"""
<section id="step5" data-step="s5">
  {sec_head("__ICO_STD_SCALES__", "Step 05 · Quantization Matrix", "Validate Quantization, GPU Architecture &amp; VRAM Headroom", "s5")}
  <p class="lede">Check the GPU precision and leave memory for the KV cache and CUDA graphs.</p>

  <div class="tw">
  <table>
    <thead>
      <tr><th>Precision</th><th>Bytes / Param</th><th>L40S (Ada SM89 · 48 GB)</th><th>H100 / H200 (Hopper SM90 · 80–141 GB)</th><th>B200 (Blackwell SM100 · 192 GB)</th></tr>
    </thead>
    <tbody>
      <tr><td><strong>FP16 / BF16</strong></td><td><code>~2.0 B</code></td><td>Native Tensor Core (up to ~14B single GPU)</td><td>Native Tensor Core (up to ~32B single GPU)</td><td>Native Tensor Core (up to ~70B single GPU)</td></tr>
      <tr><td><strong>FP8 (W8A8)</strong></td><td><code>~1.0 B</code></td><td><strong>Native FP8 Tensor Core</strong> (sweet spot &le;27B)</td><td><strong>Native FP8 Tensor Core</strong> (sweet spot &le;70B)</td><td>Native FP8 Tensor Core</td></tr>
      <tr><td><strong>INT4 weights (W4A16)</strong></td><td><code>~0.55 B</code></td><td>Marlin W4A16 kernel (fits ~32B–70B tight)</td><td>Marlin W4A16 kernel</td><td>Marlin / FP4</td></tr>
      <tr><td><strong>FP4 (NVFP4)</strong></td><td><code>~0.55 B</code></td><td>Software kernel</td><td>Software kernel</td><td><strong>Native FP4 Tensor Core</strong></td></tr>
    </tbody>
  </table>
  </div>

  {pt.fold_note("Measured result and memory formula", quant_deep, kind="warn", hint="Expand formula &amp; examples")}
</section>
""")

    # -----------------------------------------------------------------------
    # PHASE 4: KUEUE QUOTAS & LLM-D DISTRIBUTED SERVING
    # -----------------------------------------------------------------------
    parts.append(phase_band("Phase 4 · Multi-Tenant Governance &amp; Distributed Scale-Out", "GPU quotas with Kueue &amp; llm-d routing", "~30 min"))

    # STEP 06
    kueue_notes = """
<div class="mini-note warn"><h5>Trainer v2 with Kueue: test it first</h5>
The 3.5 release notes listed Trainer v2 as incompatible with Red Hat build of Kueue 1.4 and later (RHOAIENG-87625). The 3.6 release notes do not mention the issue, so its state is not clear. We did not test this combination.</div>
<ul>
  <li><strong>Embedded Kueue Removed/Deprecated:</strong> Install the standalone <strong>Red Hat build of Kueue Operator</strong> (requires <code>cert-manager</code>) and set <code>DataScienceCluster</code> <code>kueue.managementState: Unmanaged</code>.</li>
  <li><strong>Self-Managed Queues Default:</strong> <code>autoCreateQueues</code> defaults to <code>false</code>, giving admins full GitOps control over <code>ResourceFlavor</code>, <code>ClusterQueue</code>, and <code>LocalQueue</code>. (Note: enabling <code>disableKueue: false</code> in Dashboard creates a default LocalQueue for brand-new UI projects independently of <code>autoCreateQueues</code>.)</li>
  <li><strong>Non-Preemptive Workbenches:</strong> Workbenches are <em>not suspendable</em> — their backing <code>ClusterQueue</code> <strong>must</strong> set <code>preemption.withinClusterQueue: Never</code>. Give batch jobs their own <code>ClusterQueue</code>.</li>
  <li><strong>No shared cohorts:</strong> Red Hat does not support them in OpenShift AI 3.6, so one queue can't borrow idle GPUs from another. Set each <code>nominalQuota</code> to what the team really gets. See <a href="https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/administer-managing_distributed_workloads" target="_blank" rel="noopener">the documentation</a>.</li>
  <li><strong>Webhook Enforcement Scope:</strong> Labeling a namespace <code>kueue.openshift.io/managed=true</code> activates validating webhook enforcement of <code>kueue.x-k8s.io/queue-name</code> on <code>InferenceService</code>, <code>Notebook</code>, <code>PyTorchJob</code>, <code>RayCluster</code>, and <code>RayJob</code>.</li>
</ul>
"""
    parts.append(f"""
<section id="step6" data-step="s6">
  {sec_head("__ICO_COMP_ORCHESTRATOR__", "Step 06 · GPU Governance", "Set GPU quotas with the Red Hat build of Kueue", "s6")}
  <p class="lede">In Unmanaged mode, connect a ResourceFlavor, ClusterQueue and LocalQueue to share GPU capacity.</p>
  {pt.inline_code("Verify RHBoK controller, queues, and admitted workloads", CMD_KUEUE_VERIFY)}
  {pt.fold_note("Kueue rules and limits", kueue_notes, kind="warn", hint="Read before you turn it on")}
  {pt.fold_code("Turn on Kueue in the DataScienceCluster and the dashboard (flag is Developer Preview)", CMD_KUEUE_ACTIVATE, "CLI")}
  {pt.fold_code("ResourceFlavor, two ClusterQueues (serving and batch) &amp; LocalQueue", YAML_KUEUE_QUEUES, "YAML")}
  {pt.fold_code("Verify GPU Admission with a Suspended Batch Smoke Job", YAML_KUEUE_SMOKE_JOB, "YAML")}
</section>
""")

    # STEP 07 + DIAGRAM 2
    llmd_topology_notes = """
<div class="tw">
<table>
  <thead><tr><th>Topology (<code>opendatahub.io/config-type</code>)</th><th>GPUs &amp; Network</th><th>When to Use</th><th>Dashboard / Operator Notes</th></tr></thead>
  <tbody>
    <tr><td><strong>Single-node</strong> (<code>workload-single-node</code>)</td><td>1+ GPUs · 10&ndash;25 Gbps</td><td>Models &le;30B fitting on 1 node; dev/test &amp; standard serving</td><td>Built-in default; supports <code>HardwareProfile</code> selection</td></tr>
    <tr><td><strong>Multi-node Data-Parallel</strong> (<code>workload-multi-node-data-parallel</code>)</td><td>4&ndash;8+ GPUs · 50&ndash;100 Gbps</td><td>High QPS horizontal throughput for 7B&ndash;70B models</td><td>Requires admin <code>LLMInferenceServiceConfig</code> template</td></tr>
    <tr><td><strong>Single-node P/D Disagg</strong> (<code>workload-single-node-pd</code>) Technology Preview</td><td>2&ndash;4 GPUs · <strong>RDMA (RoCE v2 / IB)</strong></td><td>Latency-sensitive / long-context RAG (30B&ndash;70B)</td><td>RDMA required for NIXL KV transfer even on 1 node (pods cannot use NVLink across processes)</td></tr>
    <tr><td><strong>Multi-node P/D Disagg</strong> (<code>workload-multi-node-data-parallel-pd</code>) Technology Preview</td><td>8+ GPUs · <strong>200&ndash;400G RDMA</strong></td><td>70B+ frontier models needing both low TTFT and low ITL</td><td>Requires <code>LeaderWorkerSet</code> when single server &gt;8 GPUs</td></tr>
    <tr><td><strong>WideEP (MoE)</strong> <span class="chip dark">Developer Preview</span></td><td>All GPUs/node · RDMA + NVLink</td><td>Very large MoE models (e.g., DeepSeek-R1) with DeepEP</td><td>One pod per node with <code>LeaderWorkerSet</code>. Not supported by Red Hat</td></tr>
  </tbody>
</table>
</div>
<div class="mini-note info"><h5>Routing changed in 3.6</h5>
The new default sends a request to a replica that already holds the same prompt start, then picks the one with the fewest tokens in progress. It uses <code>prefix-cache-affinity-filter</code> and <code>token-load-scorer</code>. OpenShift AI 3.5 used four weighted scorers. A service that you created in 3.5 keeps the old routing after the upgrade. See <a href="https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/optimize-scheduler_configuration" target="_blank" rel="noopener">the scheduler documentation</a>.</div>
<div class="mini-note warn"><h5>One replica needs no scheduler</h5>
The Qwen example leaves out <code>spec.router.scheduler</code>. With one replica there is nothing to choose, and you save the scheduler pod.</div>
<div class="mini-note info"><h5>Topology selector</h5>
The topology selector in the dashboard is a Technology Preview. Set <code>llmdTemplates: true</code> and <code>llmGatewayField: true</code> in <code>OdhDashboardConfig</code> to see it.</div>
"""
    parts.append(f"""
<section id="step7" data-step="s7">
  {sec_head("__ICO_STD_ORCHESTRATION__", "Step 07 · Distributed Serving", "Scale Beyond 1 GPU with Distributed Inference (llm-d)", "s7")}
  <p class="lede">Route requests to vLLM replicas through the inference gateway and endpoint picker.</p>

  {pt.slide(HERE / 'llm-d.yaml')}

  {pt.inline_code("Verify LLMInferenceService &amp; Endpoint Picker (EPP) scheduler logs", CMD_LLMD_VERIFY)}
  {pt.fold_note("llm-d Deployment Topology Decision Matrix &amp; Feature Flags (OpenShift AI 3.6)", llmd_topology_notes, kind="info", hint="Expand topology matrix")}
  {pt.fold_code("Topology config for Qwen4-35B-A3B-NVFP4 (Blackwell 96GB)", YAML_LLMD_QWEN4_CONFIG, "YAML · Other cluster")}
  {pt.inline_code("Use a second GPU: go to two replicas", CMD_TWO_REPLICAS)}
  {pt.fold_note("One or two GPUs: what we measured", TWO_REPLICAS_NOTE, kind="info", hint="43 to 990 tokens/s")}
  {pt.shot("infrastructure-two-gpus", "Infrastructure page: two of two accelerators in use", "<strong>Observe &amp;amp; monitor → Infrastructure</strong> with one replica on each GPU.")}
  {pt.fold_code("Two replicas with the default 3.6 routing", YAML_LLMD_EPP, "YAML")}
  {pt.fold_code("Autoscaling with KEDA: part to merge into the service", YAML_KEDA, "YAML · Part")}
  {pt.fold_code("Separate prefill and decode pods, Technology Preview (needs RDMA)", YAML_LLMD_PD, "YAML")}
</section>
""")

    # STEP 08
    parts.append(f"""
<section id="step8" data-step="s8">
  {sec_head("__ICO_COMP_OBSERVABILITY__", "Step 08 · Telemetry &amp; Validation", "Monitor DCGM / GPUaaS Metrics &amp; Run End-to-End Check", "s8")}
  <p class="lede">Check DCGM metrics in OpenShift Monitoring and the GPUaaS dashboard.</p>
  {pt.inline_code("Verify DCGM Exporter pods &amp; OpenShift AI 3.6 GPUaaS dashboard flags", CMD_TELEMETRY_CHECK)}
  {pt.shot("gpu-in-use", "Infrastructure page: one of one accelerators in use", "<strong>Observe &amp;amp; monitor → Infrastructure</strong>. vLLM reserves its memory at the start, so memory is at 86% without any request.")}
  {pt.shot("llm-utilization", "LLM Utilization tab with GPU utilization over time", "<strong>Observe &amp;amp; monitor → Metrics → LLM Utilization</strong> during a load test.")}
  {pt.shot("llm-traffic", "LLM Traffic tab with error rate, requests and tokens per second", "<strong>LLM Traffic</strong> over six hours: errors, requests and tokens per second. The peaks are load tests.")}
  {pt.shot("llm-performance", "LLM Performance tab with time to first token, request latency and inter-token latency", "<strong>LLM Performance</strong> over one hour: P50, P95 and P99 of the latency, and the KV cache below. Pick a short time range, because one slow request changes the scale.")}
  {pt.fold_code("Add NVIDIA's GPU dashboard to the OpenShift console", CMD_GPU_DASHBOARD, "Bash")}
  {pt.shot("gpu-dashboard", "NVIDIA DCGM Exporter Dashboard with the temperature of two GPUs", "OpenShift console: <strong>Observe → Dashboards → NVIDIA DCGM Exporter Dashboard</strong>, with the project <strong>All Projects</strong>. It shows temperature, power, clocks, utilization and memory. The rise on the right is a load test.")}
  {pt.fold_code("Core PromQL Queries (DCGM GPU, vLLM KV Cache, Kueue Queues)", PROMQL_QUERIES, "PromQL")}
  {pt.fold_code("Consolidated End-to-End GPU Platform Verification Script", CMD_E2E_SMOKE, "Bash")}
</section>
""")

    # -----------------------------------------------------------------------
    # TROUBLESHOOTING TABLE
    # -----------------------------------------------------------------------
    parts.append("""
<section id="troubleshooting">
  <div class="sec-head">
    <div class="sec-title-box">
      <div class="sec-ico"><img class="rh-ico s24" src="__ICO_STD_ALERT__" alt=""></div>
      <div><div class="sec-kicker">Diagnostics</div><h2>Filterable GPU, Kueue &amp; llm-d Troubleshooting</h2></div>
    </div>
  </div>
  <p class="lede">Filter by subsystem or search for the pod event.</p>

  <div class="filter-bar">
    <input id="tSearch" class="filter-input" type="search" placeholder="Filter symptoms, CRDs, or errors (e.g. OLMv1, Pending, OOM, NIXL, RHOAIENG)...">
    <button type="button" class="fpill active" data-cat="all">All</button>
    <button type="button" class="fpill" data-cat="gpu">GPU Operator</button>
    <button type="button" class="fpill" data-cat="profile">Profiles &amp; Taints</button>
    <button type="button" class="fpill" data-cat="storage">RWX &amp; VRAM</button>
    <button type="button" class="fpill" data-cat="kueue">Kueue</button>
    <button type="button" class="fpill" data-cat="llmd">llm-d</button>
  </div>

  <div class="tw">
  <table id="tTable">
    <thead><tr><th>Category</th><th>Symptom / Error</th><th>Likely Cause</th><th>Diagnostic &amp; Fix</th></tr></thead>
    <tbody>
      <tr data-cat="llmd">
        <td><span class="chip dark">vLLM</span></td>
        <td>Qwen answers the first long prompt well. The same prompt again returns repeated words, or the Playground waits forever</td>
        <td>Prefix caching. Qwen3.8 mixes linear and full attention. With <code>--enable-prefix-caching</code> and the draft model, a repeated prompt of more than about 8,000 tokens came back broken in vLLM 0.31.0</td>
        <td>Use <code>--no-enable-prefix-caching</code>, as in <code>qwen38-single-gpu.yaml</code>. Test every change with the same long prompt twice. Step 04 compares both options.</td>
      </tr>
      <tr data-cat="gpu">
        <td><span class="chip dark">GPU</span></td>
        <td>The Software Catalog redirects the NFD or NVIDIA install to <code>ClusterExtensions</code></td>
        <td>OCP 4.21+ Tech Preview OLMv1 catalog is enabled by default</td>
        <td>Disable the OLMv1 catalog, then install NFD and NVIDIA GPU Operator via standard OLM.</td>
      </tr>
      <tr data-cat="gpu">
        <td><span class="chip dark">GPU</span></td>
        <td><code>nvidia.com/gpu</code> absent in Dashboard despite healthy GPU nodes</td>
        <td>Stale <code>migration-gpu-status</code> ConfigMap in <code>redhat-ods-applications</code></td>
        <td>Run <code>oc delete cm migration-gpu-status -n redhat-ods-applications</code> and <code>oc rollout restart deploy/rhods-dashboard -n redhat-ods-applications</code>.</td>
      </tr>
      <tr data-cat="profile">
        <td><span class="chip dark">Profile</span></td>
        <td>Pod stuck <code>Pending</code>: <code>untolerated taint {nvidia.com/gpu}</code></td>
        <td>HardwareProfile missing toleration or using <code>Equal</code> with mismatched value</td>
        <td>Use <code>operator: Exists</code> for key <code>nvidia.com/gpu</code> (effect <code>NoSchedule</code>) on the <code>HardwareProfile</code> or <code>LLMInferenceService</code> pod template.</td>
      </tr>
      <tr data-cat="profile">
        <td><span class="chip dark">Profile</span></td>
        <td>Cannot set node selectors/tolerations on Kueue-enabled HardwareProfile</td>
        <td>OpenShift AI 3.6 enforces mutual exclusion between <code>Node</code> and <code>Queue</code> scheduling</td>
        <td>Move <code>nodeLabels</code> and <code>tolerations</code> into the Kueue <code>ResourceFlavor</code> referenced by the profile&rsquo;s <code>ClusterQueue</code>.</td>
      </tr>
      <tr data-cat="storage">
        <td><span class="chip dark">Storage</span></td>
        <td><code>CUDA out of memory</code> loading 27B+ model on 1&times; L40S 48GB</td>
        <td>Using FP16 (~54 GB) or oversized <code>--max-model-len</code> KV cache allocation</td>
        <td>Use an FP8 or INT4 checkpoint (e.g., <code>RedHatAI/Qwen3.8-27B-INT4</code>), lower <code>--max-model-len</code>, and tune <code>--gpu-memory-utilization=0.90</code>.</td>
      </tr>
      <tr data-cat="storage">
        <td><span class="chip dark">Storage</span></td>
        <td><code>qwen3-8-27b-int4-pvc</code> PVC stuck <code>Pending</code> or multi-replica mount fails</td>
        <td>StorageClass is RWO block (<code>ceph-rbd</code>) instead of RWX file (<code>cephfs</code>)</td>
        <td>Recreate PVC with <code>storageClassName: ocs-storagecluster-cephfs</code> and <code>accessModes: [ReadWriteMany]</code>.</td>
      </tr>
      <tr data-cat="kueue">
        <td><span class="chip dark">Kueue</span></td>
        <td>Webhook rejects Notebook/InferenceService: missing <code>queue-name</code> label</td>
        <td>Namespace has <code>kueue.openshift.io/managed=true</code> but workload lacks label or Kueue HardwareProfile</td>
        <td>Select a Kueue-enabled <code>HardwareProfile</code> in Dashboard or add <code>kueue.x-k8s.io/queue-name: team-gpu-local-queue</code> to CLI/GitOps manifests.</td>
      </tr>
      <tr data-cat="kueue">
        <td><span class="chip dark">Kueue</span></td>
        <td>Workbench pod evicted/restarted unexpectedly under GPU pressure</td>
        <td>Workbench assigned to a preemptive <code>ClusterQueue</code></td>
        <td>Move workbenches to a dedicated non-preemptive <code>ClusterQueue</code> (<code>preemption.withinClusterQueue: Never</code>); allow preemption only on batch queues.</td>
      </tr>
      <tr data-cat="kueue">
        <td><span class="chip dark">Kueue</span></td>
        <td>Trainer v2 jobs fail admission with Red Hat build of Kueue 1.4 or later</td>
        <td>Known in 3.5 as <strong>RHOAIENG-87625</strong>. The 3.6 release notes do not mention it</td>
        <td>Run the training job in a project without the Kueue label, or use <code>BatchJob</code>, <code>RayJob</code> or <code>Notebook</code>.</td>
      </tr>
      <tr data-cat="llmd">
        <td><span class="chip dark">llm-d</span></td>
        <td>Non-single-node topologies grayed out in Deploy Model wizard</td>
        <td><code>llmdTemplates</code> flag disabled or no admin <code>LLMInferenceServiceConfig</code> exists</td>
        <td>Enable <code>llmdTemplates: true</code> in <code>OdhDashboardConfig</code> and create topology configs labeled <code>opendatahub.io/config-type</code>.</td>
      </tr>
      <tr data-cat="llmd">
        <td><span class="chip dark">llm-d</span></td>
        <td>Disaggregated P/D KV-cache transfer fails or falls back to local recompute</td>
        <td>Missing RDMA (RoCE v2 / IB) between pods or <code>NixlConnector</code> hash mismatch during rolling upgrade</td>
        <td>Verify RDMA interfaces on GPU nodes (NVLink cannot cross pod boundaries) and confirm prefill/decode pods run matching vLLM image versions.</td>
      </tr>
      <tr data-cat="llmd">
        <td><span class="chip dark">llm-d</span></td>
        <td><strong>Qwen4 35B A3B crash:</strong> <code>invalid tool call parser: qwen4</code> or <code>model type qwen4_moe</code> unrecognized</td>
        <td>RHOAI 3.6 built-in RHAIIS vLLM (<code>0.31.0+rhaiv.9.cuda</code>) predates <code>Qwen4MoeForConditionalGeneration</code></td>
        <td>Create a single-node <code>LLMInferenceServiceConfig</code> (<code>llmd-single-node-qwen4-ocp</code>) using <code>quay.io/eercan/vllm-openai-ocp:qwen4</code> with writable <code>/tmp</code> cache env vars and reference it in <code>spec.baseRefs</code>. Verified on <code>g7e.2xlarge</code> Blackwell 96 GB (21.2 GiB weights + 63.2 GiB KV cache, ~138&ndash;166 tok/s).</td>
      </tr>
      <tr data-cat="profile">
        <td><span class="chip dark">Profile</span></td>
        <td>New GPU pod stuck <code>Pending: 1 Insufficient nvidia.com/gpu</code> during <code>LLMInferenceService</code> update</td>
        <td>The default update starts the new pod first, but the old pod still holds the only GPU</td>
        <td>Set <code>spec.rolloutStrategy</code> to <code>maxSurge: 0</code> and <code>maxUnavailable: 1</code>, as in the Qwen example. The model is offline while the new pod loads.</td>
      </tr>
      <tr data-cat="profile">
        <td><span class="chip dark">Serving</span></td>
        <td>The pod restarts after about 10 minutes, before the model has loaded</td>
        <td>The startup probe allows 60 checks of 10 seconds. A slow first read from CephFS can use most of it</td>
        <td>Check <code>oc -n llm logs</code> for load progress. The second start is faster. Red Hat advises against changing the probe values.</td>
      </tr>
      <tr data-cat="gpu">
        <td><span class="chip dark">GPU</span></td>
        <td>GPU charts in the dashboard are empty or show an error</td>
        <td>GPU Operator 26.7 renamed its metrics</td>
        <td>Apply YAML 3C-1 from <a href="platform-operators-runbook.html">module 00</a>.</td>
      </tr>
      <tr data-cat="gpu">
        <td><span class="chip dark">GPU</span></td>
        <td>The NVIDIA dashboard in the OpenShift console says <strong>No datapoints found</strong></td>
        <td>The original file uses metric names that the exporter drops when it also exports the old names, or a single project is selected</td>
        <td>Create the dashboard with the command in step 08, which changes the names. Then choose <strong>All Projects</strong>.</td>
      </tr>
    </tbody>
  </table>
  </div>
</section>
""")

    # -----------------------------------------------------------------------
    # SOURCES
    # -----------------------------------------------------------------------
    sources_body = """
<ul>
  <li><a href="https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/configure-header_set_up_hardware_profiles_and_accelerators" target="_blank" rel="noopener">Hardware profiles and accelerators (3.6)</a></li>
  <li><a href="https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/deploy-assembly_llmd_deployment_patterns" target="_blank" rel="noopener">llm-d deployment patterns (3.6)</a></li>
  <li><a href="https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/optimize-scheduler_configuration" target="_blank" rel="noopener">Inference scheduler (3.6)</a></li>
  <li><a href="https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/optimize-llmd_configure_keda_autoscaling" target="_blank" rel="noopener">KEDA autoscaling (3.6)</a></li>
  <li><a href="https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/optimize-advanced_inference_settings" target="_blank" rel="noopener">Shutdown and probe settings (3.6)</a></li>
  <li><a href="https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/deploy-configure_shared_model_storage" target="_blank" rel="noopener">Shared model cache (3.6)</a></li>
  <li><a href="https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/administer-managing_workloads_with_kueue" target="_blank" rel="noopener">Red Hat build of Kueue (3.6)</a></li>
  <li><a href="https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/whats_new-red_hat_openshift_ai_3_6_release_notes" target="_blank" rel="noopener">Release notes (3.6)</a></li>
  <li><a href="https://docs.nvidia.com/datacenter/dcgm/latest/installation/install-dcgm-exporter.html" target="_blank" rel="noopener">NVIDIA DCGM Exporter</a></li>
  <li><a href="https://docs.nvidia.com/datacenter/cloud-native/openshift/latest/enable-gpu-monitoring-dashboard.html" target="_blank" rel="noopener">NVIDIA GPU dashboard for OpenShift</a></li>
</ul>
"""

    rhoai_36_gpu_yaml = """# 1. Shared model cache: turn on the feature first. It is off by default.
#    oc patch datasciencecluster default-dsc --type=merge -p \\
#      '{"spec":{"components":{"kserve":{"modelCache":{"managementState":"Managed","cacheSize":"100Gi","nodeNames":["<node>"]}}}}}'
#    The cache serves InferenceService objects. sourceModelUri must match storageUri.
apiVersion: serving.kserve.io/v1alpha1
kind: LocalModelNamespaceCache
metadata:
  name: qwen3-8-27b-cache
  namespace: llm
spec:
  sourceModelUri: hf://RedHatAI/Qwen3.8-27B-INT4
  modelSize: 25Gi
  pvcRef: shared-model-cache
---
# 2. Cluster-wide serving runtime. List them: oc get clusterservingruntimes
apiVersion: serving.kserve.io/v1beta1
kind: InferenceService
metadata:
  name: qwen-runtime-example
  namespace: llm
spec:
  predictor:
    model:
      modelFormat:
        name: vLLM
      runtime: v3-6-0-csr-kserve-vllm-cuda
      storageUri: pvc://qwen3-8-27b-int4-pvc/Qwen3.8-27B-INT4
      resources:
        limits:
          nvidia.com/gpu: "1"
---
# 3. Hardware profile for a MIG slice with DRA (Technology Preview)
#    The ResourceClaimTemplate must already exist in the project of the workload.
apiVersion: infrastructure.opendatahub.io/v1
kind: HardwareProfile
metadata:
  name: nvidia-mig-dra-profile
  namespace: redhat-ods-applications
  annotations:
    opendatahub.io/display-name: NVIDIA MIG slice (DRA)
spec:
  identifiers: []
  dra:
    resourceClaimTemplateName: mig-1g-10gb-claim-template"""

    rhoai_36_gpu_notes = """<ul>
  <li><strong>Cluster-wide serving runtimes:</strong> name a runtime such as <code>v3-6-0-csr-kserve-vllm-cuda</code> in an <code>InferenceService</code>. You no longer need a <code>ServingRuntime</code> in every project.</li>
  <li><strong>Shared model cache:</strong> <code>LocalModelNamespaceCache</code> with <code>pvcRef</code> imports a model once to an RWX volume. Turn on <code>kserve.modelCache</code> first.</li>
  <li><strong>KEDA replaces the Workload Variant Autoscaler:</strong> remove <code>kserve.wva</code> and set <code>spec.scaling.keda</code> in the service.</li>
  <li><strong>Updates on one GPU:</strong> <code>spec.rolloutStrategy</code> sets <code>maxSurge</code> and <code>maxUnavailable</code>. You no longer patch the Deployment.</li>
  <li><strong>llm-d 1.0:</strong> new default routing, an OpenAI-compatible batch API at <code>/v1/batches</code> (Technology Preview), and separate prefill and decode pods over RDMA (Technology Preview on OpenShift). See <a href="https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/deploy-llmd_overview" target="_blank" rel="noopener">the llm-d overview</a>.</li>
  <li><strong>Kueue:</strong> a new <strong>Quota usage</strong> tab under <em>Observe &amp; monitor → Infrastructure</em>. Without Kueue it shows <code>404 page not found</code>.</li>
  <li><strong>Intel Gaudi is deprecated.</strong> Red Hat plans to remove it in 3.7.</li>
</ul>"""

    parts.append(f"""
<section id="rhoai36">
  {sec_head("__ICO_RH_AI__", "What changed", "GPU and serving changes in OpenShift AI 3.6")}
  <p class="lede">Read this if you know the 3.5 version of this module.</p>
  {pt.fold_note("List of changes", rhoai_36_gpu_notes, kind="info", hint="7 changes")}
  {pt.fold_code("Examples: model cache, serving runtime and MIG profile", rhoai_36_gpu_yaml, "YAML")}
</section>
""")

    parts.append(f"""
<section id="audit">
  {sec_head("__ICO_STD_CHECKLIST__", "Governance &amp; Provenance", "Sources and references")}
  <p class="lede">See the documentation for GPU scheduling and serving.</p>
  {pt.fold_note("Documentation for this module", sources_body, kind="ok", hint="Expand sources")}
</section>
""")

    return "\n".join(parts)


def main() -> None:
    rail_items = [
        ("overview", "00", "Overview & Stack"),
        ("step1", "01", "GPU Operator & NFD"),
        ("step2", "02", "Node Isolation"),
        ("step3", "03", "Hardware Profiles"),
        ("step4", "04", "RWX Model Cache"),
        ("step5", "05", "Quantization & VRAM"),
        ("step6", "06", "RHBoK / Kueue"),
        ("step7", "07", "llm-d Serving"),
        ("step8", "08", "Telemetry & Verify"),
        ("rhoai36", "36", "What changed in 3.6"),
        ("troubleshooting", "TS", "Troubleshooting"),
        ("audit", "AU", "Sources"),
    ]

    badges_html = (
        '<span class="chip v">OpenShift AI 3.6.0 · vLLM 0.31</span>'
        '<span class="chip d">OCP 4.22 · llm-d 1.0</span>'
        '<span class="chip v">One L40S 48GB</span>'
        '<span class="chip tp">KEDA · Kueue · MIG</span>'
        '<span class="chip dark">Module 02 · Serving</span>'
    )

    verified_html = pt.fold_note(
        "What this module was tested on",
        (
            "<ul>"
            "<li><strong>Platform:</strong> OpenShift 4.22 and OpenShift AI 3.6.0.</li>"
            "<li><strong>GPU node:</strong> one AWS <code>g6e.2xlarge</code> with an NVIDIA L40S 48 GB.</li>"
            "<li><strong>Storage:</strong> ODF CephFS, storage class <code>ocs-storagecluster-cephfs</code>.</li>"
            "<li><strong>Not run:</strong> KEDA, Kueue, prefill and decode, and MIG. They need more GPUs or other GPU types.</li>"
            "</ul>"
        ),
        kind="ok",
        hint="Tested and not tested",
    )

    pt.render_subguide(
        module_id="gpu",
        page_title="GPU Management, Hardware Profiles & Distributed Serving",
        eyebrow="Red Hat OpenShift AI 3.6 · Module 02 Runbook",
        h1="GPU Management, Hardware Profiles & Distributed Serving",
        subtitle='Set up the GPU node, download Qwen to shared storage and serve it with llm-d.',
        badges_html=badges_html,
        skus=[
            ("ICO_RH_OPENSHIFT", "OpenShift 4.22"),
            ("ICO_RH_AI", "OpenShift AI 3.6.0"),
        ],
        comps=[
            ("ICO_STD_GPU", "NVIDIA GPU Operator"),
            ("ICO_COMP_OPERATOR", "NFD & KMM"),
            ("ICO_COMP_ORCHESTRATOR", "RHBoK (Kueue)"),
            ("ICO_COMP_OBSERVABILITY", "DCGM & llm-d EPP"),
        ],
        verified_html=verified_html,
        sections_html=pt.cluster_execution("gpu") + build_sections(),
        rail_items=rail_items,
        out_path=OUT_PATH,
    )

    res = pt.verify_html(OUT_PATH)
    print("VERIFY RESULT:", res)


if __name__ == "__main__":
    main()
