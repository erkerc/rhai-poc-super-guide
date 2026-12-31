---
type: procedure
products: [rhoai]
versions: [rhoai-3.5, rhoai-3.6]
sources:
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L867-893
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L894-935
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L936-957
verified: 2026-12-31
confidence: documented
---

# Enabling and analyzing playground tracing

Technology Preview. OpenTelemetry instrumentation on each chat request: the
dashboard server and the inference server each emit spans, routed through an
OpenTelemetry Collector and stored in **MLflow** for viewing.
(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L867-893)

Use it to explain a slow response, confirm a guardrail actually fired, or see
which component owns the latency.

## Preconditions

(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L894-935)

- Administrator has enabled the platform observability stack —
  [[enabling-observability-stack]].
- Administrator has enabled the `genAiTracing` feature flag.
- Administrator has enabled the MLflow Operator component, with an MLflow
  instance running in the project namespace.
- A playground configured **with tracing enabled**.

## Enable it

Tracing is opt-in and scoped to one playground session. The **Enable tracing**
toggle appears in the **Configure playground** dialog footer only when the
observability stack and `genAiTracing` are in place — see
[[configuring-a-genai-playground]]. Leave it off and no trace data is collected
at all; the playground behaves exactly as it does with tracing unconfigured.
(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L867-893)

Refreshing the browser or starting a new session initialises a **new** tracing
session. Earlier traces are not correlated with new ones, but remain in MLflow.

## Inline metrics

Once tracing is on, each assistant response carries a collapsible metrics
section. Click **Show metrics**.
(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L936-957)

| Metric | Shown as | Caveat |
|---|---|---|
| Response latency | ms under 1 s, otherwise seconds to 2 dp | total, request sent to complete response received |
| Total tokens | `Tokens: n` | input + output. **Only shown when the inference server reports token usage** — absent for runtimes that do not. No cost estimation is offered. |
| Time to first token | `TTFT: duration` | **streaming responses only**. Measured server-side: includes model processing and server-to-inference-server network, excludes browser-to-server. |

That TTFT boundary matters when comparing against a client-side measurement —
the playground's number will look better than the user's experience by exactly
the browser hop.

## Read a trace

(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L894-935)

1. Send a chat message. Inline metrics appear beneath the response.
2. Find **View trace** on the assistant response.
3. Click it. The trace opens in MLflow in a new tab.
4. Navigate the span tree. A typical trace has a root span for the overall chat
   request, `GUARDRAIL` child spans for moderation checks if guardrails are on,
   and child spans from the OGX inference server for the inference itself.
5. Click a span for its inputs and outputs — messages sent to the model, the
   response content, the span type (`CHAIN` for the root, `GUARDRAIL` for
   moderation).
6. Use the timeline view to see each span's duration relative to the total, and
   identify what dominates.

### Verification

- MLflow shows a complete span tree with timing.
- The root span's service name is **`gen-ai-bff`** (the dashboard server).
- Span attributes include `mlflow.spanInputs` and `mlflow.spanOutputs`.
- With guardrails on, `GUARDRAIL` child spans are present.

## When View trace does not appear

(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L894-935)

1. Confirm the observability stack is running — the
   `data-science-collector-collector` pod must be `Running` in the monitoring
   namespace. (The docs leave the namespace as an unresolved
   `{monitoring-default-namespace}` placeholder; check your DSCI. See
   [[enabling-observability-stack]].)
2. Confirm the MLflow Operator component is enabled and an MLflow instance runs
   in the project namespace.
3. If the link opens but MLflow errors, the trace data may not be fully
   collected and stored yet — retry.

The absence of the button is almost always upstream configuration, not the
playground.

## Observed on 3.6.0

On December 31, 2026, on one OpenShift 4.22.27 cluster:

- An existing playground gets tracing with **⋮ → Update playground → Enable
  tracing → Update and restart playground**. The dashboard then creates the
  collector `gen-ai-trace-collector` in `redhat-ods-monitoring`.
- **View trace** opens a panel in the Playground, not a new tab.
- No trace arrived at first. The collector log showed `PermissionDenied` and
  `HTTP Status Code 403` for `/mlflow/v1/traces`. The collector runs as
  `data-science-collector-collector`, which had no MLflow rights in the project.
  A RoleBinding to the ClusterRole `mlflow-operator-mlflow-integration` fixed it.
  The guide has it in `02-mlflow.yaml.in`.
- The root span is `gen-ai-bff POST /api/v1/lsd/responses`. Below it are
  `list_mcp_tools`, `invoke_mcp_tool` and one `chat` span for each model call,
  with tokens.

## See also

- [[gen-ai-playground]]
- [[configuring-a-genai-playground]]
- [[configuring-playground-guardrails]]
- [[enabling-observability-stack]]
- [[viewing-traces-in-external-tools]]
