---
type: component
products: [rhoai, llm-d]
versions: [rhoai-3.5]
sources:
verified: 2026-10-07
confidence: documented
---

# llm-d Flow Control

GA as of RHOAI 3.5. Priority-aware admission
control for mixed workloads sharing one model pool — the mechanism that lets
you safely run interactive and batch traffic, or multiple tenants, against
the same GPU capacity without one workload starving another.

## Problem it solves

Without flow control, every request to a saturated model pool is treated
identically — a batch job or a low-priority tenant can consume capacity that
a latency-sensitive interactive request needed, and the only operational
fix today is over-provisioning: reserving separate GPU capacity for every
possible traffic peak. Flow control lets multiple workload classes share
one pool safely instead.

## How it works

1. Requests are organized into queues by **priority band** and **tenant
   identity** — this classification happens before admission, not after.
2. While the pool has capacity, requests are admitted normally — flow
   control adds no overhead in the unsaturated case.
3. Once the pool **saturates** (a configured threshold), the scheduler
   starts queueing and advances higher-priority traffic first, applying a
   configured fairness policy across tenants so no single tenant's
   low-priority backlog can block every other tenant's queue.

Configuration surface: priority bands, tenant identity, the saturation
threshold, and the fairness policy.

## Two named request classes (the worked example)

A documented deployment pattern multiplexes two request classes onto one
model:

- **Critical** — always honored first; SLO objectives (TTFT, TPOT, NTPOT)
  are enforced even under load.
- **Sheddable** — lower priority; may be delayed, and is the first thing
  **shed** (dropped) to protect critical-traffic SLOs when the pool is
  overloaded. SLOs for sheddable traffic are best-effort, not guaranteed.

This is also exposed as a **Batch Gateway**: an OpenAI-compatible
`/v1/batches` + `/v1/files` API — a drop-in batch interface that runs large
jobs (bulk dataset inference, embeddings, evals) *alongside* interactive
traffic on the same deployment. A dispatcher watches queue depth, latency,
and utilization, and throttles the batch flow so it only consumes capacity
interactive traffic isn't using — flow control is the guardrail that keeps
batch jobs from ever violating interactive SLOs.

## Queueing discipline: EDF, deadline-ordered, per flow

Each flow (tenant × priority combination) gets its **own queue, ordered by
deadline** — earliest-deadline-first (EDF) within a flow. **Negative
priority values are shed first**, before anything else. Worked numeric
example from the architecture:

| Flow | Requests (name, deadline) |
|---|---|
| tenant A · priority 100 | R2 (120ms), R1 (200ms), R6 (400ms) |
| tenant B · priority 100 | R3 (300ms) |
| any · priority < 0 | R4 (shed), R5 (shed) |

Outcome when saturated: **admit now** — R2, R1, R3 (earliest deadlines
across the non-negative-priority flows); **queued** — R6; **shed** — R4, R5
(negative priority, dropped outright rather than queued). The negative-
priority class is explicitly a *shed* class, not a low-priority queue —
it never waits, it is simply dropped under saturation.

## Related

- [[llm-d-endpoint-picker]] — the EPP component flow control's admission decision sits alongside; EPP picks *which pod*, flow control decides *whether/when* a request is admitted at all.
- [[llm-d-tiered-kv-cache-offloading]] — the other RHOAI 3.5 GA llm-d operability feature, orthogonal to this one (memory management vs. admission control).
- [[kuadrant-ratelimitpolicy]], [[kuadrant-tokenratelimitpolicy]] — a different layer: those govern *how many requests/tokens a client may send* (gateway-level, policy CRDs); llm-d flow control governs *how the inference pool itself schedules admitted requests under saturation* (scheduler-level). They compose rather than overlap.
