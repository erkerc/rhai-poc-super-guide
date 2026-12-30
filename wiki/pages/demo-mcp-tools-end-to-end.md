---
type: recipe
products: [rhoai, rhcl, ocp]
versions: [rhoai-3.5, rhcl-1.4, ocp-4.22]
sources:
  - raw/rhoai/3.5/working-with-the-mcp-catalog.md#L218-251
  - raw/rhoai/3.5/working-with-the-mcp-catalog.md#L301-341
  - raw/rhcl/1.4/install-the-mcp-gateway.md#L47-76
  - raw/rhcl/1.4/install-the-mcp-gateway.md#L320-333
  - raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L110-131
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L200-227
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L1234-1243
verified: 2026-08-30
confidence: documented
---

# MCP catalog, gateway and playground end to end

**Goal.** Stand up the whole MCP path on one cluster: deploy a tool server from
the AI Hub catalog, put it behind the governed MCP gateway, and drive it from
the gen AI playground — then layer RAG, guardrails and tracing onto the same
session.

**Audience.** Enablement or a customer workshop. One sitting.

**Everything here is Technology Preview**, and saved agents are Developer
Preview. Say so at the start, not at the end — see [[mcp-in-rhoai-overview]].

## Cluster prerequisites

| Need | Why |
|---|---|
| OCP **4.22+** | the MCP Lifecycle Operator's floor, tighter than the gateway's 4.19–4.22 |
| RHOAI 3.5 | everything |
| RHCL **1.4.1+** | 1.4.0 is deprecated and causes auth failures and gateway instability |
| GPU or a small CPU-servable model | the playground needs something to chat with |
| A tool-calling-capable model | see below — this is the step people skip |
| An identity provider (Keycloak) | only for parts 5–6 |

**Do the model check first.** A model that cannot call tools makes parts 4 and 7
fail silently, with no error text, halfway through the demo. Confirm before you
start:

```bash
oc get servingruntime <name> -n <ns> -o yaml | grep -A20 'args:'
```

You want `--enable-auto-tool-choice`, a `--tool-call-parser` matching the model
family, and `--chat-template` on an **absolute** `/opt/app-root/template/` path.
See [[playground-model-requirements]].

## Timing

| Part | Minutes |
|---|---|
| 1. Enable the lifecycle operator | 5 |
| 2. Deploy a server from the catalog | 5 |
| 3. Install the gateway | 20 |
| 4. Register the server, verify by protocol | 10 |
| 5. Authentication | 15 |
| 6. Authorization and revocation | 20 |
| 7. Playground: model, MCP, RAG, guardrails, tracing | 25 |

Parts 5–6 need a working IdP; drop them for a shorter session and the rest still
demonstrates the value.

---

## Part 1 — enable MCP server lifecycle management

```bash
oc get datasciencecluster
oc patch datasciencecluster default-dsc --type=merge \
  -p '{"spec":{"components":{"mcplifecycleoperator":{"managementState":"Managed"}}}}'
oc patch odhdashboardconfig odh-dashboard-config -n redhat-ods-applications \
  --type=merge -p '{"spec":{"dashboardConfig":{"mcpCatalog":true}}}'
```

Both switches. One alone gives you a hidden UI or a disabled button.

```bash
oc get pods -n redhat-ods-applications \
  -l app.kubernetes.io/name=mcp-lifecycle-operator
oc get datasciencecluster default-dsc \
  -o jsonpath='{.status.installedComponents.mcplifecycleoperator}'
```

Expected: a `Running` pod, and `true`.

Full detail: [[enabling-the-mcp-lifecycle-operator]].

## Part 2 — deploy a server from the catalog

**AI hub → MCP servers**. The support tier on each card — Red Hat, Partner,
Community — is worth pausing on with a customer; it is the difference between a
supported dependency and a best-effort one.

Open a server, review its tools, **Deploy MCP server** → **Deploy**.

```bash
oc get mcpservers -n <namespace>
```

Expected `READY True` and `ACCEPTED True`. Accepted-but-not-ready is an image
pull; on a disconnected cluster catalog server images may need mirroring that
the operator's own image did not.

Full detail: [[deploying-mcp-servers-from-the-catalog]].

