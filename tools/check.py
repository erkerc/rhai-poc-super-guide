#!/usr/bin/env python3
"""Every check that a pull request must pass. Run `make build` first."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

import yaml
from bs4 import BeautifulSoup

import assets
import policy
import sync_gitops
import wiki

ROOT = Path(__file__).resolve().parents[1]
GUIDE, SITE = ROOT / "guide", ROOT / "site"
DOCS_MCP = "https://docs-mcp.api.redhat.com/mcp"
MCP_FILES = [".mcp.json", ".codex/config.toml", ".cursor/mcp.json", ".agents/mcp_config.json", ".vscode/mcp.json", ".gemini/settings.json"]
MODULE_KEYS = {"id", "order", "code", "title", "shortTitle", "navLabel", "category", "href", "icon", "status", "statusClass",
               "duration", "summary", "capabilities", "prerequisites", "storageKey", "totalSteps", "owner", "source", "verification"}
STATUSES = {"verified", "partial", "needs-review", "not-run"}


def tracked() -> list[Path]:
    out = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT, capture_output=True, text=True)
    return [ROOT / f for f in out.stdout.splitlines() if (ROOT / f).is_file()]


def modules() -> list[str]:
    errors, seen = [], {}
    top = json.loads((GUIDE / "guide.json").read_text(encoding="utf-8"))
    ids = set()
    for path in sorted(GUIDE.glob("modules/*/module.json")):
        m = json.loads(path.read_text(encoding="utf-8"))
        name = path.parent.name
        errors += [f"{name}/module.json: missing '{k}'" for k in sorted(MODULE_KEYS - m.keys())]
        for key in ("id", "order", "code", "href", "storageKey"):
            other = seen.setdefault((key, m.get(key)), name)
            if other != name:
                errors.append(f"{name}/module.json: {key} '{m.get(key)}' is already used by {other}")
        ids.add(m.get("id"))
        support = m.get("support") or {}
        sources = support.get("source") or []
        sources = [sources] if isinstance(sources, str) else sources
        if (support.get("tp") or support.get("dp")) and not (sources and all(u.startswith("https://") for u in sources)):
            errors.append(f"{name}/module.json: support needs a source URL for its labels")
        page = SITE / m.get("href", "")
        written = set(re.findall(r'class="sup (tp|dp)"', re.sub(r"<aside.*?</aside>", "", page.read_text(encoding="utf-8"), flags=re.S))) if page.is_file() else set()
        errors += [f"{name}/module.json: the page mentions a {k.upper()} feature, but support.{k} is empty" for k in sorted(written) if not support.get(k)]
        v = m.get("verification", {})
        if v.get("status") not in STATUSES:
            errors.append(f"{name}/module.json: verification.status must be one of {', '.join(sorted(STATUSES))}")
        if v.get("status") == "verified" and not all(v.get(k) for k in ("rhoai", "date", "by", "environment", "evidence")):
            errors.append(f"{name}/module.json: a verified module needs rhoai, date, by, environment and evidence")
        if not m.get("draft") and not (SITE / m.get("href", "")).is_file():
            errors.append(f"{name}: site/{m.get('href')} was not built")
    for t in top["tracks"]:
        errors += [f"guide.json: track '{t['id']}' lists unknown module '{x}'" for x in t["modules"] if x not in ids]
    if not top["platformBaseline"]["rhoai"].startswith(top["release"]["rhoaiMinor"] + "."):
        errors.append("guide.json: platformBaseline.rhoai does not match release.rhoaiMinor")
    return errors


def links() -> list[str]:
    errors, soups = [], {}
    pages = sorted(SITE.rglob("*.html"))
    for p in pages:
        soups[p.resolve()] = BeautifulSoup(p.read_text(encoding="utf-8"), "html.parser")
    ids = {p: {t["id"] for t in s.find_all(id=True)} for p, s in soups.items()}
    for p, soup in soups.items():
        targets = [a["href"] for a in soup.find_all("a", href=True)]
        targets += [o["value"] for o in soup.select("#modSwitcher option[value]")]
        for href in map(unquote, targets):
            if re.match(r"[a-z][a-z0-9+.-]*:", href):
                continue
            target, _, anchor = href.partition("#")
            dest = (p.parent / target).resolve() if target else p
            if not dest.exists():
                errors.append(f"{p.relative_to(SITE.resolve())}: link {href} does not exist")
            elif anchor and dest in ids and anchor not in ids[dest]:
                errors.append(f"{p.relative_to(SITE.resolve())}: anchor {href} does not exist")
    return errors


class UniqueKeys(yaml.SafeLoader):
    """YAML allows a key once. The default loader and oc take the last one without a word."""

    def construct_mapping(self, node, deep=False):
        seen = set()
        for key, _ in node.value:
            if key.tag != "tag:yaml.org,2002:merge" and isinstance(key, yaml.ScalarNode):
                if key.value in seen:
                    raise yaml.constructor.ConstructorError(None, None, f"duplicate key '{key.value}' in line {key.start_mark.line + 1}", key.start_mark)
                seen.add(key.value)
        return super().construct_mapping(node, deep)


def manifests() -> list[str]:
    errors = sync_gitops.check()
    for base in (GUIDE / "manifests", ROOT / "gitops"):
        for path in [*base.rglob("*.yaml"), *base.rglob("*.yml")]:
            try:
                list(yaml.load_all(path.read_text(encoding="utf-8"), Loader=UniqueKeys))
            except yaml.YAMLError as e:
                errors.append(f"{path.relative_to(ROOT)}: {str(e).splitlines()[0]}")
    tool = shutil.which("kustomize") or shutil.which("oc") or shutil.which("kubectl")
    if not tool:
        print("     note: kustomize, oc and kubectl are missing, so the overlays were not built")
        return errors
    cmd = [tool, "build"] if tool.endswith("kustomize") else [tool, "kustomize"]
    for path in sorted([*(ROOT / "gitops/overlays").glob("*/kustomization.yaml"), *(ROOT / "gitops/submodules").glob("*/kustomization.yaml"),
                        *(GUIDE / "manifests").glob("*/kustomization.yaml")]):
        run = subprocess.run([*cmd, str(path.parent)], capture_output=True, text=True)
        if run.returncode:
            errors.append(f"{path.parent.relative_to(ROOT)}: {run.stderr.strip().splitlines()[-1]}")
    return errors


def content() -> list[str]:
    errors = []
    for path in tracked():
        rel = path.relative_to(ROOT)
        if path.suffix in {".png", ".jpg", ".webp", ".woff2", ".svg"} or rel.parts[0] == "tools":
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        # snapshots of public documents keep their own example hosts
        errors += [f"{rel}: {v}" for v in policy.violations(text, hosts=rel.parts[0] != "raw")]
    return errors


def diagrams() -> list[str]:
    """Diagrams come from YAML, so that all of them look like our slides."""
    files = [p for d in ("modules", "hub", "templates") for p in (GUIDE / d).rglob("*") if p.suffix in {".py", ".html", ".md", ".svg", ".js"}]
    return [f"{p.relative_to(ROOT)}: draws an SVG by hand. Use a YAML diagram, see wiki/pages/diagram-style.md"
            for p in files if "<svg" in p.read_text(encoding="utf-8")]


def agents() -> list[str]:
    errors = [f"{f}: does not configure {DOCS_MCP}" for f in MCP_FILES if DOCS_MCP not in (ROOT / f).read_text(encoding="utf-8")]
    for f in MCP_FILES:
        if f.endswith(".json"):
            json.loads((ROOT / f).read_text(encoding="utf-8"))
    size = (ROOT / "AGENTS.md").stat().st_size
    if size > 12_000:
        errors.append(f"AGENTS.md is {size} bytes. Keep it under 12,000 so that every agent reads all of it; move detail to the wiki")
    return errors


def main() -> int:
    failed = 0
    for label, check in (("modules", modules), ("site links", links), ("manifests", manifests), ("wiki", wiki.lint), ("assets", assets.lint),
                         ("content rules", content), ("diagrams", diagrams), ("agent setup", agents)):
        problems = check()
        print(f"{'FAIL' if problems else 'ok  '} {label}")
        for p in problems:
            print(f"     {p}")
        failed += len(problems)
    print(f"\n{failed} problem(s)" if failed else "\nAll checks passed")
    return bool(failed)


if __name__ == "__main__":
    sys.exit(main())
