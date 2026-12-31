#!/usr/bin/env python3
"""Release helpers. The process is in wiki/pages/release-management.md.

    release.py status     verification status of each module
    release.py gate       fail unless every module is ready for the release in guide.json
    release.py start 3.7  move this branch to a new RHOAI minor and reset every verification
    release.py package    zip the built site, the GitOps folder and the release notes
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOP = json.loads((ROOT / "guide/guide.json").read_text(encoding="utf-8"))
MINOR, REVISION = TOP["release"]["rhoaiMinor"], TOP["release"]["revision"]
TAG = f"rhoai-{MINOR}-r{REVISION}"


def modules(drafts: bool = False) -> list[dict]:
    found = [json.loads(p.read_text(encoding="utf-8")) for p in (ROOT / "guide/modules").glob("*/module.json")]
    return sorted((m for m in found if drafts or not m.get("draft")), key=lambda m: m["order"])


def status() -> int:
    print(f"Next release: {TAG} ({TOP['release']['status']})\n")
    print(f"{'':4} {'Module':18} {'Status':13} {'RHOAI':7} {'Date':11} {'By':16} Owner")
    for m in modules(drafts=True):
        v = m["verification"]
        cells = [v["status"], v.get("rhoai") or "-", v.get("date") or "-", v.get("by") or "-"]
        print(f"{m['code']:4} {m['shortTitle'][:18]:18} {cells[0]:13} {cells[1]:7} {cells[2]:11} {cells[3]:16} {m['owner']}{'  (draft, not in the release)' if m.get('draft') else ''}")
    return 0


def notes() -> str | None:
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    m = re.search(rf"^## {re.escape(TAG)}\b.*?(?=^## |\Z)", text, re.M | re.S)
    return m[0].strip() if m else None


def gate() -> int:
    problems = []
    for m in modules():
        v = m["verification"]
        where = f"{m['code']} {m['shortTitle']}"
        if v["status"] not in ("verified", "partial"):
            problems.append(f"{where}: status is '{v['status']}'")
        elif not str(v.get("rhoai") or "").startswith(MINOR + "."):
            problems.append(f"{where}: verified on RHOAI {v.get('rhoai')}, not {MINOR}")
        elif v["status"] == "partial" and not v.get("knownGaps"):
            problems.append(f"{where}: a partial module needs verification.knownGaps")
        elif not v.get("by"):
            problems.append(f"{where}: verification.by is empty")
        if m["owner"] == "unassigned":
            problems.append(f"{where}: no owner")
    if not notes():
        problems.append(f"CHANGELOG.md has no '## {TAG}' section")
    if TOP["release"]["status"] != "ready":
        problems.append("guide.json: set release.status to 'ready' when the review is complete")
    if "YOUR-ORG" in TOP["repoUrl"]:
        problems.append("guide.json: repoUrl still has a placeholder")
    ref = os.environ.get("GITHUB_REF_NAME", "")
    if ref.startswith("rhoai-") and ref != TAG:
        problems.append(f"the tag is {ref}, but guide.json describes {TAG}")
    print("\n".join(f"- {p}" for p in problems) if problems else f"Ready. Tag it: git tag -s {TAG} -m 'PoC super guide for RHOAI {MINOR}, revision {REVISION}'")
    return bool(problems)


def package() -> int:
    if not (ROOT / "site/index.html").exists():
        print("Run 'make build' first")
        return 1
    out = ROOT / "dist" / f"rhai-poc-super-guide-{TAG}.zip"
    out.parent.mkdir(exist_ok=True)
    gitops = subprocess.run(["git", "ls-files", "gitops"], cwd=ROOT, capture_output=True, text=True).stdout.split("\n")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        base = f"rhai-poc-super-guide-{TAG}"
        for path in sorted((ROOT / "site").rglob("*")):
            if path.is_file():
                z.write(path, f"{base}/{path.relative_to(ROOT / 'site')}")
        for name in filter(None, gitops):
            z.write(ROOT / name, f"{base}/{name}")
        z.writestr(f"{base}/RELEASE-NOTES.md", notes() or f"# {TAG}\n\nDevelopment build. Not a release.\n")
    (ROOT / "dist/release-notes.md").write_text((notes() or "") + "\n", encoding="utf-8")
    print(f"Wrote {out.relative_to(ROOT)}")
    return 0


def start(minor: str) -> int:
    if not re.fullmatch(r"\d+\.\d+", minor):
        print("Give a minor version, for example: release.py start 3.7")
        return 2
    TOP["release"] = {"rhoaiMinor": minor, "revision": 1, "status": "in-verification"}
    TOP["platformBaseline"]["rhoai"] = f"{minor}.0"
    (ROOT / "guide/guide.json").write_text(json.dumps(TOP, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for path in (ROOT / "guide/modules").glob("*/module.json"):
        m = json.loads(path.read_text(encoding="utf-8"))
        old = m["verification"]
        before = f"Last status: {old['status']} on RHOAI {old['rhoai']} ({old['date']}). " if old.get("rhoai") else ""
        m["verification"] = {**{k: None for k in ("rhoai", "date", "by", "environment")}, "status": "needs-review", "evidence": before + old.get("evidence", "")}
        path.write_text(json.dumps(m, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"guide.json now targets RHOAI {minor}. Review platformBaseline (OCP, RHCL and the other operators) by hand.")
    return 0


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "start":
        sys.exit(start(sys.argv[2]))
    commands = {"status": status, "gate": gate, "package": package}
    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        sys.exit(__doc__)
    sys.exit(commands[sys.argv[1]]())
