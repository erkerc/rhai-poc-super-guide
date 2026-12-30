---
type: error
products: [rhcl, rhoai, ocp]
versions: [rhcl-1.4, rhoai-3.5]
sources:
  - raw/rhcl/1.4/install-the-mcp-gateway.md#L29-46
  - raw/rhcl/1.4/install-the-mcp-gateway.md#L98-123
  - raw/rhcl/1.4/install-the-mcp-gateway.md#L124-144
  - raw/rhcl/1.4/install-the-mcp-gateway.md#L174-229
  - raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L49-74
  - raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L194-214
  - raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L514-534
  - raw/rhoai/3.5/working-with-the-mcp-catalog.md#L99-132
verified: 2026-08-30
confidence: documented
---

# Troubleshooting MCP gateway and server registration

Keyed by what the cluster or the protocol tells you. Most failures here are
name-matching between two objects that have to agree and do not.

## MCPGatewayExtension never goes Ready

**Symptom.**

```
error: timed out waiting for the condition on mcpgatewayextensions/mcp-gateway-one
```

**Diagnose.** The condition reason names the cause; do not retry the wait.

```bash
oc get mcpgatewayextension <name> -n <mcp_system> \
  -o jsonpath='{.status.conditions[?(@.type=="Ready")].reason}{"\n"}'
```

| Reason | Cause | Fix |
|---|---|---|
| `ValidMCPGatewayExtension` | it is fine — you waited on the wrong object | — |
| `ReferenceGrantRequired` | cross-namespace `Gateway` reference with no grant | create a `ReferenceGrant` in the **Gateway's** namespace |
| `DeploymentNotReady` | the broker-router pods are not up | `oc get pods -n <mcp_system>`, then pod logs |
| `SecretNotFound` | `trustedHeadersKey` or `sessionStore` secret absent | create it, in the CR's namespace |
| `SecretInvalid` | secret exists, wrong data key | `key` for trusted headers, `CACHE_CONNECTION_STRING` for session store |
| `InvalidMCPGatewayExtension` | spec problem | usually `sectionName`, next entry |

