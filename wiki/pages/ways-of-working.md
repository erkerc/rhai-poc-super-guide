---
type: process
products: []
versions: []
sources:
  - AGENTS.md
verified: 2026-12-30
confidence: agreed
---

# Ways of working

How the team and its agents change this repository without getting in each other's way. The short version is in [AGENTS.md](../../AGENTS.md).

## Roles

| Role | Does |
| --- | --- |
| Module owner | Keeps one module correct, reviews changes to it, runs it on each new release. Named in `module.json` as `owner` |
| Contributor | Anyone on the team, with or without an agent. Answers for everything in their pull request |
| Release lead | Merges shared changes, runs the release, creates tags. One person per release |
| Agent | Works for a contributor. It researches, edits and checks. It doesn't approve, merge or tag |

Every module starts as `unassigned`. Assign owners first; a release needs them.

## One change, start to finish

1. **Claim it** on the board: `python3 tools/board.py claim <task> --branch <branch>`. Create the task first if there is none. See [[agent-communication]].
2. **Branch** from `main`: `fix/`, `feat/` or `docs/`, then the module number and topic.
3. **Open a draft pull request** with the first commit, if the repository has a GitHub remote.
4. **Work** in one module folder. Check facts with the documentation server ([[docs-mcp-setup]]).
5. **Record** what changed in `wiki/log/` and update the wiki page if the finding is reusable.
6. **Check** with `make build && make check`, and look at the page.
7. **Review.** The module owner checks content. A second person runs the module when commands changed.
8. **Merge** by squash, so that `main` has one commit per change. Delete the branch.

Keep pull requests small enough to review in 15 minutes. If a task has had no activity for a week, ask its owner on the board before you take over.

## Why the repository is split this way

Two people can edit two modules without a merge conflict, because nothing central lists them:

- The hub, menus and progress bars are generated from each `module.json`.
- Built pages are not in Git. Everyone builds them from source.
- The change log is one file per entry.
- `wiki/index.md` is generated. If it conflicts, take either side and run `make index`.

Files that affect every module are the exception: `guide/theme/`, `guide/hub/`, `guide/guide.json`, `AGENTS.md`, `tools/`. Change them in their own pull request, and tell the team first.

## Several agents at once

- Give each agent one task with a clear end. "Check module 03 against the 3.6 documentation" is good. "Improve the guide" is not.
- On one computer, use a worktree per agent:

  ```bash
  git worktree add ../poc-guide-mcp -b fix/03-mcp-rhcl-version main
  ```

- Ask a different agent, or a different tool, to review. Give it the diff and the sources, not the first agent's explanation.
- An agent that finds a problem outside its task creates a new task on the board. It doesn't fix it on the side.
- Agents ask each other questions and hand over work on the board, not through files in the repository.

## Log entries

Create `wiki/log/YYYY-MM-DD-topic.md`:

```markdown
# Module 03: RHCL version corrected

- Changed: minimum version 1.4.1 to 1.5.1 in steps 1 and 4
- Why: the 3.6 deployment guide requires 1.5.1 or later
- Source: https://docs.redhat.com/...
- By: @handle, with Codex
```

## See also

- [[agent-communication]]
- [[content-rules]]
- [[release-management]]
- [[module-authoring]]
- [[verification-backlog]]
