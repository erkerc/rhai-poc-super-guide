---
type: component
products: [rhoai, llm-d]
versions: [rhoai-3.5]
sources:
verified: 2026-10-07
confidence: documented
---

# llm-d tiered KV-cache offloading

The GPU→CPU tier reached GA in RHOAI 3.5; a further GPU→CPU→POSIX-filesystem
tier is Developer Preview . Extends the
prefix-cache reuse that [[llm-d-endpoint-picker]] already routes toward, by
giving cached KV blocks somewhere to go when GPU memory is full instead of
evicting them outright.

## Why it exists

vLLM does not use host RAM at all during inference by default — the KV
cache is an LRU cache that lives entirely in GPU memory. If a cluster's GPU
RAM holds roughly 100k tokens of cache and ten concurrent requests average
10k tokens each, that budget is tight: without somewhere else to put a
cache entry, you either evict it before a follow-up request can reuse it
(losing the whole point of prefix caching — see [[llm-d-endpoint-picker]]'s
prefix-aware routing) or you simply can't cache as much as the traffic
pattern would benefit from.

## The two offload tiers

1. **CPU RAM offloading (GA)** — cached KV blocks move from GPU memory to
   host CPU RAM with a **global index**, so any pod in the pool can be
   routed toward a cache hit that now lives in CPU RAM rather than only
   in the GPU memory of the specific pod that created it. Documented as
   effectively free capacity: CPU RAM is otherwise idle for a workload
   that's GPU-bound, so this tier costs no extra hardware.
2. **Remote/POSIX-filesystem storage offloading (Developer Preview)** —
   a further tier beyond CPU RAM, for cache entries too large or too old
   to justify RAM but still worth avoiding a full prefill recompute for.
   Referenced alongside NVIDIA's CMX (Context Memory Storage) platform as
   an example of the hybrid storage/RAM layer this tier targets.

The stated goal across both tiers: **leverage all system resources — not
just GPU memory — to maximize the prefix-cache hit rate across the
cluster**, rather than treating GPU memory as the only place a cache entry
can live.

## How it's wired into routing

Both tiers plug into the same [[llm-d-endpoint-picker]] architecture already
documented in this wiki: the EPP's prefix-aware scorer reads live KV-cache-
event data (pushed by vLLM pods as they populate/evict cache blocks) to
decide which pod has a warm hit for a given prompt prefix. Tiered offloading
changes *where* a "warm" cache entry can physically live — GPU, then CPU
RAM, then remote storage — without changing the scoring/routing contract
the EPP already uses.

## Related

- [[llm-d-endpoint-picker]] — the scorer/router this offloading tier extends the reach of; prefix-cache locality is one of the EPP's scoring inputs.
- [[llm-d-flow-control]] — the other RHOAI 3.5 GA llm-d feature shipped alongside this one; orthogonal (admission control vs. memory tiering).
- [[demo-llm-d-cache-aware-routing]] — the existing demo recipe for prefix-cache-aware routing; this page's offload tiers are the memory-management layer underneath that demo's routing behavior.
