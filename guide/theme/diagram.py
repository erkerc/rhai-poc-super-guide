#!/usr/bin/env python3
"""Draw a diagram in the style of the Red Hat AI slides from a small YAML file.

The rules and every field are in wiki/pages/diagram-style.md. Coordinates are slide units:
the drawing area is 1664 wide, and text never gets smaller than 21.
"""
from __future__ import annotations

import html as hlib
import re
from pathlib import Path

import yaml

WIDTH = 1664
INK, PURPLE, PURPLE2, RED, CARD, LAV, LINE = "#151515", "#1b0d33", "#2f2153", "#ee0000", "#f3f2f5", "#ece8f6", "#b9b2d6"
# kind: fill, border, border width, dashed, title color, text color, white icon
KINDS = {
    "white": ("#ffffff", "#e3e0ec", 2, False, INK, "#5f6368", False),
    "card": (CARD, "none", 0, False, INK, "#5f6368", False),
    "lav": (LAV, "none", 0, False, INK, "#3c3f42", False),
    "dark": (PURPLE, "none", 0, False, "#ffffff", "#cfc8e3", True),
    "red": (RED, "none", 0, False, "#ffffff", "#ffffff", True),
    "ghost": ("#ffffff", LINE, 3, True, INK, "#5f6368", False),
    "stop": ("#ffffff", RED, 3, True, "#c9190b", "#5f6368", False),
    "ok": ("#f3faf2", "#3e8635", 3, False, INK, "#3c3f42", False),
}
CHIP = {"ga": "#3e8635", "tp": "#5e40be", "dp": "#a35200", "no": "#5f6368"}
# Width of the characters 32 to 126 in 1/100 em: Red Hat Display 700 and Red Hat Text 400
_W = {
    "d": [20,23,40,72,59,78,67,23,40,40,47,60,25,46,25,50,68,33,60,60,66,60,60,60,60,63,25,25,60,60,60,52,78,72,68,72,73,64,63,79,73,26,63,67,62,87,74,81,67,81,67,62,64,72,72,92,68,68,61,38,50,38,57,49,60,54,62,53,62,58,41,61,58,23,23,54,23,89,58,61,62,62,39,48,41,58,56,75,54,56,49,41,31,41,59],
    "t": [23,22,36,69,55,74,67,21,40,40,46,60,25,46,25,47,66,31,60,60,62,60,60,60,60,62,25,25,60,60,60,51,77,66,67,73,73,62,61,80,73,25,60,61,61,86,74,81,65,81,65,62,62,71,66,90,65,65,60,36,47,36,60,46,60,53,58,51,58,56,37,58,55,22,22,49,22,84,55,58,58,58,35,45,38,55,50,70,49,50,46,39,29,39,60],
}
FONT = {"d": "Red Hat Display,Arial,sans-serif", "t": "Red Hat Text,Arial,sans-serif", "m": "Red Hat Mono,monospace"}


def text_width(text: str, font: str, size: float) -> float:
    if font == "m":
        return len(text) * size * 0.6
    return sum(_W[font][ord(c) - 32] if 32 <= ord(c) < 127 else 60 for c in text) * size / 100


