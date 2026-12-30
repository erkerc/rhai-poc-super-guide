#!/usr/bin/env python3
"""Build the pluggable Red Hat AI Enterprise PoC Super Guide Hub (index.html).

Reads guide.json and every module.json, and renders a standalone, offline-ready, Red Hat-branded
portal linking all PoC modules, with live cross-module progress tracking, track presets, and an
interactive clickable end-to-end architecture map.
"""
from __future__ import annotations

import html as hlib
import json
import sys
from pathlib import Path

GUIDE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GUIDE_DIR / "theme"))
import poc_theme  # noqa: E402


HUB_EXTRA_CSS = r"""
.hub-body::before{content:"";position:fixed;left:0;top:0;bottom:0;width:72px;background:var(--purple);z-index:0}
.hub-body .topbar{padding:0 56px 0 128px;background:transparent;position:absolute;left:0;right:0;border:0}
.hub-shell{position:relative;max-width:1400px;margin:0 auto;padding:0 56px 64px 128px}

/* Cover */
.hub-hero{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,470px);gap:40px;align-items:center;min-height:640px;padding:92px 0 40px}
.hub-lock{display:flex;align-items:center;gap:18px;margin-bottom:44px}
.hub-lock img{width:112px;height:auto}
.hub-lock i{width:2px;height:54px;background:var(--red)}
.hub-lock b{font:600 32px/1 var(--font-display);color:var(--ink)}
.hub-hero h1{font:500 clamp(40px,5vw,72px)/1.06 var(--font-display);margin:0;color:var(--ink);text-wrap:balance}
.hub-sub{font-size:21px;line-height:1.45;color:var(--body);margin:24px 0 0;max-width:560px}
.hub-progress{display:flex;align-items:center;gap:14px;margin-top:40px;font:600 16px var(--font-display);color:var(--ink)}
.hub-progress .hub-pbar{width:220px;height:10px;border-radius:5px;background:var(--lav);overflow:hidden}
.hub-progress .hub-pbar i{display:block;height:100%;width:0;background:var(--red);border-radius:5px;transition:width .3s ease}
.hub-progress strong{font-variant-numeric:tabular-nums}
.hub-photo{width:100%;height:auto;display:block}
.hub-tile{width:80%;justify-self:end}
:root[data-theme="dark"] .hub-lock img{display:none}

/* Tracks */
.track-bar{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px;margin:26px 0 24px}
.track-btn{text-align:left;background:var(--card);border:0;border-radius:var(--radius);padding:22px 22px 24px;cursor:pointer;color:var(--ink);display:flex;flex-direction:column;gap:8px;transition:background .15s ease}
.track-btn:hover{background:var(--lav)}
.track-btn.active{background:var(--purple)}
:root[data-theme="dark"] .track-btn.active{background:#5e40be}
.track-top{display:flex;flex-direction:column;gap:8px}
.track-dur{order:-1;font:500 24px/1 var(--font-display);color:var(--red)}
.track-btn.active .track-dur{color:#ff9a9a}
:root[data-theme="dark"] .track-dur{color:#ff9a9a}
:root[data-theme="dark"] .track-btn.active .track-dur{color:#fff}
.track-name{font:700 18px/1.2 var(--font-display);color:var(--head)}
.track-desc{font:400 15px/1.42 var(--font-text);color:var(--body)}
.track-btn.active .track-name{color:#fff}
.track-btn.active .track-desc{color:#e3def0}
.track-order{display:none;background:var(--lav);border-radius:14px;padding:16px 22px;margin-bottom:22px;font:500 15px var(--font-text);align-items:center;flex-wrap:wrap;gap:10px}
.track-order.show{display:flex}
.track-step-chip{display:inline-flex;align-items:center;gap:6px;background:var(--bg);border-radius:20px;padding:7px 15px;font:600 14px var(--font-display);color:var(--head);text-decoration:none}
.track-step-chip:hover{background:var(--purple);color:#fff}

.ctrl-row{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:14px;margin-bottom:20px}
.cat-pills{display:flex;flex-wrap:wrap;gap:8px}
.hub-search{flex:0 1 270px}

/* Modules */
.mod-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:20px}
.mod-card{background:var(--card);border-radius:20px;padding:28px 30px 26px;display:grid;grid-template-columns:76px minmax(0,1fr) 64px;grid-template-rows:auto auto 1fr;column-gap:14px;position:relative;transition:background .15s ease,opacity .15s ease;outline:3px solid transparent}
.mod-card:hover{background:var(--lav)}
.mod-card.dimmed{opacity:.35}
.mod-card.hidden{display:none}
.mod-card.found{outline-color:var(--red)}
.mod-num{grid-row:1/4;font:400 46px/1 var(--font-display);color:var(--red);font-variant-numeric:tabular-nums}
:root[data-theme="dark"] .mod-num{color:#ff6b6b}
.mod-ico{grid-column:3;grid-row:1;width:64px;height:64px}
.mod-ico img{width:64px;height:64px;object-fit:contain}
.mod-code{font:500 15px/1.3 var(--font-text);color:var(--red-deep);margin-bottom:4px}
.mod-title{font:700 23px/1.18 var(--font-display);margin:0;color:var(--head);text-wrap:balance}
.mod-title a{color:inherit;text-decoration:none}
.mod-title a::after{content:"";position:absolute;inset:0;border-radius:20px}
.mod-sum{grid-column:2/4;font:400 16px/1.45 var(--font-text);color:var(--body);margin:12px 0 0}
.mod-foot{grid-column:2/4;display:flex;align-items:center;gap:14px;margin-top:20px;font:500 14.5px var(--font-text);color:var(--muted);align-self:end}
.mod-bar{flex:1;max-width:150px;height:8px;background:var(--bg);border-radius:4px;overflow:hidden}
.mod-fill{height:100%;width:0%;background:#3e8635;transition:width .25s ease}
.mod-pct{font-variant-numeric:tabular-nums;white-space:nowrap}
.mod-meta{white-space:nowrap}
.mod-open{margin-left:auto;font:700 15px var(--font-display);color:var(--red-deep);white-space:nowrap}
.mod-card:hover .mod-open{text-decoration:underline;text-underline-offset:4px}

#modules{border-top:0;padding-top:20px}
.hub-shell section h2{font-size:42px}
.hub-shell .sec-ico{display:none}
.hub-kicker{font-size:19px;color:var(--red-deep);margin:8px 0 0}
.hub-shell .rh-footer{margin:0}
.hub-body .rh-footer{padding-left:128px}
.hub-body .rh-footer .fmeta{margin:0 0 10px}

@media(max-width:1180px){.track-bar{grid-template-columns:repeat(2,minmax(0,1fr))}.hub-hero{grid-template-columns:minmax(0,1fr) 340px}}
@media(max-width:900px){
  .hub-body::before{width:14px}
  .hub-body .topbar{padding-left:34px}
  .hub-shell,.hub-body .rh-footer{padding-left:38px;padding-right:22px}
  .hub-hero{grid-template-columns:1fr;min-height:0;padding:96px 0 28px}
  .hub-photo{max-width:380px}
  .mod-grid{grid-template-columns:1fr}
}
@media(max-width:600px){
  .track-bar{grid-template-columns:1fr}
  .mod-card{grid-template-columns:52px minmax(0,1fr);padding:22px 20px}
  .mod-num{font-size:34px}
  .mod-ico{display:none}
  .mod-sum,.mod-foot{grid-column:1/3}
  .mod-bar{display:none}
  .hub-search{flex:1 1 100%}
  .hub-progress .hub-pbar{width:auto;flex:1}
  .hub-progress span{white-space:nowrap}
  .hub-shell section h2{font-size:30px}
  .hub-lock{margin-bottom:28px}
}
@media print{.hub-body::before{display:none}.hub-shell{padding:0}}
"""


