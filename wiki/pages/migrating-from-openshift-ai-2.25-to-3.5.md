---
type: procedure
products: [rhoai, ocp]
versions: [rhoai-2.25, rhoai-3.5]
sources:
  - raw/rhoai/3.5/assess-and-plan-for-migration-from-openshift-ai-22510-and-la.md#L39-50
  - raw/rhoai/3.5/assess-and-plan-for-migration-from-openshift-ai-22510-and-la.md#L51-77
  - raw/rhoai/3.5/assess-and-plan-for-migration-from-openshift-ai-22510-and-la.md#L78-110
  - raw/rhoai/3.5/assess-and-plan-for-migration-from-openshift-ai-22510-and-la.md#L111-186
  - raw/rhoai/3.5/assess-and-plan-for-migration-from-openshift-ai-22510-and-la.md#L187-211
  - raw/rhoai/3.5/assess-and-plan-for-migration-from-openshift-ai-22510-and-la.md#L212-263
  - raw/rhoai/3.5/assess-and-plan-for-migration-from-openshift-ai-22510-and-la.md#L264-294
  - raw/rhoai/3.5/assess-and-plan-for-migration-from-openshift-ai-22510-and-la.md#L295-327
  - raw/rhoai/3.5/assess-and-plan-for-migration-from-openshift-ai-22510-and-la.md#L328-341
  - raw/rhoai/3.5/assess-and-plan-for-migration-from-openshift-ai-22510-and-la.md#L342-364
verified: 2026-09-30
confidence: documented
---

# Assessing and planning migration from OpenShift AI 2.25.10 (and later) to 3.5

