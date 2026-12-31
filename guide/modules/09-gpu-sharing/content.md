# GPU sharing: MIG, time-slicing and hardware profiles

## Choose a sharing mode {#modes kicker="Choose" icon="ICO_STD_SCALES" nav="Choose a mode" num="–"}

Commands assume that the NVIDIA GPU Operator runs in `nvidia-gpu-operator`. For serving on whole GPUs with llm-d, Kueue and shared weights, use [module 02](gpu-management-runbook.html).

> [!WARNING] Not run on a cluster yet
> Commands and manifests come from the NVIDIA and Red Hat documentation in [Sources and gaps](#sources). Nobody has run this module on H100, H200 or B300 nodes. If you do, record the result in `module.json`.

> [!NOTE] One L40S, as in the rest of this guide
> The L40S has no MIG. Only time-slicing works there, and it gives no memory protection. Qwen from module 02 uses almost all of the 48 GB, so don't share its GPU: a second model on it would fail to start or stop Qwen.

Enter your nodes' real `nvidia.com/gpu.product` values. Step 1 shows how to read them. The code blocks below follow.

<!-- variables -->

<!-- diagram: diagram.svg | From GPU settings to a hardware profile | Select a box | You set a ClusterPolicy value and a node label. The operator does the rest, and OpenShift AI publishes the result. -->

H100, H200 and B300 support both sharing mechanisms. They solve different problems, and you can stack them: MIG first, then time-slice each MIG instance.

|   | MIG | Time-slicing | MIG + time-slicing |
| --- | --- | --- | --- |
| What it does | Splits one GPU into up to 7 hardware instances, each with dedicated SMs, memory, L2 and copy engines | Advertises one GPU as N schedulable replicas; CUDA time-multiplexes their processes | Each MIG instance is advertised as N replicas |
| Memory and fault isolation | Yes, enforced in hardware | None. One pod can exhaust memory for all the others | Between instances yes, inside an instance no |
| Kubernetes resource | `nvidia.com/gpu` (single strategy) or `nvidia.com/mig-<profile>` (mixed) | `nvidia.com/gpu`, or `nvidia.com/gpu.shared` when renamed | Same names as MIG, multiplied by replicas |
| Reconfiguration cost | GPU workloads on the node must stop; MIG Manager restarts GPU operands | Device plugin reload, seconds; running pods are not evicted | Both |
| Good fit | Serving several small or medium models with predictable latency; multi-tenant notebooks | Dev notebooks, bursty low-duty jobs, demos | Dense dev environments on large B300 or H200 slices |
| Watch out for | No NCCL, so no tensor parallelism across MIG instances. One instance per model replica. | vLLM preallocates memory: set `--gpu-memory-utilization` so all replicas together stay under 1.0 | All of the left, compounded |

> [!NOTE] Rule of thumb for LLM serving
> Use full GPUs (or tensor parallel across full GPUs) for anything that needs more than one 4g slice. Use MIG for 7B–30B class models that fit in one slice. Keep time-slicing out of latency-sensitive production serving.

## Before you start {#prepare step kicker="Prepare" icon="ICO_STD_CHECKLIST" nav="Before you start" num="1"}

1.  **Operators are installed and healthy.** Node Feature Discovery and the NVIDIA GPU Operator, with a `ClusterPolicy` in state `ready`. B300 needs GPU Operator 25.10.0 or later (the release that added HGX B300 and its MIG profiles).

    ```bash title="check operators"
    # GPU Operator version and ClusterPolicy state
    oc get csv -n nvidia-gpu-operator | grep -i gpu-operator
    oc get clusterpolicy gpu-cluster-policy -o jsonpath='{.status.state}{"\n"}'

    # Current MIG strategy (single is the default)
    oc get clusterpolicy gpu-cluster-policy -o jsonpath='{.spec.mig.strategy}{"\n"}'
    ```

2.  **Inventory your GPU nodes.** Note each node's `nvidia.com/gpu.product` value and enter it in the fields at the top of this page. GPU Feature Discovery derives it from the GPU name, so an `NVIDIA H100 80GB HBM3` becomes `NVIDIA-H100-80GB-HBM3`.

    ```bash title="inventory"
    oc get nodes -l nvidia.com/gpu.present=true \
      -L nvidia.com/gpu.product -L nvidia.com/gpu.count \
      -L nvidia.com/mig.capable -L nvidia.com/mig.config -L nvidia.com/mig.config.state
    ```

3.  **Read the PCI device IDs** from the driver pod. You need them only for custom MIG layouts that must target one GPU model (step 3).

    ```bash title="device ids"
    export NODE_NAME=gpu-worker-0.example.com
    DRIVER_POD=$(oc get pods -n nvidia-gpu-operator -l app=nvidia-driver-daemonset \
      --field-selector spec.nodeName=$NODE_NAME -o name)

    oc exec -n nvidia-gpu-operator $DRIVER_POD -c nvidia-driver-ctr -- \
      nvidia-smi --query-gpu=index,name,pci.device_id,memory.total,mig.mode.current --format=csv
    ```

    Device IDs used in NVIDIA's own default MIG config: H100 80GB `0x233010DE` / `0x233110DE`, H100 NVL 94GB `0x232110DE`, H200 and H200 NVL `0x233510DE` / `0x233B10DE`, B300 `0x318210DE`. Trust your own `nvidia-smi` output over this list.

4.  **Plan a window.** MIG changes require that nothing holds the GPUs. MIG Manager stops the GPU Operator's own clients (device plugin, DCGM, GFD) for you, but not your workloads. Scale InferenceServices and workbenches off the node, or drain it.

    ```bash title="drain"
    # Multi-node cluster: move user workloads away (GPU Operator pods are DaemonSets and stay)
    oc adm cordon $NODE_NAME
    oc adm drain $NODE_NAME --ignore-daemonsets --delete-emptydir-data --timeout=10m

    # Confirm no user pod still requests a GPU on the node
    oc get pods -A --field-selector spec.nodeName=$NODE_NAME -o json \
      | jq -r '.items[] | select([.spec.containers[].resources.limits // {} | keys[]] | any(startswith("nvidia.com/"))) | "\(.metadata.namespace)/\(.metadata.name)"'
    ```

    On single-node OpenShift you cannot drain; stop the GPU workloads instead. Uncordon after the MIG state reaches `success`.

> [!WARNING] Hopper and Blackwell MIG mode is not persistent across reboots
> Unlike A100, enabling MIG on H100, H200 and B300 does not need a GPU reset, but the mode lives only as long as the driver is loaded. On OpenShift this is fine: MIG Manager re-applies whatever `nvidia.com/mig.config` label the node carries after every driver start.

## Profile reference and slice explorer {#profiles kicker="Reference" icon="ICO_STD_GPU" nav="MIG profiles" num="–"}

A MIG profile name reads `<compute slices>g.<memory>gb`. Each of these GPUs has 7 compute slices and 8 memory slices. Pick a GPU and a layout to see which slices it consumes, what an 8-GPU node advertises, and the label to apply. Slice positions are illustrative; the driver picks the actual placement.

<!-- include: explorer.html -->

### Profiles per GPU

From the NVIDIA MIG User Guide (release 615) for H100 and H200. B300 is not yet in that guide; its profiles and instance counts come from the GPU Operator 25.10.0 release notes and NVIDIA's default mig-parted config, and the fractions follow the same geometry as B200.

| Slices (compute / memory) | H100 80GB | H100 NVL 94GB | H200 141GB | B300 269GB | Max per GPU |
| --- | --- | --- | --- | --- | --- |
| 1/7 SM, 1/8 mem | 1g.10gb | 1g.12gb | 1g.18gb | 1g.34gb | 7 |
| 1/7 SM, 1/8 mem + media engines | 1g.10gb+me | 1g.12gb+me | 1g.18gb+me | 1g.34gb+me | 1 |
| 1/7 SM, 2/8 mem | 1g.20gb | 1g.24gb | 1g.35gb | 1g.67gb | 4 |
| 2/7 SM, 2/8 mem | 2g.20gb | 2g.24gb | 2g.35gb | 2g.67gb | 3 |
| 3/7 SM, 4/8 mem | 3g.40gb | 3g.47gb | 3g.71gb | 3g.135gb | 2 |
| 4/7 SM, 4/8 mem | 4g.40gb | 4g.47gb | 4g.71gb | 4g.135gb | 1 |
| 7/7 SM, full memory | 7g.80gb | 7g.94gb | 7g.141gb | 7g.269gb | 1 |

Built-in `nvidia.com/mig.config` labels exist for every row: `all-<profile>` (with `+me` written as `.me`, e.g. `all-1g.18gb.me`), plus `all-balanced`, `all-enabled` and `all-disabled`. `all-balanced` is 2× 1g + 1× 2g + 1× 3g on all four GPUs.

> [!NOTE] Why 3g and 4g have the same memory
> A 3g instance takes half the memory but only 3 of 7 compute slices. Two 3g instances fit one GPU; a 4g leaves room only for a 3g. For memory-bound LLM serving, 3g is usually the better slice.

## Enable MIG {#mig step kicker="Partition" icon="ICO_STD_HIERARCHY" nav="Enable MIG" num="2"}

MIG on OpenShift is driven by two settings: a cluster-wide **advertisement strategy** in the `ClusterPolicy`, and a per-node `nvidia.com/mig.config` **label** that MIG Manager watches.

### Pick the strategy

| Strategy | Pods request | Layouts allowed | Choose it when |
| --- | --- | --- | --- |
| `single` | `nvidia.com/gpu: 1`, steered by a `nodeSelector` on `nvidia.com/gpu.product: <product>-MIG-<profile>` | Homogeneous only: every GPU on the node gets the same profile. `all-balanced` is not valid. | Large clusters with node pools per slice size; existing manifests that already ask for `nvidia.com/gpu` |
| `mixed` | `nvidia.com/mig-3g.40gb: 1` (profile in the resource name) | Any valid combination, per GPU; also MIG on some GPUs and full GPUs on others | Few GPU nodes that must serve many slice sizes. The usual choice for OpenShift AI. |

The strategy is cluster-wide. If you run B300 nodes with `all-balanced` and H100 nodes with `all-3g.40gb`, use `mixed` for both.

### Apply it

1.  **Set the strategy** on the ClusterPolicy. The device plugin and GFD roll out again; allow 10–20 minutes on a large cluster before troubleshooting.

    ```bash title="set strategy"
    STRATEGY=mixed
    oc patch clusterpolicy/gpu-cluster-policy --type=json \
      -p='[{"op":"replace","path":"/spec/mig/strategy","value":"'$STRATEGY'"}]'

    oc get clusterpolicy gpu-cluster-policy -o jsonpath='{.status.state}{"\n"}'   # wait for: ready
    ```

2.  **Check which layouts the node offers.** With GPU Operator 26.3.0 or later, MIG Manager discovers the GPUs through NVML and writes a per-node ConfigMap named `<node-name>-mig-config`. Older operators, or 535-branch drivers, fall back to the static `default-mig-parted-config`.

    ```bash title="list layouts"
    # 26.3+: generated per-node config
    oc get configmap -n nvidia-gpu-operator ${NODE_NAME}-mig-config -o yaml | grep -E '^ {6}[a-z0-9.-]+:$'

    # Older operators: static config
    oc get configmap -n nvidia-gpu-operator default-mig-parted-config -o yaml | grep -E '^ {6}[a-z0-9.-]+:$'
    ```

3.  **Label the node** with the layout for its GPU model. Pick one line per node.

    ```bash title="label node"
    # H100 80GB
    oc label node $NODE_NAME nvidia.com/mig.config=all-3g.40gb --overwrite     # 2 x 3g.40gb per GPU
    # H100 NVL 94GB
    oc label node $NODE_NAME nvidia.com/mig.config=all-3g.47gb --overwrite     # 2 x 3g.47gb per GPU
    # H200 141GB
    oc label node $NODE_NAME nvidia.com/mig.config=all-2g.35gb --overwrite     # 3 x 2g.35gb per GPU
    # B300 269GB
    oc label node $NODE_NAME nvidia.com/mig.config=all-balanced --overwrite    # 2x 1g.34gb + 2g.67gb + 3g.135gb (mixed only)
    ```

    For many nodes of the same model, label by selector instead of by name:

    ```bash title="label by product"
    oc label nodes -l nvidia.com/gpu.product={{H200}} \
      nvidia.com/mig.config=all-2g.35gb --overwrite
    ```

4.  **Watch MIG Manager.** The `nvidia.com/mig.config.state` label moves from `pending` to `success` (or `failed`, see Troubleshoot).

    ```bash title="watch"
    oc -n nvidia-gpu-operator logs ds/nvidia-mig-manager --all-containers -f --prefix

    oc get node $NODE_NAME -L nvidia.com/mig.config -L nvidia.com/mig.config.state -w
    ```

5.  **Verify** what the node now advertises, and the instances on the GPUs.

    ```bash title="verify"
    # Allocatable MIG resources (mixed) or nvidia.com/gpu count (single)
    oc get node $NODE_NAME -o jsonpath='{.status.allocatable}' | jq 'with_entries(select(.key|startswith("nvidia.com/")))'

    # MIG labels written by GFD (count, memory, SMs per profile)
    oc get node $NODE_NAME --show-labels | tr ',' '\n' | grep -E 'nvidia.com/(mig|gpu.product)'

    # GPU instances as the driver sees them
    oc exec -n nvidia-gpu-operator $DRIVER_POD -c nvidia-driver-ctr -- nvidia-smi mig -lgi
    ```

    An 8× B300 node on `all-balanced` with the mixed strategy should show `nvidia.com/mig-1g.34gb: 16`, `nvidia.com/mig-2g.67gb: 8` and `nvidia.com/mig-3g.135gb: 8`. Uncordon the node once the state is `success`.

> [!NOTE] Autoscaled MachineSets
> Put the `nvidia.com/mig.config` label in the MachineSet template (`spec.template.spec.metadata.labels`) so new nodes come up already partitioned.

## Custom MIG layouts {#custom-mig step kicker="Partition" icon="ICO_STD_CONTROL_PANEL" nav="Custom layouts" num="3"}

The built-in labels cover homogeneous layouts and `all-balanced`. Anything else, like one 4g plus one 3g per GPU, or MIG on half of a node's GPUs, needs your own mig-parted config.

> [!WARNING] A custom ConfigMap replaces the generated one
> MIG Manager then knows only the layouts in your file. Start from the node's generated config so `all-disabled` and the `all-*` layouts remain available, then append.

1.  **Export the generated config** as a starting point. Check the data key name first; it is normally `config.yaml`.

    ```bash title="export"
    oc get configmap -n nvidia-gpu-operator ${NODE_NAME}-mig-config -o jsonpath='{.data}' | jq 'keys'
    oc get configmap -n nvidia-gpu-operator ${NODE_NAME}-mig-config \
      -o jsonpath='{.data.config\.yaml}' > custom-mig-config.yaml
    ```

2.  **Append your layouts** under `mig-configs`. A `device-filter` lets one layout name carry a different geometry per GPU model, so the same label works on H100, H200 and B300 nodes. The sum per GPU must stay within 7 compute and 8 memory slices.

    ```yaml title="custom-mig-config.yaml (appended entries)" file="../../manifests/gpu-sharing/custom-mig-config.yaml" fold
    ```

3.  **Create the ConfigMap and point the ClusterPolicy at it.**

    ```bash title="apply custom config"
    oc create configmap custom-mig-parted-config -n nvidia-gpu-operator \
      --from-file=config.yaml=custom-mig-config.yaml

    oc patch clusterpolicy/gpu-cluster-policy --type=merge \
      -p '{"spec":{"migManager":{"config":{"name":"custom-mig-parted-config","default":"all-disabled"}}}}'
    ```

4.  **Label the node** with the new layout name and watch it as in step 2.

    ```bash title="label custom"
    oc label node $NODE_NAME nvidia.com/mig.config=inference-4g-3g --overwrite
    ```

> [!NOTE] Validate placements before a change window
> On a GPU already in MIG mode, `nvidia-smi mig -lgipp` in the driver pod lists every legal placement per profile. If a layout is illegal, MIG Manager sets the state to `failed` and restores the previous clients; nothing is left half-applied.

> [!WARNING] MIG and full GPUs on one node
> With drivers 570.124.06 through 570.158.01, pods could stay `Pending` on nodes mixing MIG slices and full GPUs (layouts like `b300-half-1g`). NVIDIA recommends 570.172.08 or later.

## Enable time-slicing {#time-slicing step kicker="Oversubscribe" icon="ICO_STD_RECYCLE" nav="Time-slicing" num="4"}

Time-slicing is configured on the device plugin, not on MIG Manager: one ConfigMap holds named sharing configs, and a per-node `nvidia.com/device-plugin.config` label picks one. It works on whole GPUs and on MIG instances.

> [!CAUTION] There is no memory isolation between replicas
> The replica count only changes how many pods the scheduler will place. Each pod still sees the whole GPU's (or MIG instance's) memory. For vLLM, give every replica `--gpu-memory-utilization` of roughly `0.9 / replicas`, or the first pod takes everything and the rest fail to start.

