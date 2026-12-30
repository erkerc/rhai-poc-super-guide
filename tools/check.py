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

import wiki

ROOT = Path(__file__).resolve().parents[1]
GUIDE, SITE = ROOT / "guide", ROOT / "site"
DOCS_MCP = "https://docs-mcp.api.redhat.com/mcp"
MCP_FILES = [".mcp.json", ".codex/config.toml", ".cursor/mcp.json", ".agents/mcp_config.json", ".vscode/mcp.json", ".gemini/settings.json"]
MODULE_KEYS = {"id", "order", "code", "title", "shortTitle", "navLabel", "category", "href", "icon", "art", "status", "statusClass",
               "duration", "summary", "capabilities", "prerequisites", "storageKey", "totalSteps", "owner", "source", "verification"}
STATUSES = {"verified", "partial", "needs-review", "not-run"}

# Content that must never reach this repository. See wiki/pages/content-rules.md
SECRETS = {
    "private key": r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
    "OpenShift token": r"\bsha256~[A-Za-z0-9_-]{30,}",
    "AWS access key": r"\bAKIA[0-9A-Z]{16}\b",
    "GitHub token": r"\bgh[pousr]_[A-Za-z0-9]{30,}",
    "OpenAI or Anthropic key": r"\bsk-(?:ant-|proj-)?[A-Za-z0-9_-]{24,}",
    "Hugging Face token": r"\bhf_[A-Za-z0-9]{30,}",
    "NVIDIA API key": r"\bnvapi-[A-Za-z0-9_-]{30,}",
    "signed JWT": r"\beyJ[A-Za-z0-9_-]{20,}\.eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}",
    "MaaS key": r"\bsk-oai-[A-Za-z0-9_-]{16,}",
}
EXAMPLES = ("sk-oai-9876543210abcdef", "sk-maas-REPLACE_WITH_YOUR_MAAS_KEY")  # made-up values
HOST = re.compile(r"\b(?:api|apps)\.((?:[a-z0-9-]+\.)+[a-z]{2,})\b")
SAFE_HOST = re.compile(r"(?:^|\.)(?:example\.(?:com|org|net)|redhat\.com|openshift\.io|openshift\.com|k8s\.io|github\.com|openai\.com|anthropic\.com|githubcopilot\.com|"
                       r"toystore\.com|externalhostname\.com|abc\.p1\.openshiftapps\.com|local)$")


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
        v = m.get("verification", {})
        if v.get("status") not in STATUSES:
            errors.append(f"{name}/module.json: verification.status must be one of {', '.join(sorted(STATUSES))}")
        if v.get("status") == "verified" and not all(v.get(k) for k in ("rhoai", "date", "by", "environment", "evidence")):
            errors.append(f"{name}/module.json: a verified module needs rhoai, date, by, environment and evidence")
        if not (SITE / m.get("href", "")).is_file():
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
        for a in soup.find_all("a", href=True):
            href = unquote(a["href"])
            if re.match(r"[a-z][a-z0-9+.-]*:", href):
                continue
            target, _, anchor = href.partition("#")
            dest = (p.parent / target).resolve() if target else p
            if not dest.exists():
                errors.append(f"{p.relative_to(SITE.resolve())}: link {href} does not exist")
            elif anchor and dest in ids and anchor not in ids[dest]:
                errors.append(f"{p.relative_to(SITE.resolve())}: anchor {href} does not exist")
    return errors


def manifests() -> list[str]:
    errors = []
    for base in (GUIDE / "manifests", ROOT / "gitops"):
        for path in [*base.rglob("*.yaml"), *base.rglob("*.yml")]:
            try:
                list(yaml.safe_load_all(path.read_text(encoding="utf-8")))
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


def policy() -> list[str]:
    assert not SAFE_HOST.search(HOST.findall("api.lab.acme-corp.io")[0]), "the hostname rule is broken"
    errors = []
    for path in tracked():
        rel = path.relative_to(ROOT)
        if path.suffix in {".png", ".jpg", ".webp", ".woff2", ".svg"} or rel.parts[0] == "tools":
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for example in EXAMPLES:
            text = text.replace(example, "")
        for label, pattern in SECRETS.items():
            if re.search(pattern, text):
                errors.append(f"{rel}: looks like a {label}")
        if rel.parts[0] != "raw":  # snapshots of public documents keep their own examples
            for host in sorted({h for h in HOST.findall(text) if not SAFE_HOST.search(h)}):
                errors.append(f"{rel}: real-looking cluster host '{host}'. Use example.com")
    return errors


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
    for label, check in (("modules", modules), ("site links", links), ("manifests", manifests), ("wiki", wiki.lint),
                         ("content rules", policy), ("agent setup", agents)):
        problems = check()
        print(f"{'FAIL' if problems else 'ok  '} {label}")
        for p in problems:
            print(f"     {p}")
        failed += len(problems)
    print(f"\n{failed} problem(s)" if failed else "\nAll checks passed")
    return bool(failed)


if __name__ == "__main__":
    sys.exit(main())