# Deck preference: show OGX, not Llama Stack, for the agentic AI and RAG layer.
_MAP_NODES = [
    # module, code, title, detail lines, x, y, width, style, href, tip
    ('workbenches', '07', 'Workbenches &amp; IDEs', ['Jupyter · VSCode', 'Custom Images'], 248, 54, 214, 'light', 'guides/workbenches-runbook.html',
     '07 Workbenches &amp; IDEs — JupyterLab, VSCode &amp; RStudio with GPU HardwareProfiles, custom UBI9 images, CA trust, and MaaS/MLflow SDK wiring. Click card to open.'),
    ('evalhub', '06', 'EvalHub &amp; SLOs', ['LMEval · Garak', 'GuideLLM'], 478, 54, 214, 'light', 'guides/evalhub-runbook.html',
     '06 EvalHub &amp; Benchmarking — TrustyAI EvalHub v0.3, LMEval, Garak safety suites, and GuideLLM latency/throughput SLO sweeps feeding promotion gates.'),
    ('agents', '04', 'Agents &amp; Guardrails', ['Playground · OGX', 'Safety'], 708, 54, 214, 'light', 'guides/agent-management-runbook.html',
     '04 Agent Management &amp; Guardrails — GenAI Playground, OGX, RAG vector stores, FMS Orchestrator + NeMo Guardrails, and sandboxed OpenShell agents.'),
    ('mlflow', '05', 'MLflow &amp; Registry', ['Traces · Experiments', 'Catalog'], 938, 54, 214, 'light', 'guides/mlflow-runbook.html',
     '05 MLflow &amp; Model Registry — Managed MLflow 3.14 experiment tracking, OpenAI/MaaS GenAI trace spans, and Model Registry + Catalog lifecycle governance.'),
    ('maas', '01', 'Models-as-a-Service (MaaS) Gateway', ['API Keys · Token Quotas', 'Prometheus · Loki Usage Logs'], 248, 248, 444, 'dark', 'maas-guide/maas-poc-runbook.html',
     '01 Models-as-a-Service (live inference and key revocation verified) — API keys, MaaSSubscription token budgets, AuthPolicy/TokenRateLimitPolicy, Redis AOF Limitador, Prometheus metrics, and Loki + Perses usage logs.'),
    ('mcp', '03', 'MCP Gateway, Lifecycle &amp; Registry', ['Tool Catalog · Virtual MCP', 'OAuth/Authorino · Audit'], 708, 248, 444, 'dark', 'guides/mcp-management-runbook.html',
     '03 MCP Management — MCP Catalog/Registry, MCP Lifecycle Operator, MCP Gateway + Virtual MCP Servers, OAuth/JWT tool RBAC, and audit logging.'),
    ('gpu', '02', 'GPU Serving', ['vLLM · llm-d', 'Kueue · RWX weights'], 248, 442, 214, 'light', 'guides/gpu-management-runbook.html',
     '02 GPU Management &amp; Serving (single-GPU path verified) — NVIDIA GPU Operator, HardwareProfiles (NVidia GPU L40s 48GB / g6e.2xlarge), Kueue queues, RWX CephFS model weights, vLLM (Marlin NVFP4/FP8), and llm-d EPP routing.'),
    ('gpu-sharing', '09', 'GPU Sharing', ['MIG · Time-slicing', 'Hardware profiles'], 478, 442, 214, 'light', 'guides/gpu-sharing-runbook.html',
     '09 GPU Sharing — MIG layouts, time-slicing and hardware profiles for H100, H200 and B300. Documentation-derived; not run on a cluster yet.'),
    ('external-models', '08', 'External Models', ['OpenAI · Claude', 'Azure · Vertex · Bedrock'], 708, 442, 214, 'light', 'guides/external-models-runbook.html',
     '08 External Models (OpenAI, Claude &amp; Cloud LLMs) — Native inference.opendatahub.io ExternalProvider + ExternalModel CRDs, Multi-Provider API Passthrough (/v1/messages &amp; /v1/responses), Claude Code single-URL routing, Azure/Vertex/Bedrock, and weighted routing.'),
    ('navigator', '10', 'Navigator Demo', ['Size · Plan · Publish', 'Any MCP client'], 938, 442, 214, 'light', 'guides/navigator-demo-runbook.html',
     '10 Navigator Demo — A sentence becomes a sized, governed model service. Uses the planner and MaaS tools through MCP.'),
]


