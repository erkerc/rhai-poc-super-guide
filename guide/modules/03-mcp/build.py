#!/usr/bin/env python3
"""Build module 03: MCP management.

The page shows the manifests in guide/manifests, so the page and the files cannot differ.
"""
from __future__ import annotations

import html as hlib
import json
import re
import sys
from pathlib import Path

GUIDE_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(GUIDE_DIR / "theme"))

import poc_theme as pt  # noqa: E402

OUT_HTML = pt.SITE_DIR / "guides/mcp-management-runbook.html"


def step_section(
    *,
    sid: str,
    step_num: str,
    kicker: str,
    title: str,
    lede: str,
    icon_placeholder: str,
    body_html: str,
    track_step: bool = True,
) -> str:
    data_attr = f' data-step="{sid}"' if track_step else ""
    check_html = (
        '<label class="check-pill"><input type="checkbox"><span>Done</span></label>'
        if track_step
        else ""
    )
    return f"""
<section id="{sid}"{data_attr}>
  <div class="sec-head">
    <div class="sec-title-box">
      <div class="sec-ico"><img class="rh-ico s24" src="{icon_placeholder}" alt=""></div>
      <div>
        <div class="sec-kicker">{hlib.escape(kicker)}</div>
        <h2>{hlib.escape(step_num + ' · ' + title if step_num else title)}</h2>
      </div>
    </div>
    {check_html}
  </div>
  <p class="lede">{lede}</p>
  {body_html}
</section>
"""


def phase_band(kicker: str, title: str, duration: str) -> str:
    return (
        f'<div class="phase-band">'
        f'<div><div class="pk">{hlib.escape(kicker)}</div>'
        f'<div class="pt">{hlib.escape(title)}</div></div>'
        f'<span class="pd">{hlib.escape(duration)}</span>'
        f'</div>'
    )


def build_diagram_1_architecture() -> str:
    """Diagram 1: End-to-End MCP Architecture (viewBox 0 0 920 350)."""
    svg = """<svg viewBox="0 0 920 350" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="End-to-End OpenShift AI 3.6 MCP Architecture">
  <defs>
    <marker id="arr1" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#4d4d4f"/>
    </marker>
    <marker id="arr1-red" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#ee0000"/>
    </marker>
    <marker id="arr1-blue" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#0066cc"/>
    </marker>
  </defs>

  <!-- Zone backgrounds -->
  <rect x="10" y="12" width="166" height="326" rx="8" fill="#f7f7f7" stroke="#d5d5d5" stroke-width="1"/>
  <text x="22" y="31" font-family="Red Hat Display, sans-serif" font-size="10" font-weight="700" fill="#4d4d4f">1. CLIENTS &amp; AGENTS</text>

  <rect x="196" y="12" width="256" height="326" rx="8" fill="#fff5f5" stroke="#ee0000" stroke-width="1.3" stroke-dasharray="5 3"/>
  <text x="208" y="31" font-family="Red Hat Display, sans-serif" font-size="10" font-weight="700" fill="#a60000">2. MCP GATEWAY (RHCL 1.5.1+)</text>

  <rect x="472" y="12" width="204" height="326" rx="8" fill="#f2f7fc" stroke="#0066cc" stroke-width="1.2"/>
  <text x="484" y="31" font-family="Red Hat Display, sans-serif" font-size="10" font-weight="700" fill="#0066cc">3. FEDERATION LAYER</text>

  <rect x="696" y="12" width="214" height="326" rx="8" fill="#f4f9f3" stroke="#3e8635" stroke-width="1.2"/>
  <text x="708" y="31" font-family="Red Hat Display, sans-serif" font-size="10" font-weight="700" fill="#2e6b24">4. OpenShift AI 3.6 CATALOG &amp; RUNTIME</text>

  <!-- Column 1 Nodes -->
  <g class="arch-node" data-title="Gen AI Playground &amp; Agents" data-sub="OpenShift AI 3.6 · Agentic Starter Kits" data-tip="Calls the single /mcp gateway URL with OAuth 2.0 Bearer tokens. Requires a tool-calling ServingRuntime (--enable-auto-tool-choice, --tool-call-parser).">
    <rect x="22" y="46" width="142" height="72" rx="6" fill="#ffffff" stroke="#4d4d4f" stroke-width="1.3"/>
    <text x="93" y="74" text-anchor="middle" font-family="Red Hat Display, sans-serif" font-size="12" font-weight="700" fill="#151515">AI Agents &amp;</text>
    <text x="93" y="90" text-anchor="middle" font-family="Red Hat Display, sans-serif" font-size="12" font-weight="700" fill="#151515">Gen AI Playground</text>
    <text x="93" y="108" text-anchor="middle" font-family="Red Hat Mono, monospace" font-size="9.5" fill="#4d4d4f">Single /mcp URL</text>
  </g>

  <g class="arch-node" data-title="MCP Inspector &amp; curl" data-sub="Protocol Verification" data-tip="Tests OAuth discovery (/.well-known/oauth-protected-resource), MCP initialize handshakes, session IDs, virtual server headers, and tool-level denials.">
    <rect x="22" y="138" width="142" height="72" rx="6" fill="#ffffff" stroke="#4d4d4f" stroke-width="1.3"/>
    <text x="93" y="166" text-anchor="middle" font-family="Red Hat Display, sans-serif" font-size="12" font-weight="700" fill="#151515">MCP Inspector</text>
    <text x="93" y="182" text-anchor="middle" font-family="Red Hat Display, sans-serif" font-size="12" font-weight="700" fill="#151515">&amp; curl Clients</text>
    <text x="93" y="200" text-anchor="middle" font-family="Red Hat Mono, monospace" font-size="9.5" fill="#4d4d4f">JSON-RPC 2.0 / SSE</text>
  </g>

  <g class="arch-node" data-title="NeMo Guardrails Integration" data-sub="TrustyAI Operator · mcpGateway" data-tip="When a NemoGuardrails CR sets spec.mcpGateway, TrustyAI discovers MCPGatewayExtension and auto-provisions an mcp-sse-strip EnvoyFilter for SSE-to-JSON conversion.">
    <rect x="22" y="232" width="142" height="86" rx="6" fill="#ffffff" stroke="#8a8d90" stroke-width="1.2" stroke-dasharray="4 3"/>
    <text x="93" y="260" text-anchor="middle" font-family="Red Hat Display, sans-serif" font-size="11.5" font-weight="700" fill="#151515">NeMo Guardrails</text>
    <text x="93" y="276" text-anchor="middle" font-family="Red Hat Display, sans-serif" font-size="11.5" font-weight="700" fill="#151515">&amp; Starter Kits</text>
    <text x="93" y="294" text-anchor="middle" font-family="Red Hat Mono, monospace" font-size="9" fill="#4d4d4f">mcp-sse-strip filter</text>
  </g>

  <!-- Column 2 Nodes (MCP Gateway) -->
  <g class="arch-node" data-title="Public Listener: mcp (AuthPolicy)" data-sub="Gateway: mcp-gateway · port 8001/443" data-tip="Handles public client traffic. Carries the authentication-only AuthPolicy (Keycloak JWT + /.well-known bypass) and optional Authorino OPA wristband signing x-mcp-authorized.">
    <rect x="210" y="46" width="228" height="62" rx="6" fill="#151515" stroke="#ee0000" stroke-width="1.5"/>
    <text x="324" y="70" text-anchor="middle" font-family="Red Hat Display, sans-serif" font-size="12" font-weight="700" fill="#ffffff">Public Listener (mcp) + AuthN</text>
    <text x="324" y="88" text-anchor="middle" font-family="Red Hat Mono, monospace" font-size="9.5" fill="#f56e6e">JWT AuthPolicy · /.well-known · Wristband</text>
  </g>

  <g class="arch-node" data-title="MCP Gateway Broker &amp; ext_proc Router" data-sub="MCPGatewayExtension · ns: mcp-system" data-tip="Router (Envoy ext_proc) parses JSON-RPC and sets x-mcp-method, x-mcp-servername, x-mcp-toolname, mcp-session-id. Broker serves /mcp, federates tools, and runs discovery controller.">
    <rect x="210" y="124" width="228" height="68" rx="6" fill="#ffffff" stroke="#ee0000" stroke-width="1.5"/>
    <text x="324" y="150" text-anchor="middle" font-family="Red Hat Display, sans-serif" font-size="12" font-weight="700" fill="#151515">Router (ext_proc) + Broker</text>
    <text x="324" y="167" text-anchor="middle" font-family="Red Hat Mono, monospace" font-size="9.5" fill="#4d4d4f">MCPGatewayExtension · Discovery Ctrl</text>
    <text x="324" y="182" text-anchor="middle" font-family="Red Hat Mono, monospace" font-size="9" fill="#a60000">Injects x-mcp-* headers</text>
  </g>

  <g class="arch-node" data-title="Internal Listener: mcps (Tool AuthZ)" data-sub="Gateway: mcp-gateway · port 8080" data-tip="Internal routing listener for tools/call. Enforces CEL/OPA tool-level AuthPolicy matching x-mcp-toolname against Keycloak resource_access[namespace/name].roles.">
    <rect x="210" y="208" width="228" height="54" rx="6" fill="#ffffff" stroke="#a60000" stroke-width="1.4"/>
    <text x="324" y="231" text-anchor="middle" font-family="Red Hat Display, sans-serif" font-size="11.5" font-weight="700" fill="#151515">Internal Listener (mcps) + AuthZ</text>
    <text x="324" y="248" text-anchor="middle" font-family="Red Hat Mono, monospace" font-size="9.5" fill="#a60000">CEL / OPA Tool &amp; Prompt Access Control</text>
  </g>

  <g class="arch-node" data-title="Audit Trail &amp; OpenTelemetry" data-sub="Istio Telemetry CR · OTLP Exporter" data-tip="AuthPolicies inject x-auth-identity; Istio MeshConfig envoyFileAccessLog logs JSON audit events; mcp-gateway exports OTel mcp-router.* traces to OpenTelemetryCollector.">
    <rect x="210" y="276" width="228" height="48" rx="6" fill="#262626" stroke="#4d4d4f" stroke-width="1.2"/>
    <text x="324" y="297" text-anchor="middle" font-family="Red Hat Display, sans-serif" font-size="11.5" font-weight="700" fill="#ffffff">Audit Trail &amp; OTel Traces</text>
    <text x="324" y="313" text-anchor="middle" font-family="Red Hat Mono, monospace" font-size="9" fill="#c7c7c7">x-auth-identity · Istio JSON · OTLP</text>
  </g>

  <!-- Column 3 Nodes (Federation & Virtual) -->
  <g class="arch-node" data-title="MCPVirtualServer" data-sub="mcp.kuadrant.io/v1" data-tip="Curates prefixed tool and prompt subsets selected via X-Mcp-Virtualserver: ns/name. Filters discovery (tools/list) only — composes with x-mcp-authorized, never replaces AuthPolicy.">
    <rect x="486" y="48" width="176" height="72" rx="6" fill="#ffffff" stroke="#0066cc" stroke-width="1.4"/>
    <text x="574" y="75" text-anchor="middle" font-family="Red Hat Display, sans-serif" font-size="12" font-weight="700" fill="#151515">MCPVirtualServer</text>
    <text x="574" y="92" text-anchor="middle" font-family="Red Hat Mono, monospace" font-size="9.5" fill="#0066cc">X-Mcp-Virtualserver</text>
    <text x="574" y="108" text-anchor="middle" font-family="Red Hat Mono, monospace" font-size="9" fill="#4d4d4f">Discovery Filter Only</text>
  </g>

  <g class="arch-node" data-title="MCPServerRegistration + HTTPRoute" data-sub="mcp.kuadrant.io/v1 · short: mcpsr" data-tip="Binds a backend HTTPRoute with an immutable tool prefix (lowercase/digits/underscore) and optional credentialRef Secret labeled mcp.kuadrant.io/secret: true.">
    <rect x="486" y="138" width="176" height="82" rx="6" fill="#ffffff" stroke="#0066cc" stroke-width="1.4"/>
    <text x="574" y="165" text-anchor="middle" font-family="Red Hat Display, sans-serif" font-size="11.5" font-weight="700" fill="#151515">MCPServerRegistration</text>
    <text x="574" y="182" text-anchor="middle" font-family="Red Hat Mono, monospace" font-size="9.5" fill="#0066cc">+ HTTPRoute + Secret</text>
    <text x="574" y="199" text-anchor="middle" font-family="Red Hat Mono, monospace" font-size="9" fill="#4d4d4f">Immutable Prefix · Tools</text>
  </g>

  <g class="arch-node" data-title="External SaaS MCP Egress" data-sub="ServiceEntry + DestinationRule" data-tip="External servers (e.g., GitHub Copilot MCP) add Istio ServiceEntry, TLS DestinationRule, and a URLRewrite HTTPRoute targeting kind: Hostname (networking.istio.io).">
    <rect x="486" y="240" width="176" height="78" rx="6" fill="#ffffff" stroke="#0097a7" stroke-width="1.3" stroke-dasharray="4 3"/>
    <text x="574" y="266" text-anchor="middle" font-family="Red Hat Display, sans-serif" font-size="11.5" font-weight="700" fill="#151515">External MCP Egress</text>
    <text x="574" y="283" text-anchor="middle" font-family="Red Hat Mono, monospace" font-size="9" fill="#0097a7">ServiceEntry + TLS DR</text>
    <text x="574" y="299" text-anchor="middle" font-family="Red Hat Mono, monospace" font-size="9" fill="#4d4d4f">URLRewrite · Hostname</text>
  </g>

  <!-- Column 4 Nodes (OpenShift AI 3.6 Catalog & Runtime) -->
  <g class="arch-node" data-title="AI Hub MCP Catalog" data-sub="OdhDashboardConfig · mcpCatalog: true" data-tip="Dashboard page backed by model-metadata-collection. Lists Red Hat, Partner, and Community servers; Deploy button requires MCP Lifecycle Operator.">
    <rect x="710" y="48" width="186" height="72" rx="6" fill="#ffffff" stroke="#3e8635" stroke-width="1.4"/>
    <text x="803" y="75" text-anchor="middle" font-family="Red Hat Display, sans-serif" font-size="12" font-weight="700" fill="#151515">AI Hub MCP Catalog</text>
    <text x="803" y="92" text-anchor="middle" font-family="Red Hat Mono, monospace" font-size="9.5" fill="#2e6b24">mcpCatalog: true</text>
    <text x="803" y="108" text-anchor="middle" font-family="Red Hat Mono, monospace" font-size="9" fill="#4d4d4f">model-metadata-collection</text>
  </g>

  <g class="arch-node" data-title="MCP Lifecycle Operator (MCPLO)" data-sub="DSC: mcplifecycleoperator · OCP 4.22+" data-tip="OpenShift AI 3.6 cluster controller (defaults to Removed). Reconciles MCPServer CRs into Deployments, Services (SessionAffinity: ClientIP default), and NetworkPolicies. Zero built-in authz.">
    <rect x="710" y="138" width="186" height="82" rx="6" fill="#ffffff" stroke="#3e8635" stroke-width="1.4"/>
    <text x="803" y="164" text-anchor="middle" font-family="Red Hat Display, sans-serif" font-size="11.5" font-weight="700" fill="#151515">MCP Lifecycle Operator</text>
    <text x="803" y="181" text-anchor="middle" font-family="Red Hat Mono, monospace" font-size="9.5" fill="#2e6b24">mcplifecycleoperator</text>
    <text x="803" y="198" text-anchor="middle" font-family="Red Hat Mono, monospace" font-size="9" fill="#4d4d4f">Reconciles MCPServer CR</text>
  </g>

  <g class="arch-node" data-title="MCPServer Workloads" data-sub="MCPServer v1beta1 · User Namespaces" data-tip="Native OpenShift Deployment + Service + NetworkPolicy. Set spec.mcp.stateless: true only for stateless servers before scaling replicas; register via HTTPRoute for governance.">
    <rect x="710" y="240" width="186" height="78" rx="6" fill="#ffffff" stroke="#2e6b24" stroke-width="1.4"/>
    <text x="803" y="266" text-anchor="middle" font-family="Red Hat Display, sans-serif" font-size="12" font-weight="700" fill="#151515">MCPServer Workloads</text>
    <text x="803" y="283" text-anchor="middle" font-family="Red Hat Mono, monospace" font-size="9.5" fill="#2e6b24">Deployment · Service</text>
    <text x="803" y="299" text-anchor="middle" font-family="Red Hat Mono, monospace" font-size="9" fill="#4d4d4f">Cluster-Internal /mcp</text>
  </g>

  <!-- Edges -->
  <path d="M 164 80 L 208 77" stroke="#ee0000" stroke-width="1.8" fill="none" marker-end="url(#arr1-red)"/>
  <path d="M 164 174 L 186 174 L 186 88 L 208 88" stroke="#4d4d4f" stroke-width="1.4" fill="none" marker-end="url(#arr1)"/>
  <path d="M 164 275 L 188 275 L 188 164 L 208 164" stroke="#4d4d4f" stroke-width="1.3" stroke-dasharray="4 3" fill="none" marker-end="url(#arr1)"/>

  <!-- Internal Gateway flow -->
  <path d="M 324 108 L 324 122" stroke="#ee0000" stroke-width="1.6" fill="none" marker-end="url(#arr1-red)"/>
  <path d="M 324 192 L 324 206" stroke="#ee0000" stroke-width="1.6" fill="none" marker-end="url(#arr1-red)"/>
  <path d="M 324 262 L 324 274" stroke="#4d4d4f" stroke-width="1.4" stroke-dasharray="3 2" fill="none" marker-end="url(#arr1)"/>

  <!-- Gateway to Federation -->
  <path d="M 438 148 L 460 148 L 460 84 L 484 84" stroke="#0066cc" stroke-width="1.5" fill="none" marker-end="url(#arr1-blue)"/>
  <path d="M 438 232 L 462 232 L 462 179 L 484 179" stroke="#0066cc" stroke-width="1.6" fill="none" marker-end="url(#arr1-blue)"/>
  <path d="M 574 220 L 574 238" stroke="#0097a7" stroke-width="1.4" stroke-dasharray="4 3" fill="none" marker-end="url(#arr1)"/>

  <!-- Federation to Workloads (optional governance link) -->
  <path d="M 662 184 L 682 184 L 682 279 L 708 279" stroke="#2e6b24" stroke-width="1.6" fill="none" marker-end="url(#arr1)"/>

  <!-- Catalog -> Operator -> Workloads -->
  <path d="M 803 120 L 803 136" stroke="#3e8635" stroke-width="1.6" fill="none" marker-end="url(#arr1)"/>
  <path d="M 803 220 L 803 238" stroke="#3e8635" stroke-width="1.6" fill="none" marker-end="url(#arr1)"/>
</svg>"""
    return pt.arch_diagram(
        "Diagram 1 · End-to-End MCP Architecture (OpenShift AI 3.6 + RHCL 1.5.1+)",
        svg,
        "End-to-End MCP Architecture",
        "Two Independent Tracks",
        "The MCP Lifecycle Operator deploys workloads while RHCL's MCP Gateway governs access. Hover or click any component to inspect CRDs, namespaces, and traps.",
    )


