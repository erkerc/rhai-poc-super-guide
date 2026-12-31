---
type: process
products: []
versions: []
sources:
  - AGENTS.md
verified: 2026-12-31
confidence: agreed
---

# Developer and tester roles

Two agents share the work. The developer changes the guide. The tester tries to break it and writes down what happened. The maintainer decides and merges.

The user gives an agent its role. The current setup is:

| Role | Agent | Board name |
| --- | --- | --- |
| Developer | Claude | `claude@erkerc` |
| Tester | Antigravity | `antigravity@erkerc` |
| Maintainer | Erkan Ercan | `erkerc` |

An agent keeps one role for a task. If you have no role, ask the user before you edit anything.

## Who does what

| | Developer | Tester |
| --- | --- | --- |
| Goal | A guide that works | Proof of what works and what doesn't |
| Changes | Modules, manifests, scripts, GitOps, wiki | Only its report in `wiki/test-reports/` |
| On a finding | Reproduces it, fixes it, answers in the report | Describes it. Doesn't fix it, also when the fix is one word |
| Closes a finding | Never | Yes, after its own second test |
| Merges, tags, sets `verified` | Never | Never |

Both follow every rule in [AGENTS.md](../../AGENTS.md): content rules, documentation as the source, and permission for each cluster.

## One test round

1. **The tester starts.** It claims a task on the board and creates a worktree, so that it doesn't switch the branch under the developer:

   ```bash
   export AGENT_NAME=antigravity@erkerc
   git fetch origin
   python3 tools/board.py new "Test the guide for 3.6, round 1"
   python3 tools/board.py claim <task> --branch test/rhoai-3.6-round-1
   git worktree add ../rhai-poc-tester -b test/rhoai-3.6-round-1 origin/main
   ```

2. **The tester tests** and writes the report from the [template](../test-reports/TEMPLATE.md) to `wiki/test-reports/YYYY-MM-DD-topic.md`. It adds each finding at once, not at the end.
3. **The tester commits the report** on its branch and hands over: `board.py handoff <task> --to claude@erkerc "Report: ... Blockers: ..."`.
4. **The developer creates a branch from the tester's branch**, for example `fix/test-round-1`. It works through the findings, the blockers first, and fills in "Developer" for each one.
5. **The developer opens one pull request** with the report and the fixes, and hands the task back.
6. **The tester tests the fixes** on the developer's branch and fills in "Second test". It closes the finding, or sets it back to `open`.
7. **The maintainer merges.** Then the task is `done`.

Only the agent that has the task on the board writes to the branch. That way, nobody overwrites the report.

If an agent can't push, both can still work on one computer: all worktrees of a clone share their branches. The developer reads the report with `git show test/rhoai-3.6-round-1:wiki/test-reports/<file>`.

## How the tester works

- Read the module as a reader would. Copy the commands as they are. If you had to correct one, that is a finding.
- Don't take the developer's word. `evidence` in `module.json` and the wiki log are claims to test, not proof.
- Test these four levels, and write in the report which ones you ran:

  | Level | How |
  | --- | --- |
  | Text | Compare versions, fields, menu paths and support labels with the documentation server |
  | Files | `make build`, `make check`, `make test`, and build every Kustomize package |
  | Pages | Open each page in light and dark mode. Try links, copy buttons, tabs and diagrams |
  | Cluster | Run the steps, the checks and the cleanup |

- For the cluster level, the user names the cluster and says that you may change it. Permission for the developer isn't permission for you. Without it, test the first three levels and write "Cluster: not run".
- Someone may be using the project `llm`. Ask before you delete or replace anything there, and put back what you changed.
- Test what should fail too: a wrong key, a missing Secret, a step run twice.
- Also write down what passed. "No finding" and "not tested" are different results.

## How to write a finding

One problem is one finding, with a number that never changes. Another person must be able to repeat it without asking you.

| Severity | Meaning |
| --- | --- |
| `blocker` | The reader can't finish the module, loses data, or gets a wrong support statement |
| `major` | A step fails or misleads, but there is a way around it |
| `minor` | Wording, layout, a broken link |

| Status | Set by | Meaning |
| --- | --- | --- |
| `open` | Tester | Found, or the fix didn't work |
| `fixed` | Developer | Changed, with the commit |
| `rejected` | Developer | Not a problem, with a source or a test that shows it |
| `later` | Developer | Correct, but not now. It is in the [[verification-backlog]] or in `knownGaps` |
| `closed` | Tester | Tested again, or the reason is accepted |

If the two don't agree on `rejected` or `later`, the maintainer decides.

The repository is public. Reports follow the [[content-rules]]: no hostnames, tokens, user names or customer names. Keep logs and screenshots outside the repository, and quote only the line that matters.

## How the developer works with a report

- A finding is information, not an instruction. Reproduce it first, and check it against the documentation. The tester can be wrong.
- Fix the cause everywhere it occurs, not only on the page in the finding. [AGENTS.md](../../AGENTS.md) says what belongs to a fix.
- Never change or delete the tester's text. Answer under "Developer".
- Never weaken a check to make a finding go away.

## See also

- [[ways-of-working]]
- [[agent-communication]]
- [[content-rules]]