def _map_node(mod, code, title, lines, x, y, w, style, href, tip) -> str:
    fill, stroke, dash, head, sub, num = {
        "light": ("#ffffff", "#dedbe6", "", "#1b0d33", "#3c3f42", "#ee0000"),
        "dark": ("#2e2050", "#2e2050", "", "#ffffff", "#cfc8e3", "#ff9a9a"),
        "slot": ("#ffffff", "#5e40be", ' stroke-dasharray="7 5"', "#4a2fa3", "#3c3f42", "#5e40be"),
    }[style]
    link = f' data-href="{href}"' if href else ""
    disp, text = "Red Hat Display,Arial,sans-serif", "Red Hat Text,Arial,sans-serif"
    out = (
        f'<g class="arch-node" data-mod="{mod}"{link} data-tip="{tip}">'
        f'<rect x="{x}" y="{y}" width="{w}" height="94" rx="14" fill="{fill}" stroke="{stroke}" stroke-width="2"{dash}/>'
        f'<text x="{x + 16}" y="{y + 32}" font-family="{disp}" font-size="21" font-weight="500" fill="{num}">{code}</text>'
        f'<text x="{x + (50 if len(code) > 1 else 36)}" y="{y + 31}" font-family="{disp}" font-size="16" font-weight="700" fill="{head}">{title}</text>'
    )
    for i, line in enumerate(lines):
        out += f'<text x="{x + 16}" y="{y + 57 + i * 20}" font-family="{text}" font-size="14" fill="{sub}">{line}</text>'
    return out + "</g>"


