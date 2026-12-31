---
type: version
products: [rhoai]
versions: [rhoai-3.5, rhoai-3.6]
sources:
  - raw/rhoai/3.6/release-notes.md
  - https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/whats_new-red_hat_openshift_ai_3_6_release_notes
  - https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/secure-getting_started_with_maas_guardrails
  - observed: live OCP 4.22 / RHOAI 3.6.0 + RHCL 1.5.1 cluster, 2026-12-19
verified: 2026-12-19
confidence: documented
---

# RHOAI 3.6 GA — what changes from 3.5

Follows [[rhoai-3.5-changes-from-3.4]] and supersedes [[rhoai-3.6-early-access]] with official Red Hat OpenShift AI 3.6 GA release notes (`raw/rhoai/3.6/release-notes.md`, last modified `2026-12-01`) plus live cluster verification (`rhods-operator.3.6.0`, `rhcl-operator.v1.5.1`, `2026-12-19`).

## Major platform & breaking changes

- **`DataScienceCluster` v3 API (`datasciencecluster.opendatahub.io/v3`):** New storage version (v2 deprecated with conversion webhook; v1 retired — run `rhai-cli lint --target-version 3.6.0` and `dsc.storage-version.migrate` via `registry.redhat.io/rhoai/rhai-cli-rhel9:v3.6` before upgrading).
  - `dashboard.managementState` → `dashboard.standard.managementState` + `dashboard.maasPortal.managementState`
  - `modelregistry` (`registriesNamespace`) → `aiHub` (`instancesNamespace`)
  - `feastoperator` + `dataRegistry` → `data.featureStore` + `data.dataRegistry`
  - `kserve.modelsAsService` → `aigateway.modelsAsAService` (removed from `kserve` in v3)
  - Removed in v3: `trainingoperator`, `llamastackoperator`, `kserve.wva` (Workload Variant Autoscaler replaced by KEDA).
- **Operator-managed `NetworkPolicy` (GA):** Every RHOAI operator automatically reconciles least-privilege `NetworkPolicy` resources for its operands (CIS 5.3.2 / OCP 5.0 compliance).
- **Central TLS profile consistency (GA):** Components inherit the cluster TLS security profile and restart if it cannot be read.
- **Red Hat AI Python Index 3.6 path:** `https://packages.redhat.com/api/pypi/public-rhai/rhoai/3.6/<variant>/simple/`.
- **FMS Guardrails removed:** NeMo Guardrails is now the sole supported guardrails runtime (`NemoGuardrails.spec.MCPGatewayConfig` also removed; migrate MCP Gateway guardrails to RHCL 1.5 `MCPGateway` CRs).
- **EvalHub drops `MLFLOW_INSECURE_SKIP_VERIFY=true`:** Configure `EvalHub.spec.mlflow.tls.caBundle` instead.

## Key GA graduations & new capabilities (3.6 GA)

- **Models-as-a-Service:** External model egress **GA**; **MaaS Guardrails GA** (`AIGuardrail` `aigateway.opendatahub.io/v1alpha1` + `NemoGuardrails` `aiGatewayMode: true`, `exposeRoute: false`, built-in offline CPU profiles `default-pii`, `default-injection`, `default-safety`, `default-all`); **Loki-based showback GA** (replaces legacy Prometheus dashboard); **Praxis ExtProc** (TP/auto-enabled replacing IPP); Dashboard external-model CRUD (TP); non-default tenant external models via `gatewayRefs` + `tenantRef` (TP); MaaS Portal SSO (TP); Embedding models `endpointType` (TP); Subscription `inferencePriority` (TP); Multi-cluster model access (TP).
- **Serving & GPU:** 11 built-in `ClusterServingRuntime`s (`v3-6-0-csr-kserve-*`, live-verified on 3.6.0); `LocalModelNamespaceCache.spec.pvcRef` shared RWX cache (GA); KEDA autoscaling replacing WVA; llm-d 1.0 (Hierarchical KV Cache Tiering, InfiniBand P/D Disaggregation, OpenAI `/v1/batches`, Tool-Calling Observability, KServe Audit Logs, Tempo MaaS→EPP→vLLM tracing); Kueue Cluster Queue Utilization tab (GA) & DRA MIG `HardwareProfile.spec.dra.resourceClaimTemplateName` (TP); Intel Gaudi deprecated (planned removal 3.7).
- **MCP & Agents:** **MCP Lifecycle Operator GA**; **Feast MCP Server GA**; **Gen AI Studio GA**; **AutoRAG GA** (Milvus/PGVector, MaaS models, OCR, audio transcription); **AutoML GA**; Red Hat–built **OpenShell (TP)**; callable Playground agents via Agent Sandbox Operator (`genAiAgentDeployment`, DP).
- **MLflow & EvalHub:** MLflow `3.17.0` (live-verified) with dedicated **Observe & monitor → Agent traces** nav (the release notes call it agent observability), streaming/workspace-isolated artifacts, **Skill Registry (TP)**, **Data Registry (TP)**; EvalHub **LightEval** & **AISI Inspect AI** (GA), HF Hub & Git datasets (GA), K8s lifecycle events & `metrics_schema` (GA), **Python-native TrustyAI + PostgreSQL** (GA).
- **Workbenches:** New minimal multi-arch images (`jupyter-universal-notebook`, `code-server-minimal-notebook`), **GitHub Copilot in `code-server` v4.122.1 (GA)**, ARM64 (`aarch64`) support (GA), **Connection Verification GA**, 3.6–3.8 deprecation timeline (5 legacy images in Stage 1 Notice), and **Workbenches 2.0 (DP)**.

