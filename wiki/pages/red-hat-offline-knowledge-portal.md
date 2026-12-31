---
type: component
products: [rhokp, rhel, ocp, rhoai]
versions: [rhokp-1.2, rhokp-1.3.0]
sources:
  - https://docs.redhat.com/en/documentation/red_hat_offline_knowledge_portal/1/whats_new-new_features (fetched 2026-12-07 via redhat-docs MCP)
  - https://docs.redhat.com/en/documentation/red_hat_offline_knowledge_portal/1/integrate-rhokp_mcp_server_overview (fetched 2026-12-07 via redhat-docs MCP)
  - https://docs.redhat.com/en/documentation/red_hat_offline_knowledge_portal/1/integrate-configuring_ai_tools_for_rhokp_mcp_server (fetched 2026-12-07 via redhat-docs MCP)
  - https://docs.redhat.com/en/documentation/red_hat_offline_knowledge_portal/1/integrate-searching_rhokp_from_your_ide (fetched 2026-12-07 via redhat-docs MCP)
  - https://docs.redhat.com/en/documentation/red_hat_offline_knowledge_portal/1/install-proc_launching_rhokp (fetched 2026-12-07 via redhat-docs MCP)
  - https://docs.redhat.com/en/documentation/red_hat_offline_knowledge_portal/1/install-customize_your_red_hat_offline_knowledge_portal_deployment (fetched 2026-12-07 via redhat-docs MCP)
  - https://docs.redhat.com/en/documentation/red_hat_offline_knowledge_portal/1/install-launch_the_red_hat_offline_knowledge_portal_without_an_access_key (fetched 2026-12-07 via redhat-docs MCP)
verified: 2026-12-31
confidence: documented
---

# Red Hat Offline Knowledge Portal (RHOKP)

The **Red Hat Offline Knowledge Portal (RHOKP)** (`registry.redhat.io/offline-knowledge-portal/rhokp-rhel9`, OCI image for `x86_64` and `aarch64`) packages Red Hat product documentation (10,000+ documents), Knowledgebase articles and solutions (160,000+), CVEs, errata, and product lifecycle pages into a single offline-capable container. As of **v1.2.13**, its offline RAG knowledge base also indexes OpenShift layered products including Red Hat OpenShift AI, OpenShift Data Foundation, OpenShift GitOps, Red Hat Lightspeed, and OpenShift Logging (`whats_new-new_features`, fetched 2026-12-07).

## Built-in MCP server (as of v1.3.0)

Starting in **RHOKP v1.3.0**, the container includes a built-in, stateless **Model Context Protocol (MCP)** server (`whats_new-new_features`, `integrate-rhokp_mcp_server_overview`, fetched 2026-12-07):

- **Endpoint:** `<rhokp_url>/mcp` (for example, `http://localhost:8080/mcp` or `https://rhokp.example.com/mcp`). Enabled by default with no extra container or configuration flag required.
- **Transport:** Streamable HTTP (`streamable-http` / `http`) with JSON responses. Compatible with standard Streamable HTTP MCP clients (Antigravity, Claude Code, VS Code, Cursor).
- **Architecture:** Stateless — no session affinity or sticky sessions required across multiple replicas.
- **Authentication:** None built-in; any client able to reach `/mcp` can query it. Restrict access at the deployment layer via reverse proxy, API gateway, or network policy (or register behind [[mcp-gateway]] using [[registering-external-mcp-servers]]).
- **Capabilities:** Exposes a hybrid lexical + semantic search tool across product documentation, CVEs, and errata/security advisories, with optional filtering by product identifier (listable at `<rhokp_url>/rag/products/`) and version strings. Default limit is 5 results per query (max 20) (`integrate-searching_rhokp_from_your_ide`, fetched 2026-12-07).
- **Version boundary (tested 2026-12-07):** Older **v1.2** `rhokp-rhel9` images (`cpe:/a:redhat:offline_knowledge_portal:1.2::el9`) do **not** include the built-in `/mcp` route (`http://localhost:8080/mcp` returns HTTP `404`). Upgrade to v1.3.0+ for built-in `/mcp`.

## Single-system Podman deployment

Minimum per-pod requirements: **1 CPU core, 1 GB RAM, 50 GB disk**; recommended: **2 CPU cores, 2 GB RAM, 75 GB disk** (`install-proc_launching_rhokp`, fetched 2026-12-07).