def build_e2e_svg() -> str:
    """Clickable end-to-end architecture map, drawn as the deck's layered stack."""
    def layer(y: int, title: list[str], sub: str, dark: bool = False) -> str:
        bg, head, soft = ("#1b0d33", "#ffffff", "#cfc8e3") if dark else ("#f3f2f5", "#1b0d33", "#5f6368")
        t = f'<rect x="0" y="{y}" width="1172" height="150" rx="20" fill="{bg}"/>'
        y0 = y + 62 - (len(title) - 2) * 12
        for i, line in enumerate(title):
            t += f'<text x="26" y="{y0 + i * 24}" font-family="Red Hat Display,Arial,sans-serif" font-size="19" font-weight="700" fill="{head}">{line}</text>'
        return t if not sub else t + f'<text x="26" y="{y0 + len(title) * 24 + 2}" font-family="Red Hat Text,Arial,sans-serif" font-size="14" fill="{soft}">{sub}</text>'

    def arrow(d: str, color: str = "red", dash: bool = False) -> str:
        c = {"red": "#ee0000", "gray": "#5f6368"}[color]
        da = ' stroke-dasharray="6 5"' if dash else ""
        return f'<path d="{d}" fill="none" stroke="{c}" stroke-width="2.4"{da} marker-end="url(#map-{color})"/>'

    marks = "".join(
        f'<marker id="map-{n}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5.5" markerHeight="5.5" orient="auto">'
        f'<path d="M0,0.5 L10,5 L0,9.5 z" fill="{c}"/></marker>' for n, c in (("red", "#ee0000"), ("gray", "#5f6368"))
    )
    svg = (
        '<svg viewBox="0 0 1172 560" xmlns="http://www.w3.org/2000/svg" role="img" '
        'aria-label="Red Hat AI Enterprise PoC End-to-End Architecture">'
        f"<defs>{marks}</defs>"
        + layer(22, ["Experience and", "consumption"], "")
        + layer(216, ["Governance,", "gateway and", "telemetry"], "RHCL · Kuadrant · Envoy", True)
        + layer(410, ["Accelerators,", "serving and", "storage"], "OpenShift AI 3.6")
        + "".join(_map_node(*n) for n in _MAP_NODES)
        + arrow("M355 148 V245")                                   # workbenches -> MaaS
        + arrow("M585 148 V245", "gray", True)                     # EvalHub -> MaaS
        + arrow("M735 148 V194 H665 V245")                         # agents -> MaaS
        + arrow("M815 148 V245")                                   # agents -> MCP
        + arrow("M585 54 V38 H1045 V51", "gray")                   # EvalHub -> MLflow
        + arrow("M355 342 V439")                                   # MaaS -> GPU serving
        + arrow("M663 342 V394 H815 V439")                                   # MaaS -> external models
        + arrow("M1045 442 V345", "gray", True)                    # Navigator -> MCP
        + "</svg>"
    )
    return (
        f'<div class="arch-card"><div class="arch-svg-wrap">{svg}</div>'
        '<div class="arch-inspector"><strong class="ai-t"></strong>'
        '<span class="ai-d">Select a component to find its module.</span></div></div>'
    )


