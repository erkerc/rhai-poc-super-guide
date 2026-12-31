---
type: procedure
products: [rhoai]
versions: [rhoai-3.5, rhoai-3.6]
sources:
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L802-830
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L831-866
  - raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L33-52
  - raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L231-289
  - raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L90-104
  - raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L440-500
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L1055-1070
  - raw/rhoai/3.5/working-with-the-mcp-catalog.md#L63-71
verified: 2026-12-31
confidence: documented
---

# Configuring guardrails in the playground

Technology Preview. The playground integrates NeMo Guardrails so safety controls
can be validated alongside the model, rather than deployed and tested
separately.
(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L802-830)

This is the dashboard front end to [[nemo-guardrails]]. Everything it does is
also available, with far more control, by writing the `NemoGuardrails` CR
directly — see [[deploying-nemo-guardrails-with-an-llm]].

## The model that judges is a second model

Guardrails evaluate content with a **guardrail model**, distinct from the chat
model but chosen from the same set available in the playground configuration. It
can be any running model there — it does not have to be, and usually should not
be, the model under test.

This is the `self check input` / `self check output` pattern from the flows
library, with the judge model chosen for you from a dropdown; for what the
underlying rails are and what they cost, see [[nemo-guardrails-flows-library]],
and for the judge-model recommendation as of 3.5 see
[[nemo-guardrail-configuration-patterns]].

Two independent controls:

| | Runs | On a violation |
|---|---|---|
| **Input guardrails** | on the user prompt, before it reaches the chat model | request blocked, safety message shown. **You must start a new chat to continue.** |
| **Output guardrails** | on the model response, after generation | response suppressed, safety message shown instead. For streaming, evaluated in chunks as they generate. |

Either, both, or neither. They do not interact.

In multi-model comparison, guardrails are configured **per chat panel** — so you
can hold the guardrail configuration constant and vary the model, or hold the
model constant and vary the guardrails.

## Preconditions

(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L831-866)

- A cluster administrator has set `guardrails: true` in `OdhDashboardConfig`.
- A playground configured for the project. When guardrails are enabled at the
  cluster level, the `NemoGuardrails` CR is created automatically as part of
  playground configuration — you do not create it.

Because the CR is created for you, the TrustyAI component must be `Managed` in
the [[datasciencecluster]] for anything to reconcile it.
(raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L90-104)

## Procedure

1. **Gen AI studio → Playground**.
2. **Guardrails** tab in the settings panel. Its absence means the cluster flag
   is off.
3. Select a **Guardrail model**.
4. Turn on **Input guardrails** for pre-request filtering.
5. Turn on **Output guardrails** for post-response filtering.
6. Send a prompt.

## Verification

Three checks, in this order:

- A safe prompt returns a normal response with no interference.
- A prompt with harmful content, such as a prompt injection attempt, produces a
  guardrail violation message.
- With output guardrails on, a harmful model response is suppressed and replaced
  by a safety message.

Only the first proves nothing is over-blocking; the others prove it is blocking
at all. Run all three.

After an input block, click **New Chat** before sending anything else.

## Inspecting what the playground created

The playground-created CR is an ordinary `NemoGuardrails` resource in the
project namespace, so you can read it — and its `PHASE` — with the same commands
as a hand-built one:

```bash
oc get nemoguardrails -n <project_namespace>
oc get nemoguardrails <name> -n <project_namespace> -o yaml
```

Field-by-field meaning is on [[nemo-guardrails]]. Treat it as
dashboard-managed: hand-editing a CR the Gen AI Studio service owns is the same
class of hazard as hand-editing the `genai-pgvector-*` resources described on
[[gen-ai-playground]].

## Observed on 3.6.0

On December 31, 2026, on one OpenShift 4.22.27 cluster:

- The tab said **No guardrail configuration found** for a playground that was
  created earlier. **⋮ → Update playground → Update and restart playground**
  created the `NemoGuardrails` object `nemoguardrails`, and the tab worked.
- With other NeMo servers in the project, the Playground sent its checks to the
  first one by name (`nemo-poc-guardrails`), not to the one it had created.
- That server has a network policy, so the check hung until it was canceled.
  `spec.networkPolicy.additionalIngress` for the `gen-ai` pods of
  `redhat-ods-applications` fixed it. The guide has it in `04-nemo.yaml` and
  `14-nemo-enterprise.yaml.in`.
- After that, a safe prompt was answered and a prompt injection was flagged.

## Not saved with an agent

Guardrail settings are **not** included in a saved playground agent. Loading an
agent restores the model, parameters, prompt reference, knowledge sources and
MCP servers, and leaves guardrails at whatever the session already had. See
[[saving-playground-prompts-and-agents]].
(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L1055-1070)

## Related: guardrails and the MCP gateway

Separately from the playground, a `NemoGuardrails` CR configured with an
`mcpGateway` field makes the TrustyAI operator discover `MCPGatewayExtension`
resources and auto-provision an `mcp-sse-strip` EnvoyFilter. That is one of the
two RHOAI features that genuinely require the [[mcp-gateway]] — see
[[mcp-in-rhoai-overview]], and
[[configuring-nemo-guardrails-for-mcp-gateway]] for the full procedure and its
Technology Preview status.
(raw/rhoai/3.5/working-with-the-mcp-catalog.md#L63-71,
raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L440-500)

## Observability

With tracing enabled, guardrail moderation appears as `GUARDRAIL` child spans in
the trace tree — the fastest way to confirm a guardrail actually ran and to see
what it cost in latency. See [[enabling-playground-tracing]]. The equivalent for
a CR-managed service is [[configuring-nemo-guardrails-observability]].

## Beyond the playground

The playground exposes input and output self-check only. The CR supports
considerably more, none of which has a dashboard control:

- Presidio and regex detection that needs no judge model at all —
  [[nemo-guardrails-standalone-quickstart]]
- Hugging Face classifier rails — [[hf-classifier-rail]]
- Retrieval rails over RAG chunks — [[nemo-guardrails-flows-library]]
- Validation without generation — [[checking-content-against-guardrails]]

## See also

- [[gen-ai-playground]]
- [[nemo-guardrails]]
- [[enabling-playground-tracing]]
- [[configuring-a-genai-playground]]