## Dashboard menus in 3.6.0

Read from the dashboard on 2026-12-31. The guide uses these names.

- **AI hub:** Agents (Developer Preview), Models (Catalog, Registry, Deployments with Internal and External models), MCP servers (Catalog, Registry, Deployments)
- **Gen AI studio:** AutoRAG, Playground, AI asset endpoints, API keys, Prompts
- **Develop & train:** Pipelines, Experiments, Jobs, AutoML, Evaluations (Technology Preview)
- **Observe & monitor:** Metrics, Infrastructure, Agent traces
- **Settings:** Cluster settings, Environment setup, Model resources and operations, MCP resources, User management, MaaS governance

## Critical 3.6.0 known issues & workarounds

1. **RHCL 1.5.0 stream cutoffs (45–50s):** RHOAI 3.6 enables `maas-telemetry` by default; upgrade RHCL to **1.5.1+** (`stable-1.5`).
2. **RHCL `MissingDependency` startup cache (fails open):** Restart `kuadrant-operator-controller-manager` with `-l app=kuadrant,control-plane=controller-manager` after GatewayClass/Istio CRDs are ready.
3. **`ExternalModel` + `AIGuardrail` 401/403:** One attached `AIGuardrail` makes every `ExternalModel` of the tenant return 401 in 3.6.0. Use one or the other. Cause: [[gateway-guardrails-per-model]].
4. **GCP `oauth2` / AWS `sigv4` `ExternalProvider` failure:** `ai-gateway-controller` accepts only `apikey`/`bearer_token` in 3.6.0 (use Bedrock Mantle `bedrock-openai` with `apikey`, or remain on 3.5).
5. **MCP Gateway cross-namespace HTTP 504:** Set explicit `MCPServer.spec.network.ingressFrom` peers including the Gateway data-plane namespace.
6. **EvalHub MLflow `x509` 400 after upgrade:** Populate `EvalHub.spec.mlflow.tls.caBundle` from `openshift-config-managed/default-ingress-cert` and restart EvalHub pods.
7. **AI Hub reset on 3.5→3.6 upgrade:** Re-enable `spec.components.aiHub.managementState: Managed` in DSC v3 if reset during OLM CRD transition.
8. **Fresh RHOAI 3.6 `OdhDashboardConfig` CEL validation (live-observed `2026-12-21`):** Omit legacy `spec.dashboardConfig.externalModels` and `maasAuthPolicies` on fresh 3.6 installs (CEL rejects them).
9. **COO 1.5.7 `ValidatingAdmissionPolicy` (`authorize-cr-writes.observability.openshift.io`, live-observed `2026-12-21`):** Bind a `ClusterRole` granting `observability.openshift.io` + `monitoring.rhobs` + `perses.dev` writes to RHOAI 3.6's modular operator ServiceAccounts in `redhat-ods-applications` (`odh-observability`, `kserve-module-controller-manager`, `data-science-pipelines-operator-controller-manager`) and restart those controllers.
10. **OpenTelemetry Operator 0.158.0 `data-science-collector` webhook (`cert-manager is not available`, live-observed `2026-12-21`):** Grant `cert-manager.io` (`certificates`, `issuers`, `clusterissuers`) CRUD to `openshift-opentelemetry-operator/opentelemetry-operator-controller-manager` and restart the operator pods.
11. **Authorino Service CA trust for MaaS `maas-api:8443` (live-observed `2026-12-21`):** Keep `Authorino.spec.listener.tls.enabled: false` (matching Kuadrant's plaintext gRPC EnvoyFilter `kuadrant-auth-maas-default-gateway`) while mounting `openshift-service-ca.crt` via `Authorino.spec.volumes` and setting `SSL_CERT_DIR=/etc/pki/tls/certs:/etc/ssl/certs/openshift-service-ca` on `Deployment/authorino` (setting `listener.tls.enabled: true` returns HTTP 500 on inference calls).
12. **RHCL 1.5.2 MCP Gateway + `MCPServer` `v1beta1` (`2026-12-21`):** Use a single hostname-less HTTPS listener on `Gateway/mcp-gateway`, `MCPGatewayExtension.spec.publicHost`, passthrough `Route`, and `MCPServer` `mcp.x-k8s.io/v1beta1` with `spec.gateway` (`kuadrant`) and `spec.network.ingressFrom` (including `redhat-ods-applications`, `mcp-poc`, `openshift-ingress`, and `opendatahub.io/dashboard: "true"` for zero-token Gen AI Playground access via `ConfigMap/gen-ai-aa-mcp-servers`).
13. **NeMo Guardrails bundled offline detectors (`2026-12-21`):** RHOAI 3.6 ships Microsoft Presidio, `RedHatAI/wolf-defender-prompt-injection` (`/app/models/prompt-injection`), `RedHatAI/granite-guardian-hap-125m` (`/app/models/hap`), and `injection_detection` (`code`, `sqli`, `template`, `xss`) inside the NeMo Guardrails container; custom default catalog ConfigMaps in `redhat-ods-applications` require prefix `trustyai-service-operator-nemo-guardrails-default-` and label `nemo-guardrails-config: "true"`.