1.  **Confirm GPU Feature Discovery is on** (it is by default). It writes the `-SHARED` product labels you will select on later.

    ```bash title="gfd"
    oc get clusterpolicy gpu-cluster-policy -o jsonpath='{.spec.gfd.enable}{"\n"}'   # expect: true
    ```

2.  **Create the sharing configs.** Key names are yours; they become label values. Replica counts below aim at roughly 20 GB (H100, H200) or 33 GB (B300) of memory per replica; tune for your models. The MIG entries apply on nodes that are already partitioned with the mixed strategy.

    ```yaml title="device-plugin-config.yaml" file="../../manifests/gpu-sharing/device-plugin-config.yaml" fold
    ```

    `failRequestsGreaterThanOne: true` rejects pods that ask for two replicas, because two replicas of one GPU are not twice the compute. NVIDIA recommends it; it defaults to `false` only for backward compatibility. Set `renameByDefault: true` instead if you want shared GPUs exposed as a separate resource, `nvidia.com/gpu.shared`.

3.  **Create it and register it** with the ClusterPolicy. Leave `default` unset so nodes without a label stay unshared.

    ```bash title="register"
    oc apply -f device-plugin-config.yaml

    oc patch clusterpolicy gpu-cluster-policy -n nvidia-gpu-operator --type=merge \
      -p '{"spec":{"devicePlugin":{"config":{"name":"device-plugin-config"}}}}'
    ```