**Say this out loud here:** the server is now running with **no rate limiting,
no access control and no policy enforcement**. That is the motivation for part 3
— do not skip the framing, it is the whole argument for the gateway.

## Part 3 — install the MCP gateway

Namespaces: `mcp-system` for the operator, `gateway-system` for the `Gateway`.

```bash
oc create ns mcp-system
oc apply -n mcp-system -f mcp-gateway-subscription.yaml   # Subscription + OperatorGroup
oc get crd | grep mcp.kuadrant.io
```

Then the `Gateway`. **Create both the `mcp` and `mcps` listeners now** — `mcps`
is where part 6's authorization policy attaches, and adding it later means
editing the Gateway and re-running the extension mid-demo.

```bash
oc describe gateway mcp-gateway -n gateway-system   # Accepted/Programmed True
```

Then the `MCPGatewayExtension` targeting `sectionName: mcp`:

```bash
oc wait --for=condition=Ready mcpgatewayextension/mcp-gateway-one -n mcp-system
oc get httproute mcp-gateway-route -n mcp-system
```

Prove the broker answers:

```bash
curl -X POST http://mcp.example.com:8001/mcp \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc": "2.0", "id": 1, "method": "initialize"}'
```

Expected `serverInfo.name` = `Kuadrant MCP Gateway`. **That string is the demo
beat** — it proves traffic reached the broker, not the backend.

Full detail: [[installing-the-mcp-gateway]].

## Part 4 — register the server behind the gateway

`HTTPRoute` first, then [[mcpserverregistration]] pointing at it. Choose the
prefix carefully: immutable, lowercase/digits/underscore only.

```bash
oc apply -f mcp-server-route.yaml
oc apply -f mcp-server-registration.yaml
oc get mcpsr -A
```

Expected `READY True` with a **non-zero** `TOOLS` count. Ready with zero tools
means a protocol or capability mismatch, not success —
[[troubleshooting-mcp-gateway-registration]].

Now the protocol verification, which is the most convincing part of the whole
demo because it shows the federation working:

```bash
curl -s -D /tmp/mcp_headers -X POST http://mcp.example.com:8001/mcp \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize",
       "params":{"protocolVersion":"2025-11-25","capabilities":{},
                 "clientInfo":{"name":"demo","version":"1.0.0"}}}'

SESSION_ID=$(grep -i "mcp-session-id:" /tmp/mcp_headers | cut -d' ' -f2 | tr -d '\r')

curl -X POST http://mcp.example.com:8001/mcp \
  -H "Content-Type: application/json" \
  -H "mcp-session-id: $SESSION_ID" \
  -d '{"jsonrpc":"2.0","id":2,"method":"tools/list"}'
```

Expected: the catalog server's tools, **prefixed**. Point at the prefix — that
is the aggregation working.

Register a second server and re-run `tools/list` to show one endpoint carrying
two servers. Then add an [[mcpvirtualserver]] and re-run with
`-H "X-Mcp-Virtualserver: mcp-system/dev-tools"` to show the curated list.
Emphasise that this filters discovery only; it is not access control.

Full detail: [[registering-mcp-servers-with-the-gateway]],
[[creating-virtual-mcp-servers]].

## Part 5 — authentication

`AuthPolicy` on the **`mcp`** listener, plus the `OAUTH_*` environment variables
on the broker.

```bash
curl http://mcp.example.com:8001/.well-known/oauth-protected-resource   # 200
curl -v http://mcp.example.com:8001/mcp -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'                   # 401
```

Both calls matter: discovery open, everything else closed. A `200` on the second
means the policy is not enforced.

Full detail: [[configuring-mcp-gateway-authentication]].

## Part 6 — authorization and revocation

`AuthPolicy` on the **`mcps`** listener. The Keycloak client ID must be exactly
`<namespace>/<name>` of the `MCPServerRegistration`.

Demo arc, in this order:

1. User with the role calls the tool — works.
2. Remove the role in Keycloak, **log out and back in** for a fresh token, call
   again — denied, with that misleading
   `likely a legacy SSE server` message. Explain that it is an authorization
   denial.
3. Point out the tool is **still in `tools/list`**.
4. Configure trusted headers — ECDSA pair, replacement `AuthPolicy` (**delete,
   do not apply**), `trustedHeadersKey` on the extension — and show it now
   vanishes from the list.

