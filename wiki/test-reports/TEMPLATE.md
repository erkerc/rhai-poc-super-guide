# Test report: <topic>, round <n>

Copy this file to `YYYY-MM-DD-topic.md`. The rules are in [developer and tester roles](../pages/agent-roles.md).

- Tester: antigravity@erkerc (<model>)
- Date: YYYY-MM-DD
- Tested commit: <hash>, branch or tag <name>
- Environment: OpenShift <version>, OpenShift AI <version>, <GPU>. No hostnames
- Board task: <task>

## Result

| Module | Text | Files | Pages | Cluster | Findings |
| --- | --- | --- | --- | --- | --- |
| 00-operators | passed | passed | passed | not run | T1 |

Use `passed`, `failed` or `not run`. Say here in one or two sentences what a reader can rely on.

## Findings

### T1: <what is wrong, in one line>

- Severity: blocker | major | minor
- Status: open
- Where: <module, step or file with line>
- Did: <exact command or click>
- Expected: <what the guide or the documentation says, with URL>
- Got: <the result, only the line that matters>
- Kind: observed on a cluster | documentation says otherwise | inferred
- Suggestion: <optional>

**Developer:** <filled in by the developer: cause, change, commit, or the reason to reject it>

**Second test:** <filled in by the tester: what was run again, date, result>

## Passed

- <what you ran, and what it proves>

## Not tested

- <what, and why>
