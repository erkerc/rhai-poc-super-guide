---
type: procedure
products: [rhoai, rhcl]
versions: [rhoai-3.5, rhcl-1.4]
sources:
  - raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L440-500
  - raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L501-564
  - raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L290-378
verified: 2026-09-14
confidence: documented
---

# Enforcing guardrails on MCP gateway agent tool calls

**Technology Preview as of RHOAI 3.5** — not supported under production SLAs,
possibly not functionally complete, and not recommended for production by Red
Hat. It exists to gather feedback.
(raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L440-500)

Put [[nemo-guardrails]] in the path of **agent tool calls** at the gateway,
rather than in each agent. Define the rails once and every agent using the
[[mcp-gateway]] inherits them — PII leakage, prompt injection and content safety
enforced at infrastructure level. This is one of the two RHOAI features that
genuinely require the gateway; see [[mcp-in-rhoai-overview]].

For this use you can run NeMo Guardrails **standalone**, without the full
TrustyAI observability and explainability stack, which cuts resource overhead
when guardrail enforcement is all you want.
(raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L440-500)

## How the integration is assembled

You do not wire anything to the gateway. You set one field and the TrustyAI
operator does the rest, each reconcile:
(raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L440-500)

1. It scans `EnvoyFilter` resources in the gateway namespace for the **Inference
   Payload Processing (IPP)** `ext_proc` filter, identified by the sub-filter
   name `envoy.filters.http.ext_proc.bbr`.
2. IPP carries Body-Based Routing (BBR) plugins including `nemo-request-guard`
   and `nemo-response-guard` — external processing filters that intercept
   gateway traffic and route it to the NeMo Guardrails service.
3. When **both** the gateway and the BBR plugin are found, the operator creates
   an `EnvoyFilter` named **`mcp-sse-strip`** in the gateway namespace, inserted
   immediately after the BBR `ext_proc` filter in the chain. It converts MCP
   server responses from server-sent events to JSON, which NeMo Guardrails
   requires.

Lifecycle is fully operator-managed: auto-created when both prerequisites
appear; the workload selector auto-patched if the gateway name changes;
auto-deleted if you remove the `mcpGateway` field or either prerequisite
disappears; **discovery retried every 30 seconds**. So a prerequisite fixed
after the fact needs no re-apply — wait one cycle.

### Two discovery modes

- **Named lookup** — set both `name` and `namespace`. The operator finds the
  `MCPGatewayExtension` whose `targetRef.name` matches your `name`. Note the
  indirection: `name` is the Kubernetes `Gateway`, not the extension.
- **Zero-config auto-discovery** — set only `namespace`. The operator takes the
  **first** `MCPGatewayExtension` in that namespace. Fine with exactly one
  gateway; a lottery with two.

See [[mcpgatewayextension]] for the extension itself, which is one-per-namespace
and one-per-Gateway.

## Preconditions

(raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L501-564)

- RHOAI installed; TrustyAI `Managed` in the [[datasciencecluster]]. Optionally
  set `mCPGuardrailsOnlyMode=True` on the TrustyAI component for the standalone
  deployment described above.
- **A cluster administrator has installed the MCP gateway Operator** — an
  external prerequisite, called out as Important in the docs. See
  [[installing-the-mcp-gateway]].
- An MCP gateway deployed with a Kubernetes `Gateway` resource.
- The `MCPGatewayExtension` CRD from the RHCL MCP gateway available, and **at
  least one `MCPGatewayExtension` resource in the target namespace**.
- OpenShift Service Mesh or Istio with `EnvoyFilter` support at
  `networking.istio.io/v1alpha3`.
- The `nemo-request-guard` and `nemo-response-guard` BBR plugins installed in
  the gateway namespace.
- Permission to manage `NemoGuardrails` resources in your project namespace.

The TrustyAI operator's own RBAC is provisioned automatically at operator
install: the `nemo-guardrails-manager-role` ClusterRole carries read-only access
to `mcpgatewayextensions` and `gateways` for discovery, and full CRUD on
`envoyfilters` for managing `mcp-sse-strip`. You do not create it.

## Procedure

**1. Confirm the `MCPGatewayExtension` CRD and resources exist.**

