#!/usr/bin/env python3
"""Shared Red Hat AI PoC Super Guide builder, branding assets, and verifier.

Page style shared by every module:
- Official Red Hat palette (#EE0000, #151515, #FFFFFF, #F2F2F2, #EBEBEB, #4D4D4F)
- Session-deck look in shared/deck.css: white pages, deep purple rail, red section titles
- Embedded Red Hat Display / Text / Mono variable fonts (zero external CDNs)
- Inline base64 PNG official logos & icons (SKU black-square vs component white-square)
- Minimal text by default: collapsed <details class="fold"> with 1-click Copy on summary bar
- Zero nested <details>, XML-valid interactive SVGs with hover/click inspector bars
- Official Red Hat Fortune 500 closing footer
"""
from __future__ import annotations

import base64
import html as hlib
import json
import os
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from bs4 import BeautifulSoup, Tag

GUIDE_DIR = Path(__file__).resolve().parents[1]
SITE_DIR = Path(os.environ.get("GUIDE_SITE_DIR", GUIDE_DIR.parent / "site"))
BRAND_DIR = GUIDE_DIR / "theme/assets"


def load_registry() -> dict:
    """guide.json plus every modules/*/module.json, sorted by order. No central list to edit."""
    registry = json.loads((GUIDE_DIR / "guide.json").read_text(encoding="utf-8"))
    modules = []
    for path in GUIDE_DIR.glob("modules/*/module.json"):
        module = json.loads(path.read_text(encoding="utf-8"))
        module["dir"] = path.parent.name
        modules.append(module)
    registry["modules"] = sorted(modules, key=lambda m: m["order"])
    return registry

def load_brand_assets() -> dict[str, str]:
    """Load official Red Hat logos and all 27 core icons as base64 data URIs."""
    assets: dict[str, str] = {}
    for key, rel in [
        ("RH_LOGO_WHITE", "logos/red-hat-logo-white-64h.png"),
        ("RH_LOGO_BLACK", "logos/red-hat-logo-black-64h.png"),
    ]:
        data = (BRAND_DIR / rel).read_bytes()
        assets[key] = "data:image/png;base64," + base64.b64encode(data).decode("ascii")
    for p in sorted((BRAND_DIR / "icons").glob("*.png")):
        key = "ICO_" + p.stem.upper()
        assets[key] = "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode("ascii")
    return assets


def data_uri(rel: str, mime: str) -> str:
    return f"data:{mime};base64," + base64.b64encode((BRAND_DIR / rel).read_bytes()).decode("ascii")


def data_uri_file(path: Path) -> str:
    mime = {".png": "image/png", ".jpg": "image/jpeg", ".svg": "image/svg+xml", ".webp": "image/webp"}[path.suffix]
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def shot(name: str, alt: str, caption: str = "") -> str:
    """A dashboard screenshot from wiki/assets/screenshots/rhoai-3.6, built into the page."""
    src = data_uri_file(GUIDE_DIR.parent / "wiki/assets/screenshots/rhoai-3.6" / f"{name}.jpg")
    cap = f"<figcaption>{caption}</figcaption>" if caption else ""
    return f'<figure class="shot"><img src="{src}" alt="{hlib.escape(alt)}" loading="lazy">{cap}</figure>'


def font_css() -> str:
    """Embed the Red Hat variable fonts (SIL OFL 1.1) so pages stay offline and on brand."""
    faces = [
        ("Red Hat Display", "red-hat-display", "300 900"),
        ("Red Hat Text", "red-hat-text", "300 700"),
        ("Red Hat Mono", "red-hat-mono", "300 700"),
    ]
    return "".join(
        f'@font-face{{font-family:"{fam}";font-style:normal;font-weight:{wght};font-display:swap;'
        f'src:url({data_uri(f"fonts/{stem}-latin-wght-normal.woff2", "font/woff2")}) format("woff2")}}\n'
        for fam, stem, wght in faces
    )


SHARED_CSS = font_css() + (GUIDE_DIR / "theme/deck.css").read_text(encoding="utf-8")


RELEASE_NOTES = "https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/whats_new-red_hat_openshift_ai_3_6_release_notes"


def banner_html(code: str, title: str, subtitle: str, extra: str = "") -> str:
    """Compact Red Hat AI banner: dark, with the product tile on the right."""
    eye = f'<span class="bn-code">{hlib.escape(code)}</span>' if code else ""
    return (
        f'<header class="banner"><div class="bn-text"><p class="bn-eye">Red Hat AI{eye}</p>'
        f'<h1>{hlib.escape(title)}</h1><p class="bn-sub">{hlib.escape(subtitle)}</p>{extra}</div>'
        f'<img class="bn-art" src="{data_uri("illustrations/red-hat-ai-dark.webp", "image/webp")}" alt=""></header>'
    )


SUPPORT = {
    "tp": ("Technology Preview", "Not covered by production SLAs, and might not be functionally complete."),
    "dp": ("Developer Preview", "Not supported by Red Hat. Don't use it for production."),
}


def support_pill(level: str, short: bool = False) -> str:
    name = SUPPORT[level][0]
    return f'<span class="sup {level}" title="{name}">{level.upper() if short else name}</span>'


def support_html(module: dict) -> str:
    """The preview features of a module, from "support" in module.json."""
    support = module.get("support") or {}
    rows = "".join(
        f'<div class="sup-row {k}">{support_pill(k)}<div><p class="sup-list">{" · ".join(hlib.escape(x) for x in support[k])}</p>'
        f'<p class="sup-why">{hlib.escape(SUPPORT[k][1])}</p></div></div>' for k in SUPPORT if support.get(k))
    if not rows:
        return ""
    sources = [support["source"]] if isinstance(support["source"], str) else support["source"]
    links = " ".join(f'<a href="{hlib.escape(u)}">Source{f" {i}" if len(sources) > 1 else ""}</a>' for i, u in enumerate(sources, 1))
    return (f'<aside class="support" aria-label="Preview features"><p class="sup-h">Preview features in this module '
            f'{links}</p>{rows}</aside>')


_SUPPORT_WORDS = re.compile(r"(?P<tp>(?i:Tech(?:nology)? Preview)|\(TP\)|\bTP\b(?!=))|(?P<dp>(?i:Dev(?:eloper)? Preview)|\(DP\)|\bDP\b)")
_SUPPORT_SKIP = {"pre", "code", "svg", "script", "style", "select", "title", "head", "aside", "textarea", "a"}