(raw/rhcl/1.4/install-the-mcp-gateway.md#L174-229)

## A second MCPGatewayExtension is ignored

**Symptom.** A newly created extension is marked conflicted, or simply does not
take effect, while an older one works.

**Cause.** One extension per namespace, one per `Gateway`. When two target the
same `Gateway`, the controller marks the newer ones conflicted and **the oldest
wins**.
(raw/rhcl/1.4/install-the-mcp-gateway.md#L124-144)

**Fix.**

```bash
oc get mcpgatewayextension -A
```

Delete the stale one, or target a different `Gateway`.

## sectionName points at nothing

**Symptom.** The extension goes Ready but traffic never reaches the broker, or
reaches the wrong port and hostname.

**Cause.** `spec.targetRef.sectionName` must equal a listener `name` on the
target `Gateway`. The controller reads that listener's port and hostname — a
name that does not exist, or exists but is the wrong listener, misconfigures the
instance rather than failing.
(raw/rhcl/1.4/install-the-mcp-gateway.md#L145-173)

**Fix.**

```bash
oc get gateway <gw> -n <gateway_ns> -o jsonpath='{.spec.listeners[*].name}{"\n"}'
oc get mcpgatewayextension <name> -n <mcp_system> \
  -o jsonpath='{.spec.targetRef.sectionName}{"\n"}'
```

They must match exactly.

## Gateway not Programmed

**Symptom.** `Accepted` or `Programmed` not `True` on the `Gateway`.

**Diagnose.**

```bash
oc describe gateway <gw> -n <gateway_ns>
```

The `Events` section is where the real cause appears: port conflicts, a bad
`gatewayClassName`, missing routes, or a lack of permission to read the
certificate secret.
(raw/rhcl/1.4/install-the-mcp-gateway.md#L98-123)

For a listener specifically:

```bash
oc get gateway <gw> -n <gateway_ns> \
  -o jsonpath='{.status.listeners[?(@.name=="https")]}'
```

A GatewayClass stuck at `Accepted: Unknown` is an OpenShift Service Mesh
subscription conflict, not an MCP problem — [[gatewayclass-stuck-waiting-for-controller]].

## MCPServerRegistration READY True but TOOLS 0

**Symptom.**

```
NAMESPACE  NAME            PREFIX     TARGET              PATH  READY  TOOLS  CREDENTIALS  AGE
mcp-test   mcp-server-one  serverone  mcp-api-key-server  /mcp  True   0                   3m
```

**Cause.** The gateway reached the server but federated nothing. The broker
validates that a discovered server meets the minimum protocol version and
capabilities before including its tools, so a version or capability mismatch
produces exactly this.
(raw/rhcl/1.4/mcp-gateway.md#L69-102)

**Diagnose.**

```bash
oc get mcpsr <name> -n <ns> -o yaml
oc logs -n <mcp_system> -l app.kubernetes.io/name=mcp-gateway
```

Check `status.conditions` message and `status.discoveredTools`. A healthy
registration reports `server added successfully. Total tools added N`.

**Also check `spec.path`.** It defaults to `/mcp`; a server exposing its
endpoint elsewhere needs it set explicitly.
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L75-109)

## CREDENTIALS column empty when a Secret was created

**Symptom.** `oc get mcpsr -A` shows no value under `CREDENTIALS`, and upstream
calls fail authentication.

**Cause.** The `Secret` is missing the label
`mcp.kuadrant.io/secret: "true"`. Without it **the controller cannot see the
Secret at all** — this is not a permissions error and produces no event.
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L194-214)

**Fix.**

```bash
oc label secret <secret> -n <ns> mcp.kuadrant.io/secret=true
```

The same label is required on a `sessionStore` secret referenced from an
`MCPGatewayExtension`.

## Cannot update the prefix

**Symptom.** An update to `spec.prefix` is rejected, or a registration with an
odd prefix refuses all edits.

**Cause.** `prefix` is **immutable**, and the CRD schema allows only lowercase
letters, digits and underscores, starting with a letter or digit. A CR created
before that constraint with a non-conforming prefix keeps working but can never
be updated.
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L49-74)

**Fix.** Delete and re-create with a conforming prefix. Remember the namespaced
name is also the IdP client ID — see
[[configuring-mcp-gateway-authorization]].

## tools/list returns unprefixed names

**Symptom.** Tool names come back without the registration prefix.

**Cause.** You are talking to the backend MCP server directly, not through the
gateway. Federation and prefixing happen in the broker.

**Fix.** Check the URL and port against the `mcp` listener, and confirm
`serverInfo.name` in the `initialize` response reads
`Kuadrant MCP Gateway`.
(raw/rhcl/1.4/install-the-mcp-gateway.md#L320-333)

## Revoked tool call returns a confusing SSE error

**Symptom.**

```
failed to create session for mcp server: failed to create client: transport error:
server returned 4xx for initialize POST, likely a legacy SSE server
```

**Cause.** This is **an authorization denial**, not a protocol or SSE problem.
The `tools/call` CEL check compared `x-mcp-toolname` against the user's
`resource_access` roles and denied it. The message text is misleading.
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L514-534)

**Fix.** Grant the role, or accept the denial. Note the token must be reissued —
an existing token keeps its old permissions until it expires. See
[[revoking-mcp-tool-access]].

## Revoked tools still appear in the list

**Symptom.** A role was removed, the tool cannot be called, but it is still
listed.

**Cause.** Expected until trusted-header filtering is configured. `tools/call`
enforcement and `tools/list` filtering are separate mechanisms.

**Fix.** [[revoking-mcp-tool-access]], part 2 — the ECDSA key pair, the
wristband `AuthPolicy`, and `trustedHeadersKey` on the extension.

## Authorization configured but never enforced

**Symptom.** Every authenticated user can call every tool.

**Cause.** The authorization `AuthPolicy` targets the `mcp` listener. It must
target **`mcps`** — `mcp` carries public traffic and the authentication-only
policy.
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L476-507)

**Fix.**

```bash
oc get authpolicy -A -o custom-columns=\
NS:.metadata.namespace,NAME:.metadata.name,SECTION:.spec.targetRef.sectionName
oc get authpolicy <name> -n <ns> \
  -o jsonpath='{.status.conditions[?(@.type=="Enforced")].status}{"\n"}'
```

Also confirm the IdP client ID equals `<namespace>/<name>` of the
`MCPServerRegistration`, exactly.

## Two AuthPolicies are active after an edit

**Symptom.** Old and new rules both appear to apply after replacing a policy.

**Cause.** `oc apply` **merges** the old and new policies. The docs are explicit
that an `AuthPolicy` must be deleted and re-created, not applied over.
(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L562-596)

**Fix.**

```bash
oc delete authpolicy <name> -n <ns> --ignore-not-found
oc create -f <new-policy>.yaml
```

## Authentication loop; clients never discover the auth server

**Symptom.** Clients cannot complete the OAuth flow.

**Cause.** The `AuthPolicy` is enforcing on `/.well-known` too, so the discovery
document is unreachable without a token that cannot be obtained without it.

**Fix.** Restore the predicate:

```yaml
when:
  - predicate: "!request.path.contains('/.well-known')"
```

Verify unauthenticated:

```bash
curl http://<host>/.well-known/oauth-protected-resource
```

(raw/rhcl/1.4/registering-mcp-servers-and-creating-policies.md#L414-447)

## Unexplained auth failures, API key errors, gateway pod memory pressure

**Cause.** Connectivity Link **1.4.0**, which is deprecated. Clusters running it
can see authentication failures, API key management errors, gateway instability
and gateway pod memory pressure from integration changes that are not compatible
across all supported OCP and OpenShift Service Mesh combinations.
(raw/rhcl/1.4/install-the-mcp-gateway.md#L29-46)

**Fix.** Upgrade to 1.4.1 or later. The same version hazard is recorded for MaaS
in [[maas-api-401-and-crashloop-errors]].

## MCP CRDs missing after installing the operator

**Diagnose.**

```bash
oc get crd | grep mcp.kuadrant.io
oc get csv -A | grep mcp-gateway
```

Expected: `mcpgatewayextensions.mcp.kuadrant.io`,
`mcpserverregistrations.mcp.kuadrant.io`, and a CSV in `Succeeded`.

A CSV not reaching `Succeeded` on OCP outside **4.19–4.22** is the version
floor — see [[mcp-in-rhoai-overview]].
(raw/rhoai/3.5/working-with-the-mcp-catalog.md#L99-132)

## See also

- [[installing-the-mcp-gateway]]
- [[mcpgatewayextension]]
- [[mcpserverregistration]]
- [[revoking-mcp-tool-access]]
- [[gatewayclass-stuck-waiting-for-controller]]
- [[troubleshooting-mcp-gateway-connectivity]] — pod health, listener/route/EnvoyFilter triage, external-server connectivity, empty-401/valid-token-rejected/CEL auth failures; this page's `MCPGatewayExtension`/`MCPServerRegistration` status-reason focus is the narrower complement.
- [[rhcl-1.4-release-notes]] — the `toolPrefix`→`prefix` rename and the 1.4.0 deprecation referenced above, with full z-stream fix history.
