---
source: rhai-inference
kind: product-docs
product: Red Hat AI Inference
version: 3.5
title: 3.6 early access release notes
url: "https://docs.redhat.com/en/documentation/red_hat_ai_inference/3.5/html-single/3.6_early_access_release_notes/index"
tokens: 3833
---

# 3.6 early access release notes

---

Red Hat AI Inference 3.5

## Highlights of what is new and what has changed with this Red Hat AI Inference release

Red Hat AI Documentation Team

Legal Notice

**Abstract**

The release notes for Red Hat AI Inference 3.6 summarize all new features and enhancements, notable technical changes, major corrections from the previous version, and any known bugs for each release.

---

## PrefaceCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

Review the highlights of what is new and what has changed with each Red Hat AI Inference 3.6 release.

## Chapter 1. Red Hat AI Inference release notesCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

Red Hat AI Inference provides developers and IT organizations with a scalable inference platform for deploying and customizing AI models on secure, scalable resources with minimal configuration and resource usage.

These release notes document new features, enhancements, bug fixes, known issues, and deprecated functionality for each Red Hat AI Inference release. Security advisories and asynchronous errata updates are published separately as container images become available.

## Chapter 2. Version 3.6 release notesCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

Red Hat AI Inference 3.6 provides fast release container images that optimize inferencing with large language models (LLMs) for NVIDIA CUDA, AWS Neuron, CPU, AMD `ROCm` (Radeon Open Compute), Google TPU (Tensor Processing Unit), Intel Gaudi, and IBM Spyre AI accelerators with multi-architecture support for s390x (IBM Z) and ppc64le (IBM Power). This document covers two releases: the Fast 2 release, and the Red Hat AI Inference 3.6 EA2 release for Distributed Inference with llm-d and Models as a Service (`MaaS`) features.

Note

Starting with version 3.6, Red Hat AI Inference publishes **fast-build container images** in the `rhaii-fast` registry namespace on a cadence independent of the General Availability (GA) release cycle. Fast-build images replace Early Access (EA) container images. Fast-build images apply to Red Hat AI Inference container images only and do not include Distributed Inference with llm-d.

For more information about release types and support durations, see the Red Hat AI Inference life cycle link in the Additional resources section.

### 2.1. Fast 2 releaseCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

The following container images are available as fast releases from the Red Hat Container Registry:

- `registry.redhat.io/rhaii-fast/vllm-cuda-rhel9:3.6.0-fast.2-1791425534`
- `registry.redhat.io/rhaii-fast/vllm-rocm-rhel9:3.6.0-fast.2-1791298717`
- `registry.redhat.io/rhaii-fast/vllm-spyre-rhel9:3.6.0-fast.2-1791296734` for s390x and ppc64le
- `registry.redhat.io/rhaii-fast/model-opt-cuda-rhel9:3.6.0-fast.2-1791410408`
- `registry.redhat.io/rhaii-fast/vllm-cpu-rhel9:3.6.0-fast.2-1791425550`

The following container images are Technology Preview features:

- `registry.redhat.io/rhaii-fast/vllm-spyre-rhel9:3.6.0-fast.2-1791296734` for x86_64
- `registry.redhat.io/rhaii-fast/vllm-tpu-rhel9:3.6.0-fast.2-1791292574`
- `registry.redhat.io/rhaii-fast/vllm-neuron-rhel9:3.6.0-fast.2-1790195844`
- `registry.redhat.io/rhaii-fast/vllm-gaudi-rhel9:3.6.0-fast.2-1791298285`
- `registry.redhat.io/rhaii-fast/vllm-omni-cuda-rhel9:3.6.0-fast.2-1791209357`

Important

Technology Preview features are not supported with Red Hat production service level agreements (SLAs) and might not be functionally complete. Red Hat does not recommend using them in production. These features provide early access to upcoming product features, enabling customers to test functionality and provide feedback during the development process.

For more information about the support scope of Red Hat Technology Preview features, see the Technology Preview Features Support Scope link in the Additional resources section.

The Red Hat AI Inference supported product and hardware configurations have been expanded. For more information, see the Supported product and hardware configurations link in the Additional resources section.

Note

The following Technology Preview container images bundle different upstream vLLM versions:

- `vllm-spyre-rhel9:3.6.0-fast.2` bundles vLLM v0.27.1.
- `vllm-tpu-rhel9:3.6.0-fast.2` bundles vLLM v0.27.1.
- `vllm-neuron-rhel9:3.6.0-fast.2` bundles vLLM v0.16.0.

Red Hat AI Inference 3.6.0-fast.2 packages the upstream vLLM v0.28.0 release. For the complete list of updates, see the vLLM v0.28.0 release notes link in the Additional resources section.

Red Hat AI Model Optimization Toolkit 3.6.0-fast.2 packages the upstream LLM Compressor v0.13.0 release. For the complete list of updates, see the LLM Compressor v0.13.0 release notes link in the Additional resources section.

