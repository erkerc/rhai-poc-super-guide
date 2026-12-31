# Red Hat AI PoC super guide

An interactive, offline guide for OpenShift AI proofs of concept and demos, with the GitOps files and the knowledge base behind it. Maintained by the Red Hat EMEA AI team.

`main` targets the latest OpenShift AI GA release, currently **3.6**. For another release, use its [tag](wiki/pages/release-management.md), such as `rhoai-3.6-r1`.

> **Status: in verification.** There is no release yet. Run `make status` for the state of each module, and see the [verification backlog](wiki/pages/verification-backlog.md) for known gaps.

## Use the guide

```bash
git clone https://github.com/erkerc/rhai-poc-super-guide.git
cd rhai-poc-super-guide
make setup build
open index.html             # the latest build, in site/. Linux: xdg-open
```

You need Python 3.10 or later and Node.js. Releases also carry a zip file with the built pages, which needs no tools.

| Module | Topic |
| --- | --- |
| 00 | Platform and operators, with the CLI |
| G0 | The same platform with GitOps and Kustomize |
| 01 | Models-as-a-Service |
| 02 | GPU management and serving with llm-d |
| 03 | MCP gateway, lifecycle and registry |
| 04 | Agents and guardrails |
| 05 | MLflow and model registry |
| 06 | EvalHub and benchmarking |
| 07 | Workbenches |
| 08 | External models |
| 09 | GPU sharing: MIG, time-slicing and hardware profiles |
| 10 | Navigator demo |
| 11 | Guardrails in the MaaS gateway, with a switch for each model on the cluster |

Technology Preview and Developer Preview features are part of the guide. They carry a colored label on the hub and in each module.

## Improve the guide

Read [CONTRIBUTING.md](CONTRIBUTING.md). If you work with a coding agent, set up the documentation server first: [MCP setup](wiki/pages/docs-mcp-setup.md) covers Claude Code, Codex, Cursor, Antigravity, Gemini CLI, VS Code and OpenCode.

```text
AGENTS.md            rules for people and agents
guide/               modules, theme, hub, manifests, scripts and the module template
gitops/              Kustomize operators, overlays and one package per module, copied from guide/manifests
wiki/                sourced knowledge, process pages, Red Hat logos and icons, change log
raw/                 snapshots of the sources that the wiki cites
tools/               build, checks, team board, asset search and release helpers
```