4.  **Label the nodes.** Label by product so every node of that model picks up the same config.

    ```bash title="label for time-slicing"
    oc label --overwrite nodes -l nvidia.com/gpu.product={{H100}} nvidia.com/device-plugin.config=h100-ts-4
    oc label --overwrite nodes -l nvidia.com/gpu.product={{H200}} nvidia.com/device-plugin.config=h200-ts-7
    oc label --overwrite nodes -l nvidia.com/gpu.product={{B300}} nvidia.com/device-plugin.config=b300-ts-8

    # MIG + time-slicing: the node is already on mig.config=all-balanced
    oc label --overwrite node $NODE_NAME nvidia.com/device-plugin.config=b300-balanced-ts
    ```

    Label the full-GPU nodes before any time-slice config is applied: afterwards their product label carries `-SHARED` and the selector above no longer matches them.

5.  **Verify.** Capacity multiplies, and GFD adds `-SHARED` plus a replica count.

    ```bash title="verify time-slicing"
    oc get node $NODE_NAME -o jsonpath='{.status.capacity}' | jq 'with_entries(select(.key|startswith("nvidia.com/")))'
    # 8 x H200 with h200-ts-7  ->  "nvidia.com/gpu": "56"

    oc get node $NODE_NAME -L nvidia.com/gpu.product -L nvidia.com/gpu.replicas -L nvidia.com/device-plugin.config
    ```