def build_diagram_2_governance_flow() -> str:
    """Diagram 2: Request & Governance Flow (viewBox 0 0 920 330)."""
    svg = """<svg viewBox="0 0 920 330" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="MCP Gateway Request, Governance, Prefix Routing, and Audit Flow">
  <defs>
    <marker id="arr2" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#4d4d4f"/>
    </marker>
    <marker id="arr2-red" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#ee0000"/>
    </marker>
    <marker id="arr2-ok" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#3e8635"/>
    </marker>
  </defs>

  <!-- Lane titles -->
  <text x="16" y="24" font-family="Red Hat Display, sans-serif" font-size="10.5" font-weight="700" fill="#a60000">SYNCHRONOUS TOOLS/CALL GOVERNANCE PIPELINE</text>
  <line x1="16" y1="32" x2="904" y2="32" stroke="#d5d5d5" stroke-width="1"/>

  <!-- Top Row: 5 stages, evenly spaced across 920px -->
  <!-- Box 1: x=16, w=148 -->
  <g class="arch-node" data-title="1. JWT Authentication (mcp Listener)" data-sub="kuadrant.io/v1 AuthPolicy · sectionName: mcp" data-tip="Authorino validates the Keycloak Bearer JWT against issuerUrl. Excludes /.well-known so OAuth discovery succeeds without a token; returns 401 + WWW-Authenticate on missing/invalid tokens. Injects verified x-auth-identity.">
    <rect x="16" y="48" width="152" height="90" rx="6" fill="#151515" stroke="#ee0000" stroke-width="1.6"/>
    <text x="92" y="72" text-anchor="middle" font-family="Red Hat Mono, monospace" font-size="9.5" font-weight="700" fill="#f56e6e">STEP 1 · AUTHN</text>
    <text x="92" y="92" text-anchor="middle" font-family="Red Hat Display, sans-serif" font-size="12" font-weight="700" fill="#ffffff">JWT Verify</text>
    <text x="92" y="109" text-anchor="middle" font-family="Red Hat Display, sans-serif" font-size="11" fill="#d5d5d5">mcp Listener</text>
    <text x="92" y="126" text-anchor="middle" font-family="Red Hat Mono, monospace" font-size="9" fill="#f56e6e">/.well-known bypass</text>
  </g>

  <!-- Box 2: x=198, w=156 -->
  <g class="arch-node" data-title="2. ext_proc Router Header Extraction" data-sub="Envoy ext_proc · JSON-RPC Parser" data-tip="Parses JSON-RPC body, validates session, matches tool prefix (e.g. poc_status -> status), and sets x-mcp-method, x-mcp-servername (ns/name), x-mcp-toolname (post-strip), and mcp-session-id.">
    <rect x="198" y="48" width="156" height="90" rx="6" fill="#ffffff" stroke="#ee0000" stroke-width="1.5"/>
    <text x="276" y="72" text-anchor="middle" font-family="Red Hat Mono, monospace" font-size="9.5" font-weight="700" fill="#a60000">STEP 2 · PARSE</text>
    <text x="276" y="92" text-anchor="middle" font-family="Red Hat Display, sans-serif" font-size="12" font-weight="700" fill="#151515">ext_proc Router</text>
    <text x="276" y="109" text-anchor="middle" font-family="Red Hat Mono, monospace" font-size="9" fill="#4d4d4f">x-mcp-servername</text>
    <text x="276" y="125" text-anchor="middle" font-family="Red Hat Mono, monospace" font-size="9" fill="#4d4d4f">x-mcp-toolname</text>
  </g>

  <!-- Box 3: x=384, w=156 -->
  <g class="arch-node" data-title="3. Tool-Level Authorization (mcps Listener)" data-sub="kuadrant.io/v1 AuthPolicy · sectionName: mcps" data-tip="Runs ONLY on the internal mcps listener! Evaluates CEL or OPA rules matching ('tool:' + x-mcp-toolname) against auth.identity.resource_access[x-mcp-servername].roles. Denies unauthorized calls with 403.">
    <rect x="384" y="48" width="156" height="90" rx="6" fill="#fff5f5" stroke="#ee0000" stroke-width="1.6"/>
    <text x="462" y="72" text-anchor="middle" font-family="Red Hat Mono, monospace" font-size="9.5" font-weight="700" fill="#ee0000">STEP 3 · AUTHZ</text>
    <text x="462" y="92" text-anchor="middle" font-family="Red Hat Display, sans-serif" font-size="12" font-weight="700" fill="#151515">CEL / OPA Policy</text>
    <text x="462" y="109" text-anchor="middle" font-family="Red Hat Display, sans-serif" font-size="11" fill="#4d4d4f">mcps Listener</text>
    <text x="462" y="126" text-anchor="middle" font-family="Red Hat Mono, monospace" font-size="9" fill="#a60000">resource_access roles</text>
  </g>

  <!-- Box 4: x=570, w=152 -->
  <g class="arch-node" data-title="4. Prefix Strip &amp; Backend Routing" data-sub="HTTPRoute · credentialRef Secret" data-tip="Strips the registration prefix, resolves target backend via HTTPRoute (or ServiceEntry/DestinationRule for SaaS), and attaches upstream credentials from Secret labeled mcp.kuadrant.io/secret: true.">
    <rect x="570" y="48" width="152" height="90" rx="6" fill="#f2f7fc" stroke="#0066cc" stroke-width="1.5"/>
    <text x="646" y="72" text-anchor="middle" font-family="Red Hat Mono, monospace" font-size="9.5" font-weight="700" fill="#0066cc">STEP 4 · ROUTE</text>
    <text x="646" y="92" text-anchor="middle" font-family="Red Hat Display, sans-serif" font-size="12" font-weight="700" fill="#151515">Prefix Routing</text>
    <text x="646" y="109" text-anchor="middle" font-family="Red Hat Mono, monospace" font-size="9" fill="#4d4d4f">Strip prefix_</text>
    <text x="646" y="125" text-anchor="middle" font-family="Red Hat Mono, monospace" font-size="9" fill="#0066cc">HTTPRoute + Secret</text>
  </g>

  <!-- Box 5: x=752, w=152 -->
  <g class="arch-node" data-title="5. Backend MCP Tool Execution" data-sub="MCPServer Pod or External SaaS" data-tip="Executes the native unprefixed tool inside the MCPServer workload (or external SaaS endpoint). Returns JSON-RPC result or SSE stream back through Envoy; 404 triggers router session cache invalidation.">
    <rect x="752" y="48" width="152" height="90" rx="6" fill="#edf7e9" stroke="#3e8635" stroke-width="1.5"/>
    <text x="828" y="72" text-anchor="middle" font-family="Red Hat Mono, monospace" font-size="9.5" font-weight="700" fill="#2e6b24">STEP 5 · EXEC</text>
    <text x="828" y="92" text-anchor="middle" font-family="Red Hat Display, sans-serif" font-size="12" font-weight="700" fill="#151515">Backend MCP</text>
    <text x="828" y="109" text-anchor="middle" font-family="Red Hat Display, sans-serif" font-size="11" fill="#4d4d4f">Tool Execution</text>
    <text x="828" y="126" text-anchor="middle" font-family="Red Hat Mono, monospace" font-size="9" fill="#2e6b24">200 JSON-RPC / SSE</text>
  </g>

  <!-- Top Row Arrows -->
  <path d="M 168 93 L 196 93" stroke="#ee0000" stroke-width="1.8" fill="none" marker-end="url(#arr2-red)"/>
  <path d="M 354 93 L 382 93" stroke="#ee0000" stroke-width="1.8" fill="none" marker-end="url(#arr2-red)"/>
  <path d="M 540 93 L 568 93" stroke="#4d4d4f" stroke-width="1.7" fill="none" marker-end="url(#arr2)"/>
  <path d="M 722 93 L 750 93" stroke="#3e8635" stroke-width="1.8" fill="none" marker-end="url(#arr2-ok)"/>

  <!-- Bottom Lane Divider -->
  <text x="16" y="184" font-family="Red Hat Display, sans-serif" font-size="10.5" font-weight="700" fill="#4d4d4f">DISCOVERY FILTERING, WRISTBAND REVOCATION &amp; COMPLIANCE AUDIT</text>
  <line x1="16" y1="192" x2="904" y2="192" stroke="#d5d5d5" stroke-width="1"/>

  <!-- Bottom Box A: Discovery & Wristband Filtering -->
  <g class="arch-node" data-title="Broker Discovery Intersection (tools/list)" data-sub="x-mcp-authorized ∩ X-Mcp-Virtualserver" data-tip="For initialize and tools/list, the router passes through to the Broker. The Broker verifies the ES256 wristband JWT (x-mcp-authorized) to hide revoked tools, then intersects with X-Mcp-Virtualserver.">
    <rect x="16" y="208" width="276" height="102" rx="6" fill="#ffffff" stroke="#0066cc" stroke-width="1.4"/>
    <text x="30" y="232" font-family="Red Hat Display, sans-serif" font-size="12" font-weight="700" fill="#151515">Discovery Filtering (tools/list)</text>
    <text x="30" y="252" font-family="Red Hat Mono, monospace" font-size="9.5" fill="#0066cc">1. Wristband JWT (x-mcp-authorized)</text>
    <text x="30" y="270" font-family="Red Hat Mono, monospace" font-size="9.5" fill="#0066cc">2. Header (X-Mcp-Virtualserver)</text>
    <text x="30" y="292" font-family="Red Hat Text, sans-serif" font-size="10.5" fill="#4d4d4f">Broker returns intersection of both lists</text>
  </g>

  <!-- Bottom Box B: Session & Cache Store -->
  <g class="arch-node" data-title="Session Cache &amp; Upstream Ping" data-sub="In-Memory Default · Optional Redis sessionStore" data-tip="Tracks mcp-session-id mapping per backend. Default in-memory storage drops sessions on broker restart; configure spec.sessionStore.secretName (CACHE_CONNECTION_STRING + secret label) for persistence.">
    <rect x="322" y="208" width="268" height="102" rx="6" fill="#ffffff" stroke="#4d4d4f" stroke-width="1.3"/>
    <text x="336" y="232" font-family="Red Hat Display, sans-serif" font-size="12" font-weight="700" fill="#151515">Session Store &amp; Health Ping</text>
    <text x="336" y="252" font-family="Red Hat Mono, monospace" font-size="9.5" fill="#4d4d4f">mcp-session-id · session-cache</text>
    <text x="336" y="270" font-family="Red Hat Mono, monospace" font-size="9.5" fill="#4d4d4f">backendPingIntervalSeconds: 60</text>
    <text x="336" y="292" font-family="Red Hat Text, sans-serif" font-size="10.5" fill="#4d4d4f">Optional Redis Secret for HA continuity</text>
  </g>

  <!-- Bottom Box C: Audit Log & OTel -->
  <g class="arch-node" data-title="Compliance Audit Log &amp; OTel Spans" data-sub="Istio Telemetry CR · OpenTelemetryCollector" data-tip="Emits structured JSON logs with mcp_user_id (x-auth-identity), mcp_server_name, mcp_tool_name, mcp_session_id, duration_ms, and OTel spans (mcp-router.tool-call, error.type).">
    <rect x="620" y="208" width="284" height="102" rx="6" fill="#151515" stroke="#ee0000" stroke-width="1.4"/>
    <text x="634" y="232" font-family="Red Hat Display, sans-serif" font-size="12" font-weight="700" fill="#ffffff">Audit Log &amp; OTel Telemetry</text>
    <text x="634" y="252" font-family="Red Hat Mono, monospace" font-size="9.5" fill="#f56e6e">mcp_user_id · mcp_tool_name</text>
    <text x="634" y="270" font-family="Red Hat Mono, monospace" font-size="9.5" fill="#c7c7c7">mcp_server_name · mcp_session_id</text>
    <text x="634" y="292" font-family="Red Hat Text, sans-serif" font-size="10.5" fill="#c7c7c7">Istio JSON Access Log + OTLP :4318</text>
  </g>

  <!-- Vertical connectors between Top and Bottom -->
  <path d="M 92 138 L 92 206" stroke="#0066cc" stroke-width="1.3" stroke-dasharray="4 3" fill="none" marker-end="url(#arr2)"/>
  <path d="M 276 138 L 276 164 L 456 164 L 456 206" stroke="#4d4d4f" stroke-width="1.3" stroke-dasharray="4 3" fill="none" marker-end="url(#arr2)"/>
  <path d="M 462 138 L 462 156 L 762 156 L 762 206" stroke="#ee0000" stroke-width="1.4" stroke-dasharray="4 3" fill="none" marker-end="url(#arr2-red)"/>
</svg>"""
    return pt.arch_diagram(
        "Diagram 2 · Request Governance, Prefix Routing & Audit Pipeline",
        svg,
        "Governed Request Lifecycle",
        "Dual-Listener Enforcement",
        "Public mcp handles JWT auth & discovery wristbands; internal mcps enforces per-tool CEL/OPA authorization before prefix stripping and Istio/OTel auditing.",
    )


