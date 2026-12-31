#!/usr/bin/env python3
"""Copy the tested guide manifests into the GitOps packages.

    python3 tools/sync_gitops.py          # write the copies
    python3 tools/sync_gitops.py --check  # fail if a copy is missing or different

guide/manifests is the source. Never edit a generated file under gitops/submodules.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE, TARGET = ROOT / "guide/manifests", ROOT / "gitops/submodules"

PACKAGES = {
    "00-base": ["00-projects.yaml", "01-storage.yaml"],
    "01-workaround-usage-dashboard": ["workarounds/usage-dashboard-missing-tokens.yaml"],  # not supported, never in an overlay
    "02-gpu": ["qwen38-hardware-profile.yaml", "qwen38-cache.yaml", "qwen38-download.yaml", "qwen38-single-gpu.yaml", "qwen38-maas.yaml"],
    "03-mcp": ["07-mcp-server.yaml", "08-mcp-gateway.yaml"],
    "04-agents": ["05-ogx.yaml.in", "14-nemo-enterprise.yaml.in"],
    "05-mlflow": ["02-mlflow.yaml.in", "03-model-registry.yaml"],
    "06-evalhub": ["06-evalhub.yaml.in"],
    "07-workbenches": ["15-workbench.yaml.in"],
    "08-external-models": ["external-models/openai-compatible.yaml.in"],
    "11-gateway-guardrails": ["12-maas-guardrails.yaml"],
    "11-workaround-external-models": ["workarounds/guardrails-external-models.yaml"],  # not supported, never in an overlay
}
# Guide variables become placeholders that `sed` or an overlay replaces.
VALUES = {
    "POC_APPS_DOMAIN": "REPLACE_CLUSTER_DOMAIN",
    "POC_MAAS_HOST": "maas.REPLACE_CLUSTER_DOMAIN",
    "POC_AI_HOST": "rh-ai.REPLACE_CLUSTER_DOMAIN",
    "POC_S3_HOST": "s3-openshift-storage.REPLACE_CLUSTER_DOMAIN",
    "POC_BUCKET": "super-guide-mlflow",
    "POC_EXTERNAL_HOST": "REPLACE_EXTERNAL_HOST",
    "POC_EXTERNAL_MODEL": "REPLACE_EXTERNAL_MODEL",
}


def render(name: str) -> str:
    text = (SOURCE / name).read_text(encoding="utf-8")
    text = re.sub(r"^#.*(?:envsubst|export POC_).*\n", "", text, flags=re.M)
    text = re.sub(r"\$\{(POC_\w+)\}", lambda m: VALUES[m.group(1)], text)
    # GitOps can't read a generated bucket name, so it asks for a fixed one.
    text = text.replace("generateBucketName: super-guide-mlflow", "bucketName: super-guide-mlflow")
    return f"# Generated from guide/manifests/{name} by tools/sync_gitops.py. Edit that file.\n{text}"


def files() -> dict[Path, str]:
    out = {}
    for package, names in PACKAGES.items():
        targets = []
        for name in names:
            target = re.sub(r"\.in$", "", Path(name).name)
            targets.append(target)
            out[TARGET / package / target] = render(name)
        extra = sorted(p.name for p in (TARGET / package).glob("*.yaml") if p.name not in {*targets, "kustomization.yaml"})
        assert not extra, f"gitops/submodules/{package}: not in tools/sync_gitops.py: {', '.join(extra)}"
        out[TARGET / package / "kustomization.yaml"] = (
            "apiVersion: kustomize.config.k8s.io/v1beta1\nkind: Kustomization\nresources:\n" + "".join(f"  - {t}\n" for t in targets))
    return out


def check() -> list[str]:
    try:
        wanted = files()
    except (AssertionError, FileNotFoundError, KeyError) as e:
        return [str(e)]
    return [f"{p.relative_to(ROOT)} differs from the guide. Run: python3 tools/sync_gitops.py"
            for p, text in wanted.items() if not p.is_file() or p.read_text(encoding="utf-8") != text]


if __name__ == "__main__":
    if "--check" in sys.argv:
        problems = check()
        print("\n".join(problems) or "GitOps copies are up to date")
        sys.exit(bool(problems))
    for path, text in files().items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        print(path.relative_to(ROOT))
