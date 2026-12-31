---
type: error
products: [rhoai, rhai-inference]
versions: [rhoai-3.6]
sources:
  - observed:2026-12-31 Qwen3.8-27B-INT4 on one L40S, vLLM 0.31.0+rhaiv.9, OpenShift AI 3.6.0 lab cluster
  - https://arxiv.org/pdf/2610.38095
verified: 2026-12-31
confidence: tested
---

# Prefix caching with hybrid models

Qwen3.8 mixes linear and full attention. On vLLM 0.31.0 in OpenShift AI 3.6.0, use **either** prefix caching **or** the draft model with it, not both.

## Symptom

The first answer to a long prompt is good. The same prompt again returns one word over and over ("Register Register Register"). In the Playground, a chat with tools calls the tools and then waits. Agents hit this first, because every step repeats the prompt.

## Test

Send one prompt of 10,000 tokens or more twice, with temperature 0. Compare both answers. The vLLM log shows a draft acceptance rate of exactly `0.0%` for a broken request.

| Options | Prompt | First answer | Same prompt again |
| --- | --- | --- | --- |
| Caching and draft model | 7,100 tokens | Good | Good |
| Caching and draft model | 9,500 and 14,500 tokens | Good | **Broken** |
| Draft model, no caching | up to 25,000 tokens | Good | Good (3 runs) |
| Caching, no draft model | up to 25,000 tokens | Good | Good |

## Cause

Inferred, not confirmed by the vLLM team: the cache restores a wrong state. A hybrid model needs the KV cache and also the state of its linear layers at the same position, and engines keep that state in large blocks. The Nemotron 3.5 paper describes how this makes caching with speculative decoding difficult (section 5.3).

## Fix

`guide/manifests/qwen38-single-gpu.yaml` uses the draft model and `--no-enable-prefix-caching`. For many parallel users with a long shared prompt, use caching instead: remove the three `--speculative-config` options and set `--enable-prefix-caching`.

| Measured on one L40S, 400 output tokens | Draft model (guide) | Prefix caching |
| --- | --- | --- |
| Short prompt, 1 request | **140 tokens/s** | 43 tokens/s |
| Short prompt, 8 parallel | **739 tokens/s** | 295 tokens/s |
| 9,500 shared tokens, 1 request | **6.0 s** | 9.4 s |
| 9,500 shared tokens, 8 parallel | 31.7 s | **11.5 s** |

One run each, inside the vLLM pod, without MaaS. Repeat it with your own prompts.

## With two replicas

`guide/manifests/qwen38-ha.yaml` uses caching without the draft model, because the llm-d scheduler prefers the replica that already holds the start of a prompt. Measured through MaaS on two L40S, 400 output tokens, one run each:

| Load | One replica | Two replicas |
| --- | --- | --- |
| 16 parallel | 519 tokens/s | 516 tokens/s |
| 32 parallel, unrelated prompts | not measured | 990 tokens/s, 16 requests on each replica |
| 32 parallel, prompts with the same start | not measured | 554 tokens/s, most requests on one replica |
| 48 parallel, prompts with the same start | not measured | 788 tokens/s |

Load tests that repeat one prompt therefore hide the second GPU. Use unrelated prompts to measure capacity, and your real prompts to measure what users get.

## See also

- [[configuring-speculative-decoding-and-multimodal-inferencing]]
- [[troubleshooting-the-genai-playground]]
- [[maas-http-500-errors]]
