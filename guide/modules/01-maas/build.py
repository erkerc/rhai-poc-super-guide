#!/usr/bin/env python3
"""Build module 01 (MaaS). Edit page.html for content; styles, fonts and images are added here."""
from __future__ import annotations

import sys
from pathlib import Path

MODULE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(MODULE_DIR.parents[1] / "theme"))

import poc_theme as pt  # noqa: E402

OUT_HTML = pt.SITE_DIR / "maas-guide/maas-poc-runbook.html"


def main() -> None:
    page = (MODULE_DIR / "page.html").read_text(encoding="utf-8")
    css = pt.SHARED_CSS + (pt.GUIDE_DIR / "theme/maas.css").read_text(encoding="utf-8")
    page = page.replace("<!-- build:styles -->", f"<style>\n{css}</style>")
    page = page.replace("__ART_GOVERNED__", pt.data_uri("illustrations/shield.webp", "image/webp"))
    page = page.replace("__ART_PLATFORM__", pt.data_uri("illustrations/red-hat-ai.webp", "image/webp"))
    for image in (MODULE_DIR / "images").iterdir():
        page = page.replace(f"__IMG_{image.name}__", pt.data_uri_file(image))
    for key, uri in pt.load_brand_assets().items():
        page = page.replace(f"__{key}__", uri)
    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(page, encoding="utf-8")
    print(pt.verify_html(OUT_HTML))


if __name__ == "__main__":
    main()