Speculators library update (Technology Preview) Updated the Speculators library to version 0.7.0.2.

Day 0 access to tested PyTorch wheels through Red Hat AI Inference Server base images Red Hat AI Inference Server provides PyTorch base images with the Public Index for PyTorch preconfigured. The images provide Red Hat-built PyTorch wheels that are tested in the corresponding base image and are available on the day of an upstream PyTorch release. For supported CPU and CUDA variants, ML engineers can select the PyTorch version that matches their model or application requirements without waiting for a new Red Hat AI Inference Server release. The Public Index is supported through the PyTorch base image and is not a standalone installation path.

The Gaudi container image bundles vLLM v0.26.0, which fixes the following CVEs:

- CVE-2026-90553
- CVE-2026-93592
- CVE-2026-73558
- CVE-2026-78684
- CVE-2026-69147

The TPU and Spyre container images bundle vLLM v0.27.1, which addresses the following CVEs:

- CVE-2026-90553 (GHSA-3c86-2m5g-59q7)
- CVE-2026-93592 (GHSA-25q3-v2hm-8vpf)

### 2.2. Red Hat AI Inference 3.6 EA2 releaseCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

Important

The Distributed Inference with llm-d and Models as a Service (`MaaS`) features are Early Access features. Early Access releases are not supported by Red Hat in any way and are not functionally complete or production-ready. Do not use Early Access releases for production or business-critical workloads. Use Early Access releases to test upcoming product features in advance of their possible inclusion in a Red Hat product offering. Use them to test functionality and provide feedback during the development process. These features might not have any documentation, are subject to change or removal at any time, and testing is limited. Red Hat might provide ways to submit feedback on Early Access features without an associated SLA (service level agreement).

You can use CPU inference with Distributed Inference with llm-d in your cluster.

CPU inference is suitable for smaller models, cost-sensitive workloads, and developer or test environments where lower throughput is not a concern.

To configure CPU inference, you select the CPU `LLMInferenceServiceConfig` for your release and add it to `spec.baseRefs` in your `LLMInferenceService` CR. The config supplies CPU serving settings for the model pods, which can run on CPU-only nodes when the cluster has enough capacity. The Endpoint Picker (EPP) routes requests to the CPU-backed model server.

Run the following `oc` command to see the available `LLMInferenceServiceConfig` resources in the cluster:

```bash
$ oc get llminferenceserviceconfigs -A
```

To apply the config, add the relevant `LLMInferenceServiceConfig` entry to the `LLMInferenceService` CR, for example:

```yaml
spec:
  baseRefs:
    - name: v3-6-0-kserve-config-llm-template-cpu
```

Distributed inference with llm-d routing on IBM P/Z (ppc64le, s390x) Platform Operators can deploy LLM inference workloads with intelligent request routing across multiple model-serving replicas on IBM Power (ppc64le) and IBM Z (s390x) architectures.

### 2.3. Known issuesCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

- IBM P/Z authentication cannot be enabled for `LLMInferenceService` due to unsupported RHCL Operator. The Red Hat Connectivity Link Operator (RHCL) is not supported on IBM Power (ppc64le) and IBM Z (s390x). As a result, you cannot enable authentication for `LLMInferenceService`. To work around this issue, in the `LLMInferenceService` metadata, add the following annotation: `[security.opendatahub.io/enable-auth:|http://security.opendatahub.io/enable-auth:] 'false'` This annotation bypasses the authentication requirement and missing CRDs from the RHCL Operator and allows the creation of the `LLMInferenceService`.