def mark_support(doc: str) -> str:
    """Turn every written support label into a colored pill, outside code, diagrams and existing chips."""
    doc = re.sub(r'<span class="chip (?:tp|d|dark)">\s*(Tech(?:nology)? Preview|TP)\s*</span>', support_pill("tp"), doc)
    doc = re.sub(r'<span class="chip (?:tp|d|dark)">\s*(Dev(?:eloper)? Preview|DP)\s*</span>', support_pill("dp"), doc)
    out, skip = [], []
    for part in re.split(r"(<!--.*?-->|<[^>]+>)", doc, flags=re.S):
        tag = re.match(r"<(/?)([a-zA-Z][\w-]*)", part)
        if tag:
            name = tag[2].lower()
            if skip and name == skip[-1]:
                skip.append(name) if not tag[1] else skip.pop()
            elif not skip and not tag[1] and not part.endswith("/>") and (
                    name in _SUPPORT_SKIP or (name == "span" and re.search(r'class="(?:chip|sup)[ "]', part))):
                skip.append(name)
        elif not skip and part:
            part = _SUPPORT_WORDS.sub(lambda m: support_pill(m.lastgroup, short=len(m[0]) <= 4), part)
        out.append(part)
    return "".join(out)


# Diagram recolor: old palette -> session-deck palette. Labels and structure are untouched.
_SVG_SHAPE = {
    "#151515": "#1b0d33", "#262626": "#2e2050", "#0a0a0a": "#1b0d33", "#3a3a3a": "#2e2050",
    "#0066cc": "#5e40be", "#e8f2fc": "#ece8f6", "#f2f7fc": "#f5f3fa", "#f4f9f3": "#f3f8f0",
    "#f2f2f2": "#f3f2f5", "#f7f7f7": "#f3f2f5", "#f8f8f8": "#f3f2f5", "#d5d5d5": "#dedbe6", "#b8b8b8": "#b9b2d6",
    "#fff5f5": "#fef5f5", "#fcebeb": "#fdecec", "#edf7e9": "#eaf4e6", "#fef0eb": "#fdf1e3",
    "#f0561d": "#a35200", "#4d4d4f": "#5f6368", "#666666": "#5f6368", "#525252": "#5f6368",
    "#8a8a8a": "#9a8fc9", "#8a8d90": "#9a8fc9", "#0097a7": "#37a3a3",
}
_SVG_TEXT = {
    "#151515": "#1b0d33", "#4d4d4f": "#3c3f42", "#666666": "#5f6368", "#a60000": "#c9190b", "#0066cc": "#4a2fa3",
    "#b83d10": "#8a4500", "#f0561d": "#8a4500", "#c7c7c7": "#cfc8e3", "#d5d5d5": "#e3def0", "#f56e6e": "#ff9a9a",
    "#f48157": "#f5b77a", "#8bc163": "#a3d977", "#0097a7": "#147878", "#006064": "#147878",
}


# Labels that a connector used to run through: drawn last, on a white halo
_SVG_CROSSED = ("file_search / pgvector", "DISCOVERY FILTERING", "PHASE B ·")


def lift_label(svg: str) -> str:
    for label in _SVG_CROSSED:
        m = re.search(r"<text\b[^>]*>" + re.escape(label) + r"[^<]*</text>", svg)
        if m:
            halo = m.group(0).replace("<text", '<text paint-order="stroke" stroke="#ffffff" stroke-width="7" stroke-linejoin="round"', 1)
            svg = svg.replace(m.group(0), "", 1).replace("</svg>", halo + "</svg>")
    return svg


def deck_svg(svg: str) -> str:
    """Repaint one inline SVG with the deck palette and softer corners."""
    def tag(m: re.Match) -> str:
        t = m.group(0)
        table = _SVG_TEXT if re.match(r"<(text|tspan)\b", t) else _SVG_SHAPE
        t = re.sub(
            r'\b(fill|stroke)="(#[0-9a-fA-F]{6})"',
            lambda c: f'{c.group(1)}="{table.get(c.group(2).lower(), c.group(2))}"', t,
        )
        if t.startswith("<rect"):
            def soften(c: re.Match) -> str:
                r = float(c.group(1))
                return f'rx="{ {True: 6, False: 9}[r <= 4] if r <= 6 else (14 if r <= 8 else c.group(1)) }"'
            t = re.sub(r'\brx="([\d.]+)"', soften, t)
        return t
    return lift_label(re.sub(r"<[a-zA-Z][^>]*>", tag, svg))


def deck_svgs(html: str) -> str:
    return re.sub(r"<svg\b.*?</svg>", lambda m: deck_svg(m.group(0)), html, flags=re.S)