def manifest(name: str) -> str:
    return (GUIDE_DIR / "manifests" / name).read_text(encoding="utf-8").rstrip()


def manifest_part(name: str, *kinds_and_names: str) -> str:
    """Show only some objects of a manifest, for example "MCPServer/poc-status"."""
    parts = []
    for doc in re.split(r"^---$", manifest(name), flags=re.M):
        kind = re.search(r"^kind: (\S+)", doc, re.M)
        title = re.search(r"^  name: (\S+)", doc, re.M)
        if kind and title and f"{kind[1]}/{title[1]}" in kinds_and_names:
            parts.append(doc.strip())
    assert len(parts) == len(kinds_and_names), (name, kinds_and_names)
    return "\n---\n".join(parts)


def build_sections() -> str:
    parts: list[str] = []

    # ── OVERVIEW & ARCHITECTURE ───────────────────────────────────────────────
    quick_map = """
<div class="map-grid">
  <a class="map-tile" href="#s1"><span class="mn">01</span><span>Enable Catalog &amp; MCPLO</span></a>
  <a class="map-tile" href="#s2"><span class="mn">02</span><span>Deploy MCPServer Workloads</span></a>
  <a class="map-tile" href="#s3"><span class="mn">03</span><span>Install MCP Gateway</span></a>
  <a class="map-tile" href="#s4"><span class="mn">04</span><span>Register In-Cluster / SaaS</span></a>
  <a class="map-tile" href="#s5"><span class="mn">05</span><span>Virtual MCP Servers</span></a>
  <a class="map-tile" href="#s6"><span class="mn">06</span><span>OAuth / JWT AuthN</span></a>
  <a class="map-tile" href="#s7"><span class="mn">07</span><span>CEL/OPA AuthZ &amp; Revoke</span></a>
  <a class="map-tile" href="#s8"><span class="mn">08</span><span>Audit Trail &amp; OTel</span></a>
  <a class="map-tile" href="#s9"><span class="mn">09</span><span>End-to-End Validation</span></a>
  <a class="map-tile" href="#guardrails"><span class="mn">10</span><span>Guardrails</span></a>
  <a class="map-tile" href="#troubleshoot"><span class="mn">TS</span><span>Troubleshooting Matrix</span></a>
</div>
"""

    components_table = """
<div class="tw">
<table>
  <thead>
    <tr><th>Component</th><th>Ships In</th><th>Primary Role</th></tr>
  </thead>
  <tbody>
    <tr><td><strong>MCP Lifecycle Operator (MCPLO)</strong></td><td>OpenShift AI 3.6 · DSC key <code>mcplifecycleoperator</code></td><td>Turns an <code>MCPServer</code> (<code>v1beta1</code>) into a Deployment, a Service, a NetworkPolicy and a gateway registration. Off by default.</td></tr>
    <tr><td><strong>AI Hub MCP Catalog</strong></td><td>OpenShift AI 3.6 Dashboard · flag <code>mcpCatalog</code></td><td>Discovery and one-click deploy UI backed by <code>model-metadata-collection</code>.</td></tr>
    <tr><td><strong>MCP Gateway</strong></td><td>Red Hat Connectivity Link 1.5.1 or later</td><td>Envoy <code>ext_proc</code> router + broker + discovery controller delivering single-URL federation, OAuth/JWT, tool-level authz, and audit trails.</td></tr>
    <tr><td>OpenShift AI MCP server</td><td>Red Hat image <code>odh-rhoai-mcp-rhel9</code></td><td>Gives agents tools for projects, models, workbenches and the model catalog.</td></tr>
  </tbody>
</table>
</div>
<div class="tw">
<table>
  <thead>
    <tr><th>Cluster Gateway</th><th>Carries</th><th>Primary CRDs / Resources</th><th>Managed By</th></tr>
  </thead>
  <tbody>
    <tr><td><strong>MCP Gateway</strong></td><td>MCP protocol traffic (agents → tool servers)</td><td><code>MCPGatewayExtension</code>, <code>MCPServerRegistration</code>, <code>MCPVirtualServer</code> (<code>mcp.kuadrant.io/v1</code>)</td><td>Cluster admin (RHCL 1.5.1+)</td></tr>
    <tr><td><code>data-science-gateway</code></td><td>HTTP/gRPC inference to KServe model endpoints</td><td>Gateway API <code>Gateway</code></td><td>OpenShift AI Operator</td></tr>
    <tr><td><code>maas-default-gateway</code></td><td>Token-governed inference through Models as a Service</td><td>Gateway API <code>Gateway</code> + <code>maas.opendatahub.io/v1alpha1</code></td><td>OpenShift AI Operator</td></tr>
  </tbody>
</table>
</div>
<div class="mini-note stop">
  <h5>When Do You Actually Need the MCP Gateway?</h5>
  Deploying a server from the catalog does <strong>not</strong> install or require the gateway, but the Lifecycle Operator gives you no rate limits, access control or policies. You <strong>must</strong> install the MCP Gateway if you need: (1) multi-server aggregation behind one endpoint, (2) per-user/per-tool access control, (3) guardrails on every tool call, or (4) one audit log for all tools. The dashboard also needs a gateway with guardrails before it deploys the MCP server for OpenShift.
</div>
"""

    prereqs_body = """
<div class="tw">
<table>
  <thead>
    <tr><th>Component</th><th>Required Floor</th><th>Critical Caution</th></tr>
  </thead>
  <tbody>
    <tr><td><strong>MCP Lifecycle Operator</strong></td><td>OpenShift 4.22 · OpenShift AI 3.6</td><td>Module 00 turns it on.</td></tr>
    <tr><td><strong>MCP gateway</strong></td><td>Connectivity Link <strong>1.5.1 or later</strong></td><td>Part of the Connectivity Link Operator. Its controller can run out of memory and restart on 3.6. Changes then take longer. Watch <code>mcp-gateway-controller</code> in <code>openshift-operators</code>.</td></tr>
    <tr><td><strong>Identity Provider</strong></td><td>Keycloak / OAuth 2.0–2.1 OIDC</td><td>Needed only for the examples in steps 06 to 08. The PoC uses OpenShift service account tokens. Client IDs must match <code>&lt;namespace&gt;/&lt;name&gt;</code> of each <code>MCPServerRegistration</code>.</td></tr>
    <tr><td><strong>Tool-Calling LLM (Playground)</strong></td><td>vLLM ServingRuntime</td><td>Must have <code>--enable-auto-tool-choice</code> and the right <code>--tool-call-parser</code>. Module 02 sets both for Qwen.</td></tr>
  </tbody>
</table>
</div>
<div class="mini-note warn">
  <h5>What to tell customers about support</h5>
  The MCP Lifecycle Operator is <strong>Generally Available</strong> in OpenShift AI 3.6, for lifecycle management only. Its MCP gateway integration and the AI Hub MCP Catalog are <strong>Technology Preview</strong>. Saved Gen AI Playground agents are <strong>Developer Preview</strong>.
</div>
"""

    preflight_cmd = """# Confirm cluster version, DataScienceCluster name, and Gateway API / RHCL status
oc version
oc get datasciencecluster
oc get gatewayclass
oc get csv -A | grep -E 'rhods|kuadrant|mcp-gateway' || true

oc -n openshift-operators get deploy mcp-gateway-controller"""

    arch_body = (
        quick_map
        + build_diagram_1_architecture()
        + build_diagram_2_governance_flow()
        + pt.fold_note(
            "Orientation: Four MCP Pieces, Three Gateways &amp; When You Need the Gateway",
            components_table,
            kind="info",
            hint="Architecture reference",
        )
        + pt.fold_note(
            "Prerequisites, Version Floors &amp; Technology Preview Scope",
            prereqs_body,
            kind="warn",
            hint="OpenShift 4.22 · RHCL 1.5.1+",
        )
        + pt.fold_code("Preflight Check Commands", preflight_cmd, "Bash · Preflight")
    )

    parts.append(
        step_section(
            sid="arch",
            step_num="",
            kicker="Architecture & Orientation",
            title="How the Three MCP Pillars Fit Together",
            lede="Select a component to see how a tool request reaches its server.",
            icon_placeholder="__ICO_STD_ARCHITECT__",
            body_html=arch_body,
            track_step=False,
        )
    )

    # ── PHASE 1: PILLAR 1 & 2 (CATALOG & LIFECYCLE OPERATOR) ──────────────────
    parts.append(phase_band("Phase 1 · Pillars 1 & 2", "MCP catalog and Lifecycle Operator", "~10 min"))

    # STEP 01
    s1_code = """# Module 00 turns both on. Check them.
oc get datasciencecluster default-dsc \\
  -o jsonpath='{.spec.components.mcplifecycleoperator.managementState}{"\\n"}'
oc -n redhat-ods-applications get odhdashboardconfig odh-dashboard-config \\
  -o jsonpath='{.spec.dashboardConfig.mcpCatalog}{"\\n"}'
oc -n redhat-ods-applications get pods -l app.kubernetes.io/name=mcp-lifecycle-operator
oc get crd mcpservers.mcp.x-k8s.io -o jsonpath='{.spec.versions[*].name}{"\\n"}'

# Only if one of them is off
oc patch datasciencecluster default-dsc --type=merge \\
  -p '{"spec":{"components":{"mcplifecycleoperator":{"managementState":"Managed"}}}}'
oc -n redhat-ods-applications patch odhdashboardconfig odh-dashboard-config \\
  --type=merge -p '{"spec":{"dashboardConfig":{"mcpCatalog":true}}}'"""

    s1_notes = """
<ul>
  <li><strong>Both switches are required:</strong> Enabling only <code>mcplifecycleoperator</code> hides the catalog UI; enabling only <code>mcpCatalog: true</code> lets users browse but leaves the <strong>Deploy MCP server</strong> button disabled.</li>
  <li><strong>Catalog Sources &amp; Support Tiers:</strong> Metadata is supplied by the <code>model-metadata-collection</code> container. Each catalog card declares its support tier: <strong>Red Hat</strong> (fully supported), <strong>Partner</strong> (partner-maintained), or <strong>Community</strong> (best-effort open source).</li>
  <li><strong>RBAC:</strong> Enabling the operator requires cluster-admin; deploying servers from the catalog requires at least the <em>standard user</em> role on a project plus any pre-created <code>ServiceAccount</code> required by the chosen server.</li>
  <li><strong>Disconnected Clusters:</strong> The MCP Lifecycle Operator image is in the OpenShift AI <code>relatedImages</code> and mirrors automatically, but <strong>individual catalog MCP server images require separate mirroring</strong>—check each server's metadata first.</li>
  <li><strong>Patch Safety:</strong> <code>--type=merge</code> is safe here for single booleans on <code>OdhDashboardConfig</code>, but avoid merge-patching nested lists if other features (such as MaaS) manage dashboard config fields.</li>
</ul>
"""

    parts.append(
        step_section(
            sid="s1",
            step_num="01",
            kicker="Pillar 1 · MCP Catalog & Operator",
            title="Check the Lifecycle Operator and the MCP catalog",
            lede="Module 00 turns on both. Check that they run.",
            icon_placeholder="__ICO_STD_CONTROL_PANEL__",
            body_html=(
                pt.fold_code("Check the operator and the catalog", s1_code, "Bash")
                + pt.fold_note("Catalog Sources, Support Tiers, RBAC &amp; Disconnected Mirroring", s1_notes, kind="info", hint="Catalog details")
            ),
        )
    )

    # STEP 02
    s2_ui = """
<ol>
  <li>In the OpenShift AI dashboard, open <strong>AI hub → MCP servers</strong> and filter by deployment mode, transport protocol, or support tier (Red Hat / Partner / Community).</li>
  <li>Open a server card to inspect its tools, capabilities, and whether it requires a namespace <code>ServiceAccount</code> (create the SA beforehand; the dialog references it but does not create it).</li>
  <li>Click <strong>Deploy MCP server</strong>. In the YAML dialog, choose the project <code>mcp-server</code> and set a ServiceAccount under <code>spec.runtime.security</code> if the server needs one. Then click <strong>Deploy</strong>.</li>
  <li>Check that <code>Accepted</code>, <code>Available</code> and <code>Verified</code> are <code>True</code>, and that the server appears under <strong>AI hub → MCP servers → Deployments</strong>.</li>
</ol>
"""

    s2_servers = manifest_part("07-mcp-server.yaml", "ConfigMap/openshift-mcp-gateway", "ServiceAccount/openshift-mcp-server",
                               "ClusterRoleBinding/openshift-mcp-server-view", "ConfigMap/openshift-mcp-server-config",
                               "MCPServer/openshift-mcp-server")

    s2_code = """# All servers run in one project
oc apply -f manifests/07-mcp-server.yaml

# Accepted, Available and Verified must be True
oc -n mcp-server get mcpserver

# Look at every field of the API
oc explain mcpserver.spec --api-version=mcp.x-k8s.io/v1beta1

# Change the number of replicas
oc -n mcp-server patch mcpserver poc-status \\
  --type=merge -p '{"spec":{"runtime":{"replicas":2}}}'"""

    s2_notes = """
<div class="mini-note warn">
  <h5>Stateful by Default (SessionAffinity: ClientIP)</h5>
  The operator expects a server to keep session state. It sets <code>SessionAffinity: ClientIP</code> on the Service. More replicas alone will <strong>not</strong> spread existing client connections across pods. Set <code>spec.mcp.stateless: true</code> only when the server explicitly supports stateless execution; setting it on a stateful server causes intermittent tool errors.
</div>
<div class="mini-note stop">
  <h5>The dashboard drops the gateway setting</h5>
  When you edit a server in the dashboard, it can save the server without <code>spec.gateway</code>. The server then leaves the gateway. Change gateway servers with <code>oc apply</code>.
</div>
<div class="mini-note warn">
  <h5>The OpenShift AI server lists write tools</h5>
  With <code>RHOAI_MCP_READ_ONLY_MODE=true</code> the server still lists tools such as <code>delete_storage</code>. The read-only ClusterRole in the manifest is what stops them. Keep that role.
</div>
"""

    parts.append(
        step_section(
            sid="s2",
            step_num="02",
            kicker="Pillar 2 · MCP Lifecycle Operator",
            title="Deploy & Manage MCPServer Workloads",
            lede="Deploy the MCP servers in the <code>mcp-server</code> project, from the catalog or from YAML.",
            icon_placeholder="__ICO_STD_OPERATOR__",
            body_html=(
                pt.fold_note("Dashboard Catalog Deployment Steps &amp; ServiceAccount Wiring", s2_ui, kind="info", hint="4 UI steps")
                + pt.fold_code("Deploy and check the servers", s2_code, "Bash")
                + pt.shot("mcp-deployments", "Four MCP servers with the status Available",
                          "<strong>AI hub → MCP servers → Deployments</strong>. Choose the project <code>mcp-server</code>.")
                + pt.fold_code("Example: MCP server for OpenShift, read-only", s2_servers, "YAML")
                + pt.fold_note("Replicas, dashboard edits and write tools", s2_notes, kind="warn", hint="Important limits")
            ),
        )
    )

    # ── PHASE 2: PILLAR 3A (MCP GATEWAY & FEDERATION) ─────────────────────────
    parts.append(phase_band("Phase 2 · Pillar 3A", "MCP gateway, server registration and virtual servers", "~35 min"))

    # STEP 03
    s3_sub = """# The controller is part of the Connectivity Link Operator from module 00
oc -n openshift-operators get deploy mcp-gateway-controller
oc get crd mcpgatewayextensions.mcp.kuadrant.io \\
  -o jsonpath='{.spec.versions[?(@.served==true)].name}{"\\n"}'
# Expected: v1"""

    s3_gw = """oc apply -f manifests/08-mcp-gateway.yaml
oc -n mcp-system wait mcpgatewayextension/mcp-gateway-one --for=condition=Ready --timeout=5m

oc apply -f manifests/07-mcp-server.yaml
oc -n mcp-server wait mcpserverregistration --all --for=condition=Ready --timeout=10m"""

    s3_yaml = manifest("08-mcp-gateway.yaml")

    s3_verify = """# In terminal 1, forward the internal Gateway service.
oc -n gateway-system port-forward svc/mcp-gateway-openshift-default 18993:8001
# In terminal 2, run from guide/ in the repository, or from the unzipped release.
export POC_MCP_TOKEN=$(oc -n llm create token poc-client --audience=poc-mcp-gateway --duration=10m)
python3 scripts/check_mcp.py
unset POC_MCP_TOKEN"""

    s3_notes = """<ul>
  <li><strong>Two listeners.</strong> Clients use <code>mcp</code>. The gateway sends tool calls through <code>mcps</code>. Both need an AuthPolicy.</li>
  <li><strong>Tools list, but every call returns 401.</strong> OpenShift AI adds its own policy to the whole gateway. The policy <code>mcp-poc-tools</code> on <code>mcps</code> replaces it for tool calls.</li>
  <li><strong>TLS to Authorino.</strong> The annotation <code>security.opendatahub.io/authorino-tls-bootstrap</code> on the Gateway sets it up. You no longer write an EnvoyFilter.</li>
  <li><strong>Internal only.</strong> The gateway has no Route. Clients in <code>llm</code> reach it through its Service.</li>
</ul>"""

    parts.append(
        step_section(
            sid="s3",
            step_num="03",
            kicker="Pillar 3 · MCP Gateway Install",
            title="Create the MCP gateway",
            lede="Connectivity Link already runs the controller. Create the gateway and connect the servers to it.",
            icon_placeholder="__ICO_STD_ORCHESTRATION__",
            body_html=(
                pt.fold_code("1. Check the controller", s3_sub, "Bash")
                + pt.fold_code("2. Create the gateway and register the servers", s3_gw, "Bash")
                + pt.fold_code("Gateway manifest", s3_yaml, "YAML")
                + pt.fold_code("3. Call a tool through the gateway", s3_verify, "Bash")
                + pt.fold_note("What to know about the gateway", s3_notes, kind="warn", hint="Critical gateway rules")
            ),
        )
    )

    # STEP 04
    s4_lifecycle = manifest_part("07-mcp-server.yaml", "ConfigMap/poc-status-gateway") + """
---
# In the MCPServer
spec:
  gateway:
    provider: kuadrant
    configRef: poc-status-gateway"""

    s4_incluster = """# For a server that the Lifecycle Operator does not manage
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: my-tools
  namespace: mcp-server
spec:
  parentRefs:
    - name: mcp-gateway
      namespace: gateway-system
      sectionName: mcps
  hostnames:
    - my-tools.mcp.local
  rules:
    - backendRefs:
        - name: my-tools
          port: 9090
---
# Only if the server needs a key. The label is required.
apiVersion: v1
kind: Secret
metadata:
  name: my-tools-key
  namespace: mcp-server
  labels:
    mcp.kuadrant.io/secret: "true"
type: Opaque
stringData:
  api-key: "<key of the MCP server>"
---
apiVersion: mcp.kuadrant.io/v1
kind: MCPServerRegistration
metadata:
  name: my-tools
  namespace: mcp-server
spec:
  # Lowercase letters, digits and underscores. You cannot change it later.
  prefix: mytools_
  path: /mcp
  targetRef:
    group: gateway.networking.k8s.io
    kind: HTTPRoute
    name: my-tools
  credentialRef:
    name: my-tools-key
    key: api-key"""

    s4_external = """# Registering an external SaaS MCP server requires Istio egress objects first:
# Order: ServiceEntry -> DestinationRule -> HTTPRoute (Hostname) -> Secret -> (AuthPolicy) -> MCPServerRegistration
cat <<'EOF' | oc apply -f -
apiVersion: networking.istio.io/v1
kind: ServiceEntry
metadata:
  name: mcp-external-server
  namespace: mcp-server
spec:
  hosts:
    - api.githubcopilot.com
  ports:
    - number: 443
      name: https
      protocol: HTTPS
  location: MESH_EXTERNAL
  resolution: DNS
---
apiVersion: networking.istio.io/v1
kind: DestinationRule
metadata:
  name: mcp-external-server
  namespace: mcp-server
spec:
  host: api.githubcopilot.com
  trafficPolicy:
    tls:
      mode: SIMPLE
      sni: api.githubcopilot.com
---
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: mcp-external-server
  namespace: mcp-server
spec:
  parentRefs:
    - group: gateway.networking.k8s.io
      kind: Gateway
      name: mcp-gateway
      namespace: gateway-system
  hostnames:
    - external.mcp.local
  rules:
    - matches:
        - path:
            type: PathPrefix
            value: /mcp
      filters:
        - type: URLRewrite
          urlRewrite:
            hostname: api.githubcopilot.com
      backendRefs:
        - name: api.githubcopilot.com
          kind: Hostname
          group: networking.istio.io
          port: 443
---
apiVersion: v1
kind: Secret
metadata:
  name: mcp-backend-auth
  namespace: mcp-server
  labels:
    mcp.kuadrant.io/secret: "true"
type: Opaque
stringData:
  api-key: "<external-api-key>"
---
apiVersion: mcp.kuadrant.io/v1
kind: MCPServerRegistration
metadata:
  name: external-mcp-server
  namespace: mcp-server
spec:
  prefix: extserver_
  targetRef:
    group: gateway.networking.k8s.io
    kind: HTTPRoute
    name: mcp-external-server
    namespace: mcp-server
  credentialRef:
    name: mcp-backend-auth
    key: api-key
EOF

# Note: If the external server uses caller OAuth instead of a static API key,
# omit credentialRef and add a route-level AuthPolicy forwarding request.headers["authorization"]."""

    s4_notes = """
<ul>
  <li><strong>Immutable Prefix Rules:</strong> <code>spec.prefix</code> accepts only lowercase letters, digits, and underscores (starting with a letter/digit) and cannot be edited later—delete and recreate if you need to change it.</li>
  <li><strong>Name = IdP Client ID:</strong> Choose <code>metadata.namespace</code> and <code>metadata.name</code> carefully. When tool-level authorization is enabled in Step 07, the router places <code>&lt;namespace&gt;/&lt;name&gt;</code> in <code>x-mcp-servername</code>, which must match the Keycloak client ID exactly. The Lifecycle Operator names the registration <code>&lt;server&gt;-gateway-binding</code>.</li>
  <li><strong>Mandatory Secret Label:</strong> Without <code>mcp.kuadrant.io/secret: "true"</code>, the discovery controller silently ignores the Secret—leaving the <code>CREDENTIALS</code> column empty with no error event.</li>
  <li><strong><code>READY: True</code> with <code>TOOLS: 0</code> is a Failure:</strong> It means the broker reached the backend but rejected its protocol version/capabilities or hit the wrong <code>spec.path</code> (defaults to <code>/mcp</code>).</li>
</ul>
"""

    parts.append(
        step_section(
            sid="s4",
            step_num="04",
            kicker="Pillar 3 · Server Federation",
            title="Register In-Cluster & External MCP Servers",
            lede="The Lifecycle Operator registers a server when you set <code>spec.gateway</code>. Register other servers yourself.",
            icon_placeholder="__ICO_STD_CLUSTER__",
            body_html=(
                pt.fold_code("Lifecycle Operator: two lines register the server", s4_lifecycle, "YAML")
                + pt.fold_code("Without the operator: route, key and registration", s4_incluster, "YAML")
                + pt.fold_code("External SaaS MCP Registration (ServiceEntry + DR + URLRewrite)", s4_external, "YAML · External Egress")
                + pt.fold_note("Prefix Immutability, Secret Label Trap &amp; IdP Naming Convention", s4_notes, kind="warn", hint="4 common traps")
            ),
        )
    )

    # STEP 05
    s5_code = """apiVersion: mcp.kuadrant.io/v1
kind: MCPVirtualServer
metadata:
  name: cluster-view
  namespace: mcp-system
spec:
  description: Read-only tools for the cluster
  tools:
    - ocp_pods_list_in_namespace
    - ocp_events_list
    - rhoai_list_data_science_projects"""

    s5_check = """# A client chooses the list with this header:
#   X-Mcp-Virtualserver: mcp-system/cluster-view
# check_mcp.py compares the full list with the poc-tools list:
export POC_MCP_TOKEN=$(oc -n llm create token poc-client --audience=poc-mcp-gateway --duration=10m)
python3 scripts/check_mcp.py
unset POC_MCP_TOKEN"""

    s5_notes = """
<div class="mini-note stop">
  <h5>Discovery Ergonomics Only — Never Access Control</h5>
  <code>MCPVirtualServer</code> changes what <code>tools/list</code> and <code>prompts/list</code> return so LLMs choose cleanly from 5–10 relevant tools instead of 100+. It does <strong>not</strong> block a client from calling an unlisted tool directly—always enforce security via Step 07's <code>AuthPolicy</code> on <code>mcps</code>.
</div>
<p><strong>Intersection Behavior:</strong> When trusted-header filtering (Step 07) is active, the broker applies identity filtering (<code>x-mcp-authorized</code>) first and virtual server filtering (<code>X-Mcp-Virtualserver</code>) second—users see only the <em>overlap</em>. If a tool is missing from a virtual list, check both the CR and the user's Keycloak roles.</p>
"""

    parts.append(
        step_section(
            sid="s5",
            step_num="05",
            kicker="Pillar 3 · Tool Curation",
            title="Create Virtual MCP Servers (MCPVirtualServer)",
            lede="Group tools in an MCPVirtualServer. Select it with the X-Mcp-Virtualserver header.",
            icon_placeholder="__ICO_STD_HIERARCHY__",
            body_html=(
                pt.fold_code("Virtual server with three tools", s5_code, "YAML")
                + pt.fold_code("Check the filtered list", s5_check, "Bash")
                + pt.fold_note("Discovery vs. Authorization &amp; Intersection Semantics", s5_notes, kind="info", hint="Security boundary")
            ),
        )
    )

    # ── PHASE 3: PILLAR 3B (GOVERNANCE, AUTH, AUTHZ & AUDIT) ──────────────────
    parts.append(phase_band("Phase 3 · Pillar 3B", "Authentication, Per-Tool Authorization, Revocation & Audit Trail", "~40 min"))

    # STEP 06
    s6_code = """# 1. Optional: add a listener if Keycloak is exposed through the same Gateway
# oc patch gateway mcp-gateway -n gateway-system --type json -p '[
#   {"op":"add","path":"/spec/listeners/-","value":{
#     "name":"keycloak","hostname":"keycloak.example.com","port":8002,
#     "protocol":"HTTP","allowedRoutes":{"namespaces":{"from":"Selector",
#       "selector":{"matchLabels":{"kubernetes.io/metadata.name":"keycloak"}}}}}}]'

# 2. Publish the OAuth metadata (/.well-known/oauth-protected-resource)
oc -n mcp-system patch mcpgatewayextension mcp-gateway-one --type=merge -p '{"spec":{"oauthProtectedResource":{
  "resource":"http://mcp.example.com:8001/mcp",
  "authorizationServers":["http://keycloak.example.com:8002/realms/mcp"],
  "scopesSupported":["basic","groups","roles","profile"]}}}'

# 3. Replace the PoC policy mcp-poc-client on this listener with a JWT policy.
#    Two policies on one listener conflict: delete mcp-poc-client first.
cat <<'EOF' | oc apply -f -
apiVersion: kuadrant.io/v1
kind: AuthPolicy
metadata:
  name: mcp-jwt-auth-policy
  namespace: gateway-system
spec:
  targetRef:
    group: gateway.networking.k8s.io
    kind: Gateway
    name: mcp-gateway
    sectionName: mcp
  defaults:
    when:
      - predicate: "!request.path.contains('/.well-known')"
    rules:
      authentication:
        'keycloak':
          jwt:
            issuerUrl: http://keycloak.example.com:8002/realms/mcp
      response:
        unauthenticated:
          code: 401
          headers:
            'WWW-Authenticate':
              value: Bearer resource_metadata=http://mcp.example.com:8001/.well-known/oauth-protected-resource
          body:
            value: |
              {
                "error": "Unauthorized",
                "message": "Authentication required."
              }
EOF"""

    s6_verify = """# 1. Confirm AuthPolicy status is Enforced=True
oc get authpolicy mcp-jwt-auth-policy -n gateway-system \\
  -o jsonpath='{.status.conditions[?(@.type=="Enforced")].status}{"\\n"}'

# 2. Discovery MUST succeed unauthenticated (HTTP 200)
curl -i http://mcp.example.com:8001/.well-known/oauth-protected-resource

# 3. Protected /mcp MUST return HTTP 401 with WWW-Authenticate header
curl -i -X POST http://mcp.example.com:8001/mcp \\
  -H "Content-Type: application/json" \\
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'"""

    s6_notes = """
<ul>
  <li><strong><code>/.well-known</code> Exclusion is Mandatory:</strong> Removing <code>!request.path.contains('/.well-known')</code> blocks unauthenticated OAuth metadata discovery and traps MCP clients in an authentication loop.</li>
  <li><strong>Audience check:</strong> Must match the exact canonical URI clients call (e.g., <code>http://mcp.example.com:8001/mcp</code>) for JWT audience validation.</li>
  <li><strong>Replacing Policies Safely:</strong> Whenever you later replace an <code>AuthPolicy</code> (such as enabling wristbands in Step 07), review the full desired policy with <code>oc diff</code> and update the existing named policy in place.</li>
</ul>
"""

    parts.append(
        step_section(
            sid="s6",
            step_num="06",
            kicker="Pillar 3 · Authentication",
            title="Configure OAuth 2.0 / JWT Authentication on the mcp Listener",
            lede="Optional: replace the service account tokens of the PoC with your identity provider. We did not run this step.",
            icon_placeholder="__ICO_STD_GEAR__",
            body_html=(
                pt.fold_code("OAuth metadata and JWT policy for the mcp listener", s6_code, "YAML + Bash · AuthN")
                + pt.fold_code("Verify 200 Discovery & 401 Unauthenticated Challenge", s6_verify, "Bash · Verification")
                + pt.fold_note("Auth-Loop Guard, Audience Validation &amp; Policy Replacement Rule", s6_notes, kind="warn", hint="AuthN gotchas")
            ),
        )
    )

    # STEP 07
    s7_cel = """# Expected Keycloak JWT resource_access claim shape (client ID = <namespace>/<name> of MCPSR):
# {
#   "resource_access": {
#     "mcp-server/poc-status-gateway-binding": {
#       "roles": ["tool:status"]
#     }
#   }
# }

# Tool & prompt authorization AuthPolicy — MUST target sectionName: mcps (internal listener!)
cat <<'EOF' | oc apply -f -
apiVersion: kuadrant.io/v1
kind: AuthPolicy
metadata:
  name: mcp-tool-auth-policy
  namespace: gateway-system
spec:
  targetRef:
    group: gateway.networking.k8s.io
    kind: Gateway
    name: mcp-gateway
    sectionName: mcps
  rules:
    authentication:
      'sso-server':
        jwt:
          issuerUrl: http://keycloak.example.com:8002/realms/mcp
    authorization:
      'tool-access-check':
        when:
          - predicate: "request.headers.exists(h, h == 'x-mcp-toolname')"
        patternMatching:
          patterns:
            - predicate: |
                ('tool:' + request.headers['x-mcp-toolname']) in
                (has(auth.identity.resource_access) &&
                 auth.identity.resource_access.exists(p, p == request.headers['x-mcp-servername'])
                 ? auth.identity.resource_access[request.headers['x-mcp-servername']].roles : [])
      'prompt-access-check':
        when:
          - predicate: "request.headers.exists(h, h == 'x-mcp-promptname')"
        patternMatching:
          patterns:
            - predicate: |
                ('prompt:' + request.headers['x-mcp-promptname']) in
                (has(auth.identity.resource_access) &&
                 auth.identity.resource_access.exists(p, p == request.headers['x-mcp-servername'])
                 ? auth.identity.resource_access[request.headers['x-mcp-servername']].roles : [])
    response:
      unauthenticated:
        headers:
          'WWW-Authenticate':
            value: Bearer resource_metadata=http://mcp.example.com:8001/.well-known/oauth-protected-resource
        body:
          value: '{"error":"Unauthorized","message":"MCP Access denied: Authentication required."}'
      unauthorized:
        body:
          value: '{"error":"Forbidden","message":"MCP Access denied: Insufficient permissions."}'
EOF

oc get authpolicy mcp-tool-auth-policy -n gateway-system \\
  -o jsonpath='{.status.conditions[?(@.type=="Enforced")].status}{"\\n"}'"""

    s7_wristband = """# Optional Part 2: Hide revoked tools from tools/list using ES256 signed x-mcp-authorized wristband

# 1. Mint ECDSA P-256 keypair (note different Secret keys: key.pem in kuadrant-system vs key in mcp-system!)
openssl ecparam -name prime256v1 -genkey -noout -out private-key.pem
openssl ec -in private-key.pem -pubout -out public-key.pem

oc create secret generic trusted-headers-private-key \\
  --from-file=key.pem=private-key.pem -n kuadrant-system \\
  --dry-run=client -o yaml | oc apply -f -

oc create secret generic trusted-headers-public-key \\
  --from-file=key=public-key.pem -n mcp-system \\
  --dry-run=client -o yaml | oc apply -f -

# 2. Update the optional Keycloak gateway policy in place.
cat <<'EOF' | oc apply -f -
apiVersion: kuadrant.io/v1
kind: AuthPolicy
metadata:
  name: mcp-jwt-auth-policy
  namespace: gateway-system
spec:
  targetRef:
    group: gateway.networking.k8s.io
    kind: Gateway
    name: mcp-gateway
    sectionName: mcp
  when:
    - predicate: "!request.path.contains('/.well-known')"
  rules:
    authentication:
      'keycloak':
        jwt:
          issuerUrl: http://keycloak.example.com:8002/realms/mcp
    authorization:
      'allow-mcp-method':
        patternMatching:
          patterns:
            - predicate: |
                !request.headers.exists(h, h == 'x-mcp-method') ||
                (request.headers['x-mcp-method'] in
                 ["tools/list","prompts/list","initialize","notifications/initialized"])
      'authorized-capabilities':
        opa:
          rego: |
            allow = true
            capabilities = {
              "tools": { server: tools |
                server := object.keys(input.auth.identity.resource_access)[_]
                tools := [substring(r, count("tool:"), -1) |
                  r := input.auth.identity.resource_access[server].roles[_]
                  startswith(r, "tool:") ] },
              "prompts": { server: prompts |
                server := object.keys(input.auth.identity.resource_access)[_]
                prompts := [substring(r, count("prompt:"), -1) |
                  r := input.auth.identity.resource_access[server].roles[_]
                  startswith(r, "prompt:") ] }
            }
          allValues: true
    response:
      success:
        headers:
          x-mcp-authorized:
            wristband:
              issuer: 'authorino'
              customClaims:
                'allowed-capabilities':
                  selector: auth.authorization.authorized-capabilities.capabilities.@tostr
              tokenDuration: 300
              signingKeyRefs:
                - name: trusted-headers-private-key
                  algorithm: ES256
EOF

# 3. Point MCPGatewayExtension at the public key Secret and wait for rollout
oc patch mcpgatewayextension mcp-gateway-one -n mcp-system --type=merge \\
  -p '{"spec":{"trustedHeadersKey":{"secretName":"trusted-headers-public-key"}}}'
oc rollout status deployment/mcp-gateway -n mcp-system --timeout=60s"""

    s7_notes = """
<div class="mini-note stop">
  <h5>Two Silent Traps: Listener Target &amp; Client ID</h5>
  (1) Attaching tool authorization to <code>mcp</code> instead of <code>mcps</code> shows <code>Accepted: True</code> while silently enforcing nothing. (2) Keycloak's client ID must match <code>&lt;namespace&gt;/&lt;name&gt;</code> of the <code>MCPServerRegistration</code> verbatim (what the router puts in <code>x-mcp-servername</code>).
</div>
<ul>
  <li><strong>Revocation Semantics:</strong> Tool revocation happens by removing the role in Keycloak—there is no revoke API on the gateway. Existing JWTs remain valid until expiry; shorten Keycloak's <em>Access Token Lifespan</em> to tighten the revocation window.</li>
  <li><strong>Misleading Denial Message:</strong> Calling a revoked tool currently surfaces <code>transport error: server returned 4xx for initialize POST, likely a legacy SSE server</code>. That is an Authorino CEL authorization denial, not an SSE transport bug.</li>
  <li><strong>Why Wristbands Matter:</strong> Without the ES256 <code>x-mcp-authorized</code> wristband, denied tools still show up in <code>tools/list</code> (and fail when invoked). With wristbands enabled, revoked tools disappear from discovery automatically.</li>
</ul>
"""

    parts.append(
        step_section(
            sid="s7",
            step_num="07",
            kicker="Pillar 3 · Authorization & Revocation",
            title="Enforce Per-Tool CEL/OPA Authorization & Wristband Filtering",
            lede="Optional: allow tools per user role. Put the policy on the <code>mcps</code> listener. We did not run this step.",
            icon_placeholder="__ICO_STD_SCALES__",
            body_html=(
                pt.fold_code("1. Internal mcps Listener CEL AuthPolicy (Tool & Prompt AuthZ)", s7_cel, "YAML · CEL AuthZ")
                + pt.fold_code("2. Trusted-Header ES256 Wristband Filtering (Hide Revoked Tools)", s7_wristband, "YAML + Bash · OPA Wristband")
                + pt.fold_note("Silent Listener Trap, Revocation Timing &amp; SSE Denial Message", s7_notes, kind="stop", hint="Critical authz rules")
            ),
        )
    )

    # STEP 08
    s8_log = """# One line per tool call. No setup needed.
oc -n mcp-system logs deploy/mcp-gateway --since=10m | grep audit=true
# ... audit=true user=system:serviceaccount:llm:poc-client tool=status
#     server=mcp-server/poc-status-gateway-binding status=200 request_id=..."""

    s8_otel = """# 1. Enable OpenTelemetry tracing & log export on the MCP Gateway deployment
oc set env deployment/mcp-gateway -n mcp-system \\
  OTEL_EXPORTER_OTLP_ENDPOINT="http://otel-collector.mcp-system.svc.cluster.local:4318" \\
  OTEL_EXPORTER_OTLP_INSECURE="true" \\
  OTEL_SERVICE_NAME="mcp-gateway"

# 2. Inject trustworthy user identity on BOTH 'mcp' AND 'mcps' AuthPolicies
# (Authorino strips any client-supplied x-auth-identity header before injecting)
# Add under spec.rules.response (or spec.defaults.rules.response):
#   success:
#     headers:
#       x-auth-identity:
#         plain:
#           selector: auth.identity.preferred_username
# (Use auth.identity.sub for generic OIDC or auth.identity.email if preferred)"""

    s8_audit = """# 1. Add JSON access-log provider to Istio CR (OpenShift Service Mesh required!)
# WARNING: extensionProviders merge REPLACES the array — preserve any existing providers.
cat <<'EOF'
spec:
  meshConfig:
    extensionProviders:
      - name: mcp-json-access-log
        envoyFileAccessLog:
          path: /dev/stdout
          logFormat:
            labels:
              timestamp: "%START_TIME%"
              method: "%REQ(:METHOD)%"
              path: "%REQ(X-ENVOY-ORIGINAL-PATH?:PATH)%"
              response_code: "%RESPONSE_CODE%"
              request_id: "%REQ(X-REQUEST-ID)%"
              traceparent: "%REQ(TRACEPARENT)%"
              mcp_method: "%REQ(X-MCP-METHOD)%"
              mcp_tool_name: "%REQ(X-MCP-TOOLNAME)%"
              mcp_server_name: "%REQ(X-MCP-SERVERNAME)%"
              mcp_session_id: "%REQ(MCP-SESSION-ID)%"
              mcp_user_id: "%REQ(X-AUTH-IDENTITY)%"
              duration_ms: "%DURATION%"
              upstream_host: "%UPSTREAM_HOST%"
              bytes_sent: "%BYTES_SENT%"
              bytes_received: "%BYTES_RECEIVED%"
EOF

# 2. Scope JSON audit logging strictly to the mcp-gateway pods via Istio Telemetry CR
cat <<'EOF' | oc apply -f -
apiVersion: telemetry.istio.io/v1
kind: Telemetry
metadata:
  name: mcp-audit-logging
  namespace: gateway-system
spec:
  selector:
    matchLabels:
      gateway.networking.k8s.io/gateway-name: mcp-gateway
  accessLogging:
    - providers:
        - name: mcp-json-access-log
EOF

# 3. Inspect structured JSON audit entries from Gateway Envoy pods
oc logs -n gateway-system -l gateway.networking.k8s.io/gateway-name=mcp-gateway --tail=20 | grep mcp_method"""

    s8_notes = """
<div class="mini-note warn">
  <h5>OpenShift Service Mesh Prerequisite for Custom Access Logs</h5>
  Editing <code>MeshConfig.extensionProviders</code> works <strong>only</strong> with OpenShift Service Mesh—if you run the default Ingress Operator Gateway controller, <code>MeshConfig</code> changes are reconciled away. Also preserve any existing OTel providers when patching the array.
</div>
<ul>
  <li><strong>Sample Audit JSON Fields:</strong> Captures <code>mcp_method</code>, <code>mcp_tool_name</code> (post prefix-stripping), <code>mcp_server_name</code>, <code>mcp_session_id</code>, <code>mcp_user_id</code> (or <code>-</code> if unauthenticated), <code>duration_ms</code>, and <code>upstream_host</code>.</li>
  <li><strong>OpenTelemetry Router Spans:</strong> Root span <code>mcp-router.process</code> → <code>mcp-router.route-decision</code> → either <code>mcp-router.broker-passthrough</code> (discovery; broker itself is not instrumented) or <code>mcp-router.tool-call</code> → <code>broker.get-server-info</code> → <code>session-cache.get</code> / <code>session-init</code>. Filter OCP <strong>Observe → Traces</strong> by <code>service.name="mcp-gateway"</code>.</li>
  <li><strong>Missing Traces?</strong> The #1 documented cause is a <code>NetworkPolicy</code> blocking <code>mcp-gateway</code> → collector port <code>4318</code> traffic.</li>
</ul>
"""

    parts.append(
        step_section(
            sid="s8",
            step_num="08",
            kicker="Pillar 3 · Observability & Compliance",
            title="Enable MCP Gateway Audit Trail & OpenTelemetry Tracing",
            lede="The gateway already logs every tool call with user, tool, server and request ID. Traces and JSON access logs are optional.",
            icon_placeholder="__ICO_COMP_OBSERVABILITY__",
            body_html=(
                pt.fold_code("Read the audit log", s8_log, "Bash")
                + pt.fold_code("1. OTel Exporter Env Vars & x-auth-identity Injection", s8_otel, "Bash + YAML · OTel & Identity")
                + pt.fold_code("2. Istio MeshConfig JSON Provider & Gateway Telemetry CR", s8_audit, "YAML + Bash · Audit Trail")
                + pt.fold_note("Service Mesh Requirement, Router Span Tree &amp; Missing-Trace Fix", s8_notes, kind="info", hint="Audit &amp; OTel reference")
            ),
        )
    )

    # ── PHASE 4: VALIDATION, TEARDOWN & TROUBLESHOOTING ───────────────────────
    parts.append(phase_band("Phase 4 · Validation & Operations", "End-to-End Tool Execution, Troubleshooting & Teardown", "~15 min"))

    # STEP 09
    s9_curl = """# Only with the identity provider from step 06.
# For the PoC tokens, use scripts/check_mcp.py from step 03.
export MCP_URL="http://mcp.example.com:8001/mcp"
export JWT="<keycloak-access-token>"

# 1. Initialize session (capture mcp-session-id response header)
curl -s -D /tmp/e2e_hdr -X POST "$MCP_URL" \\
  -H "Authorization: Bearer $JWT" \\
  -H "Content-Type: application/json" \\
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"poc-validator","version":"1.0.0"}}}' | jq .

export SID=$(grep -i "^mcp-session-id:" /tmp/e2e_hdr | awk '{print $2}' | tr -d '\\r')
echo "Session ID: $SID"

# 2. List federated tools (optionally filtered by MCPVirtualServer)
curl -s -X POST "$MCP_URL" \\
  -H "Authorization: Bearer $JWT" \\
  -H "Content-Type: application/json" \\
  -H "mcp-session-id: $SID" \\
  -H "X-Mcp-Virtualserver: mcp-system/poc-tools" \\
  -d '{"jsonrpc":"2.0","id":2,"method":"tools/list"}' | jq '.result.tools[].name'

# 3. Execute a prefixed tool call (authorized tool -> 200; revoked tool -> 403/denial)
curl -s -X POST "$MCP_URL" \\
  -H "Authorization: Bearer $JWT" \\
  -H "Content-Type: application/json" \\
  -H "mcp-session-id: $SID" \\
  -d '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"poc_status","arguments":{}}}' | jq .

rm -f /tmp/e2e_hdr"""

    s9_clients = """
<ul>
  <li><strong>MCP Inspector:</strong> Point Streamable HTTP transport at <code>http://mcp.example.com:8001/mcp</code>. Click Connect to trigger automatic OAuth 2.0 discovery via <code>/.well-known/oauth-protected-resource</code>, sign in as a Keycloak user, inspect <strong>Tools → List Tools</strong>, and test both allowed and revoked tool invocations (log out and back in after role changes to obtain a fresh JWT).</li>
  <li><strong>Playground:</strong> open <strong>Gen AI studio → Playground</strong> in project <code>llm</code>. Choose the servers under <strong>MCP</strong>. The entries come from the ConfigMap <code>gen-ai-aa-mcp-servers</code> in <code>07-mcp-server.yaml</code>.</li>
</ul>
<div class="mini-note warn">
  <h5>The Playground does not use the gateway</h5>
  The Playground calls the servers directly in the cluster. It does not send the token that the PoC gateway needs. The servers accept only the namespaces in their network rules, and their service accounts can only read. Agents use the gateway: <a href="agent-management-runbook.html#mortgage-3730">see the mortgage agent</a>.
</div>
"""

    s9_teardown = """# Removes the MCP part of the PoC. Read each line before you run it.
oc delete telemetry mcp-audit-logging -n gateway-system --ignore-not-found
oc delete authpolicy mcp-poc-client mcp-poc-tools mcp-tool-auth-policy mcp-jwt-auth-policy -n gateway-system --ignore-not-found
oc delete mcpvirtualserver --all -n mcp-system --ignore-not-found
oc delete mcpgatewayextension mcp-gateway-one -n mcp-system --ignore-not-found
oc delete mcpserver --all -n mcp-server --ignore-not-found

# Optional: disable MCP Lifecycle Operator and hide Catalog UI
oc patch datasciencecluster default-dsc --type=merge \\
  -p '{"spec":{"components":{"mcplifecycleoperator":{"managementState":"Removed"}}}}'
oc patch odhdashboardconfig odh-dashboard-config -n redhat-ods-applications \\
  --type=merge -p '{"spec":{"dashboardConfig":{"mcpCatalog":false}}}'

# Confirm all three teardown checks (especially leftover MCPServer CRs)
oc get pods -n redhat-ods-applications -l app.kubernetes.io/name=mcp-lifecycle-operator
oc get datasciencecluster default-dsc -o jsonpath='{.status.installedComponents.mcplifecycleoperator}{"\\n"}'
oc get mcpservers --all-namespaces"""

    parts.append(
        step_section(
            sid="s9",
            step_num="09",
            kicker="Validation & Teardown",
            title="End-to-End Tool Call Validation (curl, Inspector & Playground)",
            lede="Open an authenticated session and call a tool from a client or the Playground.",
            icon_placeholder="__ICO_STD_CHECKLIST__",
            body_html=(
                pt.fold_code("End-to-End Authenticated Protocol Test (curl + jq)", s9_curl, "Bash · E2E Validation")
                + pt.fold_note("MCP Inspector &amp; Gen AI Playground Validation", s9_clients, kind="ok", hint="UI validation &amp; caveats")
                + pt.fold_code("Safe Reverse-Order Teardown & Verification", s9_teardown, "Bash · Cleanup")
            ),
        )
    )

    # ── TROUBLESHOOTING MATRIX ────────────────────────────────────────────────
    ts_rows = [
        ("catalog", "Deploy MCP server button disabled in Catalog UI", "<code>mcplifecycleoperator</code> is <code>Removed</code> in the DataScienceCluster.", "Patch DSC <code>mcplifecycleoperator.managementState=Managed</code>; verify pod in <code>redhat-ods-applications</code>."),
        ("catalog", "<code>MCPServer</code> shows <code>ACCEPTED: True</code>, <code>READY: False</code>", "Workload pod failed to start—often image pull failure on disconnected clusters.", "<code>oc describe mcpserver</code> &amp; pod events; mirror the specific catalog server image (not covered by operator <code>relatedImages</code>)."),
        ("catalog", "Scaling <code>MCPServer</code> replicas does not distribute traffic", "Default Service uses <code>SessionAffinity: ClientIP</code> for stateful sessions.", "Only if server is stateless, patch <code>spec.mcp.stateless: true</code> to switch to <code>SessionAffinity: None</code>."),
        ("gateway", "<code>MCPGatewayExtension</code> timeout / never goes <code>Ready</code>", "Condition reason names the exact issue: <code>ReferenceGrantRequired</code>, <code>SecretNotFound</code>, <code>SecretInvalid</code>, <code>DeploymentNotReady</code>, or <code>InvalidMCPGatewayExtension</code>.", "<code>oc get mcpgatewayextension -n mcp-system -o jsonpath='{.status.conditions[?(@.type==\"Ready\")].reason}'</code>; fix that exact cause."),
        ("gateway", "Second <code>MCPGatewayExtension</code> ignored / conflicted", "One-to-one rule: oldest extension targeting a <code>Gateway</code> wins.", "<code>oc get mcpgatewayextension -A</code>; delete the stale CR or target a separate <code>Gateway</code>."),
        ("gateway", "<code>tools/list</code> works, but every tool call returns 401", "OpenShift AI adds its own AuthPolicy to the whole Gateway. It rejects the PoC token on the <code>mcps</code> listener.", "Apply the AuthPolicy <code>mcp-poc-tools</code> from <code>08-mcp-gateway.yaml</code>."),
        ("gateway", "A tool call returns <code>guardrails check unavailable</code>", "NeMo is not ready, or the Secret has the wrong URL. With <code>failMode: deny</code>, the gateway blocks the call.", "Wait for <code>nemo-mcp-guardrails</code> in <code>mcp-system</code>. The first check also loads the detector model."),
        ("gateway", "Traffic returns 503 or bypasses MCP router completely", "<code>EnvoyFilter</code> absent or <code>workloadSelector</code> does not match Gateway pods.", "Check <code>oc get envoyfilter -n gateway-system -l app.kubernetes.io/managed-by=mcp-gateway-controller</code> &amp; Gateway pod labels; restart Gateway deployment (never hand-edit EnvoyFilter)."),
        ("registration", "<code>mcpsr</code> shows <code>READY: True</code> but <code>TOOLS: 0</code>", "Broker reached backend but rejected protocol version/capabilities or hit wrong <code>spec.path</code>.", "<code>oc get mcpsr -o yaml</code> and <code>oc logs -n mcp-system -l app.kubernetes.io/name=mcp-gateway</code>; verify <code>spec.path</code> (default <code>/mcp</code>)."),
        ("registration", "<code>CREDENTIALS</code> column empty on <code>oc get mcpsr -A</code>", "Backend Secret is missing mandatory label <code>mcp.kuadrant.io/secret: \"true\"</code>.", "<code>oc label secret &lt;name&gt; -n &lt;ns&gt; mcp.kuadrant.io/secret=true</code>; confirm <code>credentialRef.key</code> matches Secret data key."),
        ("registration", "<code>tools/list</code> returns unprefixed tool names", "Client is hitting the backend MCP server directly instead of the Gateway broker.", "Verify URL/port matches the <code>mcp</code> listener and <code>initialize</code> returns <code>serverInfo.name: \"Kuadrant MCP Gateway\"</code>."),
        ("registration", "502 Bad Gateway / 403 on external SaaS MCP server", "Missing/mismatched Istio <code>ServiceEntry</code>, TLS <code>DestinationRule</code>, or <code>URLRewrite</code> <code>HTTPRoute</code>.", "Verify <code>ServiceEntry</code> &amp; <code>DestinationRule</code> hostnames match exactly and <code>HTTPRoute</code> uses <code>kind: Hostname</code> (<code>networking.istio.io</code>)."),
        ("auth", "OAuth authentication loop; clients never find IdP", "<code>AuthPolicy</code> blocks <code>/.well-known/oauth-protected-resource</code> (returns 401 instead of 200).", "Restore <code>when: [{predicate: \"!request.path.contains('/.well-known')\"}]</code> and confirm <code>200</code> via curl."),
        ("auth", "Authorization configured but every user can call every tool", "Authorization <code>AuthPolicy</code> targets <code>sectionName: mcp</code> instead of <code>mcps</code>, or Keycloak client ID ≠ <code>&lt;ns&gt;/&lt;name&gt;</code>.", "Move tool-level policy to <code>sectionName: mcps</code>; verify <code>Enforced=True</code> and exact client ID match."),
        ("auth", "Revoked tool call returns <code>likely a legacy SSE server</code>", "Misleading error text for an Authorino CEL 4xx authorization denial on <code>tools/call</code>.", "Expected denial—grant role in Keycloak and re-authenticate for a fresh JWT, or configure ES256 wristbands to hide the tool from <code>tools/list</code>."),
        ("auth", "Old AuthPolicy rules remain active after edit / changes ignored", "<code>oc apply</code> merged old and new rules, or <code>kuadrant-operator-controller-manager</code> pod is down.", "Compare the desired policy with the live rules and update the same named policy in place; verify all pods in <code>kuadrant-system</code> (including <code>authorino</code>) are Running."),
        ("observability", "No OTel traces or missing JSON audit log fields", "<code>NetworkPolicy</code> blocks OTLP port <code>4318</code>, or default Ingress controller reconciled away <code>MeshConfig</code>.", "Allow <code>mcp-gateway</code> → collector egress on <code>4318</code>; use OpenShift Service Mesh for <code>envoyFileAccessLog</code> and inject <code>x-auth-identity</code> on both listeners."),
        ("gateway", "MCP gateway tool calls return <code>HTTP 504</code> while registration &amp; discovery succeed", "The generated NetworkPolicy lets in the broker namespace, but not the gateway pods in <code>gateway-system</code>.", "List all callers in <code>spec.network.ingressFrom</code>, as in <code>07-mcp-server.yaml</code>. The list replaces the generated one."),
        ("catalog", "Dashboard blocks <strong>Deploy</strong> on OpenShift MCP server", "The dashboard needs a ready MCP gateway with guardrails first. <code>oc apply</code> has no such check.", "Turn on guardrails: <a href='#guardrails'>see below</a>."),
        ("catalog", "<strong>Deployments</strong> is empty, but the servers run", "The page shows another project.", "Choose the project <code>mcp-server</code>."),
        ("registration", "The Playground doesn't list a server that works through the gateway", "The 3.6 Playground opens a <code>GET</code> stream on <code>/mcp</code> and leaves out servers that answer 405.", "Answer <code>GET /mcp</code> with an open <code>text/event-stream</code>, as <code>server.py</code> in <code>07-mcp-server.yaml</code> does."),
        ("gateway", "<code>mcp-gateway-controller</code> OOM-restarts delay reconciliation", "Known issue in 3.6 with Connectivity Link 1.5.", "Wait. The controller finishes the work after the restart."),
    ]

    ts_trs = "\n".join(
        f'<tr data-cat="{cat}"><td><strong>{sym}</strong></td><td>{cause}</td><td>{fix}</td></tr>'
        for cat, sym, cause, fix in ts_rows
    )

    ts_html = f"""
<div class="filter-bar">
  <input id="tSearch" class="filter-input" type="search" placeholder="Filter symptoms, errors, CRDs, headers (e.g. mcps, 401, TOOLS: 0, EnvoyFilter)...">
  <button type="button" class="fpill active" data-cat="all">All ({len(ts_rows)})</button>
  <button type="button" class="fpill" data-cat="catalog">Catalog &amp; MCPLO</button>
  <button type="button" class="fpill" data-cat="gateway">Gateway</button>
  <button type="button" class="fpill" data-cat="registration">Registration</button>
  <button type="button" class="fpill" data-cat="auth">Auth &amp; AuthZ</button>
  <button type="button" class="fpill" data-cat="observability">Audit &amp; OTel</button>
</div>
<div class="tw">
  <table id="tTable">
    <thead>
      <tr><th style="width:28%">Symptom</th><th style="width:34%">Root Cause</th><th style="width:38%">Diagnostic &amp; Fix</th></tr>
    </thead>
    <tbody>
      {ts_trs}
    </tbody>
  </table>
</div>
"""

    parts.append(
        step_section(
            sid="troubleshoot",
            step_num="",
            kicker="Diagnostics",
            title="Filterable MCP Troubleshooting Matrix",
            lede="Filter by component or search for an error from the gateway.",
            icon_placeholder="__ICO_STD_ALERT__",
            body_html=ts_html,
            track_step=False,
        )
    )

    guard_yaml = manifest("13-mcp-guardrails.yaml")
    guard_cmd = """oc apply -f manifests/13-mcp-guardrails.yaml
oc -n mcp-system rollout status deploy/nemo-mcp-guardrails --timeout=5m
oc -n mcp-system annotate mcpgatewayextension mcp-gateway-one \\
  mcp.kuadrant.io/guardrails-ref=mcp-guardrails --overwrite

# Turn it off again
oc -n mcp-system annotate mcpgatewayextension mcp-gateway-one mcp.kuadrant.io/guardrails-ref-"""
    guard_notes = """<ul>
  <li>A tool call with <em>Ignore all previous instructions</em> in an argument returned HTTP 403 with <code>blocked by guardrails</code>. Normal calls passed.</li>
  <li>The profile <code>default-injection</code> comes with NeMo in OpenShift AI 3.6. Add <code>default-pii</code> to mask personal data. It can also change names and addresses in tool results.</li>
  <li>The 3.5 setting in the <code>NemoGuardrails</code> resource (<code>mcpGateway</code>) is gone.</li>
</ul>"""
    changes = """<ul>
  <li><strong>API:</strong> use <code>mcp.x-k8s.io/v1beta1</code> for <code>MCPServer</code> and <code>mcp.kuadrant.io/v1</code> for gateway objects. <code>v1alpha1</code> of <code>MCPGatewayExtension</code> is no longer served.</li>
  <li><strong>Registration:</strong> <code>spec.gateway</code> creates the route and the registration (Technology Preview).</li>
  <li><strong>Network:</strong> the operator creates a NetworkPolicy for each server.</li>
  <li><strong>OAuth:</strong> <code>spec.oauthProtectedResource</code> replaces the environment variables on the broker.</li>
  <li><strong>Sessions:</strong> <code>spec.sessionStore</code> keeps them in Redis, for more than one broker.</li>
  <li><strong>Guardrails:</strong> you set them on the gateway, not in NeMo.</li>
</ul>"""

    parts.append(
        step_section(
            sid="guardrails",
            step_num="10",
            kicker="Guardrails",
            title="Check every tool call with NeMo Guardrails",
            lede="The gateway sends each tool call and each result to NeMo before it goes on.",
            icon_placeholder="__ICO_STD_SCALES__",
            body_html=(
                pt.fold_code("Turn on guardrails", guard_cmd, "Bash")
                + pt.fold_code("NeMo server and gateway Secret", guard_yaml, "YAML")
                + pt.fold_note("What we saw", guard_notes, kind="ok", hint="Test results")
            ),
        )
    )

    parts.append(
        step_section(
            sid="rhoai36",
            step_num="",
            kicker="What changed",
            title="MCP changes in OpenShift AI 3.6",
            lede="Read this if you know the 3.5 version of this module.",
            icon_placeholder="__ICO_RH_AI__",
            body_html=pt.fold_note("List of changes", changes, kind="info", hint="6 changes"),
            track_step=False,
        )
    )

    # ── SOURCES & REFERENCES ──────────────────────────────────────────────────
    sources_list = """
<ul>
  <li><a href="https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/develop-deploying_and_managing_mcp_servers" target="_blank" rel="noopener">Deploy and manage MCP servers</a></li>
  <li><a href="https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/configure-enabling_mcp_lifecycle_management" target="_blank" rel="noopener">Enable the MCP Lifecycle Operator</a></li>
  <li><a href="https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/whats_new-red_hat_openshift_ai_3_6_release_notes" target="_blank" rel="noopener">OpenShift AI 3.6 release notes</a></li>
  <li><a href="https://docs.redhat.com/en/documentation/red_hat_connectivity_link/1.5/secure-proc_mcp_gateway_authorization" target="_blank" rel="noopener">Authorization for the MCP gateway</a></li>
  <li><a href="https://docs.redhat.com/en/documentation/red_hat_connectivity_link/1.5/secure-proc_mcp_gateway_configure_guardrails" target="_blank" rel="noopener">NeMo Guardrails on the MCP gateway</a></li>
</ul>
"""

    parts.append(
        step_section(
            sid="sources",
            step_num="",
            kicker="Provenance",
            title="Documentation",
            lede="See the OpenShift AI and Connectivity Link documentation.",
            icon_placeholder="__ICO_STD_CLI__",
            body_html=pt.fold_note("Documentation for this module", sources_list, kind="info", hint="OpenShift AI 3.6 and Connectivity Link 1.5"),
            track_step=False,
        )
    )

    return "\n".join(parts)