> [!NOTE] Removing the label
> (`oc label node $NODE_NAME nvidia.com/device-plugin.config-`) returns the node to the ClusterPolicy default, which is no sharing unless you set `devicePlugin.config.default`.

## Create hardware profiles {#hardware-profiles step kicker="Publish" icon="ICO_RH_AI" nav="Hardware profiles" num="5"}

A `HardwareProfile` (`infrastructure.opendatahub.io/v1`) is what data scientists pick when they create a workbench or deploy a model. It sets the resource requests and limits and either node selectors and tolerations, or a Kueue LocalQueue. Profiles in `redhat-ods-applications` are visible across the platform.

### What each profile must contain

The identifier is the extended resource the pod requests; the node selector keeps it off the wrong GPU model. This is the whole design:

| Mode | Accelerator identifier | Node selector | Max count |
| --- | --- | --- | --- |
| Full GPU | nvidia.com/gpu | nvidia.com/gpu.product: <product> | GPUs per node (8) |
| MIG, mixed | nvidia.com/mig-3g.71gb | None needed; the profile name is unique to the GPU model | 1 |
| MIG, single | nvidia.com/gpu | nvidia.com/gpu.product: <product>-MIG-3g.71gb | 1 |
| Time-sliced | nvidia.com/gpu | nvidia.com/gpu.product: <product>-SHARED | 1 |
| Time-sliced, renamed | nvidia.com/gpu.shared | nvidia.com/gpu.product: <product>-SHARED | 1 |