SHARED_JS = r"""
(function(){
  const MOD_ID = document.body.dataset.module || "module";
  const STORE_KEY = "rh_ai_poc_v1_" + MOD_ID;
  const THEME_KEY = "rh_ai_poc_theme";

  // Theme toggle
  const savedTheme = localStorage.getItem(THEME_KEY);
  if (savedTheme === "dark") document.documentElement.setAttribute("data-theme", "dark");
  const tBtn = document.getElementById("themeToggle");
  if (tBtn) {
    tBtn.addEventListener("click", () => {
      const dark = document.documentElement.getAttribute("data-theme") === "dark";
      document.documentElement.setAttribute("data-theme", dark ? "light" : "dark");
      localStorage.setItem(THEME_KEY, dark ? "light" : "dark");
    });
  }

  // Expand / Collapse all
  const expBtn = document.getElementById("toggleAllFolds");
  if (expBtn) {
    expBtn.addEventListener("click", () => {
      const all = Array.from(document.querySelectorAll("details.fold"));
      const anyClosed = all.some(d => !d.open);
      all.forEach(d => d.open = anyClosed);
      expBtn.textContent = anyClosed ? "Collapse all" : "Expand all";
    });
  }

  // Module switcher
  const sel = document.getElementById("modSwitcher");
  if (sel) {
    sel.addEventListener("change", () => {
      if (sel.value) window.location.href = sel.value;
    });
  }

  // Step progress persistence (shared with Hub)
  function loadState(){
    try { return JSON.parse(localStorage.getItem(STORE_KEY) || "{}"); } catch(e){ return {}; }
  }
  function updateProgress(){
    const checks = Array.from(document.querySelectorAll("section[data-step] .check-pill input"));
    const state = loadState();
    let done = 0;
    checks.forEach(cb => {
      const sec = cb.closest("section[data-step]");
      const sid = sec.dataset.step;
      if (cb.checked) done++;
      cb.closest(".check-pill").classList.toggle("checked", cb.checked);
      const link = document.querySelector('.rail a[href="#' + sec.id + '"]');
      if (link) link.classList.toggle("done", cb.checked);
      state[sid] = cb.checked;
    });
    const pct = checks.length ? Math.round((done / checks.length) * 100) : 0;
    const fill = document.getElementById("progFill");
    const txt = document.getElementById("progText");
    if (fill) fill.style.width = pct + "%";
    if (txt) txt.textContent = done + "/" + checks.length;
    localStorage.setItem(STORE_KEY, JSON.stringify({steps: state, done: done, total: checks.length, pct: pct}));
  }
  const init = loadState();
  const savedSteps = init.steps || {};
  document.querySelectorAll("section[data-step] .check-pill input").forEach(cb => {
    const sid = cb.closest("section[data-step]").dataset.step;
    if (savedSteps[sid]) cb.checked = true;
    cb.addEventListener("change", updateProgress);
  });
  updateProgress();

  // Copy buttons (works inside collapsed summary or open code blocks; uses textContent for byte-exact raw text)
  document.querySelectorAll(".copy-btn").forEach(btn => {
    btn.addEventListener("click", (e) => {
      e.preventDefault();
      e.stopPropagation();
      const target = btn.closest("details.code-fold") || btn.closest(".code");
      const codeEl = target ? target.querySelector("pre code") : null;
      if (!codeEl) return;
      navigator.clipboard.writeText(codeEl.textContent).then(() => {
        const old = btn.textContent;
        btn.textContent = "Copied";
        btn.classList.add("copied");
        setTimeout(() => { btn.textContent = old; btn.classList.remove("copied"); }, 1400);
      });
    });
  });

  // Lightweight live Bash highlighter for dynamic widgets (e.g. Channel Picker)
  window.rhHighlightBash = function(raw) {
    const esc = s => s.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");
    return raw.split("\n").map(line => {
      if (/^\s*#/.test(line)) return '<span class="hl-com">' + esc(line) + '</span>';
      // One pass, so the highlighter never matches the markup it just inserted
      return esc(line).replace(/("[^"]*")|\b(export)\b|([A-Z0-9_]+)(?==)/g, (m, str, cmd) =>
        '<span class="' + (str ? "hl-str" : cmd ? "hl-cmd" : "hl-var") + '">' + m + '</span>');
    }).join("\n");
  };

  // Reader variables: an input labeled data-var-input="X" fills every <span data-var="X">
  const VAR_KEY = STORE_KEY + "_vars";
  let vars = {};
  try { vars = JSON.parse(localStorage.getItem(VAR_KEY) || "{}"); } catch(e) {}
  document.querySelectorAll("input[data-var-input]").forEach(inp => {
    const name = inp.dataset.varInput;
    const paint = () => document.querySelectorAll('[data-var="' + name + '"]').forEach(s => {
      s.textContent = inp.value.trim() || inp.defaultValue;
    });
    if (vars[name]) inp.value = vars[name];
    inp.addEventListener("input", () => {
      vars[name] = inp.value.trim();
      try { localStorage.setItem(VAR_KEY, JSON.stringify(vars)); } catch(e) {}
      paint();
    });
    paint();
  });

  // Tabs
  document.querySelectorAll(".tabs").forEach(tabs => {
    tabs.querySelectorAll(".tab-btn").forEach(btn => {
      btn.addEventListener("click", () => {
        const id = btn.dataset.tab;
        tabs.querySelectorAll(".tab-btn").forEach(b => b.classList.toggle("active", b === btn));
        tabs.querySelectorAll(".tab-panel").forEach(p => p.classList.toggle("active", p.dataset.panel === id));
      });
    });
  });


  // Keep diagram labels inside their boxes, whatever font the browser ends up using
  function fitDiagramText(){
    document.querySelectorAll(".arch-svg-wrap svg").forEach(svg => {
      const boxes = Array.from(svg.querySelectorAll("rect")).map(r => r.getBBox());
      svg.querySelectorAll("text").forEach(t => {
        t.style.fontSize = "";
        const x = parseFloat(t.getAttribute("x")), y = parseFloat(t.getAttribute("y")) - 3;
        const box = boxes.filter(b => x >= b.x && x <= b.x + b.width && y >= b.y && y <= b.y + b.height)
          .sort((p, q) => p.width * p.height - q.width * q.height)[0];
        if (!box) return;
        const b = t.getBBox();
        const over = Math.max(b.x + b.width - (box.x + box.width - 6), box.x + 6 - b.x);
        if (over <= 0) return;
        const room = b.width - over * (t.getAttribute("text-anchor") === "middle" ? 2 : 1);
        t.style.fontSize = Math.max(parseFloat(getComputedStyle(t).fontSize) * room / b.width, 7) + "px";
      });
    });
  }
  (document.fonts && document.fonts.ready ? document.fonts.ready : Promise.resolve()).then(fitDiagramText);

  // Mark the current step in the rail
  const railLinks = Array.from(document.querySelectorAll('.rail a[href^="#"]'));
  const targets = railLinks.map(a => document.getElementById(a.getAttribute("href").slice(1))).filter(Boolean);
  function spy(){
    let cur = targets[0];
    targets.forEach(t => { if (t.getBoundingClientRect().top <= 160) cur = t; });
    railLinks.forEach(a => a.classList.toggle("active", !!cur && a.getAttribute("href") === "#" + cur.id));
  }
  if (targets.length) {
    let queued = false;
    window.addEventListener("scroll", () => {
      if (queued) return;
      queued = true;
      requestAnimationFrame(() => { queued = false; spy(); });
    }, {passive: true});
    spy();
  }

  // Interactive SVG inspector
  document.querySelectorAll(".arch-card").forEach(card => {
    const insp = card.querySelector(".arch-inspector");
    if (!insp) return;
    const nodes = card.querySelectorAll(".arch-node");
    function show(n){
      nodes.forEach(x => x.classList.toggle("active", x === n));
      insp.innerHTML =
        '<span class="ai-t">' + (n.dataset.title || "") + '</span>' +
        (n.dataset.sub ? '<span class="ai-s">' + n.dataset.sub + '</span>' : '') +
        '<span class="ai-d">' + (n.dataset.tip || "") + '</span>';
    }
    nodes.forEach(n => {
      n.addEventListener("mouseenter", () => show(n));
      n.addEventListener("click", () => show(n));
    });
  });

  // Troubleshooting filter
  const tSearch = document.getElementById("tSearch");
  const tRows = Array.from(document.querySelectorAll("#tTable tbody tr"));
  let activeCat = "all";
  function applyFilter(){
    const q = (tSearch ? tSearch.value : "").trim().toLowerCase();
    tRows.forEach(r => {
      const catOk = activeCat === "all" || r.dataset.cat === activeCat;
      const txtOk = !q || r.innerText.toLowerCase().includes(q);
      r.style.display = (catOk && txtOk) ? "" : "none";
    });
  }
  if (tSearch) tSearch.addEventListener("input", applyFilter);
  document.querySelectorAll(".fpill").forEach(p => {
    p.addEventListener("click", () => {
      activeCat = p.dataset.cat || "all";
      document.querySelectorAll(".fpill").forEach(x => x.classList.toggle("active", x === p));
      applyFilter();
    });
  });
})();
"""


