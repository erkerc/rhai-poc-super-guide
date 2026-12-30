---
source_url: https://docs.redhat.com/en/documentation/red_hat_ai_enterprise/3.6/discover-red_hat_ai_enterprise_components
version: 3.6
fetched_date: 2026-12-21
---

Red Hat AI Enterprise components
================================



Red Hat AI Enterprise components
================================

Learn what is included in a Red Hat AI Enterprise subscription: the Red Hat AI Enterprise platform, Red Hat AI Gateway, and Red Hat AI Factory with NVIDIA.

Bundle at a glance
------------------

Red Hat AI Enterprise is an integrated AI platform for deploying and managing efficient and cost-effective AI models, agents, and AI-powered applications across hybrid cloud environments. The bundle centers on the following components on a shared Red Hat OpenShift foundation:

* Red Hat AI Enterprise platform
* Red Hat AI Gateway
* Red Hat AI Factory with NVIDIA

You can adopt the components together or independently. They share open source foundations and a consistent operational model, so that models, agents, and pipelines can move between them as your requirements change.

Red Hat AI Enterprise platform
------------------------------

Definition
:   An integrated AI platform for building, tuning, deploying, and managing predictive, generative, and agentic AI on one Kubernetes-based platform.

What it provides
:   * **AI development.** Managed workbenches, common frameworks, and self-service tools for building predictive models, tuning language models, and assembling AI-powered applications.
    * **Registry and catalog.** A central registry and governed catalogs for models, agents, and MCP servers, so that teams discover and reuse trusted, versioned assets.
    * **Inference at scale.** Optimized runtimes, including vLLM and llm-d, that serve models efficiently and scale as demand grows.
    * **Agentic AI.** A unified API and out-of-the-box components for building agentic workflows, with AgentOps for tracing and observability.
    * **Security and AI safety.** Layered security across the runtime, model, and platform, plus adversarial red teaming and runtime guardrails.
    * **GPU operations and governance.** Scheduling, prioritization, and quota management for accelerators across the organization.
    * **Observability.** Tracing, model performance monitoring, and platform health monitoring.

Foundation
:   Red Hat OpenShift, with support for multiple accelerator types and deployment on-premise, in public clouds, at the edge, and in disconnected environments.

Red Hat AI Gateway
------------------

Definition
:   A gateway layer that sits between your users and your models. It governs how users consume models and agents, and how agents reach internal and external tools.

Former name
:   Red Hat AI Gateway was formerly Red Hat Connectivity Link. It is built on the Envoy proxy and the Kubernetes Gateway API.

What it provides
:   * **Models-as-a-Service.** Expose approved models as API endpoints, control access, and meter usage for models that you host or that model providers host.
    * **Model and agent governance.** Apply authentication, authorization, and rate-limiting policies at the API level.
    * **MCP gateway.** Gather MCP servers behind a single endpoint and enforce per-tool authorization, so that each agent can reach only the tools that it is granted.
    * **Observability.** Use dashboards, metrics, tracing, and alerts to monitor gateway traffic and policy decisions.

Where it fits
:   Red Hat AI Gateway completes the inference pillar by controlling model consumption, and the agents pillar by governing agent-to-tool access.

Red Hat AI Factory with NVIDIA
------------------------------

Definition
:   A co-engineered, enterprise-supported solution that combines Red Hat AI Enterprise with NVIDIA AI Enterprise to take AI from one-off pilots to production at scale.

What it includes
:   * **Red Hat AI Enterprise** for the AI platform, lifecycle management, inference, and governance capabilities.
    * **NVIDIA AI Enterprise** for NVIDIA AI software, frameworks, and acceleration libraries.
    * **NVIDIA accelerated computing and networking** as the infrastructure foundation.

Hardware support
:   Provides Day 0 support for running inference on NVIDIA Vera Rubin hardware. Partner-optimized editions, including OpenShift for NVIDIA and Red Hat Enterprise Linux for NVIDIA, address the gap between NVIDIA hardware availability and standard release cycles so that you can test on next-generation hardware early.

Primary use
:   Organizations that want a validated, co-engineered AI factory for customizing and scaling production models on NVIDIA infrastructure.

How the components work together
--------------------------------

1. Red Hat AI Enterprise provides the development, registry, inference, agentic, safety, and observability capabilities.
2. Red Hat AI Gateway exposes approved models through Models-as-a-Service and governs how users and agents reach models and tools.
3. Red Hat AI Factory with NVIDIA supplies the NVIDIA-validated software and hardware foundation for production inference, including Day 0 support for NVIDIA Vera Rubin.