```bash
podman login registry.redhat.io
podman pull registry.redhat.io/offline-knowledge-portal/rhokp-rhel9:latest

podman run -d --name rhokp \
  -p 8080:8080 -p 8443:8443 \
  -e "ACCESS_KEY=<your_personal_access_key>" \
  registry.redhat.io/offline-knowledge-portal/rhokp-rhel9:latest
```

Wait ~30 seconds, then access `http://localhost:8080` or `https://localhost:8443` (self-signed cert) and `http://localhost:8080/mcp` on v1.3.0+.

### Environment variables

From `install-customize_your_red_hat_offline_knowledge_portal_deployment` (fetched 2026-12-07):

| Variable | Values | Purpose |
|---|---|---|
| `ACCESS_KEY` | Personal access key from `https://access.redhat.com/offline/access/` (requires a Red Hat Satellite subscription to generate, though Satellite itself need not be installed) | Unlocks encrypted Knowledgebase solutions, articles, and the search index. Without it, the container still launches (after a 10-second warning countdown) with docs, lifecycle pages, CVEs, and Security Data API only. **Observed 2026-12-31:** the current image also searches without a key; its log says that only solutions and articles need one. |
| `ONLINE_VIEW` | `true` / `false` | Displays an "Online View" link to `access.redhat.com` / `docs.redhat.com`. |
| `SOLR_MEM` | JVM heap size (e.g., `4g`; default `1g`) | Sets `-Xms` and `-Xmx` for the Solr JVM. |
| `UNCLASSIFIED_BANNER` | `true` / `false` | Displays a green `UNCLASSIFIED` banner (government environments). |

## macOS / Apple Silicon (Podman VM) tested notes (`confidence: tested`, 2026-12-07)

1. **Podman VM memory (`Memory: 2048` OOMs on pull):** Pulling the ~11.2 GB `rhokp-rhel9` v1.3+ image in the default 2 GB `podman-machine-default` VM triggers the Linux OOM killer on `podman.service`, surfacing on macOS as `Error: failed to decode message from stream: unexpected EOF`. Raise VM memory to 8 GB (`podman machine set --memory 8192 podman-machine-default`) before pulling.
2. **Solr refuses to start (`503` on `/solr` and `/mcp`) due to OpenJDK 21 SVE warning:** On Apple Silicon (`aarch64` under `vfkit`), `java -version` prints `OpenJDK 64-Bit Server VM warning: Unable to get SVE vector length on this system. Disabling SVE. Specify -XX:UseSVE=0 to shun this warning.` on line 1. `/opt/solr/bin/solr` parses line 1 (after `grep -v '_OPTIONS'`) for the Java major version, gets an empty string, and aborts (`Your current version of Java is too old to run this version of Solr.`). That prevents Solr (`127.0.0.1:8983`) and the built-in MCP server (`mimcp` on `127.0.0.1:3001`) from starting, causing HTTP `503` on both `/solr/...` and `/mcp`.
   - **Fix:** Pass `-e JAVA_TOOL_OPTIONS="-XX:UseSVE=0"` to `podman run`. Solr's `grep -v '_OPTIONS'` strips the `Picked up JAVA_TOOL_OPTIONS` line while `-XX:UseSVE=0` suppresses the SVE warning, allowing Solr (`8983`) and `mimcp` (`3001`, tool `search`) to start cleanly.
3. **`mimcp` crashes PID 1 (`ExitCode=132`, `SIGILL`) on the first MCP `search` call:** On Apple M4 (`vfkit`), `/proc/cpuinfo` advertises `sve2`/`svebf16`/`svei8mm`, causing `mel`'s statically linked `tract-linalg` (0.23.10) ONNX embedding engine to execute an SVE2 instruction and terminate PID 1 with `SIGILL`.
   - **Fix:** Also pass `-e TRACT_SVE_DISABLE=1 -e TRACT_SME_DISABLE=1` to `podman run`. Verified live with `rhokp` MCP `search` returning Red Hat OpenShift AI 3.5 hybrid-search results (`200 OK`, no crash).

### Full macOS / Apple Silicon `podman run` command (`confidence: tested`, 2026-12-07)

```bash
podman run -d --name rhokp \
  -p 8080:8080 -p 8443:8443 \
  -e "ACCESS_KEY=<your_personal_access_key>" \
  -e JAVA_TOOL_OPTIONS="-XX:UseSVE=0" \
  -e TRACT_SVE_DISABLE=1 \
  -e TRACT_SME_DISABLE=1 \
  registry.redhat.io/offline-knowledge-portal/rhokp-rhel9:latest
```

