---
type: procedure
products: [rhoai, ocp]
versions: [rhoai-3.5, ocp-4.22]
sources:
  - raw/rhoai/3.5/working-with-the-mcp-catalog.md#L218-251
  - raw/rhoai/3.5/working-with-the-mcp-catalog.md#L252-284
verified: 2026-08-30
confidence: documented
---

# Enabling the MCP Lifecycle Operator

Technology Preview. Two switches, both required: the DSC component, and the
dashboard feature flag. Turning on only the first leaves the catalog UI hidden;
only the second leaves the **Deploy MCP server** button disabled.
(raw/rhoai/3.5/working-with-the-mcp-catalog.md#L218-251)

See [[mcp-lifecycle-operator]] for what it is and its Technology Preview limits.

## Preconditions

- RHOAI 3.5 on **OpenShift 4.22 or later** — a tighter floor than the rest of
  the MCP stack. See [[mcp-in-rhoai-overview]].
- Cluster administrator privileges, `oc` installed.

## Procedure

```bash
oc get datasciencecluster
```

Use the name that returns; `default-dsc` below is a convention, not a
guarantee.

```bash
oc patch datasciencecluster default-dsc --type=merge \
  -p '{"spec":{"components":{"mcplifecycleoperator":{"managementState":"Managed"}}}}'

oc patch odhdashboardconfig odh-dashboard-config -n redhat-ods-applications \
  --type=merge -p '{"spec":{"dashboardConfig":{"mcpCatalog":true}}}'
```

The component can also be enabled from the OpenShift web console. See
[[installing-rhoai-components]] and [[datasciencecluster]].

On a cluster where MaaS or other partial-object patching is in play, the same
server-side-apply caution as [[maas-dashboard-features]] applies to
`OdhDashboardConfig` — a merge patch here replaces the field rather than merging
a nested structure, which is fine for a single boolean but not for lists.

## Verification

```bash
oc get pods -n redhat-ods-applications \
  -l app.kubernetes.io/name=mcp-lifecycle-operator
```

Expected: at least one pod `Running`, e.g.
`mcp-lifecycle-operator-<id>  1/1  Running  0  2m`.

```bash
oc get datasciencecluster default-dsc \
  -o jsonpath='{.status.installedComponents.mcplifecycleoperator}'
```

Expected: `true`.

In the dashboard, **AI hub → MCP servers** should now be present and the
**Deploy MCP server** button enabled on a server's detail page.

## Disabling

Disabling removes the operator and everything it manages. `MCPServer` CRs and
the servers they run **might** be cleaned up automatically — the docs hedge, so
confirm rather than assume. Developers lose the ability to deploy from the
catalog immediately.
(raw/rhoai/3.5/working-with-the-mcp-catalog.md#L252-284)

```bash
oc patch datasciencecluster default-dsc --type=merge \
  -p '{"spec":{"components":{"mcplifecycleoperator":{"managementState":"Removed"}}}}'

# optional: hide the catalog UI too
oc patch odhdashboardconfig odh-dashboard-config -n redhat-ods-applications \
  --type=merge -p '{"spec":{"dashboardConfig":{"mcpCatalog":false}}}'
```

Verify the teardown, all three:

```bash
oc get pods -n redhat-ods-applications \
  -l app.kubernetes.io/name=mcp-lifecycle-operator     # no output
oc get datasciencecluster default-dsc \
  -o jsonpath='{.status.installedComponents.mcplifecycleoperator}'   # false
oc get mcpservers --all-namespaces                     # No resources found
```

A missing `installedComponents` field means the component is not installed, and
is as good as `false`. The third command is the one that matters — it is what
tells you whether the automatic cleanup actually happened.

## See also

- [[mcp-lifecycle-operator]]
- [[deploying-mcp-servers-from-the-catalog]]
- [[datasciencecluster]]
- [[mcp-in-rhoai-overview]]
