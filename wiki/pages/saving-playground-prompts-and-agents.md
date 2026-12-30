---
type: procedure
products: [rhoai]
versions: [rhoai-3.5]
sources:
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L958-979
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L980-1018
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L1019-1054
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L1055-1070
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L1071-1100
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L1101-1126
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L1127-1152
verified: 2026-08-30
confidence: documented
---

# Saving playground prompts and agents

Chat history dies with the session. Two separate features preserve work across
sessions, at different maturity levels and backed by different stores:

| | Prompts | Agents |
|---|---|---|
| Preview level | Technology Preview | **Developer Preview** |
| Stored in | MLflow prompt registry | Kubernetes resources in the project namespace |
| Captures | system instructions only | model, parameters, prompt reference, RAG sources, MCP servers |
| Feature flag | — (needs MLflow) | `agentConfigManagement` |

Developer Preview is the weaker guarantee: not supported by Red Hat in any way,
not production-ready, may change or be removed at any time, possibly
undocumented. Say so before a customer builds on it.
(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L1055-1070)

---

# Prompts

Project-scoped and browsable by any project member, so a team can standardise
on instructions that work. Saving a refined prompt auto-increments a version, so
you can go back.
(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L958-979)

Two places to work with them: the **Prompt** tab inside a session, and the
standalone **Prompts** page under **Gen AI studio**.

## Preconditions

- A playground configured for the project.
- **The MLflow service available in your project.** Prompts do not work without
  it.

## Save

(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L980-1018)

1. **Gen AI studio → Playground** → **Prompt** tab.
2. Write or edit the **Instructions**.
3. **Save** → name it → optional commit message → **Create**.
4. To version: **Edit**, change the instructions, **Save**. The **New prompt
   version** dialog opens with the number already incremented; add a commit
   message describing what changed.

An **Unsaved** indicator appears whenever the instructions differ from the last
saved version.

Verification: the prompt name and version show in the **Prompt** tab.

## Template variables

Instructions can contain `{{variable}}` placeholders, in both saved and manually
written instructions. They are preserved on save. When someone loads a prompt
containing them, the playground shows an input panel under **Instructions** for
each variable, and substitutes the values before sending.
(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L958-979)

## Load

(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L1019-1054)

1. **Prompt** tab → **Load Prompt**.
2. **Project prompts** or **Global prompts** tab.
3. Optional: filter by name prefix.
4. Click a prompt to see its versions in the side panel; pick one from the
   **Version** dropdown.
5. **Load in Playground**.
6. Fill in any template variables.

## Global prompts

If an administrator has configured a global prompt registry namespace, curated
organisation-wide prompts appear under **Global prompts**. **The `Save` button
is not available on a global prompt** — use **Save As** to copy it into your
project namespace, then edit there.
(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L980-1018)

Two failures specific to this, both from the troubleshooting chapter:
(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L1244-1342)

- **No global prompts appear after configuration.** The dashboard polls every 30
  seconds; allow up to 60. Then check the RoleBinding:

  ```bash
  oc get rolebindings -n <namespace> | grep mlflow-view
  ```

  If it is missing, an MLflow server is not running in that namespace — the
  MLflow Operator only creates RBAC bindings when an active server is present.

- **Save fails, permission denied.** Your write access to the prompt's namespace
  was revoked after you loaded it. **Save As** into your own project.

---

# Agents

Developer Preview. An agent captures the whole configuration as one named object
in the project namespace: model selection, inference parameters, MLflow prompt
reference, RAG knowledge sources and MCP server connections.
(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L1055-1070)

**Not** captured: chat history, **guardrail settings**, and credential values.
The guardrails omission is the one that catches people — load an agent and your
safety configuration is whatever the session already had. See
[[configuring-playground-guardrails]].

Agents are Kubernetes resources in the namespace, so every project member can
view and load them. Browse from the **Agents** tab on the **AI asset endpoints**
page.

On load, the system validates that every referenced resource still exists. If
something was deleted, the playground warns and identifies each missing
resource, linking to the relevant settings tab.

## Preconditions

- A playground configured, at least one model selected.
- The **`agentConfigManagement`** Developer Preview feature flag enabled.

## Save

(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L1071-1100)

1. Configure the playground as you want it captured.
2. Playground header menu → **Save agent**. The dialog summarises what will be
   saved.
3. Name it, optionally describe the use case, **Save**.

To update a loaded agent: change the configuration (an unsaved-changes indicator
appears), header menu → **Save agent** → **Save** to overwrite.

**If someone else modified the agent since you loaded it, a conflict warning
appears.** Use **Save as new agent** rather than trying to force the overwrite.

Verification: the name shows in the playground header and on the **Agents** tab.

## Load

(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L1101-1126)

- From the playground: header menu → **Load agent** → pick from the table →
  **Load agent**.
- From **AI asset endpoints** → **Agents** tab → **Try in Playground**.

Verification: model, inference parameters, prompt, knowledge source and MCP
server settings all match the saved agent.

## Manage

(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L1127-1152)

- **Variant**: load an agent, adjust, header menu → **Save as new agent**. The
  original is untouched — this is the mechanism for A/B experiments.
- **Rename or re-describe**: **Agents** tab → action menu (⋮) → **Edit**.
- **Delete**: **Agents** tab → action menu (⋮) → **Delete** → confirm.
  Permanent.
- **Clear**: header menu → **Clear agent** returns the playground to its default
  state.

## See also

- [[gen-ai-playground]]
- [[configuring-a-genai-playground]]
- [[configuring-playground-guardrails]]
- [[troubleshooting-the-genai-playground]]
