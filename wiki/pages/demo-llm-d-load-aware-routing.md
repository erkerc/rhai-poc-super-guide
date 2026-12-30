---
type: recipe
products: [rhoai, llm-d]
versions: [rhoai-3.5]
sources:
  - raw/llm-d/docs/architecture/core/router/epp/scheduling.md#L85-135
  - raw/llm-d/docs/architecture/core/router/epp/scheduling.md#L167-212
  - raw/llm-d/docs/architecture/core/router/epp/configuration.md#L229-330
  - raw/rhoai/3.5/deploy-models-using-distributed-inference-with-llm-d.md#L417-540
  - raw/rhoai/3.5/deploy-models-using-distributed-inference-with-llm-d.md#L541-663
verified: 2026-08-26
confidence: documented
---

# Demo — load-aware routing

**Goal.** Show that queue depth and KV cache utilisation, used as routing
signals, keep a pool of replicas in step under a burst — and show the metric that
proves it rather than the one that merely looks good.

**Audience.** The one that asks why a Kubernetes Service with round-robin is not
sufficient.

**Time.** About 10 minutes, plus vLLM cold start. Budget the cold start before
the audience arrives; Qwen3-0.6B takes a few minutes to become Ready.

**Cost.** 4 GPUs.

Manifests and driver: `manifests/demos/load-aware/`.

## Prerequisites

- MaaS installed and verified — [[enabling-maas-on-rhoai]]
- Four GPU nodes, or four accelerators schedulable
- A subscription with headroom for ~120 requests of 256 tokens
- Ideally, [[demo-llm-d-cache-aware-routing]] run first

## The claim

Round-robin is wrong for LLM serving in a specific way. HTTP load balancers
assume requests are roughly interchangeable and roughly equal in cost. Inference
requests are neither: one generating 4,000 tokens holds a replica for a minute,
the next generating 20 is done in a second, and round-robin will put the second
behind the first.

Two signals fix most of it:
(raw/llm-d/docs/architecture/core/router/epp/scheduling.md#L98-116)

- `queue-scorer` — replicas with shorter queues score higher
- `kv-cache-utilization-scorer` — replicas with more KV headroom score higher

The second catches what the first misses. A replica can have an empty queue and
still be near its KV ceiling because it is midway through several long
generations. Routing a large prompt there causes preemption, which is strictly
worse than having waited.

## Steps

```bash
cd manifests/demos/load-aware
oc apply -f epp-config.yaml
oc apply -f llmisvc.yaml
oc wait --for=condition=Ready llminferenceservice/load-demo -n llm --timeout=900s
./run.sh
```

The config inverts the cache-aware demo: queue and KV at weight 4 each, prefix
cache at 1. Prefix affinity still breaks ties between equally loaded replicas and
loses to a real load difference — which is the behaviour you want, stated as
weights.

`--gpu-memory-utilization 0.45` in the manifest is deliberate. It gives each
replica a small KV budget so the pool saturates at a demo-sized request rate,
instead of needing a real load test to move the needle.

## What to expect

`run.sh` samples the pool mid-burst, because the interesting numbers vanish once
it drains.

```
llm_d_epp_ready_endpoints 4
llm_d_epp_average_queue_size 5.25
llm_d_epp_std_dev_queue_size 0.83
llm_d_epp_average_kv_cache_utilization 0.61
llm_d_epp_std_dev_kv_cache_utilization 0.04
```

(raw/llm-d/docs/architecture/core/router/epp/scheduling.md#L175-187)

Point at the two standard deviations, not the request counts. Even counts with a
high queue-depth std-dev means the router distributed *requests* evenly and
*work* unevenly — the round-robin failure mode wearing a disguise. That
distinction is the whole demo.

## The escalation, if the room is interested

`epp-config-flowcontrol.yaml` adds the Flow Control layer on top of the same
scorers. Scheduling decides *where*; flow control decides *when* and *in what
order*: priority bands so a latency-sensitive caller is dispatched ahead of a
batch caller filling the queue, and saturation detection so the pool holds
requests rather than melting.
(raw/llm-d/docs/architecture/core/router/epp/configuration.md#L229-300)

Requests carry priority via `InferenceObjective`. Flow Control is behind the
`flowControl` feature gate and is off unless enabled.
(raw/rhoai/3.5/deploy-models-using-distributed-inference-with-llm-d.md#L541-663)

## Timing on stage

The burst itself is under two minutes at N=120, concurrency 24. The narration
that matters happens while it runs, so have the "queue depth is not enough"
explanation ready rather than reading numbers as they scroll.

## What tends to go wrong

**One replica takes everything.** The others are not Ready.
`llm_d_epp_ready_endpoints` tells you before you go looking at pods.

**std-dev stays high with an even request count.** Expected — that is the point —
but check `MAX_TOKENS` is high enough that generations overlap. At 32 tokens each
request finishes before the next arrives and there is no load to be aware of.

**No pool metrics at all.** The EPP is not scraping the model servers. Look for
`llm_d_epp_datalayer_poll_errors_total`, which usually means it cannot reach the
backend metrics port.
(raw/llm-d/docs/architecture/core/router/epp/scheduling.md#L221-227)

**429 instead of queuing.** The MaaS token rate limit, working. Raise the
subscription limit for the demo window or bind to a higher-limit subscription.

**Changes to the config have no effect.** The EPP was not restarted. See
[[llm-d-scheduler-configuration]].

## Composes with

- [[demo-llm-d-cache-aware-routing]] — run first; the contrast is the payload
- `manifests/demos/disaggregated/` — prefill/decode split, for an audience that
  has already accepted that routing matters

## See also

- [[llm-d-endpoint-picker]]
- [[llm-d-scheduler-configuration]]
