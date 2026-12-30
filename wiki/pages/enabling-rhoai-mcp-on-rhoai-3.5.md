---
type: procedure
products: [rhoai, ocp]
versions: [rhoai-3.5, rhoai-3.6-ea2, ocp-4.22]
sources:
  - raw/rhoai/3.5/working-with-the-mcp-catalog.md#L167-284
  - https://github.com/opendatahub-io/rhoai-mcp#openshift-deployment
  - https://github.com/opendatahub-io/rhoai-mcp#usage-with-agent-harness
  - https://github.com/opendatahub-io/rhoai-mcp/tree/main/.claude/skills
  - https://github.com/red-hat-data-services/rhoai-mcp/blob/rhoai-3.6-ea.2/deploy/kustomize/base/params.env
  - https://github.com/red-hat-data-services/rhoai-mcp/blob/rhoai-3.6/deploy/kustomize/base/params.env
  - https://github.com/opendatahub-io/model-metadata-collection
verified: 2026-12-13
confidence: documented-plus-engineering
---

# Enabling OpenShift AI MCP (`rhoai-mcp`) on RHOAI 3.5

Deploy the OpenShift AI MCP server (`rhoai-mcp`) with multi-user OpenShift OIDC authentication on Red Hat OpenShift AI 3.5, optionally surface it in the RHOAI 3.5 MCP Catalog UI, connect an AI coding agent harness (Claude Code, Codex, OpenCode, Pi, or GitHub Copilot), and enable the Model Recommendation (`/navigator`) and Model Deployment (`/navigator-deploy`) skills.

## Published support guidance vs. engineering guidance

- **Published RHOAI 3.5 documentation:** The MCP Lifecycle Operator (`mcplifecycleoperator`) and AI Hub MCP Catalog (`mcpCatalog`) are **Technology Preview** (`v1alpha1` CRDs, no production SLA, not recommended for production; MCPLO requires **OpenShift 4.22+**). See [[mcp-in-rhoai-overview]] and [[enabling-the-mcp-lifecycle-operator]].
- **Engineering field guidance (not GA on 3.5):**
  - The MCP Catalog **Deploy** button is currently limited (it does not automate full multi-user OIDC RBAC, Service CA trust bundle, or external TLS Route wiring). Deploy `rhoai-mcp` via the Kustomize OpenShift OIDC overlay instead.
  - RHOAI 3.5's default `model-metadata-collection` data image predates `com.redhat/rhoai-mcp-server` (which ships out of the box in **RHOAI 3.6 EA2**). To show the RHOAI MCP card in the 3.5 Dashboard, build `opendatahub-io/model-metadata-collection` and substitute the catalog data container.
  - Engineering validates the RHDS downstream `params.env` branches (`rhoai-3.6-ea.2`, `rhoai-3.6`) or upstream `opendatahub-io/rhoai-mcp` (`main`) directly against RHOAI 3.5 clusters.

## Preconditions

- Red Hat OpenShift AI 3.5 installed (`oc get datasciencecluster`).
- **OpenShift 4.22+** if using `mcplifecycleoperator` + the `openshift-oidc-mcpserver` overlay. On **OCP 4.19–4.21**, skip MCPLO and use the standalone `openshift-oidc` overlay.
- Cluster administrator privileges (`cluster-admin`) for installation; standard user token (`oc whoami -t`) for verification and harness usage.
- Workstation CLIs: `oc`, `kustomize`, `git`, `curl`, `python3` (plus `podman`/`docker` if building the optional Step 2 metadata image).
- Red Hat registry pull secret for `registry.redhat.io` when using RHDS downstream images (`registry.redhat.io/rhoai/odh-rhoai-mcp-rhel9:...`); upstream `quay.io/opendatahub/odh-rhoai-mcp:odh-stable` is public.

## Procedure

### 1. Enable MCPLO & MCP Catalog UI (OCP 4.22+)

Follow [[enabling-the-mcp-lifecycle-operator]] to set `mcplifecycleoperator.managementState: Managed` on `DataScienceCluster` and `mcpCatalog: true` on `OdhDashboardConfig`.

### 2. Optional: Surface RHOAI MCP in the RHOAI 3.5 MCP Catalog

On RHOAI 3.6 EA2 this card ships out of the box. On RHOAI 3.5:

1. Clone `https://github.com/opendatahub-io/model-metadata-collection`, normalize `display_name` into `name` across `data/*-mcp-servers-catalog.yaml` (so the 3.5 UI shows human-readable titles instead of `com.redhat/...`), build with `podman build --platform linux/amd64`, and push to a cluster-reachable registry.
2. On RHOAI 3.5, `deploy/model-catalog` in `rhoai-model-registries` mounts the metadata image via initContainer **`catalog-data-init`** (`odh-model-metadata-collection-rhel9`, alongside `benchmark-data-init`). Patch it by name:
   ```bash
   oc patch deploy/model-catalog -n rhoai-model-registries --type=strategic \
     -p '{"spec":{"template":{"spec":{"initContainers":[{"name":"catalog-data-init","image":"<CUSTOM_METADATA_IMAGE>"}]}}}}'
   ```
   (Verify `ownerReferences` on `deploy/model-catalog` — if `model-registry-operator` reverts manual edits, override via the user-owned `mcp-catalog-sources` ConfigMap or ImageStream instead.)

