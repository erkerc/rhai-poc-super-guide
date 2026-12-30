# All modules run on OpenShift AI 3.6

- Changed: every module and the GitOps files now describe OpenShift AI 3.6.0 on OpenShift 4.22. The modules were run in order on one empty cluster with one L40S, except where [the backlog](../pages/verification-backlog.md) says otherwise.
- Changed: one layout for all modules. Models, agents, evaluations and workbenches are in `llm`, and all MCP servers are in `mcp-server`. Later modules reuse what earlier ones created.
- Changed: modules 05 to 08 and G0 are now `content.md` files.
- Changed: `gitops/submodules` is copied from `guide/manifests` by `make gitops`, and `make check` compares them.
- Removed: the GitOps route that offered cluster tools through the MCP gateway without a sign-in. The guide's gateway checks identity. Passwords and placeholder passwords are out of the GitOps files too.
- Removed: roadmap text in module 04, and details of a customer cluster in [MaaS returns HTTP 500](../pages/maas-http-500-errors.md). Both are still in the Git history.
- Learned: a MaaS gateway pod handles 8 requests at a time. See the same page.
- By: @erkerc, with Claude
