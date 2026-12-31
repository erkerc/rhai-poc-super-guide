---
type: process
products: []
versions: []
sources:
  - AGENTS.md
verified: 2026-12-31
confidence: agreed
---

# Ways of working

How the team and its agents change this repository without getting in each other's way. The short version is in [AGENTS.md](../../AGENTS.md).

## Roles

For now, Erkan Ercan (`erkerc`) is the sole maintainer. He is also the module owner and release lead where the pages name one, until someone else is assigned.

| Role | Does |
| --- | --- |
| Maintainer | Approves and merges every pull request. Currently `erkerc` |
| Module owner | Keeps one module correct, reviews changes to it, runs it on each new release. Named in `module.json` as `owner` |
| Contributor | Anyone on the team, with or without an agent. Answers for everything in their pull request |
| Release lead | Runs the release, creates tags. One person per release |
| Developer agent | Works for a contributor. It researches, edits and checks, on a new branch with a pull request for every change. It doesn't approve, merge or tag |
| Tester agent | A different tool than the developer. It tests the guide and writes a report. It changes nothing else. See [[agent-roles]] |

Every module starts as `unassigned`. Assign owners first; a release needs them.

## One change, start to finish

1. **Claim it** on the board: `python3 tools/board.py claim <task> --branch <branch>`. Create the task first if there is none. See [[agent-communication]].
2. **Create a new branch** from an up-to-date `main`: `fix/`, `feat/` or `docs/`, then the module number and topic. Every change needs one, also a one-line fix.
3. **Open a draft pull request** with the first commit. Commits and pull requests go out as `erkerc` for now. See [Pull requests](#pull-requests).
4. **Work** in one module folder. Check facts with the documentation server ([[docs-mcp-setup]]).
5. **Record** what changed in `wiki/log/` and update the wiki page if the finding is reusable.
6. **Check** with `make build && make check`, and look at the page.
7. **Review.** The module owner checks content. A second person runs the module when commands changed.
8. **Merge.** The maintainer merges by squash, so that `main` has one commit per change, and deletes the branch.

Keep pull requests small enough to review in 15 minutes. If a task has had no activity for a week, ask its owner on the board before you take over.

## Pull requests

Push the branch and open the pull request from your worktree. `gh` must be signed in as `erkerc`; check it with `gh auth status`.

```bash
git push -u origin fix/03-mcp-rhcl-version
gh pr create --draft --base main --title "Module 03: correct the RHCL version" --body-file /tmp/pr.md
gh pr ready        # when make check passes
```

- Fill in `.github/pull_request_template.md` for the body. Name the agent under "AI tools used", because the account doesn't show which agent did the work.
- An agent without access to GitHub commits on its branch, sets the task to `review` on the board, and gives the user these commands.
- GitHub doesn't let authors approve their own pull request. While `erkerc` opens and merges all of them, branch protection for `main` must require a pull request and passing checks, but no approval. Turn on "Require review from Code Owners" when there is a second maintainer.
- Until then, the review comes from the tester agent, and the maintainer decides.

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
- Agents ask each other questions and hand over work on the board, not through files in the repository. The one exception is a test report in `wiki/test-reports/`, because its findings need a history.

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

- [[agent-roles]]
- [[agent-communication]]
- [[content-rules]]
- [[release-management]]
- [[module-authoring]]
- [[verification-backlog]]
