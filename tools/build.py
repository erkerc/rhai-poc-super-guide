#!/usr/bin/env python3
"""Build site/ from guide/. With no arguments, builds the hub and every module.

    python3 tools/build.py                    # everything, from an empty site/
    python3 tools/build.py 09-gpu-sharing     # one module, plus the hub
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GUIDE, SITE = ROOT / "guide", ROOT / "site"


def main() -> int:
    names = sys.argv[1:]
    known = sorted(p.parent.name for p in GUIDE.glob("modules/*/module.json"))
    if unknown := [n for n in names if n not in known]:
        print(f"Unknown module: {', '.join(unknown)}. Choose from: {', '.join(known)}")
        return 2
    if not names and SITE.exists():
        shutil.rmtree(SITE)
    SITE.mkdir(exist_ok=True)
    for folder in ("manifests", "scripts"):  # the pages link to these files
        shutil.copytree(GUIDE / folder, SITE / folder, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
    for files in GUIDE.glob("modules/*/files"):  # module files that are served next to the page
        shutil.copytree(files, SITE, dirs_exist_ok=True)
    failed = []
    for name in ["hub", *(names or known)]:
        script = GUIDE / ("hub" if name == "hub" else f"modules/{name}") / "build.py"
        run = subprocess.run([sys.executable, str(script)], capture_output=True, text=True)
        print(f"{'ok  ' if run.returncode == 0 else 'FAIL'} {name}")
        if run.returncode:
            failed.append(name)
            print("\n".join((run.stdout + run.stderr).splitlines()[-8:]))
    print(f"\nOpen {SITE.relative_to(ROOT)}/index.html" if not failed else f"\nFailed: {', '.join(failed)}")
    return bool(failed)


if __name__ == "__main__":
    sys.exit(main())
