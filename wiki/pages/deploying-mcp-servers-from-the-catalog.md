---
type: procedure
products: [rhoai, ocp]
versions: [rhoai-3.5, ocp-4.22]
sources:
  - raw/rhoai/3.5/working-with-the-mcp-catalog.md#L301-341
  - raw/rhoai/3.5/working-with-the-mcp-catalog.md#L342-363
  - raw/rhoai/3.5/working-with-the-mcp-catalog.md#L364-384
  - raw/rhoai/3.5/working-with-the-mcp-catalog.md#L385-405
  - raw/rhoai/3.5/working-with-the-mcp-catalog.md#L406-422
verified: 2026-08-30
confidence: documented
---

# Deploying MCP servers from the MCP Catalog

Technology Preview. The catalog carries pre-curated MCP servers from Red Hat,
partners and the community, so a developer gets a running server without
sourcing an image or writing manifests.
(raw/rhoai/3.5/working-with-the-mcp-catalog.md#L301-341)

## Preconditions

- An administrator has run [[enabling-the-mcp-lifecycle-operator]].
- Standard user role or better on an RHOAI project, dashboard access.
- If the server needs a service account, a `ServiceAccount` already exists in
  your namespace. Create it before you start — the deploy dialog references it
  but does not create it.

## Deploy

1. **AI hub → MCP servers**.
2. Browse. Each card shows name, description, supported tools and support tier:

   | Tier | Means |
   |---|---|
   | Red Hat | fully supported by Red Hat |
   | Partner | supported by the technology partner maintaining it |
   | Community | best-effort, open source community |

3. Filter by deployment mode or supported transport protocols.
4. Open the server. Review the tools it exposes, its capabilities, and whether
   it needs a service account.
5. **Deploy MCP server**. Disabled means the lifecycle operator is not enabled.
6. In the dialog, review the **YAML configuration**. For a server needing a
   service account, set it under `runtime` → `security`:

   ```yaml
   spec:
     runtime:
       security:
         serviceAccountName: <service_account_name>
   ```

7. **Deploy**. The catalog submits to the operator, which creates an `MCPServer`
   CR in your namespace and provisions the Deployment and Service.

### Verification

```bash
oc get mcpservers -n <namespace>
```

```
NAME               READY  ACCEPTED  IMAGE  PORT  ADDRESS  AGE
<mcp_server_name>  True   True      ...    ...   ...      2m
```

Then confirm it appears under **AI hub → MCP servers → Deployments**.

Note the two columns: `ACCEPTED` says the operator took the spec, `READY` says
the workload is actually up. Accepted-but-not-ready points at the pod, usually
an image pull — relevant on disconnected clusters, where catalog server images
may need mirroring the operator's own image did not require. See
[[mcp-lifecycle-operator]].

## Upgrade

Dashboard: **AI hub → MCP servers → Deployments** → the server → **Edit** →
select the new version → save. Or edit the `MCPServer` CR directly.
(raw/rhoai/3.5/working-with-the-mcp-catalog.md#L342-363)

```bash
oc get mcpservers <mcp_server_name> -n <namespace>   # READY True
```

## Scale

```bash
oc patch mcpserver <mcp_server_name> -n <namespace> \
  --type=merge -p '{"spec":{"runtime":{"replicas":<replica_count>}}}'
```

`0` scales to zero. `oc explain mcpserver.spec.runtime` lists every runtime
field for the installed CRD version — worth running, since `v1alpha1` fields can
move between releases.
(raw/rhoai/3.5/working-with-the-mcp-catalog.md#L364-384)

**Scaling up alone usually achieves nothing.** The operator assumes MCP servers
are stateful and sets `SessionAffinity: ClientIP`, pinning each client to one
pod, so existing connections do not spread across new replicas. For a server
that genuinely holds no per-client state:

```bash
oc patch mcpserver <mcp_server_name> -n <namespace> --type=merge \
  -p '{"spec":{"mcp":{"stateless":true},"runtime":{"replicas":<replica_count>}}}'
```

Only set `stateless: true` when the server itself declares it is stateless. The
operator runs the workload but does not manage session state inside it; if the
server keeps state, that is the server's problem and `SessionAffinity: None`
will surface it as intermittent failures.

### Verification

```bash
oc get mcpservers <mcp_server_name> -n <namespace> \
  -o jsonpath='{.spec.runtime.replicas}{"\n"}'
oc get mcpservers <mcp_server_name> -n <namespace>
```

## Monitor

```bash
oc get mcpservers -n <namespace>
oc describe mcpserver <mcp_server_name> -n <namespace>
```

Look for a condition with `type: Ready` and `status: True`.
(raw/rhoai/3.5/working-with-the-mcp-catalog.md#L406-422)

## Remove

Dashboard: **Deployments** tab → action menu → **Delete**. Or:

```bash
oc delete mcpserver <mcp_server_name> -n <namespace>
oc get mcpservers -n <namespace>
```

The operator cleans up the Deployment, Service and its other managed resources.
(raw/rhoai/3.5/working-with-the-mcp-catalog.md#L385-405)

## What this does not give you

A deployed server has no rate limiting, no access control and no policy
enforcement — the lifecycle operator provides none. Put it behind the
[[mcp-gateway]] via [[registering-mcp-servers-with-the-gateway]] if you need
any of that.

## See also

- [[mcp-lifecycle-operator]]
- [[enabling-the-mcp-lifecycle-operator]]
- [[registering-mcp-servers-with-the-gateway]]
- [[mcp-in-rhoai-overview]]
