---
type: concept
products: [rhoai]
versions: [rhoai-3.5]
sources:
  - raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L1369-1488
  - raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L1524-1571
verified: 2026-09-14
confidence: documented
---

# FMS Guardrails vs NeMo Guardrails — architectural differences

> **As of RHOAI 3.5 the FMS Guardrails Orchestrator is deprecated** and NeMo Guardrails is
> the sole recommended guardrail framework, and is now the **default** guardrail service as
> of 3.5. FMS Guardrails was **removed in RHOAI 3.6** (see [[rhoai-3.6-feature-status]]). In the 3.5
> documentation it was planned for removal in a future release; the docs promise "at minimum one full release cycle" to
> migrate (L1379-1391). Do not start a new deployment on FMS — see
> [[migrating-from-fms-to-nemo-guardrails]] and [[nemo-guardrails]].

Read this before [[migrating-from-fms-to-nemo-guardrails]]: it is the explanation of *why*
the migration is not a field-rename exercise. Both frameworks are managed by the same
TrustyAI Operator and both deploy into model namespaces, but almost nothing else lines up.

## Why Red Hat is consolidating

Three stated reasons (L1383-1389):

- NeMo Guardrails is more flexible and programmable via Colang flows, customizable without
  deploying separate detector services.
- It aligns with the broader NVIDIA AI Enterprise ecosystem and gets active upstream
  development from NVIDIA.
- One framework means less maintenance overhead and a clearer support path.

## The two CRs

Both live in `trustyai.opendatahub.io/v1alpha1` and both honour the
`security.opendatahub.io/enable-auth` annotation with kube-rbac-proxy (L1399-1413).

| Aspect | `GuardrailsOrchestrator` (FMS, deprecated) | `NemoGuardrails` |
|---|---|---|
| Config reference | `spec.orchestratorConfig` → one ConfigMap | `spec.nemoConfigs` → list, one or more ConfigMaps per config |
| Multiple policies | requires the [[guardrails-gateway]] with named pipeline presets | built-in `config_id` request parameter |
| TLS | `spec.tlsSecrets` list mounted to `/etc/tls/` | `spec.caBundleConfig.configMapName`; credentials via `spec.env` + `secretKeyRef` |
| Auto-configuration | `spec.autoConfig` (`inferenceServiceToGuardrail`, `detectorServiceLabelToMatch`) | **not available** |
| Observability | `spec.otelExporter` (OTLP protocol, endpoints, toggles) | built-in OpenTelemetry, no CR-level knobs |
| Replicas | `spec.replicas` | `spec.replicas` |

The FMS side of that table is documented in detail on [[guardrails-orchestrator]].

## Detection mechanism

FMS fans requests out to **external detector service pods**, each a separate HTTP service
implementing the IBM `/detectors` API, each its own `InferenceService` with its own serving
runtime and pod resources — `granite-guardian-hap-38m` for content moderation, a prompt
injection classifier, and so on (L1417-1419). See [[guardrails-detectors]].

NeMo puts detection in the pod and in configuration. Four categories (L1421-1426):

- **Self-contained flows** — Presidio PII detection, regex checks; no network call, no LLM.
- **LLM-based flows** — self-check input/output, content safety checks; can use the inference
  LLM or a dedicated guardrail LLM.
- **Hugging Face classifier flows** — the `hf_classifier` rail against a model served by vLLM,
  KServe or FMS, or run locally in the NeMo container. This is the closest 1-to-1 with the FMS
  external-detector model: you can point it at the same classifiers you already serve.
- **External server flows** — e.g. GLiNER-based PII detection calling out.

## Configuration file shape

FMS: a ConfigMap `config.yaml` with three top-level sections — `chat_generation` (the model
endpoint), `detectors` (the detector registry, each with hostname, port, optional api_token,
`chunker_id`, `default_threshold`), and `tls`, plus `passthrough_headers` (L1430-1443).

NeMo: a ConfigMap `config.yaml` with `models`, `rails` (input/output/retrieval flow lists) and
optional `prompts`, plus Colang `.co` files for programmable logic.

| | FMS | NeMo |
|---|---|---|
| Model endpoint | `chat_generation.service.hostname` + `port` | `models[].parameters.openai_api_base` + `model_name` |
| Detector registration | entry under `detectors` with hostname/port/type | flow name under `rails.input.flows` / `rails.output.flows` / `rails.retrieval.flows` |
| PII | built-in regex detector (SSN, credit card, email, IP, phone) | Presidio `detect sensitive data on input/output` with configurable entity types |
| Threshold tuning | per-detector `default_threshold` and `chunker_id` | flow-level under `rails.config` |
| Custom logic | `custom_detectors.py` (developer preview) | `@action` decorator; Colang flows |

## API endpoints

FMS exposes `/api/v2/chat/completions-detection` and related `/api/v2/` endpoints; the
Guardrails Gateway adds a `/<route>/v1/chat/completions` endpoint per named preset
(L1447-1449). NeMo exposes OpenAI-compatible `/v1/chat/completions`,
`/v1/guardrail/checks` (validate without generating) and `/v1/checks` (standalone checks and
transformations such as masking/redaction) (L1451-1455). **Client applications must be
changed**, not just reconfigured (L1540).

## Deployment topology

FMS is multi-pod: the Orchestrator pod, an optional built-in detector sidecar, an optional
[[guardrails-gateway]] sidecar, and one or more external detector `InferenceService` pods
(L1459). NeMo is a single server pod that can still reach out through `hf_classifier` to
vLLM/KServe/FMS endpoints, so it can be either a self-contained orchestrator or an
FMS-shaped one with external detectors (L1461-1463).

Language stack differs too: FMS is Rust (Tokio), NeMo is Python (FastAPI) (L1550-1562).

## Capability gaps — what has no NeMo equivalent

These are the ones that stop a migration dead (L1528-1540, L1467-1487):

- **`autoConfig` automatic detector discovery — not available.** FMS discovers labelled
  detector services in the namespace, configures TLS and generates both ConfigMaps for you.
  Under NeMo you write `config.yaml` and Colang files by hand.
- **`file_type` validators (JSON/XML/YAML schema validation) — not available.** If you rely on
  them you must implement a custom action.
- **Llama Stack `trustyai_fms` provider integration — not available.** It is specific to the
  FMS architecture. This is what [[detecting-pii-with-guardrails]] uses through OGX.
- **`trustyai_guardrails_*` Prometheus metrics — gone.** `trustyai_guardrails_orchestrators`,
  `_detections`, `_requests`, `_errors`, `_runtime` have no NeMo counterpart; dashboards and
  alerts built on them must be rewritten against NeMo's OpenTelemetry data.
- **Per-detector `chunker_id` and `default_threshold` — different granularity.** NeMo has no
  configurable chunker algorithm at all.
- **`custom_detectors.py` — partial.** NeMo's `@action` decorator is the replacement; the docs
  call the action framework more flexible, but it is a different mechanism, not a port.
- **`otelExporter` CR field — different.** NeMo has OpenTelemetry built in but exposes no CR
  configuration; you configure it through environment variables in `spec.env`. Compare
  [[configuring-guardrails-otel-exporter]].
- **Guardrails Gateway named pipelines — equivalent but reshaped.** Named route endpoints
  become `config_id` in the request body against one endpoint.

## See also

- [[migrating-from-fms-to-nemo-guardrails]]
- [[guardrails-orchestrator]] · [[guardrails-detectors]] · [[guardrails-gateway]]
- [[configuring-playground-guardrails]] — NeMo guardrails as surfaced in the [[gen-ai-playground]]
- [[rhoai-3.5-changes-from-3.4]]