def cluster_execution(module_id: str) -> str:
    registry = load_registry()
    module = next(m for m in registry["modules"] if m["id"] == module_id)
    files = " · ".join(
        f'<a href="../manifests/{hlib.escape(f)}">{hlib.escape(f)}</a>' for f in module["clusterFiles"]
    )
    if script := module.get("verificationScript"):
        files += f' · <a href="../scripts/{hlib.escape(script)}">{hlib.escape(script)}</a>'
    return (
        '<section id="cluster-execution"><div class="sec-kicker">Quick start</div>'
        f'<h2>{hlib.escape(module["shortTitle"])}</h2>'
        '<p class="lede">Run from <code>guide/</code> in the repository, or from the unzipped release, with <code>oc</code>, <code>jq</code>, and <code>curl</code>.</p>'
        + fold_code("Deploy and verify", module["clusterCommands"], "Shell")
        + fold_note("Included manifests &amp; scripts", f"<p>{files}</p>", kind="info", hint="Files")
        + '</section>'
    )


def fold_note(title: str, body_html: str, kind: str = "info", hint: str = "Expand", chip: str = "") -> str:
    chip_html = f' {chip}' if chip else ''
    return (
        f'<details class="fold {kind}">\n'
        f'  <summary><span class="s-left"><span class="chev">▸</span><span>{title}{chip_html}</span></span>'
        f'<span class="s-right"><span class="s-hint">{hint}</span></span></summary>\n'
        f'  <div class="fold-body">\n{body_html}\n  </div>\n'
        f'</details>'
    )


_K8S_KEYS = frozenset({
    "apiVersion", "kind", "metadata", "spec", "status", "data", "stringData",
    "rules", "resources", "components", "patches", "listeners", "parentRefs",
    "backendRefs", "containers", "volumes", "volumeMounts", "env", "ports",
})
_BASH_CMDS = (
    "oc|kubectl|kustomize|curl|jq|git|python3|python|envsubst|export|unset|for|in|do|done|"
    "if|then|else|elif|fi|while|local|return|echo|cat|sed|grep|awk|head|tail|cd|mkdir|chmod|"
    "sh|bash|helm|podman|docker|skopeo|openssl|base64|tr|cut|sort|wc|xargs|true|false"
)
_BASH_SUBS = (
    "apply|patch|get|wait|rollout|create|delete|annotate|label|logs|set|build|diff|status|"
    "exec|port-forward|describe|explain|whoami|login|project|new-project|process|adm|expose|"
    "restart|scale|rsh|cp|rsync|edit|replace|run"
)
_PY_KWS = (
    "import|from|as|def|class|return|if|elif|else|for|in|while|try|except|finally|with|"
    "raise|pass|break|continue|and|or|not|is|None|True|False|async|await|yield|lambda"
)


def _detect_lang(code_text: str, lang_hint: str = "") -> str:
    """Detect code language cleanly from hint + content for color coding."""
    h = (lang_hint or "").lower()
    txt = code_text.strip()
    if "python" in h:
        return "python"
    if "json" in h and not any(k in h for k in ("bash", "shell", "cli")):
        return "json"
    if ("yaml" in h or "yml" in h) and not any(k in h for k in ("bash", "shell", "cli")):
        return "yaml"
    if any(k in h for k in ("bash", "shell", "kustomize", "curl")):
        return "bash"
    # Content heuristics when hint is generic ("YAML / CLI", "CLI / YAML", "")
    if txt.startswith(("{", "[")):
        return "json"
    first_code = next((ln.strip() for ln in txt.splitlines() if ln.strip() and not ln.strip().startswith("#")), "")
    if re.match(r"^(?:import |from \S+ import |def |class )", first_code):
        return "python"
    if re.search(r"(?m)^\s*(?:apiVersion|kind):\s+\S+", txt) and not re.search(
        r"(?m)^\s*(?:oc|kubectl|curl|kustomize|export|for|cat\s+<<|python3?|\./)\b", txt
    ):
        return "yaml"
    if re.search(r"(?m)^\s*(?:oc|kubectl|curl|kustomize|export|for|if|cd|git|python3?|\./|jq|envsubst|cat)\b", txt):
        return "bash"
    if re.search(r"(?m)^(?:\s*-\s+)?[A-Za-z0-9_.-]+:\s*(?:\S|$)", txt):
        return "yaml"
    return "text"


def _hl_yaml_val(val: str) -> str:
    """Highlight a YAML scalar value + optional trailing comment (100% text-preserving)."""
    if not val:
        return ""
    # Split off trailing comment outside quotes
    in_q = ""
    com_idx = -1
    for i, ch in enumerate(val):
        if in_q:
            if ch == in_q and (i == 0 or val[i - 1] != "\\"):
                in_q = ""
        else:
            if ch in ("'", '"'):
                in_q = ch
            elif ch == "#" and (i == 0 or val[i - 1].isspace()):
                com_idx = i
                break
    main_part = val[:com_idx] if com_idx >= 0 else val
    com_part = val[com_idx:] if com_idx >= 0 else ""

    m_ws = re.match(r"^(\s*)(.*?)(\s*)$", main_part)
    pre_ws, core, post_ws = m_ws.groups() if m_ws else ("", main_part, "")
    if not core:
        hl_core = ""
    elif (core.startswith('"') and core.endswith('"')) or (core.startswith("'") and core.endswith("'")):
        hl_core = f'<span class="hl-str">{hlib.escape(core)}</span>'
    elif core in ("true", "false", "True", "False", "null", "Null", "~"):
        hl_core = f'<span class="hl-bool">{hlib.escape(core)}</span>'
    elif re.match(r"^-?\d+(?:\.\d+)?(?:[KMGTPE]i?|m|s|h|d|w|%)?$", core):
        hl_core = f'<span class="hl-num">{hlib.escape(core)}</span>'
    elif core in ("|", ">", "|-", ">-", "|+", ">+", "{}", "[]"):
        hl_core = f'<span class="hl-dash">{hlib.escape(core)}</span>'
    elif core.startswith(("{", "[")):
        hl_core = _hl_json_inline(core)
    else:
        hl_core = hlib.escape(core)

    out = hlib.escape(pre_ws) + hl_core + hlib.escape(post_ws)
    if com_part:
        out += f'<span class="hl-com">{hlib.escape(com_part)}</span>'
    return out


