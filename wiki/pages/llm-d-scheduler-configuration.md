---
type: procedure
products: [rhoai, llm-d]
versions: [rhoai-3.5]
sources:
  - raw/rhoai/3.5/deploy-models-using-distributed-inference-with-llm-d.md#L417-540
  - raw/llm-d/docs/architecture/core/router/epp/configuration.md#L14-135
  - raw/llm-d/docs/architecture/core/router/epp/configuration.md#L324-400
  - raw/llm-d/docs/architecture/core/router/epp/scheduling.md#L85-135
verified: 2026-08-26
confidence: documented
---

# Configuring the llm-d scheduler

How to attach an `EndpointPickerConfig` to an `LLMInferenceService`. What the
scheduler does with it is [[llm-d-endpoint-picker]].

## Two methods, mutually exclusive

Inline and ConfigMap-based configuration cannot both be used on the same
`LLMInferenceService`.
(raw/rhoai/3.5/deploy-models-using-distributed-inference-with-llm-d.md#L423-437)

**Inline** keeps everything for one service in one file. Right for a
service-specific tuning you do not intend to reuse.

**ConfigMap** lets several services share one config and lets you manage
scheduler tuning separately from service definitions. Right for a house default,
and right for demos, because you can switch a service between configs with a
patch instead of a rewrite.

### Inline

```yaml
apiVersion: serving.kserve.io/v1alpha1
kind: LLMInferenceService
metadata:
  name: my-model
spec:
  model:
    uri: hf://org/model
    name: org/model
  router:
    scheduler:
      config:
        inline:
          apiVersion: inference.networking.x-k8s.io/v1alpha1
          kind: EndpointPickerConfig
          plugins:
            - type: prefix-cache-scorer
            - type: queue-scorer
          schedulingProfiles:
            - name: default
              plugins:
                - pluginRef: queue-scorer
                  weight: 2
                - pluginRef: prefix-cache-scorer
                  weight: 3
```

(raw/rhoai/3.5/deploy-models-using-distributed-inference-with-llm-d.md#L480-502)

### ConfigMap

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: llm-scheduler-config
  namespace: my-namespace
data:
  default-scheduler: |
    apiVersion: serving.kserve.io/v1alpha1
    kind: EndpointPickerConfig
    plugins:
      - type: prefix-cache-scorer
      - type: queue-scorer
    schedulingProfiles:
      - name: default
        plugins:
          - pluginRef: queue-scorer
            weight: 2
          - pluginRef: prefix-cache-scorer
            weight: 3
```

```yaml
  router:
    scheduler:
      config:
        ref:
          name: llm-scheduler-config
          key: default-scheduler
```

(raw/rhoai/3.5/deploy-models-using-distributed-inference-with-llm-d.md#L503-528)

Several keys in one ConfigMap is legal and useful — one per profile, switched by
changing `key`.

## The apiVersion inside the config disagrees across sources

Three values appear in current documentation for the same object:

| Source | Value |
|---|---|
| RHOAI 3.5, inline example | `inference.networking.x-k8s.io/v1alpha1` |
| RHOAI 3.5, ConfigMap example | `serving.kserve.io/v1alpha1` |
| llm-d upstream | `llm-d.ai/v1alpha1` |

(raw/rhoai/3.5/deploy-models-using-distributed-inference-with-llm-d.md#L480-528,
raw/llm-d/docs/architecture/core/router/epp/configuration.md#L14-40)

This is recorded rather than resolved: no source here says which the shipped EPP
image accepts, and it may vary by version. If the EPP logs a configuration parse
error at startup, this line is the first thing to change. Confirm against your
own EPP before standardising on one.

## The config is read once, at startup

It looks like a custom resource. It is not one, and nothing reconciles it — the
EPP reads it via `--config-file` or `--config-text` at startup and never again.
(raw/llm-d/docs/architecture/core/router/epp/configuration.md#L38-50)

Editing the ConfigMap changes nothing until the EPP pod restarts:

```bash
oc rollout restart deploy/<model>-epp -n <namespace>
```

This is the single most common reason a scheduler change "does not work".

## Defaulting behaviour worth knowing

(raw/llm-d/docs/architecture/core/router/epp/configuration.md#L356-372)

- **No `schedulingProfiles` at all** → a profile named `default` is created
  referencing **every** Filter, Scorer and Picker in the top-level `plugins`
  list. Convenient, and a trap: define two pickers and omit `schedulingProfiles`
  and the auto-generated profile references both, which is an initialisation
  error.
- **A profile with no picker** → `max-score-picker` is injected with
  `maxNumOfEndpoints: 1`.
- **A scorer with no `weight`** → 1.0.
- **Two pickers in one profile** → runtime error during profile initialisation.
  The EPP fails to start; you find out from a crash-loop, not a bad response.

## Multiple profiles need an explicit handler

One profile uses `single-profile-handler` implicitly. Two or more require a
handler plugin in the top-level `plugins` list — `disagg-profile-handler` for
prefill/decode. `single-profile-handler` cannot drive more than one, and a
config with two profiles and no handler will not start.
(raw/llm-d/docs/architecture/core/router/epp/configuration.md#L382-392)

## The plugins you will actually use

(raw/llm-d/docs/architecture/core/router/epp/scheduling.md#L85-135)

Scorers: `prefix-cache-scorer`, `queue-scorer`, `kv-cache-utilization-scorer`,
`lora-affinity-scorer`, `session-affinity-scorer`, `no-hit-lru-scorer`,
`latency-scorer`, `token-load-scorer`, `running-requests-size-scorer`.

Filters: `prefix-cache-affinity-filter`, `label-selector-filter`,
`prefill-endpoints-filter`, `decode-endpoints-filter`,
`slo-headroom-tier-filter`.

Pickers: `max-score-picker` (default), `random-picker`,
`weighted-random-picker`.

The upstream recommended production profile:
(raw/llm-d/docs/architecture/core/router/epp/configuration.md#L332-348)

```yaml
schedulingProfiles:
  - name: default
    plugins:
      - pluginRef: prefix-cache-scorer
        weight: 3.0
      - pluginRef: kv-cache-utilization-scorer
        weight: 2.0
      - pluginRef: queue-scorer
        weight: 2.0
      - pluginRef: max-score-picker
```

The RHOAI default, if you configure nothing, is queue depth at weight 2 and
prefix cache at weight 3.
(raw/rhoai/3.5/deploy-models-using-distributed-inference-with-llm-d.md#L423-437)

## Verification

```bash
oc get llminferenceservice <name> -n <namespace>          # wait for Ready
oc logs deploy/<name>-epp -n <namespace> --tail=50          # no parse errors
oc exec deploy/<name>-epp -n <namespace> -- curl -sS localhost:9090/metrics \
  | grep llm_d_epp_ready_endpoints
```

A config that failed to parse shows up as a crash-looping EPP, not as bad
routing. Check the logs before the metrics.

## See also

- [[llm-d-endpoint-picker]]
- [[demo-llm-d-cache-aware-routing]]
- [[demo-llm-d-load-aware-routing]]
- ServingRuntime and InferenceService (KServe CRDs)
