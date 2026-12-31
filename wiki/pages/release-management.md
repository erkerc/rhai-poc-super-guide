---
type: process
products: [rhoai]
versions: []
sources:
  - https://access.redhat.com/support/policy/updates/rhoai-sm/lifecycle
  - https://access.redhat.com/kb/7133798
verified: 2026-12-30
confidence: agreed
---

# Release management

A release of this guide is a Git tag that names an OpenShift AI minor release.

## Tags

`rhoai-<minor>-r<revision>`

| Tag | Meaning |
| --- | --- |
| `rhoai-3.6-r1` | First release of the guide for OpenShift AI 3.6 |
| `rhoai-3.6-r2` | Corrections or new modules, still for 3.6 |
| `rhoai-3.7-r1` | First release for 3.7 |

The `r` number belongs to this guide. It says nothing about OpenShift AI z-streams: `rhoai-3.6-r2` is not OpenShift AI 3.6.2. The exact z-stream that a module ran on is in its `module.json`.

## Branches

| Branch | Content |
| --- | --- |
| `main` | The latest OpenShift AI GA release. Demos and PoCs use this |
| `release-3.6` | Created when `main` moves to 3.7. Only for corrections to the 3.6 guide |
| `next-3.7` | Optional. Early Access work, before 3.7 is GA. Never merged into `main` before GA |

OpenShift AI ships a GA release about every three months. The [life-cycle page](https://access.redhat.com/support/policy/updates/rhoai-sm/lifecycle) has the dates.

## Verify a module

`make status` lists the state. Values in `module.json`, under `verification.status`:

| Status | Meaning | Can be released? |
| --- | --- | --- |
| `not-run` | Written from documentation | No |
| `needs-review` | Ran before, but the module or the target release changed | No |
| `partial` | Ran on the target release, with gaps listed in `knownGaps` | Yes. The gaps go into the release notes |
| `verified` | A person ran every step on the target release | Yes |

A module with `"draft": true` in `module.json` stays in the repository, but not in the site and not in the release. Build it by name to look at it: `make build M=09-gpu-sharing`. Remove the line when it has run on a cluster, and add its box to `guide/hub/map.yaml`.

Preview features don't block a release. They need a correct label: compare `support` in `module.json` with the release notes.

To verify a module:

1. Compare it with the documentation of the target release. Fix what changed.
2. Run every step on a cluster with that release, from a clean project. Use the page as a reader would: copy the commands, don't correct them silently.
3. Run the rollback or cleanup.
4. Fill in `verification`:

   ```json
   "verification": {
     "status": "verified",
     "rhoai": "3.6.0",
     "date": "2027-01-15",
     "by": "github-handle",
     "environment": "OpenShift 4.22 on AWS, one L40S",
     "evidence": "All 8 steps passed. Chat and streaming returned tool calls.",
     "knownGaps": []
   }
   ```

5. Open a pull request. The module owner, or a second person if the owner ran it, reviews it.

## Create a release

The release lead does this, or asks an agent to do it.

1. Announce a freeze: only corrections go into `main`.
2. Check that every module is `verified` or `partial` on the target minor.
3. Write the `CHANGELOG.md` section for the tag: changes, known gaps, versions tested.
4. In `guide/guide.json`, set `release.status` to `ready`. Merge.
5. On an updated `main`:

   ```bash
   make build && make check && make release-check
   git tag -s rhoai-3.6-r1 -m "PoC super guide for RHOAI 3.6, revision 1"
   git push origin rhoai-3.6-r1
   ```

6. The `release` workflow repeats the checks and publishes a GitHub release with the zip file.
7. Open a pull request that raises `release.revision` and sets `release.status` to `in-verification`.

Never move or delete a published tag. If a release is wrong, publish the next revision.

## The website

The workflow `pages` publishes the built guide to <https://erkerc.github.io/rhai-poc-super-guide/> after every merge to `main`. The website follows `main`, not the tags. A tested version is the zip file of a release.

- It needs **Settings → Pages → Source: GitHub Actions** once. Without it, the job `deploy` fails and nothing else is affected.
- Everything in `site/` becomes public. The [[content-rules]] hold for it as for the repository.
- To take it offline, use **Settings → Pages → Unpublish site**, and disable the workflow under **Actions**. Otherwise, the next merge publishes it again.

## Move to a new OpenShift AI release

When a new minor release is GA:

1. Release or close open work on the current minor.
2. Create the branch for the old release: `git branch release-3.6 && git push origin release-3.6`.
3. On a branch from `main`, run `python3 tools/release.py start 3.7`. It updates `guide.json` and sets every module to `needs-review`.
4. Read the 3.7 release notes, and update the preview labels in every `module.json`. Create a wiki page `rhoai-3.7-changes-from-3.6` and list the modules that each change affects.
5. Check the supported OpenShift versions and the required operator versions. Update `platformBaseline` in `guide.json` and the channels in `gitops/versions.env`.
6. Merge, then open one "Verify a module" issue per module.

Until the first tag of the new minor exists, tell readers who need a tested guide to use the last tag of the old one.

## See also

- [[ways-of-working]]
- [[verification-backlog]]
- [[rhoai-3.6-changes-from-3.5]]
