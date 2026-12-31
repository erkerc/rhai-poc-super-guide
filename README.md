# Red Hat AI PoC super guide

An interactive, offline guide for OpenShift AI proofs of concept and demos, with the GitOps files and the knowledge base behind it. Maintained by the Red Hat EMEA AI team.

`main` targets the latest OpenShift AI GA release, currently **3.6**. For another release, use its [tag](wiki/pages/release-management.md), such as `rhoai-3.6-r2`.

> **Status:** use the [latest release](https://github.com/erkerc/rhai-poc-super-guide/releases/latest). An agent ran the modules on a cluster, and no person has run them from start to end yet. Run `make status` for the state of each module, and see the [verification backlog](wiki/pages/verification-backlog.md) for known gaps.

## Use the guide

The built pages, and `index.html` with them, aren't in Git. Get them in one of three ways.

**Read it online:** <https://erkerc.github.io/rhai-poc-super-guide/>. It shows `main`, which can be newer than the last release.

**Read it offline, without any tools:** download the zip file of the [latest release](https://github.com/erkerc/rhai-poc-super-guide/releases/latest), unzip it, and open `index.html` in a browser.

**Build it from source:**

```bash
git clone https://github.com/erkerc/rhai-poc-super-guide.git
cd rhai-poc-super-guide
make setup build
open index.html             # the latest build, in site/. Linux: xdg-open
```

You need Python 3.10 or later and Node.js.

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