State the honest limitation: you cannot revoke an in-flight token. Revocation
lands when the token is reissued, and the lever is the IdP's access-token
lifespan.

Full detail: [[configuring-mcp-gateway-authorization]],
[[revoking-mcp-tool-access]].

## Part 7 — the playground

(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L200-227)

Prerequisites: `genAiStudio: true`, OGX Operator `Managed`, a project, a
connection, and a model deployed **with Add as AI asset endpoint checked**. That
checkbox is the single most common reason a running model is missing from the
selector.

1. **Gen AI studio → Playground** → select project → **Create playground**.
   Select an **Inference** model and an **Embedding** model — you need the
   second one for RAG later.
2. Toggle **Enable tracing** in the dialog footer if the observability stack and
   `genAiTracing` are configured.
3. **Create**.

Then, in one session:

- **Model tab** — send a prompt. Vary temperature: 0 for deterministic, 0.7
  balanced, above 1 to show it degrade.
- **MCP tab** — authorize the servers and ask a question that needs a tool.
  An empty tab means MCP servers are not configured cluster-side.
- **Knowledge tab** — upload a PDF, ask something the model cannot know. If it
  answers from training data, add "You MUST use the `knowledge_search` tool" to
  the **Prompt** tab. That recovery is worth demonstrating deliberately rather
  than hoping it does not happen.
- **Guardrails tab** — pick a guardrail model, enable input and output. Send a
  safe prompt, then a prompt injection attempt. Remember **New Chat** after an
  input block.
- **Show metrics** under a response — latency, tokens, TTFT.
- **View trace** → MLflow. Walk the span tree: root `CHAIN` span
  (`gen-ai-bff`), `GUARDRAIL` children, OGX inference spans. This is where the
  guardrail cost becomes visible rather than asserted.
- **Compare** — two models, same prompt. Warn first: it clears chat history and
  cannot be undone.
- **View code** — the Python template, carrying the model, MCP tools and RAG
  files. Note it is a starting point, not a runnable script.
- Optional, Developer Preview: **Save agent**, then **Load agent**. Mention that
  guardrail settings are **not** captured.

Full detail: [[configuring-a-genai-playground]],
[[using-rag-in-the-playground]], [[configuring-playground-guardrails]],
[[enabling-playground-tracing]],
[[saving-playground-prompts-and-agents]].

---

## What tends to go wrong on stage

| Symptom | Almost always |
|---|---|
| Model ignores RAG documents | prompt does not force the search tool |
| Model emits raw `<tool_call>` | missing `--tool-call-parser` / `--chat-template` |
| MCP tab empty | no cluster-side MCP server configuration |
| Model missing from selector | deployed without **Add as AI asset endpoint** |
| Authorization not enforced | policy on `mcp` instead of `mcps` |
| `CREDENTIALS` column blank | Secret missing `mcp.kuadrant.io/secret: "true"` |
| Old policy still active after an edit | `oc apply` merged it — delete and create |
| Extension times out | read the condition **reason**, do not re-wait |
| Playground failed post-upgrade | inline Milvus; delete and recreate |

[[troubleshooting-the-genai-playground]] and
[[troubleshooting-mcp-gateway-registration]] carry the diagnostics.

## Documentation gap to flag

The RHOAI 3.5 playground guide repeatedly links to a *Configuring Model Context
Protocol servers* section that is **not present** in the guide as captured in
`raw/`, and its chapter numbering skips 14. For the playground tools, see module 04 of the guide.

## Teardown

```bash
oc delete mcpserverregistration --all -n mcp-test
oc delete mcpgatewayextension mcp-gateway-one -n mcp-system
oc delete mcpserver --all -n <namespace>
oc patch datasciencecluster default-dsc --type=merge \
  -p '{"spec":{"components":{"mcplifecycleoperator":{"managementState":"Removed"}}}}'
oc get mcpservers --all-namespaces    # confirm cleanup actually happened
```

Delete the playground from its action menu — remembering it goes for **every**
user in the project and takes the pgvector PVC with it.

## See also

- [[mcp-in-rhoai-overview]]
- [[mcp-gateway]]
- [[gen-ai-playground]]
- [[demo-llm-d-cache-aware-routing]]
