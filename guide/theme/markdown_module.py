#!/usr/bin/env python3
"""Render a module written as content.md. See wiki/pages/module-authoring.md for the format.

    python3 guide/theme/markdown_module.py guide/modules/09-gpu-sharing
"""
from __future__ import annotations

import html as hlib
import json
import re
import sys
from pathlib import Path

import markdown

sys.path.insert(0, str(Path(__file__).resolve().parent))
import poc_theme as pt  # noqa: E402

LANG_HINT = {"yaml": "YAML", "bash": "Shell", "json": "JSON", "python": "Python", "text": "Text", "toml": "TOML", "": "Text"}
NOTE_KIND = {"NOTE": "", "TIP": "ok", "WARNING": "warn", "CAUTION": "stop", "SAY": "say", "TP": "tp", "DP": "dp"}
ASSETS = pt.GUIDE_DIR.parent / "wiki/assets"
FENCE = re.compile(r"^(?P<ind>[ ]*)```(?P<info>[^\n`]*)\n(?P<body>.*?)^(?P=ind)```[ ]*$", re.M | re.S)
HEADING = re.compile(r"^## (?P<title>.+?)\s*\{#(?P<id>[\w-]+)(?P<attrs>[^}]*)\}\s*$", re.M)


class Page:
    def __init__(self, module_dir: Path) -> None:
        self.dir = module_dir
        self.meta = json.loads((module_dir / "module.json").read_text(encoding="utf-8"))
        self.vars = self.meta.get("variables", {})
        self.blocks: list[str] = []

    # --- placeholders keep finished HTML away from the Markdown parser ---
    def hold(self, html: str) -> str:
        self.blocks.append(html)
        return f"HOLDBLOCK{len(self.blocks) - 1}X"

    def release(self, html: str) -> str:
        pattern = re.compile(r"<p>\s*HOLDBLOCK(\d+)X\s*</p>|HOLDBLOCK(\d+)X")
        while pattern.search(html):
            html = pattern.sub(lambda m: self.blocks[int(m.group(1) or m.group(2))], html)
        return html

    # --- blocks ---
    def fence(self, m: re.Match, foldable: bool) -> str:
        info, ind = m.group("info").strip(), m.group("ind")
        lang = re.match(r"[\w-]*", info).group(0)
        opts = dict(re.findall(r'(\w+)="([^"]*)"', info))
        body = m.group("body")
        if "file" in opts:
            body = (self.dir / opts["file"]).read_text(encoding="utf-8")
            for name, var in self.vars.items():  # manifests hold the default value; the page makes it editable
                body = body.replace(var["default"], "{{%s}}" % name)
        elif ind:
            body = re.sub(rf"^{ind}", "", body, flags=re.M)
        lang = {"sh": "bash", "shell": "bash", "yml": "yaml", "toml": "text"}.get(lang, lang)
        title = opts.get("title") or Path(opts.get("file", "")).name or {"bash": "Terminal"}.get(lang, "Example")
        if lang in ("prompt", "text"):  # no highlighting; prompts also wrap
            text = self.fill_vars(re.sub(r"\{\{(\w+)\}\}", r"VAR0\g<1>0VAR", hlib.escape(body.strip(), quote=False)))
            return "\n" + ind + self.hold(
                f'<div class="code {lang}"><div class="code-head"><span class="s-left"><span class="code-label">{hlib.escape(opts.get("title", "Prompt" if lang == "prompt" else "Text"))}</span></span>'
                f'<button type="button" class="copy-btn">Copy</button></div><pre><code>{text}</code></pre></div>') + "\n"
        make = pt.fold_code if foldable and re.search(r"\bfold\b", info) else pt.inline_code
        code = re.sub(r"\{\{(\w+)\}\}", lambda v: f"VAR0{v.group(1)}0VAR" if v.group(1) in self.vars else v.group(0), body)
        out = make(title, code, LANG_HINT.get(lang, lang))
        return f"\n{ind}{self.hold(self.fill_vars(out))}\n"

    def fill_vars(self, html: str) -> str:
        return re.sub(
            r"VAR0(\w+?)0VAR",
            lambda v: f'<span data-var="{v.group(1)}">{hlib.escape(self.vars[v.group(1)]["default"])}</span>', html,
        )

    def notes(self, text: str) -> str:
        def note(m: re.Match) -> str:
            ind, kind, title = m.group("ind"), m.group("kind"), m.group("title").strip()
            body = re.sub(rf"^{ind}> ?", "", m.group("body"), flags=re.M)
            pill = pt.support_pill(kind.lower()) if kind in ("TP", "DP") else ""
            head = f"<h5>{pill}{hlib.escape(title)}</h5>" if title or pill else ""
            return f'\n{ind}{self.hold(f"""<div class="mini-note {NOTE_KIND[kind]}">{head}{self.md(body)}</div>""")}\n'
        return re.sub(
            r"^(?P<ind>[ ]*)> \[!(?P<kind>\w+)\](?P<title>[^\n]*)\n(?P<body>(?:(?P=ind)>[^\n]*\n?)*)", note, text, flags=re.M,
        )

    def tabs(self, text: str) -> str:
        def group(m: re.Match) -> str:
            parts = re.split(r"^#### Tab: (.+)$", m.group(1), flags=re.M)[1:]
            pairs = list(zip(parts[::2], parts[1::2]))
            bar = "".join(
                f'<button type="button" class="tab-btn{" active" if i == 0 else ""}" data-tab="t{i}">{hlib.escape(t.strip())}</button>'
                for i, (t, _) in enumerate(pairs))
            panels = "".join(
                f'<div class="tab-panel{" active" if i == 0 else ""}" data-panel="t{i}">{self.md(b)}</div>' for i, (_, b) in enumerate(pairs))
            return "\n" + self.hold(f'<div class="tabs"><div class="tab-bar">{bar}</div>{panels}</div>') + "\n"
        return re.sub(r"^<!-- tabs -->\n(.*?)^<!-- /tabs -->$", group, text, flags=re.M | re.S)

    def details(self, text: str) -> str:
        def fold(m: re.Match) -> str:
            body = FENCE.sub(lambda f: self.fence(f, foldable=False), m.group("body"))
            return "\n" + m.group("ind") + self.hold(pt.fold_note(hlib.escape(m.group("title"), quote=False), self.md(body), hint="Details")) + "\n"
        return re.sub(
            r"^(?P<ind>[ ]*)<details><summary>(?P<title>[^\n]*?)</summary>\n(?P<body>.*?)^[ ]*</details>$", fold, text, flags=re.M | re.S)

    def directives(self, text: str) -> str:
        def include(m: re.Match) -> str:
            return "\n" + self.hold((self.dir / m.group(1)).read_text(encoding="utf-8")) + "\n"

        def diagram(m: re.Match) -> str:
            name, title, sub, tip = [x.strip() for x in m.group(1).split("|")]
            svg = (self.dir / name).read_text(encoding="utf-8")
            return "\n" + self.hold(pt.arch_diagram(title, svg, title, sub, tip)) + "\n"
        fields = "".join(
            f'<label>{hlib.escape(v["label"])}<input data-var-input="{k}" value="{hlib.escape(v["default"])}" spellcheck="false"></label>'
            for k, v in self.vars.items())
        text = re.sub(r"^<!-- include: (\S+) -->$", include, text, flags=re.M)
        text = re.sub(r"^<!-- diagram: (.+?) -->$", diagram, text, flags=re.M)
        return re.sub(r"^<!-- variables -->$", lambda _: self.hold(f'<div class="vars">{fields}</div>'), text, flags=re.M)

    def md(self, text: str) -> str:
        text = re.sub(r"\{\{(\w+)\}\}", lambda v: f"VAR0{v.group(1)}0VAR" if v.group(1) in self.vars else v.group(0), text)
        html = markdown.markdown(text, extensions=["tables", "sane_lists", "attr_list"])
        html = re.sub(r"<table>.*?</table>", lambda t: f'<div class="tw">{t.group(0)}</div>', html, flags=re.S)
        html = re.sub(r'<p>(<img [^>]*?src="[^"]*screenshots/[^>]*>)</p>', self.figure, html)
        html = re.sub(r'(<img [^>]*?src=")(?!data:|https?:|_)([^"]+)(")',  # pages work offline: embed local pictures
                      lambda i: i[1] + pt.data_uri_file((self.dir / i[2]).resolve()) + i[3], html)
        return self.fill_vars(html)

    def figure(self, m: re.Match) -> str:
        """A screenshot on its own line. The Markdown title becomes the caption."""
        title = re.search(r' title="([^"]*)"', m[1])
        img = re.sub(r' title="[^"]*"', "", m[1])
        return f'<figure class="shot">{img}{f"<figcaption>{title[1]}</figcaption>" if title else ""}</figure>'

    def body(self, text: str) -> str:
        text = self.details(text)
        text = FENCE.sub(lambda m: self.fence(m, foldable=True), text)
        text = self.directives(text)
        text = self.notes(text)
        text = self.tabs(text)
        return self.release(self.md(text))

    # --- page ---
    def render(self) -> Path:
        source = (self.dir / "content.md").read_text(encoding="utf-8")
        source = re.sub(r"\A# [^\n]*\n", "", source)
        heads = list(HEADING.finditer(source))
        assert heads, "content.md needs at least one '## Title {#id ...}' section"
        sections, rail, steps = [], [], 0
        for i, h in enumerate(heads):
            attrs = h.group("attrs")
            opts = dict(re.findall(r'(\w+)="([^"]*)"', attrs))
            text = source[h.end(): heads[i + 1].start() if i + 1 < len(heads) else len(source)]
            step = re.search(r"\bstep\b", re.sub(r'"[^"]*"', "", attrs))
            steps += bool(step)
            src = f'__{opts["icon"]}__' if "icon" in opts and "/" not in opts["icon"] else ""
            if "/" in opts.get("icon", ""):  # any icon from wiki/assets/icons, for example hardware/gpu
                src = pt.data_uri_file(ASSETS / "icons" / f'{opts["icon"]}.png')
            icon = f'<div class="sec-ico"><img class="rh-ico s24" src="{src}" alt=""></div>' if src else ""
            pill = '<label class="check-pill"><input type="checkbox"> Done</label>' if step else ""
            sid = h.group("id")
            sections.append(
                f'<section id="{sid}"{f" data-step={chr(34)}{sid}{chr(34)}" if step else ""}><div class="sec-head"><div class="sec-title-box">{icon}'
                f'<div><div class="sec-kicker">{hlib.escape(opts.get("kicker", ""))}</div><h2>{hlib.escape(h.group("title"), quote=False)}</h2></div></div>{pill}</div>'
                f'<div class="md">{self.body(text)}</div></section>')
            rail.append((sid, opts.get("num", f"{i:02d}"), opts.get("nav", h.group("title"))))
        m = self.meta
        assert steps == m["totalSteps"], f"{self.dir.name}: module.json totalSteps is {m['totalSteps']}, content.md has {steps} steps"
        page = m["page"]
        js = self.dir / "module.js"
        out = pt.render_subguide(
            module_id=m["id"], page_title=f'{m["code"]} · {m["shortTitle"]}', eyebrow="", h1=page["h1"], subtitle=page["subtitle"],
            badges_html="".join(f'<span class="chip {c}">{hlib.escape(t)}</span>' for c, t in page["badges"]),
            skus=[tuple(x) for x in page["products"]], comps=[tuple(x) for x in page["components"]],
            verified_html="", sections_html="\n".join(sections), rail_items=rail, out_path=pt.SITE_DIR / m["href"],
            compact=False, extra_js=js.read_text(encoding="utf-8") if js.exists() else "",
        )
        assert "HOLDBLOCK" not in out.read_text(encoding="utf-8"), "unreleased block"
        return out


def build(module_dir: Path) -> dict:
    return pt.verify_html(Page(module_dir.resolve()).render())


if __name__ == "__main__":
    print(build(Path(sys.argv[1])))