RHOAI 3.5 is the **first 3.x release that supports migrating from OpenShift
AI 2.25.10 (and later)** — this is a distinct, harder path than the
in-place 3.x→3.x upgrades covered elsewhere (compare
[[rhoai-3.5-changes-from-3.4]], [[migrating-maas-tiers-to-subscriptions]]).
A direct upgrade is "technically complex" because of the technology and
component changes between the 2.x and 3.x product lines; this page covers
only the **assessment and planning** phase — running the gap-analysis tool
and submitting its output to Red Hat Support — not the migration execution
itself, which the raw source does not document.
(raw/rhoai/3.5/assess-and-plan-for-migration-from-openshift-ai-22510-and-la.md#L39-50)

## Preconditions

- Open a proactive support case at access.redhat.com before starting, to
  tell Red Hat you are considering the upgrade.
- **Kueue must not be `Managed`.** The assessment script requires
  `spec.components.kueue.managementState` on the
  [[datasciencecluster]] to be `Removed` or `Unmanaged`:
  ```
  oc get datasciencecluster -A -o jsonpath='{.items[0].spec.components.kueue.managementState}{"\n"}'
  ```
  `Removed` disables Kueue entirely; `Unmanaged` hands scheduling to an
  externally-installed Red Hat build of Kueue (RHBoK) Operator, which must
  already be installed and operational. If the current state is `Managed`,
  migrate it first — see [[migrating-to-red-hat-build-of-kueue-operator]].
  The raw source notes migration paths *from* `Managed` may become possible
  in a future release, i.e. as of this guide there is none.
- A full backup of the OpenShift and RHOAI environment (see
  [[backing-up-rhoai-data]]) — the source calls this "recommended, not
  critical" for a side-by-side migration but **mandatory** for an in-place
  one, since it is the only rollback mechanism.
- `oc` CLI access with cluster-administrator privileges, and permission to
  create/delete `StatefulSets` and PVCs in a target namespace.
- A redhat.com account able to pull images from the Red Hat registry (for
  disconnected clusters, mirror the image per your internal process
  instead — see [[mirroring-images-for-disconnected-install]]).
  (raw/rhoai/3.5/assess-and-plan-for-migration-from-openshift-ai-22510-and-la.md#L51-77)

## Choosing a migration approach

Two approaches, decided before running the assessment:

- **Side-by-side environment** — stand up a second, 3.5 environment next
  to the untouched 2.25.10(+) one. Lowest risk (nothing existing is
  touched); a full backup is recommended but not critical; leaves an
  overlap window to move or re-create content into the new environment.
- **In-place migration** — migrate a single environment directly. May be
  required under a fixed maintenance window; highest effort and risk,
  since the existing environment is modified directly; a full cluster
  backup is **mandatory** as the only rollback path.

Roles involved: a **cluster administrator** (owns the migration, needs
cluster-admin + `oc`/Bash access, coordinates with the other two roles
during planning), an **OpenShift AI administrator** (dashboard/project
access, workbench images, custom runtimes, user groups), and **OpenShift
AI users** (dashboard/project access; involvement optional if the
administrator handles everything).
(raw/rhoai/3.5/assess-and-plan-for-migration-from-openshift-ai-22510-and-la.md#L78-110)

## Steps

1. **Deploy a persistent `rhai-cli` pod** on the 2.25.10(+) cluster, in an
   existing target namespace:
   ```yaml
   apiVersion: apps/v1
   kind: StatefulSet
   metadata:
     name: rhai-cli
   spec:
     serviceName: rhai-cli
     replicas: 1
     selector:
       matchLabels:
         app: rhai-cli
     template:
       metadata:
         labels:
           app: rhai-cli
       spec:
         containers:
           - name: rhai-cli
             image: registry.redhat.io/rhoai/rhai-cli-rhel9:v3.5
             command: ["sleep", "infinity"]
             resources:
               requests:
                 cpu: 100m
                 memory: 128Mi
             volumeMounts:
               - name: backup
                 mountPath: /tmp/rhoai-upgrade-backup
     volumeClaimTemplates:
       - metadata:
           name: backup
         spec:
           accessModes: ["ReadWriteOnce"]
           resources:
             requests:
               storage: 1Gi
   ```
   Apply with `oc apply -n <namespace> -f -`. The pod name is stable
   (`rhai-cli-0`); the PVC at `/tmp/rhoai-upgrade-backup` **must be
   preserved** — it holds reports and backup artifacts across sessions. If
   the PVC stays `Pending`, set `volumeClaimTemplates[0].spec.
   storageClassName` to a StorageClass that exists on the cluster. Wait for
   readiness: `oc wait pod/rhai-cli-0 -n <namespace> --for=condition=Ready
   --timeout=120s`.
2. **Log in to the cluster from inside the pod.** The script uses your own
   user token, not a service account — no extra RBAC is needed for the pod
   itself:
   ```
   oc exec -it rhai-cli-0 -n <namespace> -- /bin/bash
   export KUBECONFIG=/tmp/.kubeconfig
   oc login --token=<token> --server=<api-server-url>
   ```
   Verify with `/opt/rhai-cli/bin/rhai-cli version` (expected:
   `kubectl-odh version 1.26.4 ...`).
3. **Run the assessment script** — a read-only diagnostic; it makes no
   cluster changes and must be run against the 2.25.10(+) cluster itself
   (running it post-upgrade gives inaccurate results):
   ```
   /opt/rhai-cli/bin/rhai-cli lint --target-version 3.5
   ```
   Narrow to one component with `--checks *<component>*`, e.g.
   `--checks *datasciencepipelines*`. Valid component values: `dashboard`,
   `datasciencepipelines`, `guardrails`, `kserve`, `kueue`, `llamastack`
   (OGX), `modelmesh`, `notebook` (Workbenches), `ray`,
   `trainingoperator`.
4. **Submit the assessment output to Red Hat Support:**
   ```
   /opt/rhai-cli/bin/rhai-cli lint --target-version 3.5 --output yaml > /tmp/rhoai-upgrade-backup/rhai-cli-output.yaml
   oc cp <namespace>/rhai-cli-0:/tmp/rhoai-upgrade-backup/rhai-cli-output.yaml ./rhai-cli-output.yaml
   ```
   Open (or reuse) the proactive support case and attach the YAML file.
   (raw/rhoai/3.5/assess-and-plan-for-migration-from-openshift-ai-22510-and-la.md#L111-186,
   raw/rhoai/3.5/assess-and-plan-for-migration-from-openshift-ai-22510-and-la.md#L187-211,
   raw/rhoai/3.5/assess-and-plan-for-migration-from-openshift-ai-22510-and-la.md#L264-294,
   raw/rhoai/3.5/assess-and-plan-for-migration-from-openshift-ai-22510-and-la.md#L342-364)

## The `rhai-cli` container image

`registry.redhat.io/rhoai/rhai-cli-rhel9:v3.5` bundles both the assessment
CLI (`/opt/rhai-cli/bin/rhai-cli`) and a set of `rhai-cli migrate` actions
for specific components — these are separate, targeted migration actions,
not run automatically by `lint`:

| Component | Action | What it does |
|---|---|---|
| Kueue/RHBoK | Migrate Kueue to Red Hat build of Kueue | Migrates embedded Kueue to the RHBoK Operator |
| AI Pipelines | pre-upgrade check | DSPA pod health, v1alpha1→v1 resource migration, RBAC gap detection |
| AI Pipelines | Update custom DSP roles | Patches custom RBAC roles for the `datasciencepipelinesapplications/api` subresource |
| AI Pipelines | post-upgrade check | Verifies pipeline-server pod health against the pre-upgrade baseline |
| Model Serving | Convert Serverless → RawDeployment | Converts InferenceServices, creates ServiceAccount/Role/RoleBinding |
| Model Serving | Convert ModelMesh → RawDeployment | Converts InferenceServices, updates ServingRuntimes, creates auth resources |
| Model Serving | Add hardware-profile annotations to ignore list | Patches `inferenceservice-config` before upgrading |
| Model Serving | Add owner references to auth resources | Ties auth resources to their InferenceService |
| Model Serving | Restore managed `inferenceservice-config` | Re-enables management and restarts the KServe controller post-upgrade |
| Workbenches | Upgrade workbenches 2.x → 3.x | Updates notebook container names for 3.x |
| Workbenches | Attach Kueue queue-name label | Labels notebooks in Kueue-managed namespaces |
| Workbenches | Clean up legacy OAuth resources | Removes stale oauth-proxy Route/Service/Secrets/OAuthClient |
| Workbenches | Patch auth model oauth-proxy → kube-rbac-proxy | Migrates Notebook CRs to 3.x auth |
| Workbenches | Verify workbench migration status | Checks migration/cleanup completeness |
| TrustyAI | Break GPU deployment deadlocks | Fixes deadlocks from TrustyAI patching InferenceServices |
| TrustyAI | Patch GuardrailsOrchestrator readinessProbe | Adds a missing readinessProbe |
| TrustyAI | Migrate GuardrailsOrchestrator otelExporter schema | RHOAI 2.25 schema → current schema. See [[guardrails-orchestrator]]. |
| TrustyAI | Backup/restore scheduled metrics | Via REST API, around the upgrade |
| TrustyAI | Backup/restore data storage | TrustyAI PVC files or MariaDB |
| Training | Verify training workloads | Pre-upgrade check for Kubeflow v1 workloads needing Trainer v2 migration |
| Llama Stack | Backup LlamaStack resources | LlamaStack was renamed to OGX in 3.5 — see [[ogx-server]] |
| Ray | Backup / Migrate RayClusters | Backs up, then migrates RayCluster configs for 3.x |

(raw/rhoai/3.5/assess-and-plan-for-migration-from-openshift-ai-22510-and-la.md#L212-263)

## Verification

- The `rhai-cli-0` pod reaches `Ready`.
- The `lint` command's output categorizes each finding by `STATUS` (✗
  critical / ⚠ warning / ✓ info), `GROUP` (dependency, service, component,
  workload), `KIND` (e.g. `kserve`, `notebook`, `cert-manager`,
  `datasciencepipelines`), `CHECK`, `IMPACT`, and `MESSAGE`. Impact levels:
  `prohibited` (upgrade not possible — do not continue), `critical`
  (blocking — fix via the relevant component's pre-upgrade steps or helper
  script before proceeding), `warning` (deprecated/potential issue — review
  for long-term stability), `info` (no action needed). Exit code `0` means
  no critical/prohibited findings; exit code `1` means at least one was
  found (expected behavior, not a tool bug).
- **Before upgrading, no `prohibited` or `critical` items should remain** in
  the output.
- Retrieve artifacts from the pod at any time with:
  ```
  oc cp -n <namespace> rhai-cli-0:/tmp/rhoai-upgrade-backup ./local-reports
  ```
  (raw/rhoai/3.5/assess-and-plan-for-migration-from-openshift-ai-22510-and-la.md#L295-327,
  raw/rhoai/3.5/assess-and-plan-for-migration-from-openshift-ai-22510-and-la.md#L328-341)

## Rollback

The raw source does not document a rollback procedure for this assessment
phase itself (the `lint` script makes no cluster changes to roll back). For
the migration that follows this assessment, the full cluster backup
described under Preconditions is called out as **the only rollback
mechanism** for an in-place migration; a side-by-side migration avoids the
need for rollback by leaving the source environment untouched.

## See also

[[migrating-to-red-hat-build-of-kueue-operator]] — the Kueue-state
precondition this assessment enforces; [[backing-up-rhoai-data]] — the
backup this guide requires before an in-place migration;
[[rhoai-operator-update-channels]] — update-channel mechanics for ordinary
3.x→3.x upgrades, by contrast with this 2.x→3.x migration;
[[installing-the-rhoai-operator]] — the target-state install this
migration leads into; [[guardrails-orchestrator]], [[ogx-server]] — the
components with `rhai-cli migrate` actions of their own.
