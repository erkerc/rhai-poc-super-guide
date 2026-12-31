# Fixes for test round 1

**What:** Checked the 21 findings of `wiki/test-reports/2026-12-31-rhoai-3.6-round-1.md` against the documentation and the lab cluster, and fixed them. The answers are in the report.

- **Support status:** module 00 names the Technology Preview and Developer Preview flags of the dashboard. Modules 01, 02 and 03 label `vLLMDeploymentOnMaaS`, `disableKueue`, prefill and decode, and the batch API.
- **Kueue:** no shared cohorts. Red Hat does not support them in 3.6.
- **GitOps:** Authorino trusts the service CA, Connectivity Link gets the memory of module 00, `dsc.yaml` has one `apiVersion`, unused variables are gone.
- **Scripts:** `prepare_poc_credentials.py` trusts the ingress CA of the cluster, `workbench_register.py` uses its own project, and the Secret commands in module 01 keep existing passwords.
- **Tools:** `make check` finds duplicate YAML keys and broken links in the module switcher. `board.py` repairs its folder when another computer wrote an absolute path.
- **Pages:** sections of modules 03 and 04 follow the menu, module 01 has the module switcher, no overlaps from 390 to 1280 pixels.
- **Pictures:** eight of the 15 new screenshots of the tester are in modules 00, 01 and 05.

**Why:** The tester found commands that would fail on a new cluster and preview features without a label.

**Not run:** the GitOps scripts from start to end on an empty cluster, and the new queues.

**Sources:**

- https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/reference-dashboard_reference_details
- https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/administer-managing_distributed_workloads
- https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/deploy-llmd_overview
- https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/configure-enabling_mcp_lifecycle_management
- Lab cluster, December 31, 2026: **Observe & monitor → Infrastructure**, **Gen AI studio → API keys**, node taints
