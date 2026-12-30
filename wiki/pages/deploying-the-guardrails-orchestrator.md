---
type: procedure
products: [rhoai]
versions: [rhoai-3.5]
sources:
  - raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L1875-1985
  - raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L1986-2033
verified: 2026-09-14
confidence: documented
---

# Deploying the Guardrails Orchestrator

> **Do not use this for a new deployment.** As of RHOAI 3.5 the FMS Guardrails Orchestrator is
> deprecated and planned for removal; NeMo Guardrails is the recommended framework (L1371,
> L1550). Use [[nemo-guardrails]] instead, and
> [[migrating-from-fms-to-nemo-guardrails]] if you already run this. This page documents the
> existing deployment path for clusters that still carry it.

Deploys a [[guardrails-orchestrator]] instance in a namespace to monitor inputs to (and
outputs from) an LLM.

## Preconditions (L1879-1887)

- Cluster administrator privileges; `oc` installed.
- Familiarity with creating a ConfigMap for user-defined workload monitoring.
- KServe configured in `RawDeployment` mode.
- `spec.kserve.rawDeploymentServiceConfig` set to `Headed` in the [[datasciencecluster]].
- `trustyai` set to `Managed` in the DataScienceCluster —
  [[installing-rhoai-components]].
- An LLM for chat generation and/or text classification deployed in the namespace
  (ServingRuntime and InferenceService (KServe CRDs), [[enabling-model-serving-platform]]).

## Steps

1. **Apply the Orchestrator ConfigMap** (L1891). Its structure and every field is documented
   on [[guardrails-orchestrator]].
   ```
   $ oc apply -f <ORCHESTRATOR CONFIGMAP>.yaml -n <TEST_NAMESPACE>
   ```
2. **Optional: apply the Guardrails Gateway ConfigMap** (L1892) — see [[guardrails-gateway]].
   ```
   $ oc apply -f <GUARDRAILS GATEWAY CONFIGMAP>.yaml -n <TEST_NAMESPACE>
   ```
3. **Create the `GuardrailsOrchestrator` CR** (L1893). `orchestratorConfig` and
   `guardrailsGatewayConfig` must match the ConfigMap names from steps 1 and 2.
   ```yaml
   apiVersion: trustyai.opendatahub.io/v1alpha1
   kind: GuardrailsOrchestrator
   metadata:
     name: guardrails-orchestrator-sample
     annotations:
       security.opendatahub.io/enable-auth: "true"
   spec:
     orchestratorConfig: <orchestrator_configmap>
     guardrailsGatewayConfig: <guardrails_gateway_configmap>
     enableBuiltInDetectors: True
     enableGuardrailsGateway: True
     logLevel: INFO
     tlsSecrets:
       - <tls_secret_1_to_mount>
     env:
       - name: MODEL_TOKEN
         valueFrom:
           secretKeyRef:
             name: api-token-secret
             key: token
     replicas: 1
   ```
   Field-by-field reference: [[guardrails-orchestrator]]. Two that catch people:
   `security.opendatahub.io/enable-auth: "true"` makes the Orchestrator, gateway **and**
   built-in detector routes all require `Authorization: Bearer $xyz` (L1933); and `env`
   variables are injected into every non-kube-rbac-proxy container, which is how an
   `api_token` name in the ConfigMap gets its value (L1954).
4. **Deploy the CR** (L1958). This creates a service account, deployment, service and route.
   ```
   $ oc apply -f orchestrator_cr.yaml -n <TEST_NAMESPACE>
   ```

### Variant: let the controller generate the config (`autoConfig`)

Instead of steps 1-2, you can have the TrustyAI controller discover labelled detector services
in the namespace, handle TLS, and generate both ConfigMaps (L1988). Preconditions beyond the
above (L1992-1996): each detector service carries a label such as
`metadata.labels.<label_name>: 'true'`, and the inference service to guardrail already exists.

```yaml
apiVersion: trustyai.opendatahub.io/v1alpha1
kind: GuardrailsOrchestrator
metadata:
  name: guardrails-orchestrator
  annotations:
    security.opendatahub.io/enable-auth: 'true'
spec:
  autoConfig:
    inferenceServiceToGuardrail: <inference_service_name>
    detectorServiceLabelToMatch: <detector_service_label>
  enableBuiltInDetectors: true
  enableGuardrailsGateway: true
  replicas: 1
```

```
$ oc apply -f guardrails_orchestrator_auto_cr.yaml -n <your_namespace>
```

`inferenceServiceToGuardrail` must exactly match the model name used when deploying the model
(`oc get isvc -n $NAMESPACE` for valid names). Anything you also set manually in
`orchestratorConfig`/`guardrailsGatewayConfig` wins over the generated files (L1941). Behaviour
notes — the `trustyai/has-diverged-from-auto-config` label, regenerating by deletion, and the
`built-in-detector` entry — are on [[guardrails-orchestrator]].

**`autoConfig` has no NeMo equivalent**; a deployment built this way is the most expensive one
to migrate (L1530).

## Verification

1. Orchestrator and LLM pods running (L1962):
   ```
   $ oc get pods -n <TEST_NAMESPACE>
   ```
   Expected:
   ```
   NAME                                       READY   STATUS    RESTARTS   AGE
   guardrails-orchestrator-sample             3/3     Running   0          3h53m
   ```
   `3/3` is the Orchestrator container plus the enabled sidecars (built-in detector, gateway);
   the count varies with `enableBuiltInDetectors` / `enableGuardrailsGateway`.
2. Health endpoint — `200 OK` means the detector and generator services are functioning
   (L1968):
   ```
   $ GORCH_ROUTE_HEALTH=$(oc get routes guardrails-orchestrator-sample-health -o jsonpath='{.spec.host}' -n <TEST_NAMESPACE>)
   $ curl -v https://$GORCH_ROUTE_HEALTH/health
   ```
   Expected body:
   ```
   {"fms-guardrails-orchestr8":"0.1.0"}
   ```
   Note the health route is a **separate** route named `<cr-name>-health`, not a path on the
   main route.
3. For autoConfig, confirm the generated objects (L2030):
   ```
   $ oc get guardrailsorchestrator -n <your_namespace>
   $ oc get configmap -n <your_namespace> | grep auto-config
   $ oc get configmap/<auto-generated config map name> -n <your_namespace> -o yaml
   ```

## Rollback

The docs give no rollback for this procedure. The teardown documented for migration (L1518)
applies equally:

```
$ oc delete guardrailsorchestrator <orchestrator-name> -n <namespace>
$ oc delete configmap <orchestrator-config-name> -n <namespace>
$ oc delete configmap <gateway-config-name> -n <namespace>
```

Detector `InferenceService` objects are independent and survive; delete them separately if
they are no longer needed ([[guardrails-detectors]]).

## Next

- Observability: [[configuring-guardrails-otel-exporter]]; metrics on
  [[guardrails-orchestrator]].
- Worked use cases: [[detecting-hap-and-prompt-injection]],
  [[detecting-pii-with-guardrails]], [[guardrails-gateway]].
