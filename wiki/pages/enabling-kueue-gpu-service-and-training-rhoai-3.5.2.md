---
type: procedure
products: [rhoai, ocp]
versions: [rhoai-3.5.2, rhbok-1.5.0]
sources:
  - raw/rhoai/3.5/release-notes.md#L1400-1416
  - raw/rhoai/3.5/managing-openshift-ai.md#L977-1233
  - raw/rhoai/3.5/working-with-accelerators.md#L299-359
  - raw/rhoai/3.5/working-with-distributed-workloads.md#L1405-1630
  - raw/rhoai/3.5/working-with-ai-pipelines.md#L52-250
verified: null
reviewed: 2026-10-27
confidence: inferred
---

# Kueue GPU service and training on RHOAI 3.5.2

This procedure targets RHOAI 3.5.2 and RHBoK 1.5.0. They compose [[configuring-kueue-workload-management]], [[configuring-quota-management-for-distributed-workloads]] and [[enabling-nvidia-gpus]]. The custom pipeline launcher and quota allocation are proposed, not cluster-tested. `verified` is unset because no human/cluster execution has confirmed the procedure.

## Compatibility gate

The 3.5 release notes retain RHOAIENG-87625: Trainer v2 is incompatible with RHBoK 1.4 or later. The documented 1.3 requirement is itself unsupported and unavailable on OCP 4.22. Therefore the guide blocks Trainer–Kueue integration on 3.5.2 + 1.5.0; it does not prescribe a downgrade. The current 3.5 known-issues page was rechecked on the review date. (raw/rhoai/3.5/release-notes.md#L1400-1416; [current release notes](https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.5/html/release_notes/known-issues_relnotes))

## Procedure map

1. Inventory versions, GPU allocatable resources, and installed schemas; back up existing settings. GPU prerequisites are documented in `raw/rhoai/3.5/working-with-accelerators.md#L35-65`. The HTML contains the inventory and backup commands.
2. Set DSC Kueue to `Unmanaged` with `autoCreateQueues: false`; configure explicit queues. The older assertion that activation always creates default queues is superseded by the current source. Dashboard project queue creation is independent. (raw/rhoai/3.5/managing-openshift-ai.md#L1000-1034; #L1117-1233)
3. Enable BatchJob on the operator without replacing existing framework entries. The custom composition uses explicit QueueName policy; unlabeled jobs can bypass admission. This is a documented operator capability, not evidence of complete tenant enforcement. ([Red Hat build of Kueue, job label policy and framework configuration](https://docs.redhat.com/en/documentation/openshift_container_platform/4.22/html/ai_workloads/red-hat-build-of-kueue))
4. Apply the supplied ResourceFlavor, ClusterQueue and LocalQueue manifests after server dry-run. Quotas and names are example design choices. Check `oc get localqueues -n gpu-team-a` and queue Active conditions. (raw/rhoai/3.5/managing-openshift-ai.md#L1190-1233)
5. Run the suspended, explicitly labeled GPU batch Job from the HTML. Expected: a Kueue Workload is admitted, the Job unsuspends, GPU discovery succeeds and the Job completes. No such result has been observed here. ([Red Hat build of Kueue, running jobs with quota limits](https://docs.redhat.com/en/documentation/openshift_container_platform/4.22/html/ai_workloads/red-hat-build-of-kueue))
6. Create a hardware profile referencing the local queue; keep its workbench queue non-preemptive. (raw/rhoai/3.5/working-with-accelerators.md#L299-359; raw/rhoai/3.5/managing-openshift-ai.md#L1048-1059)
7. Prepare Trainer only within the compatibility gate above. The reference manifest uses the 3.5 `podTemplateOverrides` API, not the 3.6 API; image/script/storage inputs are placeholders. (raw/rhoai/3.5/working-with-distributed-workloads.md#L1567-1630)
8. Configure a pipeline server, then compile/import the supplied custom pipeline. Its launcher submits a queued CPU training Job, waits for terminal status, and returns a PVC artifact locator. This composition is inferred from pipeline authoring and batch-job admission capabilities, not a documented automatic whole-pipeline queuing feature. (raw/rhoai/3.5/working-with-ai-pipelines.md#L52-250; external Kueue source in step 5)

## Verification and rollback

Use `oc get jobs,workloads,pods -n gpu-team-a`, inspect Workload conditions, and check the child Job logs and persisted model/metrics. The HTML contains a quota-pressure test, expected outcomes, and [[troubleshooting-kueue]] diagnostics. Pipeline cancellation requires explicit child-job cleanup; timeout cleanup is implemented by the custom launcher. This is the supplied code's behavior, not a platform guarantee.

Stop submissions, delete only guide-created jobs, stop the test workbench, then remove guide-owned queues/RBAC after allocations drain. Retain output storage and restore only changed configuration fields from backups. Avoid deleting the pipeline server as routine cleanup: its deletion removes associated pipeline data. (raw/rhoai/3.5/working-with-ai-pipelines.md#L376-398)

See also [[rhoai-3.5-changes-from-3.4]] and [[rhoai-3.6-early-access]] for distinct version boundaries.