def _hl_yaml_line(line: str) -> str:
    if not line:
        return ""
    stripped = line.lstrip()
    if stripped.startswith("#"):
        return f'<span class="hl-com">{hlib.escape(line)}</span>'
    if re.match(r"^\s*---\s*$", line):
        return f'<span class="hl-sep">{hlib.escape(line)}</span>'
    m = re.match(r"^(\s*)(-\s+)?([A-Za-z0-9_./-]+)(:)([ \t].*)?$", line)
    if m:
        ind, dash, key, colon, rest = m.groups()
        kcls = "hl-k8s" if key in _K8S_KEYS else "hl-key"
        dash_html = f'<span class="hl-dash">{hlib.escape(dash)}</span>' if dash else ""
        return (
            hlib.escape(ind)
            + dash_html
            + f'<span class="{kcls}">{hlib.escape(key)}</span>'
            + hlib.escape(colon)
            + _hl_yaml_val(rest or "")
        )
    m_item = re.match(r"^(\s*)(-\s+)(.*)$", line)
    if m_item:
        ind, dash, rest = m_item.groups()
        return hlib.escape(ind) + f'<span class="hl-dash">{hlib.escape(dash)}</span>' + _hl_yaml_val(rest)
    return hlib.escape(line)


def _hl_yaml(code_text: str) -> str:
    return "\n".join(_hl_yaml_line(ln) for ln in code_text.split("\n"))


def _hl_json_inline(text: str) -> str:
    pat = re.compile(
        r'(?P<key>"(?:\\.|[^"\\])*")(?=\s*:)'
        r'|(?P<str>"(?:\\.|[^"\\])*")'
        r'|(?P<bool>\b(?:true|false|null)\b)'
        r'|(?P<num>-?\b\d+(?:\.\d+)?(?:[eE][+-]?\d+)?\b)'
    )
    out: list[str] = []
    pos = 0
    for m in pat.finditer(text):
        if m.start() > pos:
            out.append(hlib.escape(text[pos:m.start()]))
        tok = hlib.escape(m.group(0))
        kind = m.lastgroup
        cls = {"key": "hl-key", "str": "hl-str", "bool": "hl-bool", "num": "hl-num"}[kind]
        out.append(f'<span class="{cls}">{tok}</span>')
        pos = m.end()
    if pos < len(text):
        out.append(hlib.escape(text[pos:]))
    return "".join(out)


def _hl_json(code_text: str) -> str:
    lines = []
    for ln in code_text.split("\n"):
        if ln.lstrip().startswith("#"):
            lines.append(f'<span class="hl-com">{hlib.escape(ln)}</span>')
        else:
            lines.append(_hl_json_inline(ln))
    return "\n".join(lines)


def _hl_bash_line(line: str) -> str:
    if not line:
        return ""
    if line.lstrip().startswith("#"):
        return f'<span class="hl-com">{hlib.escape(line)}</span>'
    pat = re.compile(
        r'(?P<dstr>"(?:\\.|[^"\\])*")'
        r"|(?P<sstr>'[^']*')"
        r"|(?P<com>(?<=\s)#.*$)"
        r"|(?P<var>\$\{[^}]+\}|\$[A-Za-z_][A-Za-z0-9_]*)"
        r"|(?P<assign>(?:^|(?<=\s))[A-Z_][A-Z0-9_]*(?==))"
        r"|(?P<flg>(?<=\s)--?[A-Za-z0-9][A-Za-z0-9_.-]*(?:=)?)"
        r"|(?P<op>&&|\|\||\|)"
        rf"|(?P<cmd>(?:^|(?<=[\s;|&(]))(?:{_BASH_CMDS})\b)"
        rf"|(?P<sub>(?<=\s)(?:{_BASH_SUBS})\b)"
    )
    out: list[str] = []
    pos = 0
    for m in pat.finditer(line):
        if m.start() > pos:
            out.append(hlib.escape(line[pos:m.start()]))
        raw = m.group(0)
        kind = m.lastgroup
        if kind == "dstr":
            # Highlight $VAR inside double-quoted strings too
            inner = re.sub(
                r"\$\{[^}]+\}|\$[A-Za-z_][A-Za-z0-9_]*",
                lambda vm: f'</span><span class="hl-var">{hlib.escape(vm.group(0))}</span><span class="hl-str">',
                hlib.escape(raw),
            )
            out.append(f'<span class="hl-str">{inner}</span>')
        else:
            cls = {
                "sstr": "hl-str", "com": "hl-com", "var": "hl-var", "assign": "hl-var",
                "flg": "hl-flg", "op": "hl-dash", "cmd": "hl-cmd", "sub": "hl-sub",
            }[kind]
            out.append(f'<span class="{cls}">{hlib.escape(raw)}</span>')
        pos = m.end()
    if pos < len(line):
        out.append(hlib.escape(line[pos:]))
    return "".join(out)


def _hl_bash(code_text: str) -> str:
    """Highlight Bash/oc commands, automatically highlighting embedded YAML/JSON heredocs."""
    out_lines: list[str] = []
    heredoc_end: str | None = None
    for ln in code_text.split("\n"):
        if heredoc_end is not None:
            if ln.strip() == heredoc_end:
                out_lines.append(f'<span class="hl-sep">{hlib.escape(ln)}</span>')
                heredoc_end = None
            else:
                out_lines.append(_hl_yaml_line(ln))
            continue
        out_lines.append(_hl_bash_line(ln))
        m_hd = re.search(r"<<-?\s*['\"]?([A-Za-z0-9_]+)['\"]?", ln)
        if m_hd and not ln.lstrip().startswith("#"):
            heredoc_end = m_hd.group(1)
    return "\n".join(out_lines)


def _hl_python(code_text: str) -> str:
    pat = re.compile(
        r'(?P<com>#[^\n]*)'
        r'|(?P<str>"""[\s\S]*?"""|\'\'\'[\s\S]*?\'\'\'|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\')'
        rf'|(?P<kw>\b(?:{_PY_KWS})\b)'
        r'|(?P<num>\b\d+(?:\.\d+)?\b)'
    )
    out: list[str] = []
    pos = 0
    for m in pat.finditer(code_text):
        if m.start() > pos:
            out.append(hlib.escape(code_text[pos:m.start()]))
        kind = m.lastgroup
        cls = {"com": "hl-com", "str": "hl-str", "kw": "hl-cmd", "num": "hl-num"}[kind]
        out.append(f'<span class="{cls}">{hlib.escape(m.group(0))}</span>')
        pos = m.end()
    if pos < len(code_text):
        out.append(hlib.escape(code_text[pos:]))
    return "".join(out)


