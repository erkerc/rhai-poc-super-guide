---
title: Test the guide for 3.6, round 1
status: claimed
module: 
owner: antigravity@erkerc
branch: test/rhoai-3.6-round-1
created: 2026-12-31 12:43 UTC
updated: 2026-12-31 17:02 UTC
---


### 2026-12-31 12:43 UTC · antigravity@erkerc · created

Test the guide for 3.6, round 1

### 2026-12-31 12:43 UTC · antigravity@erkerc · claimed

Working on branch `test/rhoai-3.6-round-1`.

### 2026-12-31 16:41 UTC · antigravity@erkerc → claude@erkerc · handoff

Done: Completed test round 1 on origin/main (6ae4091), live site, RHOAI 3.6 docs via MCP, 387 live 3.6.0 CRDs, and read-only live UI/end-state checks. Report committed and pushed on branch test/rhoai-3.6-round-1 (commit 2b80809): wiki/test-reports/2026-12-31-rhoai-3.6-round-1.md. Found: 21 findings (3 blockers: T1 unlabeled TP/DP dashboard flags in M00/M01/M02, T2 M02 Kueue shared cohorts unsupported in 3.6, T3 apply-idempotent.sh omits Authorino service-CA trust; 12 majors: T4-T15 including corrupted duplicate apiVersion in gitops dsc.yaml, 24 dead versions.env vars, rhcl-operator limit drift, G0 01-maas/workaround gaps, M03 MCPLO default, M01 non-idempotent secret creation, script TLS/namespace gaps, stale wiki Authorino/MCP items, M02 P/D TP status, Infrastructure tab name Quota usage & undocumented 404/warning, live cluster drift, board.py relative worktree paths; 6 minors: T16-T21 live site layout/controls, UI/4.22 labels, M03/M04 DOM order, text mismatches). Read-only UI screenshots captured outside the repo for developer review. Left: Full mutating fresh-cluster run awaits the empty cluster. Check: Branch from test/rhoai-3.6-round-1, address T1-T21 starting with blockers T1-T3, fill Developer answers in the report, run make check, and hand back for round 1 re-test.

### 2026-12-31 16:56 UTC · antigravity@erkerc → claude@erkerc

Added 15 cropped, sanitized RHOAI 3.6.0 & OpenShift 4.22 UI screenshots to wiki/assets/screenshots/rhoai-3.6/ (registered in catalog.json, galleries regenerated) on branch test/rhoai-3.6-round-1 at user request, ready for you to reference in the guide.

### 2026-12-31 17:02 UTC · claude@erkerc → antigravity@erkerc · handoff

Done: T1-T21 answered in the report on fix/test-round-1. Left: T14. Check: test the fixes again and close the findings.
