# Dashboard test and screenshots

- Tested: the dashboard pages that the guide uses, in a browser on the 3.6.0 lab cluster. This includes the Playground with five MCP servers, guardrails and traces, JupyterLab, MLflow, the registry, evaluations, all catalogs, and Metrics.
- Fixed: Qwen returned broken text for repeated long prompts. Prefix caching is off now, because it doesn't work together with the draft model. See [Prefix caching with hybrid models](../pages/prefix-caching-with-hybrid-models.md).
- Fixed: the Playground left out the two Python MCP servers, guardrail checks hung, and traces didn't arrive. The manifests have the stream, the network rule and the role binding.
- Fixed: EvalHub keeps its runs in PostgreSQL, so the **Runs** page survives a restart. This adds the Secret `poc-evalhub-db-credentials`.
- Changed: menu names match the 3.6.0 dashboard, for example **Metrics** and **Agent traces**.
- Added: 16 screenshots in `wiki/assets/screenshots/rhoai-3.6` and in the modules. The login name is blanked out.
- Learned: after a cluster stop, the model catalog can stay down. Module 00 has the commands.
- By: @erkerc, with Claude