- IBM P/Z default RHAII vllm-cpu image for tokenizer config is unavailable on IBM P and IBM Z. The existing RHAII vllm-cpu image used for the tokenizer configuration is not available for IBM Power (ppc64le) and IBM Z (s390x). As a result, the tokenizer component cannot pull the container image or start when creating an `LLMInferenceService` on IBM P/Z. To work around this issue, when creating an `LLMInferenceService`, override the tokenizer image to use the RHOAI vllm-cpu image: [registry.redhat.io/rhoai/odh-vllm-cpu-rhel9:v3.5.0-1786557544|http://registry.redhat.io/rhoai/odh-vllm-cpu-rhel9:v3.5.0-1786557544] This allows the tokenizer pod to successfully pull the image and start on IBM Power and IBM Z.

- Aborted requests leak GPU and host memory during vLLM-Omni audio and image generation. Aborted requests leak GPU and host memory on the audio generation path and the image generation path. No known workaround exists.

- Video encoding requires an H.264 library that is not included in the container image. Video encoding requires H.264 support that is not included in the container image for licensing reasons. This limitation applies to any video workload. The `ffmpeg-free-rhai` package only enables H.264 support when a compatible `libopenh264.so.7` is provided at runtime. To work around this issue, provide `libopenh264.so.7` at runtime. For OpenShift or Kubernetes deployments, use volume mounts to make the library available to the container.
- DeepSeek-R1-Distill-Qwen-32B does not support tool calling. No dedicated tool-call parser exists upstream for the DeepSeek-R1-Distill model family, so tool-calling requests fall back to the best-effort `hermes` parser and fail. No known workaround exists.
- Tool-calling requests to Qwen3.6-35B-A3B-NVFP4 and Qwen3-32B-NVFP4 can return a truncated response. These thinking models emit a reasoning block before the tool call. When the token budget is small, reasoning can consume the entire budget before the tool-call JSON completes, truncating the response. Completion, chat, and streaming requests are not affected. No known workaround exists.

- MXFP4 GPT-OSS models fail on AMD EPYC (Zen) CPUs. When you run an MXFP4 gpt-oss model, such as `RedHatAI/gpt-oss-120b`, on an AMD EPYC (Zen) CPU, the MXFP4 Mixture of Experts (MoE) CPU backend does not support the deployment configuration. The runtime returns the following error: `ValueError: Mxfp4 MoE backend 'CPU' does not support the deployment configuration since kernel does not support current device cpu.` No known workaround exists.

- GPT-OSS chat completions return an error when `ignore_eos` is enabled. When `ignore_eos=true` and a `gpt-oss` model finishes its Harmony turn before reaching `max_completion_tokens`, vLLM suppresses the Harmony stop tokens and generation continues past the turn boundary. The response parser then receives an unexpected token and raises a `HarmonyError`, causing the Chat Completions request to fail with HTTP 500. No known workaround exists.

- Qwen2.5-VL models crash during encoder profiling on AMD `ROCm`. The `Qwen/Qwen2.5-VL-7B-Instruct` and `RedHatAI/Qwen2.5-VL-7B-Instruct-FP8-Dynamic` models crash with a `hipErrorInvalidConfiguration` error during VL encoder profiling on `ROCm` 7.14. To work around this issue, disable CUDA graph capture: `--enforce-eager true`

- Qwen3.6-FP8 produces empty streaming output on AMD `ROCm`. The `RedHatAI/Qwen3.6-35B-A3B-FP8-dynamic` model produces empty streaming output when FP8 quantization is combined with CUDA graph capture on `ROCm`. To work around this issue, disable CUDA graph capture: `--enforce-eager true`

- Gemma 4 MoE models crash on AMD `ROCm` due to unsupported activation function. The `google/gemma-4-26B-A4B-it` and `RedHatAI/gemma-4-26B-A4B-it-FP8-Dynamic` models crash because the aiter MoE kernel does not support the GELU_TANH activation function on `ROCm`. To work around this issue, use the Triton MoE backend: `--moe-backend triton`

- Distil-Whisper models crash during audio transcription on AMD `ROCm`. The `distil-whisper/distil-large-v3` model crashes with a `miopenStatusUnknownError` error in the Whisper encoder’s first convolution layer when serving audio transcription or translation requests on AMD MI300X accelerators on `ROCm`. No known workaround exists.

- Whisper models fail to load with a pin_memory error. Whisper models fail to serve with the error `RuntimeError: pin_memory=True requires a CUDA device`. This is a regression introduced in vLLM 0.25 and does not affect Red Hat AI Inference 3.5.0. To work around this issue, disable the V2 model runner: `VLLM_USE_V2_MODEL_RUNNER=0`

### 2.4. Additional resourcesCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

- [Red Hat Container Registry](https://registry.redhat.io)
- [Technology Preview Features Support Scope](https://access.redhat.com/support/offerings/techpreview/)
- [Red Hat AI Inference life cycle](https://access.redhat.com/support/policy/updates/rhaii)
- [Supported product and hardware configurations](https://docs.redhat.com/en/documentation/red_hat_ai/3/html-single/supported_product_and_hardware_configurations/index)
- [vLLM v0.28.0 release notes](https://github.com/vllm-project/vllm/releases/tag/v0.28.0)
- [LLM Compressor v0.13.0 release notes](https://github.com/vllm-project/llm-compressor/releases/tag/0.13.0)

## Legal NoticeCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

Copyright Empty© Red Hat.

Except as otherwise noted below, the text of and illustrations in this documentation are licensed by Red Hat under the Creative Commons Attribution–Share Alike 3.0 Unported license . If you distribute this document or an adaptation of it, you must provide the URL for the original version.

Red Hat, as the licensor of this document, waives the right to enforce, and agrees not to assert, Section 4d of CC-BY-SA to the fullest extent permitted by applicable law.

Red Hat, the Red Hat logo, JBoss, Hibernate, and RHCE are trademarks or registered trademarks of Red Hat, LLC. or its subsidiaries in the United States and other countries.

Linux® is the registered trademark of Linus Torvalds in the United States and other countries.

XFS is a trademark or registered trademark of Hewlett Packard Enterprise Development LP or its subsidiaries in the United States and other countries.

The OpenStack® Word Mark and OpenStack logo are trademarks or registered trademarks of the Linux Foundation, used under license.

All other trademarks are the property of their respective owners.
