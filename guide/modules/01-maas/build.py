#!/usr/bin/env python3
"""Build module 01 (MaaS). Edit page.html for content; styles, fonts and images are added here."""
from __future__ import annotations

import html
import re
import sys
from pathlib import Path

MODULE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(MODULE_DIR.parents[1] / "theme"))

import poc_theme as pt  # noqa: E402

OUT_HTML = pt.SITE_DIR / "maas-guide/maas-poc-runbook.html"


def manifest_code(match: re.Match[str]) -> str:
    """Show a file from guide/manifests, so that the page and the file never differ."""
    text = (pt.GUIDE_DIR / "manifests" / match.group(1)).read_text(encoding="utf-8").strip()
    lines = [html.escape(line, quote=False) for line in text.split("\n")]
    return "\n".join(f'<span class="t-c">{l}</span>' if l.lstrip().startswith("#") else l for l in lines)


def main() -> None:
    page = (MODULE_DIR / "page.html").read_text(encoding="utf-8")
    page = re.sub(r"%%MANIFEST:([\w./-]+)%%", manifest_code, page)
    page = re.sub(r"%%SHOT:([^|%]+)\|([^|%]+)\|([^%]*)%%", lambda m: pt.shot(m[1], m[2], m[3]), page)
    page = re.sub(r"%%DIAGRAM:([\w-]+)%%", lambda m: pt.slide(MODULE_DIR / f"{m[1]}.yaml"), page)
    css = pt.SHARED_CSS + (pt.GUIDE_DIR / "theme/maas.css").read_text(encoding="utf-8")
    page = page.replace("<!-- build:styles -->", f"<style>\n{css}</style>")
    module = next(m for m in pt.load_registry()["modules"] if m["id"] == "maas")
    banner = pt.banner_html(module["code"], "Models as a Service", "Publish a model and call it with a subscription key.")
    page = page.replace("<!-- build:banner -->", banner + pt.support_html(module))
    page = page.replace("<!-- build:modules -->", pt.module_options("maas", OUT_HTML.parent.name))
    for image in (MODULE_DIR / "images").iterdir():
        page = page.replace(f"__IMG_{image.name}__", pt.data_uri_file(image))
    for key, uri in pt.load_brand_assets().items():
        page = page.replace(f"__{key}__", uri)
    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(pt.mark_support(page), encoding="utf-8")
    print(pt.verify_html(OUT_HTML))


if __name__ == "__main__":
    main()