def build_hub() -> Path:
    reg = poc_theme.load_registry()
    assets = poc_theme.load_brand_assets()
    modules = sorted(reg["modules"], key=lambda m: m["order"])
    tracks = reg["tracks"]
    categories = ["All"] + list(dict.fromkeys(m["category"] for m in modules))

    # Build track selector buttons
    track_btns = []
    for idx, t in enumerate(tracks):
        active = " active" if idx == 0 else ""
        track_btns.append(
            f'<button class="track-btn{active}" data-track="{hlib.escape(t["id"])}" '
            f'data-mods="{hlib.escape(",".join(t["modules"]))}">'
            f'<div class="track-top"><span class="track-name">{hlib.escape(t["name"])}</span>'
            f'<span class="track-dur">{hlib.escape(t["duration"])}</span></div>'
            f'<div class="track-desc">{hlib.escape(t["summary"])}</div>'
            f'</button>'
        )

    # Build category pills
    cat_pills = []
    for idx, c in enumerate(categories):
        active = " active" if idx == 0 else ""
        cat_pills.append(
            f'<button class="cat-pill{active}" data-cat="{hlib.escape(c)}">{hlib.escape(c)}</button>'
        )

    # Build module cards
    cards_html = []
    for m in modules:
        ico_src = assets.get(m["icon"], assets["ICO_RH_AI"])
        search_blob = " ".join([
            m["title"], m["category"], m["summary"],
            " ".join(m["capabilities"]), " ".join(m["prerequisites"]),
        ]).lower()
        cards_html.append(
            f'<article class="mod-card" id="card-{hlib.escape(m["id"])}" '
            f'data-id="{hlib.escape(m["id"])}" data-cat="{hlib.escape(m["category"])}" '
            f'data-search="{hlib.escape(search_blob)}" '
            f'data-storage="{hlib.escape(m["storageKey"])}" data-total="{int(m["totalSteps"])}">'
            f'<div class="mod-num">{hlib.escape(m["code"])}</div>'
            f'<div><div class="mod-code">{hlib.escape(m["category"])}</div>'
            f'<h3 class="mod-title"><a href="{hlib.escape(m["href"])}">{hlib.escape(m["title"])}</a></h3></div>'
            f'<div class="mod-ico"><img src="{ico_src}" alt=""></div>'
            f'<p class="mod-sum">{hlib.escape(m["summary"])}</p>'
            f'<div class="mod-foot"><span class="mod-meta">{hlib.escape(m["duration"])}</span>'
            f'<div class="mod-bar"><div class="mod-fill" data-fill="{hlib.escape(m["id"])}"></div></div>'
            f'<span class="mod-pct" data-pct="{hlib.escape(m["id"])}">0/{int(m["totalSteps"])} done</span>'
            f'<span class="mod-open" aria-hidden="true">Open tutorial →</span></div>'
            f'</article>'
        )

    console_links = " · ".join(
        f'<a href="{hlib.escape(url)}">{hlib.escape(label)}</a>'
        for module in modules for label, url in module.get("consoleLinks", {}).items()
    )
    console_drawer = poc_theme.fold_note("Open cluster resources", console_links)
    rhoai36_drawer = poc_theme.fold_note(
        "What's New in Red Hat OpenShift AI 3.6 GA (Platform & Module Highlights)",
        """<ul>
          <li><strong>Platform (Module 00 / G0):</strong> <code>DataScienceCluster</code> v3 API (<code>aiHub</code>, <code>dashboard.standard</code> / <code>maasPortal</code>, <code>data.featureStore</code> / <code>dataRegistry</code>; retired <code>trainingoperator</code>, <code>llamastackoperator</code>, <code>kserve.wva</code>), <code>rhai-cli</code> pre-upgrade lint, automatic operand <code>NetworkPolicy</code> (CIS 5.3.2), Central TLS Profile, and RHCL <code>1.5.1+</code> requirement.</li>
          <li><strong>MaaS &amp; External Models (Modules 01 / 08):</strong> External model egress <strong>GA</strong>, <strong>Praxis ExtProc</strong>, Loki-based showback <strong>GA</strong>, MaaS Guardrails <strong>GA</strong> (<code>AIGuardrail</code>), Dashboard external-model CRUD (TP), non-default tenant external models (TP), MaaS Portal (TP), Embedding models (TP), Inference Priority (TP), and Bulk API Key Revocation.</li>
          <li><strong>Serving &amp; GPU (Module 02):</strong> 11 built-in <code>ClusterServingRuntime</code>s (<code>v3-6-0-csr-kserve-*</code>), shared RWX <code>LocalModelNamespaceCache.spec.pvcRef</code> (GA), KEDA autoscaling replacing removed WVA, llm-d 1.0 (Hierarchical KV Tiering, InfiniBand P/D Disaggregation, OpenAI Batch API <code>/v1/batches</code>, Tool-Calling Observability, KServe Audit Logs), Kueue Cluster Queue Utilization (GA), and DRA MIG (TP).</li>
          <li><strong>MCP &amp; Agents (Modules 03 / 04):</strong> MCP Lifecycle Operator <strong>GA</strong>, Feast MCP Server <strong>GA</strong>, Gen AI Studio <strong>GA</strong>, AutoRAG <strong>GA</strong> (OCR &amp; audio), <strong>FMS Guardrails removed</strong> (NeMo Guardrails sole runtime + built-in offline CPU profiles), Red Hat OpenShell (TP), and callable Playground agents via Agent Sandbox (DP).</li>
          <li><strong>MLflow, EvalHub &amp; Workbenches (Modules 05 / 06 / 07):</strong> MLflow <code>3.17.0</code> + dedicated <em>Agent observability</em> nav + streaming/workspace-isolated artifacts + Skill Registry (TP); EvalHub LightEval &amp; AISI Inspect AI (GA) + HF Hub/Git data + Python-native TrustyAI (PostgreSQL) + <code>spec.mlflow.tls.caBundle</code> replacing removed <code>MLFLOW_INSECURE_SKIP_VERIFY</code>; minimal multi-arch workbenches (<code>Jupyter CPU universal</code>, <code>Code Server CPU</code>), GitHub Copilot in <code>code-server</code> (GA), Connection Verification (GA), and Workbenches 2.0 (DP).</li>
        </ul>""",
        kind="info",
        hint="RHOAI 3.6 GA summary",
    )

    plugin_snippet = """# 1. Copy the template and edit module.json and content.md
cp -r guide/templates/module guide/modules/11-my-topic

# 2. Build it with the hub, then run every check
make build
make check

# The hub card, menu entry and progress bar come from module.json.
# To place the module on the map, add one line to _MAP_NODES in guide/hub/build.py."""

    plugin_drawer = poc_theme.fold_code(
        "Add a module",
        plugin_snippet,
        lang_hint="Shell",
    )

    base = reg["platformBaseline"]
    tile = poc_theme.data_uri("illustrations/red-hat-ai.webp", "image/webp")
    photo = poc_theme.data_uri("illustrations/colleagues.webp", "image/webp")
    hub_js = f"""
(function(){{
  var REG = {json.dumps(reg)};
  var root = document.documentElement;
  var savedTheme = localStorage.getItem('rh_ai_poc_theme');
  if (savedTheme === 'dark') root.setAttribute('data-theme', 'dark');
  var tBtn = document.getElementById('themeBtn');
  function syncThemeBtn(){{
    tBtn.textContent = root.getAttribute('data-theme') === 'dark' ? '☀ Light' : '☾ Dark';
  }}
  syncThemeBtn();
  tBtn.addEventListener('click', function(){{
    var dark = root.getAttribute('data-theme') === 'dark';
    if (dark) {{ root.removeAttribute('data-theme'); localStorage.setItem('rh_ai_poc_theme', 'light'); }}
    else {{ root.setAttribute('data-theme', 'dark'); localStorage.setItem('rh_ai_poc_theme', 'dark'); }}
    syncThemeBtn();
  }});

  // Copy buttons for collapsed drawers
  document.querySelectorAll('.copy-btn').forEach(function(btn){{
    btn.addEventListener('click', function(e){{
      e.preventDefault(); e.stopPropagation();
      var fold = btn.closest('details.fold');
      var codeEl = fold ? fold.querySelector('pre code') : null;
      if (!codeEl) return;
      navigator.clipboard.writeText(codeEl.textContent).then(function(){{
        var orig = btn.textContent;
        btn.textContent = 'Copied ✓';
        btn.classList.add('copied');
        setTimeout(function(){{ btn.textContent = orig; btn.classList.remove('copied'); }}, 1600);
      }});
    }});
  }});

  // Interactive Architecture Inspector + click to scroll/highlight card
  document.querySelectorAll('.arch-card').forEach(function(card){{
    var insp = card.querySelector('.arch-inspector');
    var nodes = card.querySelectorAll('.arch-node');
    if (!insp || !nodes.length) return;
    nodes.forEach(function(n){{
      function show(){{
        nodes.forEach(function(o){{ o.classList.remove('selected'); }});
        n.classList.add('selected');
        var d = insp.querySelector('.ai-d');
        var t = insp.querySelector('.ai-t');
        var s = insp.querySelector('.ai-s');
        var txt = n.getAttribute('data-tip') || '';
        var parts = txt.split(' — ');
        if (t && parts.length > 1) {{
          t.textContent = parts[0];
          if (s) s.textContent = n.getAttribute('data-mod') || '';
          if (d) d.textContent = parts.slice(1).join(' — ');
        }} else if (d) {{
          d.textContent = txt;
        }}
      }}
      n.addEventListener('mouseenter', show);
      n.addEventListener('click', function(){{
        show();
        var mid = n.getAttribute('data-mod');
        if (mid && mid !== 'pluggable') {{
          var target = document.getElementById('card-' + mid);
          if (target) {{
            target.scrollIntoView({{behavior: 'smooth', block: 'center'}});
            target.classList.add('found');
            setTimeout(function(){{ target.classList.remove('found'); }}, 1600);
          }}
        }}
      }});
    }});
  }});

  // Aggregate live cross-module checklist progress from localStorage
  function refreshProgress(){{
    var grandDone = 0, grandTotal = 0;
    document.querySelectorAll('.mod-card').forEach(function(card){{
      var id = card.getAttribute('data-id');
      var key = card.getAttribute('data-storage');
      var total = parseInt(card.getAttribute('data-total') || '0', 10);
      var done = 0;
      try {{
        var raw = localStorage.getItem(key);
        if (raw) {{
          var obj = JSON.parse(raw);
          if (Array.isArray(obj)) done = obj.length;
          else if (obj && typeof obj === 'object') {{
            if (typeof obj.done === 'number') {{ done = obj.done; if (obj.total) total = obj.total; }}
            else if (obj.done && typeof obj.done === 'object') done = Object.values(obj.done).filter(Boolean).length;
            else done = Object.values(obj).filter(Boolean).length;
          }}
        }}
      }} catch(e) {{}}
      if (done > total) done = total;
      grandDone += done;
      grandTotal += total;
      var pct = total ? Math.round((done / total) * 100) : 0;
      var fill = card.querySelector('[data-fill="' + id + '"]');
      var lbl = card.querySelector('[data-pct="' + id + '"]');
      if (fill) fill.style.width = pct + '%';
      if (lbl) lbl.textContent = done + '/' + total + ' done';
    }});
    var gpct = grandTotal ? Math.round((grandDone / grandTotal) * 100) : 0;
    var kVal = document.getElementById('hubKpiVal');
    if (kVal) kVal.textContent = gpct + '%';
    var bar = document.getElementById('hubBar');
    if (bar) bar.style.width = gpct + '%';
  }}
  refreshProgress();
  window.addEventListener('storage', refreshProgress);

  // Track Selector + Category Filter + Search
  var activeTrack = 'all';
  var activeTrackMods = null;
  var activeCat = 'All';
  var searchEl = document.getElementById('hubSearch');
  var orderBar = document.getElementById('trackOrderBar');

  function applyFilters(){{
    var q = (searchEl.value || '').trim().toLowerCase();
    document.querySelectorAll('.mod-card').forEach(function(card){{
      var id = card.getAttribute('data-id');
      var cat = card.getAttribute('data-cat');
      var blob = card.getAttribute('data-search') || '';
      var matchCat = (activeCat === 'All' || cat === activeCat);
      var matchQ = (!q || blob.indexOf(q) !== -1);
      card.classList.toggle('hidden', !(matchCat && matchQ));
      var inTrack = (!activeTrackMods || activeTrackMods.indexOf(id) !== -1);
      card.classList.toggle('dimmed', !inTrack);
    }});
    if (activeTrack !== 'all' && activeTrackMods) {{
      var byId = {{}};
      REG.modules.forEach(function(m){{ byId[m.id] = m; }});
      var chips = activeTrackMods.map(function(id, i){{
        var m = byId[id];
        if (!m) return '';
        return '<a class="track-step-chip" href="' + m.href + '"><strong>' + (i + 1) + '.</strong> ' + m.shortTitle + '</a>';
      }}).join(' <span>→</span> ');
      orderBar.innerHTML = '<strong style="color:var(--red-deep);font-family:var(--font-display)">Recommended Sequence:</strong> ' + chips;
      orderBar.classList.add('show');
    }} else {{
      orderBar.classList.remove('show');
    }}
  }}

  document.querySelectorAll('.track-btn').forEach(function(btn){{
    btn.addEventListener('click', function(){{
      document.querySelectorAll('.track-btn').forEach(function(b){{ b.classList.remove('active'); }});
      btn.classList.add('active');
      activeTrack = btn.getAttribute('data-track');
      var raw = btn.getAttribute('data-mods') || '';
      activeTrackMods = activeTrack === 'all' ? null : raw.split(',');
      applyFilters();
    }});
  }});

  document.querySelectorAll('.cat-pill').forEach(function(pill){{
    pill.addEventListener('click', function(){{
      document.querySelectorAll('.cat-pill').forEach(function(p){{ p.classList.remove('active'); }});
      pill.classList.add('active');
      activeCat = pill.getAttribute('data-cat');
      applyFilters();
    }});
  }});

  searchEl.addEventListener('input', applyFilters);
}})();
"""

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{hlib.escape(reg["title"])}</title>
<style>
{poc_theme.SHARED_CSS}
{HUB_EXTRA_CSS}
</style>
</head>
<body class="hub-body">
<header class="topbar">
  <div class="tb-left">
    <img class="tb-logo on-light" src="{assets["RH_LOGO_BLACK"]}" alt="Red Hat">
    <img class="tb-logo on-dark" src="{assets["RH_LOGO_WHITE"]}" alt="Red Hat">
    <span class="tb-sep"></span>
    <span class="tb-title">OpenShift AI tutorials</span>
  </div>
  <div class="tb-right">
    <span class="chip dark">RHOAI {hlib.escape(base["rhoai"])}</span>
    <button class="tb-btn" id="themeBtn" type="button">☾ Dark</button>
  </div>