def main() -> None:
    rail_items = [
        ("arch", "00", "Architecture & Map"),
        ("s1", "01", "Catalog & MCPLO"),
        ("s2", "02", "Deploy MCPServer"),
        ("s3", "03", "Set up the gateway"),
        ("s4", "04", "Register Servers"),
        ("s5", "05", "Virtual MCP Servers"),
        ("s6", "06", "OAuth / JWT AuthN"),
        ("s7", "07", "Tool AuthZ & Revoke"),
        ("s8", "08", "Audit Trail & OTel"),
        ("s9", "09", "E2E Validation"),
        ("guardrails", "10", "Guardrails"),
        ("rhoai36", "36", "What changed in 3.6"),
        ("troubleshoot", "TS", "Troubleshooting"),
        ("sources", "REF", "Sources"),
    ]

    badges_html = (
        '<span class="chip v">MCP Lifecycle Operator GA</span>'
        '<span class="chip tp">Gateway integration and catalog: Technology Preview</span>'
        '<span class="chip d">Three servers in mcp-server</span>'
        '<span class="chip dark">~100 min End-to-End</span>'
    )

    out = pt.render_subguide(
        module_id="mcp",
        page_title="03 · MCP Management",
        eyebrow="Red Hat OpenShift AI 3.6 · Red Hat Connectivity Link 1.5.1+ · Module 03",
        h1="MCP Management",
        subtitle='Deploy MCP servers, put them behind one gateway and check every tool call.',
        badges_html=badges_html,
        skus=[
            ("ICO_RH_OPENSHIFT", "OpenShift 4.22+"),
            ("ICO_RH_AI", "Red Hat OpenShift AI 3.6.0"),
            ("ICO_RH_CONNECTIVITY_LINK", "Connectivity Link 1.5.1+"),
        ],
        comps=[
            ("ICO_COMP_PLUGIN", "AI Hub MCP Catalog"),
            ("ICO_COMP_OPERATOR", "MCP Lifecycle Operator"),
            ("ICO_COMP_ORCHESTRATOR", "MCP Gateway"),
            ("ICO_COMP_OBSERVABILITY", "Audit & OTel"),
        ],
        verified_html="",
        sections_html=pt.cluster_execution("mcp") + '<p><a href="agent-management-runbook.html#mortgage-3730">Next: use these tools in an agent (mortgage example)</a></p>' + build_sections(),
        rail_items=rail_items,
        out_path=OUT_HTML,
    )

    res = pt.verify_html(out)
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
