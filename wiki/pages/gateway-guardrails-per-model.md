---
type: procedure
products: [rhoai, rhcl]
versions: [rhoai-3.6]
sources:
  - https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/secure-protect_ai_applications_with_maas_guardrails
  - https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/secure-getting_started_with_maas_guardrails
  - https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/secure-aiguardrail_cr_reference
  - observed:2026-12-31 OpenShift AI 3.6.0 lab cluster, Qwen on the cluster and GLM as an external model
verified: 2026-12-31
confidence: tested
---

# Gateway guardrails with a switch for each model

Module 11 has the steps. This page has what is behind them.

## The switch

`AIGuardrail` alone checks nothing. It works where something names it (documented):

| Where | Field | Applies to |
| --- | --- | --- |
| `AITenant` | `spec.guardrails[]` | All models of the tenant |
| `MaaSTenantConfig` | `spec.guardrails[]` | All models of the tenant |
| `MaaSSubscription` | `spec.modelRefs[].guardrails[]` | One model in one subscription |

The checks of all levels add up. So a policy on the tenant can't be switched off for a single model. For a switch per model, use only the subscription, and change every subscription that contains the model. `guide/scripts/guardrail.py` does that.

The dashboard of 3.6.0 has no field for it. It shows the guardrail only in the YAML tab. Saving a subscription in the form kept the guardrail (observed).

## What the gateway does with it

Observed in `openshift-ingress` when the first guardrail is attached:

1. The controller adds a filter `ai_guardrails` for each combination of checks to the ConfigMap `payload-processing-plugins`, and rolls out `payload-processing`.
2. A request carries an internal header when its model and subscription have the guardrail. Only then the filter runs.
3. The filter calls `/v1/checks` of the NeMo server. A refusal becomes `403` with the name of the rule. A timeout or an error becomes `500`. The request never goes on without its check.

## Why external models return 401 in 3.6.0

Without a guardrail, external models skip the filter `ipp`. With one guardrail anywhere in the tenant, the controller sends them through it. The order is then:

1. Filter `external-model` puts the provider's key into the header `authorization`.
2. Filter `ipp` removes `authorization` and `x-api-key`, so that a user's key never reaches a model.
3. The provider gets no key and answers `401`.

So in 3.6.0, use guardrails or external models in a tenant, not both. A second tenant has its own gateway and should keep them apart. Multi-tenancy is Technology Preview, and we didn't run it.

The order of the filters is an inference from the generated `EnvoyFilter` objects and the ConfigMap. The `401` is observed.

### Unsupported workaround

`guide/manifests/workarounds/guardrails-external-models.yaml` keeps the provider's key across step 2 with three small Lua filters in an `EnvoyFilter`. It compares the header with the one that the user sent, and never passes the user's key on. With it, GLM returned `200`, and the checks applied (observed).

**It is not officially supported.** Red Hat doesn't document it, and an update can break it. It is a separate file and a separate GitOps package, `11-workaround-external-models`, and nothing includes it. Use it only in a lab, and remove it when the product is fixed.

## Rules for personal data

`default-pii` masks 22 kinds of data, also places, dates, titles such as "Assistant", and names. A tool call for the weather in a city failed, because the model saw `<LOCATION>`. Use an own ConfigMap with the kinds that you need.

Masking happens in the gateway. Two places keep the original text:

- The log of the NeMo server, in `redhat-ai-gateway-infra`
- The trace in MLflow, because the Playground writes it before the request reaches the gateway. See [[enabling-playground-tracing]]

## Speed

The injection detector is a ModernBERT model on the CPU. It reads 2,500 characters at a time, one after the other, and all messages of the conversation count.

| Prompt | EPYC 7R13 | EPYC 7571 | No guardrail |
| --- | --- | --- | --- |
| 100 characters | 0.26 s | 0.35 s | 0.18 s |
| 2,400 | 0.63 s | 1.27 s | 0.21 s |
| 5,000 | 3.1 s | 6.5 s | 0.32 s |
| 10,000 | 11.6 s | 21.3 s | 0.17 s |
| 20,000 | over 30 s | over 30 s | 0.61 s |

- The server doesn't stop when the gateway gives up. Old requests keep the CPU busy, and the next ones wait. After a test with 16 parallel requests, short prompts took 8 seconds.
- The pod has no CPU or memory request unless you set `spec.resources`.
- `OMP_NUM_THREADS=4` was slower.

## Requests that don't work with a guardrail

Without a guardrail, all of these returned `200` for Qwen. With one:

| Request | Result |
| --- | --- |
| `content` as a list of parts | `502` with `cannot redact: message content is not a string`, or `403` |
| `/v1/responses`, `/v1/completions` | `500` |

## See also

- [[nemo-guardrails]]
- [[externalmodel]]
- [[maas-http-500-errors]]
- [[detecting-hap-and-prompt-injection]]