*(Replace `:latest` with a pinned build tag such as `:1796318326` when running a specific v1.3.0+ snapshot; omit `-e "ACCESS_KEY=..."` only if you do not need Solr search or Knowledgebase solutions/articles.)*

## Global MCP client configuration (`confidence: tested`, 2026-12-07)

- **Antigravity** (`~/.gemini/config/mcp_config.json`):
  ```json
  "rhokp": {
    "url": "http://localhost:8080/mcp"
  }
  ```
- **Claude Code** (`~/.claude.json`, user scope):
  ```bash
  claude mcp add --transport http --scope user rhokp http://localhost:8080/mcp
  ```
- **Codex** (`~/.codex/config.toml`):
  ```toml
  [mcp_servers.rhokp]
  url = "http://localhost:8080/mcp"
  ```
- **Claude Desktop** (`~/Library/Application Support/Claude/claude_desktop_config.json`, via `mcp-remote` stdio bridge):
  ```json
  "rhokp": {
    "command": "npx",
    "args": ["-y", "mcp-remote", "http://localhost:8080/mcp", "--allow-http", "--transport", "http-only"]
  }
  ```

### Verified Red Hat AI product coverage in RHOKP v1.3.0 (`rhokp-rhel9:1796318326`, tested 2026-12-07)

`registry.redhat.io/offline-knowledge-portal/rhokp-rhel9` is the sole RHOKP container image on `registry.redhat.io` and bundles all supported Red Hat products. Other related images on `registry.redhat.io` serve separate roles (verified via `podman search`, 2026-12-07): `registry.redhat.io/rhoai/odh-rhoai-mcp-rhel9` is a live-cluster RHOAI MCP server (not offline docs), while `registry.redhat.io/odf4|odf5/odf-lightspeed-rag-content-rhel9` and `registry.redhat.io/rhdh/rhdh-rag-content-rhel9` provide Lightspeed RAG content for ODF and Developer Hub only. Note that the top-level **Red Hat AI 3** umbrella hub (`/documentation/en-us/red_hat_ai/3/`) displays *"This content is not included."* on cross-product/external links (such as Learning Hub), while the actual Red Hat AI product documentation is included under the individual product entries:

| Product (Web UI / Solr `portal`) | MCP `product` slug (`portal-rag`) | Web docs (versions) | MCP/RAG chunks |
|---|---|---|---|
| Red Hat OpenShift AI Self-Managed | `red_hat_openshift_ai_self-managed` | 182 (`3.5`, `3.4`, `3.3`, `3.2`, `2.25`, `2.16`) | 959 (`3.5`, `2.25`) |
| Red Hat AI Inference | `red_hat_ai_inference` | 38 (`3.5`, `3.4`) | 210 (`3.5`) |
| Red Hat AI Inference Server | `red_hat_ai_inference_server` | 33 (`3.0`–`3.4`) | 21 (`3.4`) |
| Red Hat Enterprise Linux AI | `red_hat_enterprise_linux_ai` | 24 (`1.5`, `3.0`, `3.2`–`3.5`) | 27 (`3.5`) |
| Red Hat AI Enterprise | `red_hat_ai_enterprise` | 4 (`3`) | 73 (`3`) |
| Red Hat AI | `red_hat_ai` | 3 (`3`) | 44 (`3`) |
| Red Hat OpenShift Lightspeed | `red_hat_openshift_lightspeed` | 13 (`2.0`, `1.0`) | 78 (`2.0`, `1.0`) |

Additionally, 427 Knowledgebase solutions (`documentKind=solution`) match OpenShift AI / Red Hat AI / RHOAI keyword queries, though KB solutions in RHOKP do not populate the `product` facet filter in Solr.

## OpenShift deployment & external MCP exposure