Keep MIG and time-sliced profiles at a maximum of 1. vLLM cannot shard one model across MIG instances, and a second replica of a time-sliced GPU adds no compute.

### From the dashboard

1.  Go to **Settings → Environment setup → Hardware profiles** and click **Create hardware profile**.
2.  Name it after the slice, for example *H200 · MIG 3g.71gb*, and add a description that states the memory, so users can size models against it.
3.  Under **Workload type**, keep *All workloads*, or choose *Select workloads* to limit the profile to workbenches or model deployments.
4.  Click **Add resource**: label *GPU slice*, identifier from the table above, type *Accelerator*, default 1, minimum 1, maximum 1. Adjust the existing CPU and Memory rows.
5.  Under **Resource allocation**, choose *Add node selectors and tolerations* and add the selector from the table plus a toleration for your GPU taint (commonly key `nvidia.com/gpu`, operator *Exists*, effect *NoSchedule*). If the cluster uses Kueue, choose *Specify local queue* instead.
6.  Click **Create hardware profile** and confirm it appears in the workbench and deployment forms.

> [!NOTE] Projects that Kueue manages
> In a namespace labeled `kueue.openshift.io/managed=true`, every dashboard workload needs a profile with a local queue, and profiles with node selectors or tolerations cannot be used. The dashboard hides the Kueue options until `disableKueue` is `false` in `OdhDashboardConfig`, and the 3.6 docs label that option Developer Preview. See [Manage workloads at scale](https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/administer-managing_workloads_with_kueue).