def _hl_text(code_text: str) -> str:
    out_lines = []
    for ln in code_text.split("\n"):
        esc = hlib.escape(ln)
        if ln.lstrip().startswith("#"):
            out_lines.append(f'<span class="hl-com">{esc}</span>')
            continue
        esc = re.sub(r"\[(PASS|OK|READY|ACTIVE)\]", r'<span class="hl-ok">[\1]</span>', esc)
        esc = re.sub(r"\[(SKIP|INFO)\]", r'<span class="hl-key">[\1]</span>', esc)
        esc = re.sub(r"\[(WARN|PATCH)\]", r'<span class="hl-warn">[\1]</span>', esc)
        esc = re.sub(r"\[(FAIL|ERROR|CREATE)\]", r'<span class="hl-cmd">[\1]</span>', esc)
        out_lines.append(esc)
    return "\n".join(out_lines)


def highlight_code(code_text: str, lang_hint: str = "") -> tuple[str, str]:
    """Return (highlighted_html, detected_lang) while preserving 100% raw text fidelity."""
    lang = _detect_lang(code_text, lang_hint)
    fn = {"yaml": _hl_yaml, "bash": _hl_bash, "json": _hl_json, "python": _hl_python}.get(lang, _hl_text)
    return fn(code_text), lang


_LANG_BADGE_LABELS = {"yaml": "YAML", "bash": "BASH / OC", "json": "JSON", "python": "PYTHON", "text": "LOG"}


def fold_code(label: str, code_text: str, lang_hint: str = "YAML / CLI") -> str:
    """Collapsed color-coded code drawer with 1-click Copy right in the summary bar."""
    raw = code_text.strip()
    lines = len(raw.splitlines())
    hl_html, lang = highlight_code(raw, lang_hint)
    badge = f'<span class="lang-badge {lang}">{_LANG_BADGE_LABELS.get(lang, lang.upper())}</span>'
    return (
        f'<details class="fold code-fold lang-{lang}">\n'
        f'  <summary><span class="s-left"><span class="chev">▸</span>{badge}<span>{hlib.escape(label)}</span></span>'
        f'<span class="s-right"><span class="s-hint">{lines} lines · {hlib.escape(lang_hint)}</span>'
        f'<button type="button" class="copy-btn">Copy</button></span></summary>\n'
        f'  <div class="fold-body"><pre><code class="lang-{lang}" data-hl="1">{hl_html}</code></pre></div>\n'
        f'</details>'
    )


def inline_code(label: str, code_text: str, lang_hint: str = "CLI / YAML") -> str:
    """Short color-coded inline code block with Copy button."""
    raw = code_text.strip()
    hl_html, lang = highlight_code(raw, lang_hint)
    badge = f'<span class="lang-badge {lang}">{_LANG_BADGE_LABELS.get(lang, lang.upper())}</span>'
    return (
        f'<div class="code lang-{lang}"><div class="code-head"><span class="s-left">{badge}'
        f'<span class="code-label">{hlib.escape(label)}</span></span>'
        f'<button type="button" class="copy-btn">Copy</button></div>'
        f'<pre><code class="lang-{lang}" data-hl="1">{hl_html}</code></pre></div>'
    )


def arch_diagram(title: str, svg_markup: str, default_title: str, default_sub: str, default_tip: str) -> str:
    return (
        f'<div class="arch-card">\n'
        f'  <div class="arch-head"><h4>{hlib.escape(title)}</h4>'
        f'<span class="arch-hint">Click or hover a node</span></div>\n'
        f'  <div class="arch-svg-wrap">{svg_markup}</div>\n'
        f'  <div class="arch-inspector"><span class="ai-t">{hlib.escape(default_title)}</span>'
        f'<span class="ai-s">{hlib.escape(default_sub)}</span>'
        f'<span class="ai-d">{hlib.escape(default_tip)}</span></div>\n'
        f'</div>'
    )


def _make_fold_tag(soup: BeautifulSoup, title: str, kind: str, hint: str, nodes: list[Tag]) -> Tag:
    """Create a collapsed <details class='fold ...'> wrapping given sibling tags."""
    det = soup.new_tag("details", attrs={"class": f"fold {kind}"})
    summ = soup.new_tag("summary")
    s_left = soup.new_tag("span", attrs={"class": "s-left"})
    chev = soup.new_tag("span", attrs={"class": "chev"})
    chev.string = "▸"
    lbl = soup.new_tag("span")
    lbl.string = title
    s_left.append(chev)
    s_left.append(lbl)
    s_right = soup.new_tag("span", attrs={"class": "s-right"})
    sh = soup.new_tag("span", attrs={"class": "s-hint"})
    sh.string = hint
    s_right.append(sh)
    summ.append(s_left)
    summ.append(s_right)
    det.append(summ)
    body = soup.new_tag("div", attrs={"class": "fold-body"})
    for n in nodes:
        body.append(n)
    det.append(body)
    return det


