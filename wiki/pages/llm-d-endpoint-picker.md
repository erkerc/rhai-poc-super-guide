---
type: component
products: [rhoai, llm-d]
versions: [rhoai-3.5]
sources:
  - raw/llm-d/docs/architecture/core/router/epp/scheduling.md#L14-135
  - raw/llm-d/docs/architecture/core/router/epp/scheduling.md#L167-240
  - raw/llm-d/docs/architecture/core/router/epp/configuration.md#L14-135
  - raw/llm-d/docs/architecture/core/router/epp/configuration.md#L229-330
  - raw/llm-d/docs/architecture/advanced/kv-management/prefix-cache-aware-routing.md#L14-84
  - raw/rhoai/3.5/deploy-models-using-distributed-inference-with-llm-d.md#L417-540
verified: 2026-08-26
confidence: documented
---

# Endpoint Picker (EPP)

The Endpoint Picker is the component of llm-d that decides which model server
replica handles a given inference request. It sits between the inference gateway
and the backends, and it is where "llm-d routes intelligently" actually happens.
(raw/rhoai/3.5/deploy-models-using-distributed-inference-with-llm-d.md#L439-452)

Even a single-replica service can route through the Endpoint Picker. Check
whether it sees a ready endpoint and whether flow control is active. See
[OpenShift AI 3.5 request routing](https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.5/html-single/deploy_models_using_distributed_inference_with_llm-d/index#configuring-llm-scheduler) and
[[triaging-a-maas-request-failure]] for 503 diagnostics (documentation checked 2026-12-30).

## Two layers, and they answer different questions

(raw/rhoai/3.5/deploy-models-using-distributed-inference-with-llm-d.md#L445-478)

**Flow Control** decides *when* and *in what order* requests are dispatched:
priority-aware queuing, saturation detection, load shedding. It is optional,
gated behind the `flowControl` feature gate, and off by default.

**Scheduling** decides *where* each request goes among the ready backends. It is
always on.

A request passes through flow control first, then scheduling, then the backend.

## The scheduling lifecycle: filter, score, pick

Each request runs one or more `SchedulingProfile`s. A profile is a list of
Filters (run first, narrowing candidates), then Scorers (each returning 0.0–1.0),
then exactly one Picker.
(raw/llm-d/docs/architecture/core/router/epp/scheduling.md#L18-84)

The final score is the sum of each scorer's output multiplied by its weight. A
scorer returning 0.8 at weight 2.0 plus one returning 0.5 at weight 1.0 gives
2.1. Weights are how you express a trade-off, and the trade-off is real:
(raw/llm-d/docs/architecture/core/router/epp/scheduling.md#L73-84)

- `prefix-cache-scorer` wants the replica that already holds this prompt's prefix
- `queue-scorer` wants the replica with the shortest queue
- `kv-cache-utilization-scorer` wants the replica with the most KV headroom

Early in a burst these agree. Under load they do not, and the weights decide.
The RHOAI default profile combines queue depth at weight 2 with prefix cache hit
scoring at weight 3 — cache reuse wins ties, but not by enough for one hot
replica to absorb everything.
(raw/rhoai/3.5/deploy-models-using-distributed-inference-with-llm-d.md#L423-437)

## Prefix-cache-aware routing, approximate and precise

Two implementations, and the choice is an infrastructure decision, not a tuning
one. (raw/llm-d/docs/architecture/advanced/kv-management/prefix-cache-aware-routing.md#L22-80)

**Approximate** (`approx-prefix-cache-producer` + `prefix-cache-scorer`) runs
entirely inside the EPP. No tokenizer: it approximates tokens by character
ratios, splits the prompt into fixed-size blocks, chains hashes, and keeps an
in-memory LRU of which hashes it last sent where. After routing it assumes the
chosen pod now holds that prefix.

Cheap, no dependencies, works against any model server — and it can drift from
reality, because a pod that evicted a prefix under memory pressure does not tell
the EPP.

**Precise** (`token-producer` + `precise-prefix-cache-producer` + a KV-Cache
Indexer) gets exact token IDs from vLLM's render endpoint and subscribes to
`KVEvents` over ZeroMQ, so the index reflects what the model servers actually
hold. 100% accurate, natively supports prefill/decode disaggregation, and needs
the render endpoint and ZMQ connectivity to exist.

Point the scorer at the precise producer with
`prefixMatchInfoProducerName: precise-prefix-cache-producer`; without it the
scorer silently falls back to the approximate producer. The older single-plugin
`precise-prefix-cache-scorer` is deprecated in favour of this pair.
(raw/llm-d/docs/architecture/core/router/epp/scheduling.md#L98-116)

## Two profiles for prefill/decode disaggregation

`disagg-profile-handler` runs a prefill profile and a decode profile, then merges
them asymmetrically: the decode endpoint becomes the destination the proxy
forwards to, and the prefill endpoint is injected as a request header for the
decode pod's sidecar to act on.
(raw/llm-d/docs/architecture/core/router/epp/scheduling.md#L123-165)

Two older handlers are deprecated: `pd-profile-handler` (use
`disagg-profile-handler`) and `data-parallel-profile-handler` (use
`single-profile-handler`).

## Configuration is read once, at startup

`EndpointPickerConfig` looks like a Kubernetes custom resource and is not one. No
controller reconciles it; the EPP reads it on startup via `--config-file` or
`--config-text` and never again. Editing the ConfigMap changes nothing until the
EPP pod restarts.
(raw/llm-d/docs/architecture/core/router/epp/configuration.md#L14-50)

See [[llm-d-scheduler-configuration]] for the manifest shape.

## Metrics worth knowing

Exposed on port 9090 at `/metrics`.
(raw/llm-d/docs/architecture/core/router/epp/scheduling.md#L167-240)

| Metric | Reads as |
|---|---|
| `llm_d_epp_ready_endpoints` | how many replicas the router can actually use |
| `llm_d_epp_std_dev_queue_size` | whether the pool is balanced — near zero is the goal |
| `llm_d_epp_std_dev_kv_cache_utilization` | the same for memory; catches an idle-queue, full-KV replica |
| `llm_d_epp_scheduler_attempts_total` | requests per endpoint, labelled `endpoint_name` |
| `llm_d_epp_prefix_indexer_hit_ratio` | whether prefix matching is finding anything |
| `llm_d_epp_disagg_decision_total` | `prefill-decode` vs `decode-only` decisions |
| `llm_d_epp_datalayer_poll_errors_total` | the EPP cannot reach backend metrics |

## High availability

Set the EPP Deployment `replicas` above 1 for active-passive: one leader serves
traffic, another takes over on failure.
(raw/llm-d/docs/architecture/core/router/epp/configuration.md#L455-465)

## See also

- [[llm-d-scheduler-configuration]]
- [[demo-llm-d-cache-aware-routing]]
- [[demo-llm-d-load-aware-routing]]
- ServingRuntime and InferenceService (KServe CRDs)
- [[llm-d-flow-control]], [[llm-d-tiered-kv-cache-offloading]] — RHOAI 3.5 GA features that extend this component: admission control under saturation, and memory tiering for the prefix-cache locality this page's scorer reads.
