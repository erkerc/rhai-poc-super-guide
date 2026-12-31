---
type: process
products: []
versions: []
sources:
  - guide/theme/markdown_module.py
  - guide/theme/poc_theme.py
verified: 2026-12-31
confidence: agreed
---

# Module authoring

A module is a folder in `guide/modules/`. The build turns it into one offline HTML page and adds it to the hub.

## Add a module

```bash
cp -r guide/templates/module guide/modules/11-my-topic
# edit module.json, content.md and diagram.yaml
make build M=11-my-topic
open site/guides/my-topic-runbook.html
```

Use the next free number. To show the module on the hub's map, add a box to `guide/hub/map.yaml`. To put it in a track, add its id to `guide/guide.json`. Both are shared files, so mention them in the pull request.

## Three kinds of source

| Modules | Source | Edit |
| --- | --- | --- |
| 09, 10 and every new one | `content.md` | Markdown, as described below |
| 01 | `page.html` | HTML. Styles, fonts and images are added by the build; images are in `images/` |
| 00, G0 and 02 to 08 | `build.py` | HTML inside Python strings. Keep `{` and `}` doubled inside f-strings |

Moving an older module to `content.md` is welcome, one module per pull request. Compare the code blocks before and after.

## module.json

The template shows every field. The ones that matter most:

- `id` and `storageKey` never change after a release. Readers' progress is stored under them.
- `totalSteps` must match the number of sections marked `step`.
- `variables` creates input fields. `{{name}}` in the text and in code shows the value that the reader typed.
- `support` lists the preview features that the module covers: `tp`, `dp` and the `source` URL. The page shows them under the banner, and the hub card gets a label.
- `verification` is explained in [[release-management]].

## content.md

A section starts with a level 2 heading and attributes:

```markdown
## Enable MIG {#mig step kicker="Partition" icon="ICO_STD_HIERARCHY" nav="Enable MIG" num="2"}
```

`step` adds the Done box and counts toward progress. Leave it out for reference sections. `icon` is a path under `wiki/assets/icons`, such as `hardware/gpu`; find one with `python3 tools/assets.py find gpu`. The older `ICO_` names still work.

| You write | You get |
| --- | --- |
| A fenced block with `bash title="label"` | Code with a Copy button |
| The same with `fold` at the end | A collapsed code drawer |
| `yaml title="x.yaml" file="../../manifests/topic/x.yaml"` with an empty body | The content of that file |
| A fenced block with `prompt` | Text to paste into a chat |
| `> [!NOTE] Title`, `TIP`, `WARNING`, `CAUTION` or `SAY` | A colored box. `SAY` is for presenter lines |
| `> [!TP] Title` or `> [!DP] Title` | A box with the Technology Preview or Developer Preview label |
| `![Text](path "Caption")` | A picture, built into the page. The caption is optional. See [[brand-assets]] |
| `<details><summary>Title</summary>` … `</details>` | A collapsed section. Don't nest them |
| `<!-- tabs -->`, `#### Tab: Name`, `<!-- /tabs -->` | Tabs |
| `<!-- diagram: diagram.yaml -->` | A diagram in slide style. See [[diagram-style]] |
| `<!-- variables -->` | The input fields |
| `<!-- include: file.html -->` | Raw HTML. A `module.js` in the folder is added to the page |

Keep real files in `guide/manifests/<topic>/` and include them, so that readers and the page use the same YAML. Use the default of a variable as the placeholder in the file; the page then makes it editable.

Every page needs at least one diagram. Describe it in YAML; the build draws it. The rules are in [[diagram-style]]. Never draw an SVG by hand.

After every step in which a model calls tools, show the answer and then its trace from **Observe & monitor → Agent traces**. The trace proves which tools ran, and it is what people ask for next. Crop it to the trace, and use only your own test questions.

## When something didn't work at first

Every fix goes into the guide, in the same pull request. The test: a reader with an empty cluster follows the page and never sees your problem.

| What you did | Where it goes |
| --- | --- |
| Changed a command or a file until it worked | The step and `guide/manifests/`, then `make gitops`. Replace the version that failed |
| Applied or patched something by hand on the cluster | A command in the step, or a file. Check your history for what you forgot |
| Found the cause of an error | A row under Troubleshooting: what you see, cause, what to do. The text of the error helps people who search |
| Learned why it happens | The wiki page of the topic, with `observed:` and the date |
| Worked around a problem in the product | If it uses documented features: the step. If not: its own section at the end of the module, its own file in `guide/manifests/workarounds/` and its own GitOps package, labeled "Not officially supported". The normal steps say plainly what doesn't work. Also [[verification-backlog]] |
| Answered a question about the guide | The module, where the reader looked for it |

Example: NVIDIA's GPU dashboard stayed empty. Module 02 now has the command with the two changed metric names, the reason in one sentence and a troubleshooting row. The analysis is in [[openshift-console-gpu-and-gateway-views]].

## Before you ask for a review

- Everything that you fixed on the cluster is in the step, in the files and under Troubleshooting.

- Every command was copied from the page and run, or the page says that it wasn't.
- The page has preconditions, a way to check the result, and a cleanup.
- Sources are listed, with versions.
- It works in light and dark mode, and on a narrow window.
- `make check` passes.
