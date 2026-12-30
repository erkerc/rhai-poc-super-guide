---
type: component
products: [rhoai]
versions: [rhoai-3.5]
sources:
  - raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L1781-1874
  - raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L2514-2534
verified: 2026-09-14
confidence: documented
---

# Guardrails Gateway

> **Deprecated as of RHOAI 3.5** with the rest of FMS Guardrails
> ([[guardrails-orchestrator]]). Its named-pipeline model is the one FMS feature with a
> *behaviourally different* NeMo equivalent: `spec.nemoConfigs` entries selected by a
> `config_id` request parameter rather than one endpoint per preset (L1532). Plan the client
> change with [[migrating-from-fms-to-nemo-guardrails]].

A sidecar image you run with the [[guardrails-orchestrator]] service (L2516). It lets you
define **preset detector pipelines** and gives each preset its own endpoint, so production
applications can send ordinary OpenAI chat-completions requests to a URL that already carries
a fixed safety policy — no change to the existing inference API calls. Enabled with
`enableGuardrailsGateway: true` on the Orchestrator CR, configured by a ConfigMap named in
`spec.guardrailsGatewayConfig`.

It also narrows the exposed surface: the docs describe it as "enforcing stricter access to
its exposed endpoints" (L1948).

## Configuration

```yaml
kind: ConfigMap
apiVersion: v1
metadata:
  name: guardrails-gateway-config
data:
  config.yaml: |
    detectors:
      - name: <built_in_detector_name>
        server: <built_in_detector_server_name>
        input: <boolean>
        output: <boolean>
        detector_params:
          <detector_taxonomy>:
            - <detector_name>
      - name: <detector_2_name>
        detector_params: {}
    routes:
      - name: <preset_1_name>
        detectors:
          - <detector_name>
          - <detector_name>
      - name: passthrough
        detectors:
```

### `detectors` (L1819)

- `name` — the key you reference from `routes`. **If no `server` is given, this name must
  match a detector server name in the [[guardrails-orchestrator]] ConfigMap.** If `server`
  *is* given, `name` can be any string.
- `server` (optional) — the Orchestrator-config server name to use. This is the field that
  lets you define several parameter configurations over one underlying server — e.g. the
  built-in detector running different regex algorithms for different presets.
- `input` — `true`/`false`, whether this detector runs over user prompts.
- `output` — `true`/`false`, whether it runs over model outputs.
- `detector_params` — parameters passed to the detector endpoint; for the built-in detector
  this is the taxonomy/algorithm selection described in [[guardrails-detectors]].

### `routes` (L1820)

Each preset needs a `name` and a list of `detectors`. A route named `<name>` produces a
`/<name>/v1/chat/completions` endpoint on the gateway server — so the `passthrough` route in
the example above yields `/passthrough/v1/chat/completions`.

## Constraints that bite

- **Only `/v1/chat/completions` is provided per route preset. The older `/v1/completions` API
  is not supported** (L1824).
- **Within one route, every input and output detector must come from a unique server**
  (L1828). Two `input: true` detectors backed by `serverA` in the same route is an invalid
  configuration. An input detector and an output detector from the same server in one route
  *is* valid (L1856), and two input detectors from the same server are fine as long as they
  live in *different* routes (L1866).

## With autoConfig

When `autoConfig` is used with `enableGuardrailsGateway: true`, the controller generates a
template gateway config called `<ORCHESTRATOR_NAME>-gateway-auto-config`. Editing it triggers
an automatic redeploy and stamps `trustyai/has-diverged-from-auto-config` on it; deleting it
regenerates the original (L2026). Details on [[guardrails-orchestrator]].

## Using a preset endpoint (L2518-2532)

**Precondition**: you have configured the Guardrails gateway image.

1. Resolve the gateway route:
   ```
   GUARDRAILS_GATEWAY=https://$(oc get routes guardrails-gateway -o jsonpath='{.spec.host}')
   ```
   With the example configuration in this page's source, the guardrailed model is reachable at
   `$GUARDRAILS_GATEWAY/pii`.
2. Query through the preset:
   ```
   curl -v $GUARDRAILS_GATEWAY/pii/v1/chat/completions \
     -H "Content-Type: application/json" \
     -d '{"model": '"$MODEL"',
          "messages": [{"role": "user", "content": "btw here is my social 123456789"}]}'
   ```
   Expected response when the input is flagged:
   ```
   Warning: Unsuitable input detected. Please check the detected entities on your input and try again with the unsuitable input removed.
   Input Detections:
      0) The regex detector flagged the following text: "123-45-6789"
   ```
   Note the gateway returns a plain-text warning here, not the JSON `detections` envelope the
   Orchestrator's own `/api/v2/` endpoints return
   (compare [[detecting-hap-and-prompt-injection]]).

If `security.opendatahub.io/enable-auth` is `true` on the Orchestrator CR, the gateway route
requires an `Authorization: Bearer` header too — the annotation covers Orchestrator, gateway
and built-in detector routes together (L1933).

## Depends on / depended on by

- Depends on: [[guardrails-orchestrator]] (it is a sidecar of that pod) and
  [[guardrails-detectors]] (every name in `routes` resolves to a detector server).
- Depended on by: [[detecting-pii-with-guardrails]] and any production client that calls a
  preset endpoint.

## See also

- [[migrating-from-fms-to-nemo-guardrails]] · [[fms-vs-nemo-guardrails-architecture]]
- [[deploying-the-guardrails-orchestrator]]
