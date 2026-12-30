---
type: recipe
products: [rhoai, llm-d]
versions: [rhoai-3.5]
sources:
  - raw/llm-d/docs/architecture/advanced/kv-management/prefix-cache-aware-routing.md#L14-84
  - raw/llm-d/docs/architecture/core/router/epp/scheduling.md#L85-135
  - raw/llm-d/docs/architecture/core/router/epp/scheduling.md#L167-240
  - raw/llm-d/docs/architecture/core/router/epp/configuration.md#L324-400
  - raw/maas/docs/samples/models/simulator/model.yaml.md#L14-95
verified: 2026-08-26
confidence: documented
---

# Demo — prefix-cache-aware routing

**Goal.** Make prefix-cache-aware routing visible: the same pool of replicas
concentrates traffic when requests share a prefix and spreads it when they do
not.

**Audience.** Anyone who has been told llm-d "routes intelligently" and wants to
see what that buys.

**Time.** About 8 minutes including the EPP restart. Add 5 for the baseline
comparison.

**Cost.** Four CPU pods. No GPU.

Manifests and driver: `manifests/demos/cache-aware/`.

## Prerequisites

- MaaS installed and verified — [[enabling-maas-on-rhoai]]
- A subscription with enough token budget for ~90 small requests, or the demo
  ends in 429s partway through. Raise `TOKEN_LIMIT` for the demo window, or bind
  the key to a higher-limit subscription.
- `oc`, `jq`, `curl`, `python3`

## The claim

Two requests beginning with the same 2,000 tokens of system prompt should not
both pay to prefill those tokens. If the second lands on the replica already
holding that prefix, vLLM skips the prefill. Only routing can arrange that —
once a request reaches a model server it is too late to choose a different one.

## Why the simulator suffices

The approximate prefix-cache implementation runs entirely inside the EPP: it
approximates tokens by character ratio, hashes fixed-size blocks, keeps an
in-memory LRU of which hashes went where, and after routing assumes the chosen
pod now holds that prefix. No tokenizer, no ZMQ, no model-server cooperation.
(raw/llm-d/docs/architecture/advanced/kv-management/prefix-cache-aware-routing.md#L22-45)

That is why this runs on CPU, and it is also the thing to be honest about on
stage: you are demonstrating the routing *decision*, not a measured cache hit.
The EPP's picture can drift from reality when a pod evicts a prefix under memory
pressure. The precise implementation, driven by real KV events from vLLM over
ZMQ, closes that gap and is what production at scale should use.
(raw/llm-d/docs/architecture/advanced/kv-management/prefix-cache-aware-routing.md#L46-80)

## Steps

```bash
cd manifests/demos/cache-aware
oc apply -f epp-config.yaml
oc apply -f llmisvc.yaml
oc wait --for=condition=Ready llminferenceservice/routing-demo -n llm --timeout=300s
./run.sh
```

The scheduler config is deliberately lopsided — prefix cache at weight 5 against
queue depth at 1 — so the stickiness is unmistakable. Production wants something
nearer the RHOAI default of 3 against 2.

`run.sh` sends two waves through the same pool: 40 requests sharing one long
system prompt, then 40 with distinct long prompts. It reads the distribution from
`llm_d_epp_scheduler_attempts_total`, labelled by `endpoint_name`, rather than
from a response header — the EPP is the component making the decision, so its own
counters are the honest place to read it.
(raw/llm-d/docs/architecture/core/router/epp/scheduling.md#L188-196)

## What to expect

Wave A concentrates on one or two replicas. Wave B spreads across all four. The
exact numbers vary; the shape should not.

Then `llm_d_epp_prefix_indexer_hit_ratio` and `llm_d_epp_prefix_indexer_size`
show the indexer doing work.
(raw/llm-d/docs/architecture/core/router/epp/scheduling.md#L213-220)

## Timing on stage

Four replicas of the simulator are ready in under a minute. The EPP restart is
the slow part at roughly 30–60 seconds, and `run.sh` does it up front — start
talking through the "why the simulator suffices" section while it rolls.

Each wave takes about a minute at 40 sequential requests. Resist raising `N` for
a live audience; the shape is clear at 40 and the difference between waves is
what people remember, not the sample size.

## What tends to go wrong

**Both waves spread.** The shared prefix was shorter than one block.
`blockSizeTokens: 64` means a prompt under roughly 64 tokens produces no match at
all. Lengthen the prefix rather than lowering the block size — short blocks make
the index noisy.

**Both waves concentrate.** Only one replica is Ready. `llm_d_epp_ready_endpoints`
says so in one number.

**No prefix indexer metrics.** No prefix cache producer loaded. Either the
ConfigMap key is not being read — check the EPP logs for a parse error, and see
the `apiVersion` disagreement documented in [[llm-d-scheduler-configuration]] —
or the EPP was not restarted.

**Editing the ConfigMap changes nothing.** Expected. The config is read once at
EPP startup and is never reconciled.
(raw/llm-d/docs/architecture/core/router/epp/configuration.md#L38-50)

**429s partway through.** The MaaS token limit, working correctly. Not a routing
problem.

## Composes with

- [[demo-llm-d-load-aware-routing]] — run straight afterwards; it is the same
  idea with the weights inverted, and the pair is what makes the trade-off land
- The `baseline` config in `manifests/demos/baseline/` — `random-picker`, no
  signals, as a control to run first

## See also

- [[llm-d-endpoint-picker]]
- [[llm-d-scheduler-configuration]]
- [[enabling-maas-on-rhoai]]
- [[llm-d-tiered-kv-cache-offloading]] — the memory-tiering layer (GPU→CPU RAM→POSIX storage) underneath the prefix-cache hits this demo shows.
