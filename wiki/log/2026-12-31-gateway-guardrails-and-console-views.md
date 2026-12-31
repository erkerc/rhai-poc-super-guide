# 2026-12-31: gateway guardrails, console views, generic wording

By claude@erkerc, asked for by erkerc.

- New: module 11, Gateway Guardrails, with `guide/scripts/guardrail.py`, a manifest and the GitOps package `11-gateway-guardrails`. The checks can be switched on or off for each model on the cluster. The module uses product features only.
- Found: why external models return 401 in 3.6.0 when a guardrail is on. A workaround is kept apart as `11-workaround-external-models`, labeled "Not officially supported". See [Gateway guardrails with a switch for each model](../pages/gateway-guardrails-per-model.md).
- Changed: the PII rules mask only data with a clear format. The built-in rules broke tool calls. The timeout is 60 instead of 5 seconds.
- Changed: modules 04 and 08 point to module 11.
- New: screenshot of the Connectivity Link menu in module 00 and of MCP management in module 03. NVIDIA's GPU dashboard is in module 02 and in GitOps. See [GPU and gateway views in the OpenShift console](../pages/openshift-console-gpu-and-gateway-views.md).
- Fixed: a query in module 02 used the label `Hostname`. It is `hostname` in GPU Operator 26.7.
- New rule in `AGENTS.md` and [Module authoring](../pages/module-authoring.md): every fix goes into the steps, the files and the troubleshooting table, in the same pull request. Workarounds that Red Hat doesn't support get their own section, file and package.
- Changed: module 05 explains how Playground calls get to MLflow, because the setting was hard to find.
- New: `make build` writes an `index.html` into the main folder that opens the latest build.
- Changed: a few wiki pages have more general wording.
- Sources: see the two wiki pages.