### As YAML

The same objects, ready for GitOps. Compare the schema on your cluster first with `oc explain hardwareprofile.spec --recursive`.

```yaml title="hwp-h100-full.yaml" file="../../manifests/gpu-sharing/hwp-h100-full.yaml" fold
```

```yaml title="hwp-h200-mig-3g.yaml" file="../../manifests/gpu-sharing/hwp-h200-mig-3g.yaml" fold
```

```yaml title="hwp-b300-shared.yaml" file="../../manifests/gpu-sharing/hwp-b300-shared.yaml" fold
```

```yaml title="hwp-b300-mig-kueue.yaml" file="../../manifests/gpu-sharing/hwp-b300-mig-kueue.yaml" fold
```

With `type: Queue`, node placement comes from the Kueue `ResourceFlavor`, so put the node labels and tolerations there, and add `nvidia.com/mig-2g.67gb` to the ClusterQueue's `coveredResources` with a quota.

```bash title="apply profiles"
oc apply -f hwp-h100-full.yaml -f hwp-h200-mig-3g.yaml -f hwp-b300-shared.yaml
oc get hardwareprofiles -n redhat-ods-applications
```

### Tag the serving runtime

Mark which accelerators a runtime suits, so the deployment form flags compatible profiles. Edit your (duplicated) vLLM runtime under **Settings → Model resources and operations → Model deployment settings → Serving runtime templates**:

