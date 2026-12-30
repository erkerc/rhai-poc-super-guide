---
type: process
products: []
versions: []
sources:
  - AGENTS.md
verified: 2026-12-30
confidence: agreed
---

# Content rules

What may go into this repository, and how to support a claim. `make check` finds many violations, but not all of them.

## Allowed and not allowed

| Content | Rule |
| --- | --- |
| Public documentation, upstream code and blogs | Yes, with URL and version |
| Test results from your own lab | Yes, without hostnames, IP addresses, account IDs or user names |
| Example values | `example.com`, `YOUR-ORG`, or a named placeholder |
| Customer names, data, sizing, tickets or meeting notes | Never |
| Credentials, kubeconfigs, pull secrets, API keys | Never, also not expired ones |
| Preview features that are in the public documentation | Yes, with a label. See below |
| Red Hat roadmaps, internal decks, unreleased features, internal pricing | Never |
| Red Hat Knowledgebase solutions and articles | Link and summarize in your own words. Don't paste the text; it needs a subscription |
| Personal or preview container images | Only when nothing supported works. Say so next to the image, and pin a digest |

The rules hold for private repositories too. If something slips through, tell the release lead at once: the fix is to rotate the credential and clean the history.

## How to support a claim

Order of trust:

1. Red Hat documentation for the target release, through the MCP server ([[docs-mcp-setup]])
2. Red Hat release notes, life-cycle and support pages, errata
3. The custom resource on a cluster of the target release: `oc explain <kind>.spec`
4. Upstream documentation or source code at the version that the product ships
5. Your own test, with date and versions

Blogs, model memory and older pages of this wiki are hints, not sources.

If two sources disagree, write down both and which one you followed.

## Words for confidence

Use these values in wiki frontmatter:

| `confidence` | Meaning |
| --- | --- |
| `documented` | Taken from the cited documentation |
| `tested` | Someone ran it. The page says on which versions |
| `inferred` | Concluded from sources, not stated by them |
| `agreed` | A team decision, used for process pages |

## Support labels

Technology Preview and Developer Preview features may be in the guide, with a visible label. State the level that the release notes of the target release give:

| Level | Meaning | How to mark it |
| --- | --- | --- |
| Generally Available | Supported for production | No label needed |
| Technology Preview | No production SLA, might not be functionally complete | Write "Technology Preview" or "(TP)", or use a `[!TP]` box |
| Developer Preview | Not supported by Red Hat, not for production | Write "Developer Preview" or "(DP)", or use a `[!DP]` box |

The build turns the words into colored labels. Also list the features under `support` in `module.json`, with the source; `make check` fails if a page has a label and the list is empty. When a new release changes a level, update both.

If you can't find a label, say that you didn't find one. Never call a feature supported because it worked in a lab.