### 3. Clone `rhoai-mcp` & pick `params.env`

| Source | `deploy/kustomize/base/params.env` | Pull credentials |
|---|---|---|
| `red-hat-data-services/rhoai-mcp` (`rhoai-3.6-ea.2`) | `RHOAI_MCP_IMAGE=registry.redhat.io/rhoai/odh-rhoai-mcp-rhel9:rhoai-3.6-ea.2` | `registry.redhat.io` pull secret |
| `red-hat-data-services/rhoai-mcp` (`rhoai-3.6`) | `RHOAI_MCP_IMAGE=registry.redhat.io/rhoai/odh-rhoai-mcp-rhel9:rhoai-3.6` | `registry.redhat.io` pull secret |
| `opendatahub-io/rhoai-mcp` (`main`) | `RHOAI_MCP_IMAGE=quay.io/opendatahub/odh-rhoai-mcp:odh-stable` | Public |

### 4. Deploy the OpenShift OIDC Kustomize overlay

```bash
# Recommended when MCPLO is Managed (OCP 4.22+):
kustomize build deploy/kustomize/overlays/openshift-oidc-mcpserver | oc apply -f -

# Standalone Deployment fallback (when MCPLO is Removed / OCP < 4.22):
# kustomize build deploy/kustomize/overlays/openshift-oidc | oc apply -f -
```

### 5. Allow `rhoai-mcp` to reach the Model Catalog

```bash
oc apply -f deploy/kustomize/overlays/openshift/networkpolicy.yaml
```

This creates `allow-rhoai-mcp-to-model-catalog` in `rhoai-model-registries` (TCP 8080/8443/443) so the embedded llm-d planner can fetch model benchmarks.

### 6. Connect an agent harness & mount Navigator skills

Register the Route (`https://<RHOAI_MCP_ROUTE>/mcp`) under the literal server key `rhoai-mcp` (required by the skills' tool references) with `Authorization: Bearer ${OCP_TOKEN}` (`$(oc whoami -t)`). Tested harnesses: **Claude Code**, **Codex**, **OpenCode**, **Pi**, and **GitHub Copilot** (see `https://github.com/opendatahub-io/rhoai-mcp#usage-with-agent-harness`).

For Model Recommendation (`/navigator`) and Model Deployment (`/navigator-deploy`), load `.claude/skills/navigator` and `.claude/skills/navigator-deploy` from `rhoai-mcp`:
- **Instant demo (zero install):** Launch `OCP_TOKEN=$(oc whoami -t) claude` from the root of the `rhoai-mcp` checkout.
- **Persistent mounting:** Symlink both directories into `~/.claude/skills/`, `~/.codex/skills/`, or `.agents/skills/`.

## Verification

```bash
export RHOAI_MCP_ROUTE=$(oc get route rhoai-mcp -n rhoai-mcp -o jsonpath='{.spec.host}')
curl -skf "https://${RHOAI_MCP_ROUTE}/health"
curl -skf "https://${RHOAI_MCP_ROUTE}/.well-known/oauth-protected-resource"
curl -sk -i -X POST "https://${RHOAI_MCP_ROUTE}/mcp" | head -n 5   # expect 401
TOKEN=$(oc whoami -t)
curl -sk -i -X POST \
  -H "Authorization: Bearer ${TOKEN}" \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-03-26","capabilities":{},"clientInfo":{"name":"verify","version":"1.0"}}}' \
  "https://${RHOAI_MCP_ROUTE}/mcp"
```

Expected: `/health` returns `200`, `/.well-known/oauth-protected-resource` returns OIDC metadata JSON, unauthenticated `POST /mcp` returns `401`, and authenticated `initialize` returns `200` with an `mcp-session-id` header.

## Rollback

```bash
rm -f ~/.claude/skills/navigator ~/.claude/skills/navigator-deploy \
      ~/.codex/skills/navigator  ~/.codex/skills/navigator-deploy
oc delete -f deploy/kustomize/overlays/openshift/networkpolicy.yaml --ignore-not-found
kustomize build deploy/kustomize/overlays/openshift-oidc-mcpserver | oc delete -f - --ignore-not-found
# Optional: oc rollout undo deploy/model-catalog -n rhoai-model-registries
```

## See also

- [[mcp-in-rhoai-overview]]
- [[enabling-the-mcp-lifecycle-operator]]
- [[deploying-mcp-servers-from-the-catalog]]
- [[rhoai-3.6-early-access]]