```yaml title="ServingRuntime metadata"
metadata:
  annotations:
    opendatahub.io/recommended-accelerators: '["nvidia.com/gpu", "nvidia.com/mig-3g.71gb", "nvidia.com/mig-2g.67gb"]'
```

> [!WARNING] Hand-written InferenceServices
> The RHOAI 3.4 release notes list a known issue where an InferenceService created outside the dashboard does not get the profile's tolerations, node selector or identifiers injected; pods stay unschedulable. A search of the 3.6 documentation did not find it, so check the behavior on your cluster before you rely on hand-written manifests. Deploying from the dashboard avoids the question.

## Test and consume {#test step kicker="Verify" icon="ICO_STD_CLI" nav="Test and use" num="6"}

Before handing profiles to users, prove each mode with a throwaway pod that prints what it received.

```bash title="smoke test, MIG mixed"
cat <<EOF | oc apply -n gpu-smoke -f -
apiVersion: v1
kind: Pod
metadata:
  name: mig-smoke
spec:
  restartPolicy: Never
  tolerations:
    - key: nvidia.com/gpu
      operator: Exists
      effect: NoSchedule
  containers:
    - name: cuda
      image: nvcr.io/nvidia/cuda:12.4.1-base-ubi9
      command: ["nvidia-smi", "-L"]
      resources:
        limits:
          nvidia.com/mig-3g.71gb: 1      # use nvidia.com/gpu: 1 + a nodeSelector for single or time-sliced
EOF

oc logs -n gpu-smoke mig-smoke
# GPU 0: NVIDIA H200 (UUID: GPU-...)
#   MIG 3g.71gb     Device  0: (UUID: MIG-...)
```

Create the `gpu-smoke` project first (`oc new-project gpu-smoke`) and delete it afterwards. A pod that sees `MIG ... Device 0` and nothing else is correctly isolated.

### vLLM on a slice

-   Size the model to the slice. A 3g.71gb H200 slice holds weights plus KV cache for an FP8 model of roughly 30B parameters; the same model in BF16 needs a 4g or a full GPU.
-   Keep `--tensor-parallel-size 1`. NCCL is not supported with MIG, so a model that needs two slices needs a bigger slice or full GPUs.
-   On time-sliced GPUs, set `--gpu-memory-utilization` per replica (for 4 replicas, about `0.22`) and a `--max-model-len` that fits.
-   MIG slices share nothing with their neighbors except the PCIe link and power envelope, so per-slice latency stays stable; time-sliced replicas contend for SMs and show it in p99 latency.

## Revert and troubleshoot {#troubleshoot kicker="Recover" icon="ICO_STD_ALERT" nav="Troubleshoot" num="–"}

### Go back to whole GPUs

```bash title="revert"
# Stop GPU workloads on the node first, as in step 1
oc label node $NODE_NAME nvidia.com/device-plugin.config-                     # drop time-slicing
oc label node $NODE_NAME nvidia.com/mig.config=all-disabled --overwrite       # drop MIG
oc get node $NODE_NAME -L nvidia.com/mig.config.state -w                      # wait for: success
```

### Symptoms and fixes