def _compact_sections(sections_html: str) -> str:
    """Reduce visible text clutter while preserving 100% of commands, diagrams, and tables.

    Rules (guaranteeing zero nested <details> and zero open-by-default <details>):
    - Drop duplicate .map-grid blocks (left rail already navigates every step).
    - Shorten verbose .arch-hint text.
    - Convert standalone open .code blocks (outside #opPicker and outside <details>)
      into collapsed details.fold.code-fold drawers with 1-click Copy in the summary bar.
    - Collapse troubleshooting filter bars + #tTable into one <details class="fold warn">.
    - Collapse any open .tw / <table> (not inside <details>) into <details class="fold info">.
    - Keep at most 1 concise visible <p> per section; fold extra open prose/lists/headings
      into collapsed <details class="fold info"> drawers without ever nesting <details>.
    """
    # Preserve <svg>...</svg> byte-for-byte so HTML parser never lowercases viewBox/markerWidth
    svg_stash: dict[str, str] = {}

    def _stash_svg(m: re.Match) -> str:
        key = f"__SVG_STASH_{len(svg_stash)}__"
        svg_stash[key] = m.group(0)
        return f'<div data-svg-stash="{key}"></div>'

    stashed_html = re.sub(r"<svg\b.*?</svg>", _stash_svg, sections_html, flags=re.S)
    soup = BeautifulSoup(stashed_html, "html.parser")

    # 1. Remove redundant .map-grid (left rail already lists all steps)
    for mg in soup.select(".map-grid"):
        mg.decompose()

    # 2. Shorten verbose diagram hint text
    for hint in soup.select(".arch-hint"):
        hint.string = "Click or hover a node"

    # 3. Convert standalone open .code blocks into collapsed code-fold drawers
    for code_div in list(soup.select("div.code")):
        if code_div.find_parent("details") or code_div.find_parent(id="opPicker"):
            continue
        code_el = code_div.find("code")
        if not code_el:
            continue
        lbl_el = code_div.select_one(".code-label")
        label = lbl_el.get_text(" ", strip=True) if lbl_el else "Command"
        code_text = code_el.get_text()
        replacement = BeautifulSoup(fold_code(label, code_text, "CLI / YAML"), "html.parser")
        code_div.replace_with(replacement)

    # 3b. Syntax-highlight any remaining raw <pre><code> blocks (e.g. inside fold_note or manual HTML)
    for code_el in soup.select("pre > code"):
        if code_el.get("data-hl") == "1" or code_el.get("id") == "pickerOut":
            continue
        raw_txt = code_el.get_text()
        if not raw_txt.strip():
            continue
        hl_html, lang = highlight_code(raw_txt, "")
        code_el.clear()
        code_el["class"] = list(set((code_el.get("class") or []) + [f"lang-{lang}"]))
        code_el["data-hl"] = "1"
        frag = BeautifulSoup(f"<pre><code>{hl_html}</code></pre>", "html.parser").code
        for node in list(frag.contents):
            code_el.append(node)

    # 4. Process each section for tables, troubleshooting, and excess prose
    for sec in soup.find_all("section"):
        sid = (sec.get("id") or "").lower()

        # 4a. Troubleshooting section: fold filter bar + table into a single warn drawer
        if sid in ("troubleshooting", "troubleshoot"):
            to_fold: list[Tag] = []
            for ch in list(sec.children):
                if not isinstance(ch, Tag):
                    continue
                if ch.name == "details" or ch.find("details"):
                    continue
                cls = set(ch.get("class") or [])
                if ch.name in ("h2",) or "sec-head" in cls or "sec-kicker" in cls or "lede" in cls:
                    continue
                to_fold.append(ch)
            if to_fold:
                rows = sum(len(el.select("tbody tr")) for el in to_fold)
                hint_txt = f"{rows} issues" if rows else "Search & filter"
                anchor = to_fold[0]
                extracted = [el.extract() for el in to_fold[1:]]
                det = _make_fold_tag(soup, "Troubleshooting matrix (search & filter)", "warn", hint_txt, [])
                anchor.replace_with(det)
                fb = det.select_one(".fold-body")
                fb.append(anchor)
                for el in extracted:
                    fb.append(el)
            continue

        # 4b. Fold any open table wrapper (.tw) or direct <table> inside this section
        for tbl_wrap in list(sec.find_all(recursive=False)):
            if not isinstance(tbl_wrap, Tag):
                continue
            if tbl_wrap.name == "details" or tbl_wrap.find("details"):
                continue
            cls = set(tbl_wrap.get("class") or [])
            if tbl_wrap.name == "table" or ("tw" in cls and tbl_wrap.find("table")):
                rows = len(tbl_wrap.select("tbody tr"))
                title = "Reference table"
                prev = tbl_wrap.find_previous_sibling()
                while prev is not None and not isinstance(prev, Tag):
                    prev = prev.find_previous_sibling()
                if prev is not None and prev.name in ("h3", "h4"):
                    title = prev.get_text(" ", strip=True)
                    prev.decompose()
                hint_txt = f"{rows} rows" if rows else "Table"
                det = _make_fold_tag(soup, title, "info", hint_txt, [])
                tbl_wrap.replace_with(det)
                det.select_one(".fold-body").append(tbl_wrap)

        # 4c. Keep at most 1 concise visible <p> per section; fold extra open prose/lists/headings
        kept_p = False
        prose_run: list[Tag] = []

        def flush_run(run: list[Tag]) -> None:
            if not run:
                return
            first_h = next((x for x in run if x.name in ("h3", "h4")), None)
            if first_h:
                title = first_h.get_text(" ", strip=True)
            elif any(x.name == "ol" for x in run):
                title = "Step-by-step instructions"
            else:
                title = "Notes & details"
            words = sum(len(x.get_text(" ", strip=True).split()) for x in run)
            hint_txt = f"~{words}w" if words > 40 else "Expand"
            first = run[0]
            rest = [el.extract() for el in run[1:]]
            det = _make_fold_tag(soup, title, "info", hint_txt, [])
            first.replace_with(det)
            fb = det.select_one(".fold-body")
            if first_h is not None and first is first_h:
                first.decompose()
            else:
                fb.append(first)
            for el in rest:
                if el is first_h:
                    continue
                fb.append(el)

        for ch in list(sec.children):
            if not isinstance(ch, Tag):
                continue
            cls = set(ch.get("class") or [])
            is_boundary = (
                ch.name in ("details", "script", "style", "h2")
                or "shot" in cls
                or "sec-head" in cls
                or "sec-kicker" in cls
                or "arch-card" in cls
                or "tabs" in cls
                or ch.get("id") == "opPicker"
                or ch.find("details") is not None
            )
            if is_boundary:
                flush_run(prose_run)
                prose_run = []
                continue
            if ch.name == "p" and not kept_p and not prose_run:
                w = len(ch.get_text(" ", strip=True).split())
                if w <= 34 or "lede" in cls:
                    kept_p = True
                    continue
            prose_run.append(ch)
        flush_run(prose_run)

    out_html = str(soup)
    for key, svg_raw in svg_stash.items():
        out_html = out_html.replace(f'<div data-svg-stash="{key}"></div>', svg_raw)
    return out_html