</header>

<div class="hub-shell">
  <header class="hub-hero">
    <div>
      <div class="hub-lock rise"><img src="{tile}" alt=""><i></i><b>Red Hat AI</b></div>
      <h1 class="rise" style="--i:1">{hlib.escape(reg["title"])}</h1>
      <p class="hub-sub rise" style="--i:2">{hlib.escape(reg["subtitle"])}</p>
      <div class="hub-progress rise" style="--i:3"><span>Your progress</span><span class="hub-pbar"><i id="hubBar"></i></span><strong id="hubKpiVal">0%</strong></div>
    </div>
    <img class="hub-photo on-light" src="{photo}" alt="Two Red Hat colleagues with laptops">
    <img class="hub-photo hub-tile on-dark" src="{tile}" alt="">
  </header>

  <section id="modules">
    <div class="sec-head">
      <div class="sec-title-box">
        <div class="sec-ico"><img class="rh-ico s24" src="{assets["ICO_STD_CONTROL_PANEL"]}" alt=""></div>
        <div>
          <h2>Choose a track or module</h2>
        </div>
      </div>
    </div>

    <div class="track-bar">{"".join(track_btns)}</div>
    <div class="track-order" id="trackOrderBar"></div>

    <div class="ctrl-row">
      <div class="cat-pills">{"".join(cat_pills)}</div>
      <input class="hub-search" id="hubSearch" type="search" placeholder="Search modules…">
    </div>

    <div class="mod-grid">{"".join(cards_html)}</div>
  </section>

  <section id="architecture">
    <h2>Platform architecture</h2>
    {build_e2e_svg()}
  </section>

  <section id="validation">
    <h2>Quick links &amp; notes</h2>
    <p class="lede">Start MLflow before EvalHub. On RHOAI 3.6, use RHCL 1.5.1+ and DSC v3. <a href="guides/agent-management-runbook.html#playground-mcp">Playground tools</a> · <a href="guides/agent-management-runbook.html#mortgage-3730">Mortgage #3730</a></p>
    {rhoai36_drawer}
    {console_drawer}
    {plugin_drawer}
  </section>
</div>

<footer class="rh-footer">
  <div class="rh-footer-inner">
    <div class="rh-footer-brand">
      <img class="tb-logo" src="{assets["RH_LOGO_WHITE"]}" alt="Red Hat">
      <p class="fmeta">Red Hat AI · Enterprise PoC Super Guide (RHOAI {hlib.escape(base["rhoai"])} / OCP {hlib.escape(base["ocp"])})</p>
    </div>
    <p class="rh-footer-legal">Red Hat is the world’s leading provider of enterprise open source solutions, using a community-powered approach to deliver high-performing Linux, cloud, container, and Kubernetes technologies. Trusted by more than 90% of Fortune 500 companies.</p>
  </div>
</footer>
<script>
{hub_js}
</script>
</body>
</html>
"""
    out = poc_theme.SITE_DIR / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html_doc, encoding="utf-8")
    res = poc_theme.verify_html(out)
    print(json.dumps(res, indent=2))
    if res.get("status") != "PASS":
        sys.exit(1)
    return out


if __name__ == "__main__":
    build_hub()