```bash
oc get mcpgatewayextensions -n <gateway_namespace>
```

A list means you are fine. An error saying the resource type is not found means
the MCP gateway CRDs are not installed — go back to
[[installing-the-mcp-gateway]].

**2. Confirm the BBR plugin is present.**

```bash
oc get envoyfilters -n <gateway_namespace> \
  -o jsonpath='{range .items[*]}{.metadata.name}{"\n"}{end}'

oc get envoyfilters -n <gateway_namespace> -o yaml | grep "envoy.filters.http.ext_proc.bbr"
```

Output containing `envoy.filters.http.ext_proc.bbr` means the BBR plugin is
installed. The name of the EnvoyFilter is not what identifies it — the
sub-filter is.

**3. Write the CR.** `nemoguardrails-mcp.yaml`:

```yaml
apiVersion: trustyai.opendatahub.io/v1alpha1
kind: NemoGuardrails
metadata:
  name: <guardrails_name>
  namespace: <project_namespace>
  annotations:
    security.opendatahub.io/enable-auth: 'true'
spec:
  nemoConfigs:
    - name: <config_name>
      configMaps:
        - <configmap_name>
  template:
    pod:
      mcpGateway:
        name: <gateway_name>
        namespace: <gateway_namespace>
```

`<gateway_name>` is the Kubernetes `Gateway` named in the
`MCPGatewayExtension`'s `targetRef.name`. **Omit it** for zero-config
auto-discovery. `<gateway_namespace>` is where the `MCPGatewayExtension` lives.
The rails themselves come from `<configmap_name>` exactly as in
[[deploying-nemo-guardrails-with-an-llm]].

**4. Apply.**

```bash
oc apply -f nemoguardrails-mcp.yaml
```

**5. Wait for reconciliation** — discovery plus `EnvoyFilter` provisioning
typically completes within 30 seconds.

## Verification

All three, in order — the third is the one that proves traffic is actually
affected:
(raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L501-564)

```bash
oc get nemoguardrails <guardrails_name> -n <project_namespace> -o jsonpath='{.status.mcpGateway}'
```

Expected: `{"mcpGatewayFound":true}`

```bash
oc get nemoguardrails <guardrails_name> -n <project_namespace> -o jsonpath='{.status.bbrPlugin}'
```

Expected: `{"bbrPluginFound":true}`

```bash
oc get envoyfilters mcp-sse-strip -n <gateway_namespace>
```

Expected: the resource exists.

## Troubleshooting

```bash
oc get nemoguardrails <guardrails_name> -n <project_namespace> -o yaml
```

Read `status.mcpGateway` and `status.bbrPlugin`.
(raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L501-564)

| Symptom | Cause | Fix |
|---|---|---|
| `mcpGatewayFound: false`, error `MCP gateway not found: <name>` | the named `MCPGatewayExtension` does not exist, **or** its `targetRef` does not resolve to an existing `Gateway` | check both objects, not just the extension |
| `mcpGatewayFound: false`, error `MCP gateway not found in namespace: <namespace>` | no `MCPGatewayExtension` at all in that namespace | wrong namespace, or the gateway is not deployed |
| `bbrPluginFound: false` | no `EnvoyFilter` carrying `envoy.filters.http.ext_proc.bbr` in the gateway namespace | install the BBR plugin |
| `mcp-sse-strip` never created | one of the two above is still unresolved | the filter is provisioned only when **both** are detected |

Resolve the prerequisite and do nothing else — the operator retries every 30
seconds and completes on the next cycle.

For registration-side failures rather than discovery-side, see
[[troubleshooting-mcp-gateway-registration]].

## Rollback

Remove the `mcpGateway` field from the CR. The operator deletes `mcp-sse-strip`
on the next reconcile; tool calls then flow through the gateway unguarded. The
guardrails service itself keeps running and keeps serving its own endpoints.

## See also

- [[nemo-guardrails]]
- [[mcp-gateway]]
- [[mcpgatewayextension]]
- [[mcp-in-rhoai-overview]]
- [[installing-the-mcp-gateway]]
- [[configuring-playground-guardrails]]
- [[demo-mcp-tools-end-to-end]]
- red hat ai supportability matrix