def render_subguide(
    *,
    module_id: str,
    page_title: str,
    eyebrow: str,
    h1: str,
    subtitle: str,
    badges_html: str,
    skus: list[tuple[str, str]],
    comps: list[tuple[str, str]],
    verified_html: str,
    sections_html: str,
    rail_items: list[tuple[str, str, str]],
    out_path: Path,
    compact: bool = True,
    extra_js: str = "",
) -> Path:
    """Assemble and write a complete, offline Red Hat-branded sub-guide HTML file."""
    assets = load_brand_assets()

    opts = ['<option value="../index.html">← AI PoC Super Guide Hub</option>']
    for m in load_registry()["modules"]:
        sel = " selected" if m["id"] == module_id else ""
        opts.append(f'<option value="{os.path.relpath(m["href"], "guides")}"{sel}>{hlib.escape(m["navLabel"])}</option>')

    sku_html = "".join(
        f'<span class="sku-badge"><img class="rh-ico s18" src="{assets[ico]}" alt="">{hlib.escape(lbl)}</span>'
        for ico, lbl in skus
    )
    comp_html = "".join(
        f'<span class="comp-badge"><img class="rh-ico s18" src="{assets[ico]}" alt="">{hlib.escape(lbl)}</span>'
        for ico, lbl in comps
    )
    rail_html = "".join(
        f'<a href="#{sid}"><span class="rnum">{num}</span><span>{hlib.escape(lbl)}</span><span class="rdone">✓</span></a>\n'
        for sid, num, lbl in rail_items
    )

    sections_html = deck_svgs(_compact_sections(sections_html) if compact else sections_html)

    registry = load_registry()
    module = next(m for m in registry["modules"] if m["id"] == module_id)
    module_code = module["code"]
    rhoai = registry["platformBaseline"]["rhoai"].rsplit(".", 1)[0]

    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{hlib.escape(page_title)} — Red Hat OpenShift AI {rhoai} PoC Guide</title>
<style>{SHARED_CSS}</style>
</head>
<body data-module="{hlib.escape(module_id)}">
<header class="topbar">
  <div class="tb-left">
    <img class="tb-logo on-light" src="{assets['RH_LOGO_BLACK']}" alt="Red Hat">
    <img class="tb-logo on-dark" src="{assets['RH_LOGO_WHITE']}" alt="Red Hat">
    <span class="tb-sep"></span>
    <a class="tb-hub" href="../index.html">← AI PoC Hub</a>
    <span class="tb-title">{hlib.escape(page_title)}</span>
  </div>
  <div class="tb-right">
    <select id="modSwitcher" class="tb-select" aria-label="Switch module">
      {''.join(opts)}
    </select>
    <div class="tb-prog" title="Step completion saved in browser">
      <div class="tb-bar"><div class="tb-fill" id="progFill"></div></div>
      <span id="progText">0/0</span>
    </div>
    <button type="button" class="tb-btn" id="toggleAllFolds">Expand all</button>
    <button type="button" class="tb-btn" id="themeToggle">Theme</button>
  </div>
</header>

<div class="shell">
  <aside class="rail">
    <div class="rail-title">In this tutorial</div>
    {rail_html}
  </aside>
  <main class="main">
    {banner_html(module_code, h1, subtitle)}
    <details class="module-platform"><summary>Platform details</summary>
      <div class="mast-meta">{badges_html}</div>
      <div class="stack-strip">
        <div class="stack-grp"><span class="stack-lbl">Products</span>{sku_html}</div>
        <div class="stack-grp"><span class="stack-lbl">Components</span>{comp_html}</div>
      </div></details>
    {support_html(module)}

    {verified_html}
    {sections_html}
  </main>
</div>

<footer class="rh-footer">
  <div class="rh-footer-in">
    <div>
      <img class="tb-logo" src="{assets['RH_LOGO_WHITE']}" alt="Red Hat">
      <p>Red Hat is the world&rsquo;s leading provider of enterprise open source software solutions, using a community-powered approach to deliver reliable and high-performing Linux, hybrid cloud, container, and Kubernetes technologies. Trusted by more than 90% of Fortune 500 companies.</p>
      <div class="fmeta">Red Hat OpenShift AI {rhoai} End-to-End PoC Super Guide &middot; Offline Self-Contained Edition &middot; Module: {hlib.escape(module_id)}</div>
    </div>
    <div>
      <a class="tb-hub" href="../index.html">← Back to End-to-End AI PoC Hub</a>
    </div>
  </div>
</footer>

<script>{SHARED_JS}</script>
{f"<script>{extra_js}</script>" if extra_js else ""}</body>
</html>
"""
    # Replace any __ICO_*__ or __RH_LOGO_*__ placeholders inside sections_html
    for k, v in assets.items():
        doc = doc.replace(f"__{k}__", v)

    # Titles that arrive already escaped would otherwise show a literal "&amp;" (code blocks are left alone)
    doc = "".join(
        part if part.startswith(("<pre", "<script")) else part.replace("&amp;amp;", "&amp;")
        for part in re.split(r"(<pre\b.*?</pre>|<script\b.*?</script>)", doc, flags=re.S)
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(mark_support(doc), encoding="utf-8")
    return out_path


def verify_html(path: Path) -> dict:
    """Run full brand, SVG XML, collapsed-drawer, offline, and JS syntax checks."""
    h = path.read_text(encoding="utf-8")
    svgs = re.findall(r"<svg\b.*?</svg>", h, re.S)
    for i, s in enumerate(svgs, 1):
        ET.fromstring(s)

    depth = 0
    max_d = 0
    open_def = 0
    for m in re.finditer(r"<(/?)details(\b[^>]*)>", h):
        if m.group(1) == "":
            depth += 1
            max_d = max(max_d, depth)
            if " open" in m.group(2):
                open_def += 1
        else:
            depth -= 1

    unrep = re.findall(r"__(?:ICO|RH_LOGO)_[A-Z0-9_]+__", h)
    cdn = re.findall(r"https?://(?:fonts\.googleapis|cdn\.jsdelivr|unpkg\.com|cdnjs\.cloudflare)", h)
    pngs = len(re.findall(r"data:image/png;base64,", h))

    assert svgs, f"{path.name}: expected at least 1 SVG diagram"
    assert max_d <= 1, f"{path.name}: nested <details> detected (depth={max_d})"
    assert open_def == 0, f"{path.name}: {open_def} <details> open by default"
    assert depth == 0, f"{path.name}: unbalanced <details> tags"
    assert not unrep, f"{path.name}: unreplaced placeholders {unrep[:5]}"
    assert not cdn, f"{path.name}: external CDN URLs found {cdn[:3]}"
    assert "Red Hat Display" in h and "#ee0000" in h.lower(), f"{path.name}: missing Red Hat brand tokens"
    assert "Fortune 500" in h, f"{path.name}: missing Fortune 500 corporate footer"

    scripts = re.findall(r"<script[^>]*>(.*?)</script>", h, re.S)
    for i, sc in enumerate(scripts, 1):
        with tempfile.NamedTemporaryFile("w", suffix=".js") as tf:
            tf.write(sc)
            tf.flush()
            r = subprocess.run(["node", "--check", tf.name], capture_output=True, text=True)
            assert r.returncode == 0, f"{path.name}: JS syntax error in script {i}: {r.stderr}"

    return {
        "file": str(path),
        "bytes": len(h),
        "svgs": len(svgs),
        "details": len(re.findall(r"<details\b", h)),
        "pngs": pngs,
        "status": "PASS",
    }
