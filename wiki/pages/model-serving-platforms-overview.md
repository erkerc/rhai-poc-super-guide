---
type: concept
products: [rhoai]
versions: [rhoai-3.5]
sources: [raw/rhoai/3.5/configuring-your-model-serving-platform.md#L33-77]
verified: 2026-08-25
confidence: documented
---

# Model-serving platforms overview

RHOAI's model-serving workflow: upload a trained model to S3-compatible object storage, a
persistent volume claim, or an OCI image; access and train it from a project workbench
([[rhoai-workbench]]); then serve/deploy it on a model-serving platform. Deploying makes the
model available as a service (a model runtime server) with an inference endpoint you can query
via API ("model inferencing") — visible from the RHOAI dashboard.

As of RHOAI 3.5, an administrator chooses between two serving platforms per business need:

## Model serving platform

Deploys each model on its own dedicated runtime server. Built on [KServe](https://github.com/kserve/kserve).
Recommended for production; suited to large models such as LLMs and generative AI. Configured
through ServingRuntime and InferenceService (KServe CRDs) (the `ServingRuntime` and `InferenceService` CRDs), and
requires the `kserve` component to be enabled via [[datasciencecluster]] — see
[[installing-rhoai-components]].

### Authenticated KServe RawDeployment Routes

Checked on 15 December 2026 against the [RHOAI 3.5 inference guide](https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.5/html-single/deploying_models/index#making_inference_requests_to_deployed_models), [upstream controller constants](https://github.com/opendatahub-io/odh-model-controller/blob/main/internal/controller/constants/constants.go) and [Route reconciler](https://github.com/opendatahub-io/odh-model-controller/blob/main/internal/controller/serving/reconcilers/kserve_raw_route_reconciler.go). The controller details describe upstream source. Verify them against the deployed version.

For an `InferenceService` with `serving.kserve.io/deploymentMode: RawDeployment`, the upstream controller reads `networking.kserve.io/visibility: exposed` from **labels** and `security.opendatahub.io/enable-auth: "true"` from **annotations**. It creates a same-name re-encrypt Route targeting the protected backend. Check ownership, admission, TLS and rejection of unauthenticated requests before sending a [short-lived service account token](https://docs.redhat.com/en/documentation/openshift_container_platform/4.21/html-single/authentication_and_authorization/index#bound-service-account-tokens). Re-encryption alone does not prove authorization is enforced.

## NVIDIA NIM model serving platform

Deploys NVIDIA-optimized models using NVIDIA Inference Microservices (NIM), part of NVIDIA AI
Enterprise — a set of microservices for GPU-accelerated inferencing (virtual screening, content
generation, avatar creation, etc.). The NIM platform is **built on top of** the model serving
platform: the model serving platform must be installed and enabled first. See
[[enabling-nvidia-nim-model-serving-platform]].

## Choosing

- Want each model on its own runtime server (LLMs, gen AI, production use)? → model serving
  platform.
- Want to deploy NVIDIA-optimized models as NIMs? → NVIDIA NIM model serving platform (which
  itself depends on the model serving platform being enabled).

## See also

- ServingRuntime and InferenceService (KServe CRDs) — the CRDs the model serving platform uses
- [[accelerator-serving-runtimes]] — which preinstalled runtimes support which accelerators
- [[enabling-model-serving-platform]] — the enablement procedure
- [[enabling-nvidia-nim-model-serving-platform]] — the NIM-specific enablement procedure
- [[red-hat-openshift-ai]] — general RHOAI workflow context