class Diagram:
    def __init__(self, path: Path, icons: Path, data_uri) -> None:
        self.path, self.icons, self.data_uri = path, icons, data_uri
        self.spec = yaml.safe_load(path.read_text(encoding="utf-8"))
        self.uid = "dg-" + re.sub(r"[^a-z0-9]+", "-", f"{path.parent.name}-{path.stem}".lower())
        self.h = self.spec["height"]
        self.boxes: dict[str, tuple] = {}
        self.used: dict[str, str] = {}
        self.problems: list[str] = []

    # --- pieces ---
    def fail(self, text: str) -> None:
        self.problems.append(f"{self.path.parent.name}/{self.path.name}: {text}")

    def icon(self, name: str, x: float, y: float, size: float, white: bool) -> str:
        key = self.used.setdefault(name, f"{self.uid}-i{len(self.used)}")
        tile = name.startswith(("components/", "products/"))  # official tiles keep their colors
        flt = f' filter="url(#{self.uid}-w)"' if white and not tile else ""
        return f'<use href="#{key}" x="0" y="0" transform="translate({x:g} {y:g}) scale({size / 100:g})"{flt}/>'

    def lines(self, text, font: str, size: float, room: float, name: str) -> list[str]:
        """Wrap at spaces. Report a line that doesn't fit."""
        out: list[str] = []
        for part in text if isinstance(text, list) else [text]:
            cur = ""
            for word in str(part).split(" "):
                trial = f"{cur} {word}".strip()
                if cur and text_width(trial, font, size) > room:
                    out.append(cur)
                    cur = word
                else:
                    cur = trial
            out.append(cur)
        for line in out:
            if text_width(line, font, size) > room + 1:
                self.fail(f"'{line}' in {name} is wider than its box")
        return out

    def text(self, x: float, y: float, s: str, font: str, size: float, color: str, weight: int = 400, anchor: str = "start") -> str:
        a = f' text-anchor="{anchor}"' if anchor != "start" else ""
        return (f'<text x="{x:g}" y="{y:g}" font-family="{FONT[font]}" font-size="{size:g}" font-weight="{weight}" fill="{color}"{a}>'
                f"{hlib.escape(s, quote=False)}</text>")

    @staticmethod
    def rect(x, y, w, h, r, kind: str, extra: str = "") -> str:
        fill, stroke, sw, dash, *_ = KINDS[kind]
        i = sw / 2
        border = f' stroke="{stroke}" stroke-width="{sw}"' + (' stroke-dasharray="12 9"' if dash else "") if sw else ""
        return f'<rect x="{x + i:g}" y="{y + i:g}" width="{w - sw:g}" height="{h - sw:g}" rx="{r}" fill="{fill}"{border}{extra}/>'

    def group(self, n: dict, body: str) -> str:
        """A node that the bar under the diagram explains."""
        tip = n.get("tip")
        if not tip:
            return f"<g>{body}</g>"
        att = f' data-title="{hlib.escape(str(n.get("title") or n.get("text")))}" data-tip="{hlib.escape(tip)}"'
        if n.get("link"):
            att += f' data-href="{hlib.escape(n["link"])}" data-mod="{hlib.escape(n.get("mod", ""))}"'
        return f'<g class="arch-node" tabindex="0"{att}>{body}</g>'

    def heading(self, n: dict, x, y, w, h, kind: str, center: bool) -> tuple[str, float]:
        """Icon, title and small text. Returns the drawing and the y below it."""
        *_, tcol, scol, white = KINDS[kind]
        ts, ss, isz = n.get("size", 28), n.get("small", 23), n.get("icon_size", 52)
        name, pad = n.get("id") or n.get("title", "box"), 22
        ix = x + pad
        num = str(n["num"]) if "num" in n else ""
        nw = text_width(num, "d", 34) + 16 if num else 0
        tx = ix + (isz + 16 if n.get("icon") else 0) + nw
        room = x + w - pad - tx
        tl = self.lines(n.get("title", ""), "d", ts, room, name) if n.get("title") else []
        sf = "m" if n.get("mono") else "t"
        ssz = 21 if n.get("mono") else ss
        sl = self.lines(n["sub"], sf, ssz, room, name) if n.get("sub") else []
        block = len(tl) * ts * 1.16 + (6 if tl and sl else 0) + len(sl) * ssz * 1.28
        need = max(block, isz if n.get("icon") else 0)
        top = y + (h - need) / 2 if center else y + pad
        if center and need > h - 12:
            self.fail(f"the text of {name} is higher than its box")
        out = ""
        mid = top + need / 2
        if n.get("icon"):
            out += self.icon(n["icon"], ix, mid - isz / 2, isz, white)
        if num:
            out += self.text(tx - nw, mid + 12, num, "d", 34, RED if not white else "#ff9a9a", 500)
        cy = mid - block / 2
        for line in tl:
            out += self.text(tx, cy + ts * 0.86, line, "d", ts, tcol, 700)
            cy += ts * 1.16
        cy += 6 if tl and sl else 0
        for line in sl:
            out += self.text(tx, cy + ssz * 0.92, line, sf, ssz, scol)
            cy += ssz * 1.28
        return out, top + need

    def node(self, n: dict) -> str:
        x, y, w, h = n["at"]
        kind = n.get("kind", "white")
        if x < 0 or y < 0 or x + w > WIDTH or y + h > self.h:
            self.fail(f"{n.get('id') or n.get('title')} is outside the drawing area")
        if n.get("id"):
            self.boxes[n["id"]] = (x, y, w, h)
        shadow = f' filter="url(#{self.uid}-s)"' if kind == "white" and not n.get("flat") else ""
        base = self.rect(x, y, w, h, 24 if n.get("rows") else 18, kind, shadow)
        if "tags" in n:  # a layer: name on the left, parts on the right
            side = n.get("side", 300)
            head, _ = self.heading(n, x, y, side, h, kind, True)
            return self.group(n, base + head) + self.tags(n, x + side, y, w - side, h, kind)
        head, below = self.heading(n, x, y, w, h, kind, not n.get("rows"))
        rows = self.rows(n, x, below + 18, w, y + h, kind) if n.get("rows") else ""
        return self.group(n, base + head) + rows

    def rows(self, n: dict, x, y, w, bottom, kind: str) -> str:
        """The parts inside a panel, in one or more columns."""
        rows = [r if isinstance(r, dict) else {"text": r} for r in n["rows"]]
        cols, pad, gap = n.get("cols", 1), 26, 14
        deep = -(-len(rows) // cols)
        cw = (w - 2 * pad - gap * (cols - 1)) / cols
        rh = (bottom - pad - y - gap * (deep - 1)) / deep
        if rh < 44:
            self.fail(f"{n.get('id') or n.get('title')} is too low for its rows")
        out = ""
        for i, r in enumerate(rows):
            rx, ry = x + pad + (i % cols) * (cw + gap), y + (i // cols) * (rh + gap)
            out += self.part(r, rx, ry, cw, rh, PURPLE2 if kind == "dark" else "#c40000" if kind == "red" else "#ffffff",
                             kind in ("dark", "red"), n.get("row_size", 25), "start")
        return out

    def tags(self, n: dict, x, y, w, h, kind: str) -> str:
        tags = [t if isinstance(t, dict) else {"text": t} for t in n["tags"]]
        units = sum(t.get("span", 1) for t in tags)
        gap, pad = 12, 16
        unit = (w - pad - gap * (units - 1)) / units
        out, cx = "", x
        for t in tags:
            tw = unit * t.get("span", 1) + gap * (t.get("span", 1) - 1)
            out += self.part(t, cx, y + pad, tw, h - 2 * pad, PURPLE2 if kind == "dark" else "#c40000" if kind == "red" else "#ffffff",
                             kind in ("dark", "red"), n.get("tag_size", 25), "start" if t.get("icon") or t.get("num") else "middle")
            cx += tw + gap
        return out

    def part(self, r: dict, x, y, w, h, fill: str, white: bool, size: float, anchor: str) -> str:
        if r.get("id"):
            self.boxes[r["id"]] = (x, y, w, h)
        r = {**r, "title": r["text"]}
        num = str(r.get("num", ""))
        isz = min(38, h - 12)
        off = 16 + (isz + 12 if r.get("icon") else 0) + (text_width(num, "d", 30) + 12 if num else 0)
        room = w - off - 14 if anchor == "start" else w - 20
        ls = self.lines(r["text"], "d", size, room, r["text"])
        sl = self.lines(r["sub"], "t", 21, room, r["text"]) if r.get("sub") else []
        block = len(ls) * size * 1.14 + len(sl) * 27
        if block > h - 6:
            self.fail(f"the text of '{r['text']}' is higher than its box")
        body = f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="12" fill="{fill}"/>'
        cy = y + h / 2 - block / 2
        ax = x + 16
        if num:
            body += self.text(ax, y + h / 2 + 11, num, "d", 30, "#ff9a9a" if white else RED, 500)
            ax += text_width(num, "d", 30) + 12
        if r.get("icon"):
            body += self.icon(r["icon"], ax, y + h / 2 - isz / 2, isz, white)
        tx = x + off if anchor == "start" else x + w / 2
        for line in ls:
            body += self.text(tx, cy + size * 0.86, line, "d", size, "#ffffff" if white else INK, 600, anchor)
            cy += size * 1.14
        for line in sl:
            body += self.text(tx, cy + 21, line, "t", 21, "#cfc8e3" if white else "#5f6368", 400, anchor)
            cy += 27
        return self.group(r, body)

    # --- connections ---
    def route(self, ln: dict) -> list[tuple[float, float]]:
        a, b = self.boxes[ln["from"]], self.boxes[ln["to"]]
        (ax, ay, aw, ah), (bx, by, bw, bh) = a, b
        side = ln.get("side") or ("lr" if ax + aw <= bx else "rl" if bx + bw <= ax else "tb" if ay + ah <= by else "bt")

        def level(p0, p1, q0, q1, want):  # a straight line when the two sides overlap
            lo, hi = max(p0, q0) + 14, min(p1, q1) - 14
            if want is not None:
                return want, want if q0 <= want <= q1 else (q0 + q1) / 2
            if lo <= hi:
                c = (p0 + p1) / 2 if (p1 - p0) <= (q1 - q0) else (q0 + q1) / 2
                c = min(max(c, lo), hi)
                return c, c
            return (p0 + p1) / 2, (q0 + q1) / 2

        if side in ("lr", "rl"):
            y1, y2 = level(ay, ay + ah, by, by + bh, ln.get("y"))
            y2 = ln.get("y2", y2)
            x1, x2 = (ax + aw, bx) if side == "lr" else (ax, bx + bw)
            m = ln.get("mid", (x1 + x2) / 2)
            return [(x1, y1), (x2, y2)] if abs(y1 - y2) < 1 else [(x1, y1), (m, y1), (m, y2), (x2, y2)]
        x1, x2 = level(ax, ax + aw, bx, bx + bw, ln.get("x"))
        x2 = ln.get("x2", x2)
        y1, y2 = (ay + ah, by) if side == "tb" else (ay, by + bh)
        m = ln.get("mid", (y1 + y2) / 2)
        return [(x1, y1), (x2, y2)] if abs(x1 - x2) < 1 else [(x1, y1), (x1, m), (x2, m), (x2, y2)]

    @staticmethod
    def rounded(pts: list[tuple[float, float]], r: float = 18) -> str:
        d = f"M{pts[0][0]:g} {pts[0][1]:g}"
        for p, c, n in zip(pts, pts[1:], pts[2:]):
            def toward(t):
                dist = max(abs(t[0] - c[0]), abs(t[1] - c[1])) or 1
                k = min(r, dist / 2) / dist
                return c[0] + (t[0] - c[0]) * k, c[1] + (t[1] - c[1]) * k
            s, e = toward(p), toward(n)
            d += f" L{s[0]:g} {s[1]:g} Q{c[0]:g} {c[1]:g} {e[0]:g} {e[1]:g}"
        return d + f" L{pts[-1][0]:g} {pts[-1][1]:g}"

    def line(self, ln: dict, i: int) -> str:
        pts = [tuple(p) for p in ln["path"]] if "path" in ln else self.route(ln)
        red = ln.get("color") == "red"
        (x0, y0), (x1, y1) = pts[-2], pts[-1]
        k = 12 / (max(abs(x1 - x0), abs(y1 - y0)) or 1)  # stop before the arrowhead
        d = self.rounded(pts[:-1] + [(x1 - (x1 - x0) * k, y1 - (y1 - y0) * k)])
        cls = "dg-line" + (" red" if red else "")
        out = f'<path class="{cls}" d="{d}" marker-end="url(#{self.uid}-{"r" if red else "g"})"/>'
        if ln.get("dot"):
            out += (f'<circle class="dg-dot" r="9" fill="{RED}"><animateMotion dur="{ln.get("dur", 2.6)}s" begin="-{i * 0.7:.1f}s" '
                    f'repeatCount="indefinite" path="{self.rounded(pts)}"/></circle>')
        if ln.get("label"):
            j = max(range(len(pts) - 1), key=lambda q: abs(pts[q + 1][0] - pts[q][0]))
            lx, ly = (pts[j][0] + pts[j + 1][0]) / 2, (pts[j][1] + pts[j + 1][1]) / 2 - 14
            lx, ly = lx + ln.get("dx", 0), ly + ln.get("dy", 0)
            out += self.text(lx, ly, ln["label"], "d", 22, "#c9190b" if red else "#5f6368", 600, "middle")
        return out

    # --- the whole picture ---
    def svg(self) -> str:
        nodes = "".join(self.node(n) for n in self.spec["nodes"])
        lines = "".join(self.line(ln, i) for i, ln in enumerate(self.spec.get("lines", [])))
        labels = "".join(self.text(t["at"][0], t["at"][1], t["text"], "d", t.get("size", 24), {"red": RED, "white": "#ffffff"}.get(t.get("color"), INK), 700,
                                   t.get("anchor", "start")) for t in self.spec.get("labels", []))
        chips, cx = "", 0.0
        for c in self.spec.get("chips", []):
            (lvl, txt), = c.items()
            tag = lvl.upper() if lvl != "no" else "Not run"
            tw, bw = text_width(tag, "d", 20) + 24, text_width(txt, "d", 23)
            w, y = tw + bw + 44, self.h - 48
            chips += (f'<rect x="{cx:g}" y="{y}" width="{w:g}" height="48" rx="24" fill="{LAV}"/><rect x="{cx + 9:g}" y="{y + 9}" width="{tw:g}" height="30" rx="15" fill="{CHIP[lvl]}"/>'
                      + self.text(cx + 9 + tw / 2, y + 31, tag, "d", 20, "#ffffff", 700, "middle") + self.text(cx + tw + 22, y + 32, txt, "d", 23, PURPLE, 600))
            cx += w + 16
        if cx - 16 > WIDTH:
            self.fail("the chips are wider than the drawing area")
        if self.problems:
            raise SystemExit("Diagram problems:\n  " + "\n  ".join(self.problems))
        u = self.uid
        defs = (
            "".join(f'<marker id="{u}-{k}" viewBox="0 0 10 10" refX="1" refY="5" markerUnits="userSpaceOnUse" markerWidth="17" markerHeight="17" orient="auto"><path d="M0 .8 9 5 0 9.2z" fill="{c}"/></marker>'
                    for k, c in (("g", "#9a91c0"), ("r", RED)))
            + f'<filter id="{u}-w" color-interpolation-filters="sRGB"><feColorMatrix values="0 0 0 0 1 0 0 0 0 1 0 0 0 0 1 0 0 0 1 0"/></filter>'
            + f'<filter id="{u}-s" x="-10%" y="-20%" width="120%" height="160%"><feDropShadow dx="0" dy="12" stdDeviation="14" flood-color="{PURPLE}" flood-opacity=".11"/></filter>'
            + "".join(f'<image id="{key}" width="100" height="100" href="{self.data_uri(self.icons / (name + ".png"))}"/>' for name, key in self.used.items()))
        return (f'<svg class="dg" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {self.h}" role="img" aria-label="{hlib.escape(self.spec["title"])}">'
                f"<defs>{defs}</defs>{nodes}{lines}{labels}{chips}</svg>")

    def html(self, logo: str) -> str:
        s, e = self.spec, hlib.escape
        return (
            f'<div class="arch-card slide"><div class="sl-body"><p class="sl-hdr"><b>Red Hat AI</b> | {e(s["tag"], quote=False)}</p>'
            f'<h4 class="sl-title">{e(s["title"], quote=False)}</h4><p class="sl-kick">{e(s["kicker"], quote=False)}</p>'
            f'<div class="sl-stage">{self.svg()}</div>'
            f'<div class="sl-foot"><span>{e(s.get("note", ""), quote=False)}</span><img src="{logo}" alt="Red Hat"></div></div>'
            f'<div class="arch-inspector"><span class="ai-t"></span><span class="ai-s"></span><span class="ai-d">{e(s.get("bar", "Select a box to see what it does."), quote=False)}</span></div></div>')
