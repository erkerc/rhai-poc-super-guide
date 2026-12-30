---
type: process
products: [rhoai]
versions: []
sources:
  - guide/modules/
  - https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6
verified: 2026-12-30
confidence: inferred
---

# Verification backlog

Known gaps of the guide on December 30, 2026, before `rhoai-3.6-r1`. Move items to issues, and delete them here when they are fixed.

## Before the first release

- [ ] Assign an owner to every module, and add them to `.github/CODEOWNERS`.
- [ ] Decide who can see the repository, and add a license. Logos and icons are in it; check the brand rules before you make it public.
- [ ] Verify each module on OpenShift AI 3.6.

## Content that still describes 3.5

Modules 00 to 08 were written for 3.5 and updated to 3.6 later. Titles, versions and the main steps are current, but text and diagrams still mention 3.5. Some mentions are correct history ("new since 3.5"), others are outdated. Check each one.

| Module | Mentions of 3.5 | Known to be outdated |
| --- | --- | --- |
| 00 Operators | 34 | The dependency diagram shows `stable-3.5`, `eus-3.5` and DataScienceCluster v2. 3.6 uses its own channel and v3 |
| 01 MaaS | 59 | The runbook says that it was validated on 3.5. Run it again on 3.6 |
| 02 GPU | 44 | Diagram labels |
| 03 MCP | 19 | `RHCL 1.4.1+` in 10 places. The 3.6 MaaS prerequisites ask for 1.5.1 or later; check the MCP gateway requirement too |
| 04 Agents | 52 | Support labels were corrected on December 30, 2026. The steps for NeMo with the MCP gateway work on 3.5 only; 3.6 removed those settings. Write the 3.6 procedure with Connectivity Link 1.5. The FMS tab describes a removed feature; delete it |
| 05 MLflow | 38 | The diagram shows MLflow 3.13 and 3.14. The module text says 3.17 |
| 06 EvalHub | 25 | Diagram labels |
| 07 Workbenches | 50 | Also incomplete: IDE launch, CA injection and SDK access were never verified |
| 08 External models | 16 | - |

## New modules

- **09 GPU sharing** comes from documentation only. Nobody ran it on H100, H200 or B300. Open points are listed at the end of the module.
- **10 Navigator** was partly tested on 3.6.0. Not run: the shared model through MaaS, token limits, the playground conversation and the laptop clients. P4 was rewritten after the test.
- The Red Hat blog calls Navigator a developer preview, and the 3.6 release notes do not mention it. Confirm the status before anyone shows it to a customer. See [[navigator]].

## Images and files

- Module 02 uses `quay.io/eercan/vllm-openai-ocp:qwen4`, a personal image, because the vLLM in 3.6.0 can't serve Qwen4. Move it to a team registry and pin the digest, or drop it when the product catches up.
- Module 10 uses `quay.io/suhasvkashyap/rhoai-mcp`, a build of an open pull request. Replace it when the tools are in a product image.
- Several modules name files under `deliverables/`. They lived in the workspace that this guide came from and were not copied. Remove the mentions.

## Wiki

- Most pages describe 3.5, and `verified` shows when each was checked. Start with [[rhoai-3.6-changes-from-3.5]], then update the pages that a module needs while you verify that module.