- **Architecture & scaling (documented):** RHOKP's `/mcp` endpoint is stateless and requires no session affinity across replicas (`integrate-rhokp_mcp_server_overview`, queried 2026-12-09 via `rhokp` MCP). Minimum per-pod sizing is 1 CPU / 1 GB RAM / 50 GB disk; recommended is 2 CPU / 2 GB RAM / 75 GB disk (`install-proc_installing_rhokp`, queried 2026-12-09 via `rhokp` MCP).
- **Security & EULA (documented):** `/mcp` has **no built-in authentication** (`integrate-rhokp_mcp_server_overview`), and the RHOKP EULA prohibits publicly sharing solutions/articles (`install-make_red_hat_expert_knowledge_available_in_offline_environments`). When exposing externally on OpenShift, protect the endpoint using one of:
  1. **Red Hat Connectivity Link (RHCL) [[mcp-gateway]]** (recommended for OAuth/OIDC + audit trail — see [[registering-mcp-servers-with-the-gateway]] and [[configuring-mcp-gateway-authentication]]),
  2. An `oauth-proxy` / reverse proxy sidecar, or
  3. An OpenShift `Route` (`tls.termination: edge`, `insecureEdgeTerminationPolicy: Redirect`) restricted with `haproxy.router.openshift.io/ip_allowlist` to corporate/VPN CIDRs.
- **OpenShift runtime notes (tested on `x86_64` OpenShift via `MCPServer` `mcp.x-k8s.io/v1beta1`, 2026-12-28):**
  - Runs as `uid=1001(default) gid=0(root)` (`restricted-v2` SCC compatible; omit `runAsUser` so OpenShift assigns an arbitrary UID; do **not** set `readOnlyRootFilesystem: true` because RHOKP unpacks the encrypted Solr index into `/opt/solr/server/solr`).
  - Unpacks the encrypted Solr index at startup (~5.6 GB under `/opt/solr/server/solr`); budget `ephemeral-storage` requests/limits accordingly (e.g., `6Gi`–`10Gi`) and configure `readinessProbe` on `GET /solr/portal-rag/select?q=*:*&rows=0` (port `8080`, `initialDelaySeconds: 30`, `failureThreshold: 18`) and `livenessProbe` on `/` (`initialDelaySeconds: 60`) to cover the ~30–60s unpack/Solr/embedding-model boot window. (Note `/solr/portal-rag/admin/ping` returns `404` through Apache `8080`.)
  - When deploying via [[mcp-lifecycle-operator]] (`mcp.x-k8s.io/v1beta1` `MCPServer` CR), set `spec.mcp.stateless: true` (yields `SessionAffinity: None` on the generated Service), `spec.config.port: 8080`, `spec.config.path: /mcp`, `ACCESS_KEY` via `secretKeyRef`, and `spec.network.ingressFrom` (including `namespaceSelector.matchLabels["network.openshift.io/policy-group"]: ingress` when exposing via an OpenShift `Route` under `--network-policy-default-posture=restricted`). Verified `Accepted=True`, `Available=True`, `Verified=True` (`mimcp` v0.1.0, `tools: true`).
  - `JAVA_TOOL_OPTIONS="-XX:UseSVE=0"` and `TRACT_SVE_DISABLE=1` are only needed on Apple Silicon `vfkit` VMs — omit them on `x86_64` OpenShift nodes.
  - **RHOAI GenAI Playground (`gen-ai-ui`) incompatibility (`HTTP 405` on `GET /mcp`, tested 2026-12-28):** RHOKP's stateless `mimcp` only allows `POST` on `/mcp` (`allow: POST`) and returns `405 Method Not Allowed` to `GET /mcp` and `DELETE /mcp`. `gen-ai-ui`'s Go MCP client succeeds on `POST /mcp` (`initialize` → `200`, `notifications/initialized` → `202`), but then unconditionally opens a standalone SSE stream via `GET /mcp`, retries 5 times on `405`, and fails the Playground connection check (`standalone SSE request failed (session ID: ): connection failed after 5 attempts: Get ".../mcp": HTTP 405: Method Not Allowed`). Also use `"transport": "streamable-http"` (not `"http"`) in `redhat-ods-applications/gen-ai-aa-mcp-servers`. Workaround: front `http://rhokp.<ns>.svc.cluster.local:8080/mcp` with a lightweight proxy that forwards `POST /mcp`, returns `200 text/event-stream` (idle keep-alive) to `GET /mcp`, and returns `204` to `DELETE /mcp` (or front behind an MCP gateway that handles standalone SSE). See [[troubleshooting-the-genai-playground]].

## Related pages

- [[search-tools-for-agents]] — the portal behind a bridge for the 3.6 Playground, and web search
- [[mcp-in-rhoai-overview]] — distinguishes RHOAI/RHCL MCP infrastructure from individual MCP servers
- [[registering-external-mcp-servers]] — how to front an external Streamable HTTP MCP server such as RHOKP behind [[mcp-gateway]]
- [[maas-disconnected-and-proxy-install]] — disconnected deployment considerations in OpenShift AI environments