| Symptom | Cause | Fix |
| --- | --- | --- |
| `mig.config.state=failed`; log shows *In use by another client* | A workload still holds the GPU | Drain the node, then retrigger: `oc label node $NODE_NAME nvidia.com/mig.config-` followed by the original label |
| `failed` with a valid-looking custom layout | Illegal placement, or the layout name is missing from the ConfigMap MIG Manager is using | Check `spec.migManager.config.name`; validate with `nvidia-smi mig -lgipp` |
| MIG Manager pod never scheduled on the node | With SELinux enforcing (GPU Operator 25.10.x), GFD cannot write the MIG-capable feature label | Set `USE_NODE_FEATURE_API=true` in `spec.gfd.env` of the ClusterPolicy |
| `nvidia-mig-parted: GLIBC_2.32 not found` | RHEL 8 hosts with preinstalled drivers and MIG Manager 0.13.1+ | Pin MIG Manager to v0.12.3 (you lose generated per-node configs) |
| Allocatable shows `nvidia.com/gpu: 0` and no MIG resources | Strategy change still rolling out, or single strategy with a heterogeneous layout | Wait for ClusterPolicy `ready`; use `mixed` for `all-balanced` and custom mixes |
| GPU pods `Pending` on a node with MIG and full GPUs | Known issue with drivers 570.124.06 to 570.158.01 | Upgrade to 570.172.08 or a newer branch |
| Time-slicing label set, capacity unchanged | Label value does not match a key in `device-plugin-config`, or ClusterPolicy not pointing at the ConfigMap | `oc get clusterpolicy gpu-cluster-policy -o jsonpath='{.spec.devicePlugin.config}'`; check device plugin logs |
| MIG reconfiguration blocked after an H100 driver upgrade from 595.91.07 to 615.71.09, with Xid 119 in the node log | GPU Operator 26.7.1 known issue: the GPU was not reset after the driver changed | Reboot the node, or reset the GPUs, then set the MIG label again |
| Profile shows in the dashboard, pod unschedulable | Node selector still uses the pre-sharing product label, or no toleration for the GPU taint | Compare the profile's selector with `oc get node -L nvidia.com/gpu.product` |

## Sources and gaps {#sources kicker="Evidence" icon="ICO_STD_QUESTION" nav="Sources and gaps" num="–"}

-   [MIG Support in OpenShift Container Platform](https://docs.nvidia.com/datacenter/cloud-native/openshift/latest/mig-ocp.html), NVIDIA: strategies, labels, custom config, troubleshooting.
-   [Time-slicing NVIDIA GPUs in OpenShift](https://docs.nvidia.com/datacenter/cloud-native/openshift/latest/time-slicing-gpus-in-openshift.html), NVIDIA: device plugin ConfigMap, labels, `failRequestsGreaterThanOne`.
-   NVIDIA Multi-Instance GPU User Guide, release 615: H100 and H200 profile tables, Hopper MIG persistence, NCCL and P2P limits.
-   [GPU Operator release notes](https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/release-notes.html): B300 profiles and `all-balanced` (25.10.0), generated per-node MIG config (26.3.0), known issues.
-   [GPU Operator default mig-parted ConfigMap](https://github.com/NVIDIA/gpu-operator/blob/main/assets/state-mig-manager/0400_configmap.yaml): device IDs and `all-balanced` per GPU.
- [Set up hardware profiles and accelerators](https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/configure-header_set_up_hardware_profiles_and_accelerators), OpenShift AI 3.6: dashboard procedure, workload types, local queues and the recommended-accelerators annotation.

### Open points

- B300 is not in the MIG User Guide 615. Its fractions follow the B200 geometry. Confirm them with `nvidia-smi mig -lgip`.
- Read the H200 and B300 `nvidia.com/gpu.product` strings from your nodes.
- Check the Kueue block of `HardwareProfile` with `oc explain hardwareprofile.spec.scheduling.kueue`.
- The GPU Operator 24.6.0 release notes list H100-sized profiles for H200 `all-balanced`. The shipped ConfigMap uses 1g.18gb, 2g.35gb and 3g.71gb, which this module follows.
- Dynamic Resource Allocation for MIG in hardware profiles is Technology Preview in RHOAI 3.6. This module uses the device plugin.
