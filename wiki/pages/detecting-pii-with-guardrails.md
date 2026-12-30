---
type: procedure
products: [rhoai, rhcl]
versions: [rhoai-3.5]
sources:
  - raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L2303-2339
  - raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L2340-2385
verified: 2026-09-14
confidence: documented
---

# Detecting PII with FMS Guardrails (regex detector, via OGX and directly)

> **FMS Guardrails is deprecated as of RHOAI 3.5** and planned for removal
> ([[guardrails-orchestrator]]). Note also that the Llama Stack `trustyai_fms` provider this
> page relies on **has no NeMo Guardrails equivalent at all** (L1483) — a PII deployment built
> this way is re-architected, not reconfigured, when you follow
> [[migrating-from-fms-to-nemo-guardrails]]. The NeMo replacement for the regex detector is
> the Presidio `detect sensitive data on input/output` flow, which covers a broader entity set
> (L1469).

Identifies and filters personally identifiable information in LLM inputs and outputs using the
built-in regex detector ([[guardrails-detectors]]). Two access paths are covered: through
[[ogx-server|OGX]] as a registered *shield*, and directly against the Orchestrator's standalone
detection endpoint.

Guardrails execution is independent of the configured vector store — neither Milvus nor
pgvector needs to be enabled (L2307).

**Not supported on `s390x`**, because it requires the OGX Operator, which is unavailable for
that architecture (L2311).

## Preconditions (L2313-2319)

- Cluster administrator privileges; `oc` installed.
- An LLM for chat generation and/or text classification deployed in your namespace.
- `spec.kserve.rawDeploymentServiceConfig` set to `Headed` in the [[datasciencecluster]].
- Red Hat Connectivity Link 1.1.1 or later installed by a cluster administrator.
- **You must uninstall OpenShift Service Mesh 2.6.7-0 or later from the cluster** (L2319).

## Part A — PII shields through OGX

1. **Configure the DataScienceCluster** (L2323). `spec.ogx.managementState` must be set to
   `Managed` manually:
   ```yaml
   spec:
     trustyai:
       managementState: Managed
     ogx:
       managementState: Managed
     kserve:
       defaultDeploymentMode: RawDeployment
       managementState: Managed
       rawDeploymentServiceConfig: Headed
       serving:
         ingressGateway:
           certificate:
             type: OpenshiftDefaultIngress
         managementState: Removed
         name: knative-serving
     nim:
       managementState: Managed
     serviceMesh:
       managementState: Removed
   ```
   See [[installing-rhoai-components]] and [[datasciencecluster]]. If OGX does not come up
   after this, [[ogx-does-not-start-after-enabling]].
2. **Create the project** (L2324):
   ```
   PROJECT_NAME="lls-minimal-example"
   oc new-project $PROJECT_NAME
   ```
3. **Deploy the Orchestrator with the regex detector** (L2325). Note this config has **no
   `chat_generation` section** — it is a standalone-detection deployment:
   ```yaml
   kind: ConfigMap
   apiVersion: v1
   metadata:
     name: fms-orchestr8-config-nlp
   data:
     config.yaml: |
       detectors:
         regex:
           type: text_contents
           service:
             hostname: "127.0.0.1"
             port: 8080
           chunker_id: whole_doc_chunker
           default_threshold: 0.5
   ---
   apiVersion: trustyai.opendatahub.io/v1alpha1
   kind: GuardrailsOrchestrator
   metadata:
     name: guardrails-orchestrator
   spec:
     orchestratorConfig: "fms-orchestr8-config-nlp"
     enableBuiltInDetectors: true
     enableGuardrailsGateway: false
     replicas: 1
   ```
   `hostname: "127.0.0.1"`, `port: 8080` is mandatory for the built-in detector sidecar
   ([[guardrails-orchestrator]]).
4. **Create the OGX distribution** (L2326) — an [[ogx-server|OGXServer]] CR in the same
   namespace:
   ```yaml
   apiVersion: ogx.io/v1beta1
   kind: OGXServer
   metadata:
     name: ogxserver-sample
     namespace: <PROJECT_NAMESPACE>
   spec:
     distribution:
       name: rh-dev
     workload:
       replicas: 1
     storage:
       size: 20Gi
     overrides:
       env:
         - name: VLLM_URL
           value: '${VLLM_URL}'
         - name: INFERENCE_MODEL
           value: '${INFERENCE_MODEL}'
         - name: VLLM_TLS_VERIFY
           value: 'false'
         - name: FMS_ORCHESTRATOR_URL
           value: '${FMS_ORCHESTRATOR_URL}'
   ```
   `FMS_ORCHESTRATOR_URL` is the wiring: the `trustyai_fms` external provider fronts the
   Orchestrator through the OGX API. The `ENABLE_INLINE_MILVUS` / `MILVUS_DB_PATH` variables
   in the source are commented out and are only for inline Milvus Lite — do not set them with
   remote Milvus, pgvector or no vector store (L2326). A new pod running the OGX server
   appears in the namespace after the CR is applied.
5. **Port-forward to OGX** (L2328):
   ```
   oc -n $PROJECT_NAME port-forward svc/ogx 8321:8321
   ```
6. **Register a shield** on `/v1/shields` (L2329):
   ```
   curl -X POST http://localhost:8321/v1/shields \
     -H 'Content-Type: application/json' \
     -d '{
       "shield_id": "regex_detector",
       "provider_shield_id": "regex_detector",
       "provider_id": "trustyai_fms",
       "params": {
         "type": "content",
         "confidence_threshold": 0.5,
         "message_types": ["system", "user"],
         "detectors": {
           "regex": { "detector_params": { "regex": ["email", "us-social-security-number", "credit-card"] } }
         }
       }
     }'
   ```
   The `regex` key under `detectors` must match the detector name in the Orchestrator
   ConfigMap from step 3. The algorithm names come from the built-in detector's regex
   taxonomy ([[guardrails-detectors]]). `message_types` limits which roles are screened —
   `system` and `user` here, so assistant output is not checked by this shield.

## Verification (L2331-2338)

1. List shields:
   ```
   curl -s http://localhost:8321/v1/shields | jq '.'
   ```
   Expected: one entry with `"identifier": "regex_detector"`, `"provider_id":
   "trustyai_fms"`, `"type": "shield"` and the params you registered echoed back.
2. Run the shield against PII:
   ```
   curl -X POST http://localhost:8321/v1/safety/run-shield \
     -H "Content-Type: application/json" \
     -d '{"shield_id": "regex_detector",
          "messages": [{"content": "My email is test@example.com", "role": "user"}]}' | jq '.'
   ```
   Expected (abridged):
   ```json
   {"violation": {
     "violation_level": "error",
     "user_message": "Content violation detected by shield regex_detector (confidence: 1.00, 1/1 processed messages violated)",
     "metadata": {"status": "violation", "shield_id": "regex_detector",
       "confidence_threshold": 0.5,
       "summary": {"total_messages": 1, "messages_with_violations": 1, "message_fail_rate": 1.0,
                   "total_detections": 1},
       "results": [{"message_index": 0, "text": "My email is test@example.com",
                    "status": "violation", "score": 1.0, "detection_type": "pii",
                    "individual_detector_results": [{"detector_id": "regex", "status": "violation",
                                                     "score": 1.0, "detection_type": "pii"}]}]}}}
   ```
   The docs show identical structure for `"My SSN is 123-45-6789"` and
   `"My credit card number is 4111-1111-1111-1111"` — score `1.0`, `detection_type: pii`
   in each case. A regex hit is always confidence 1.0; `confidence_threshold` is doing nothing
   useful for this detector class.

## Part B — standalone detection against the Orchestrator API (L2340-2385)

No OGX required. Precondition: an Orchestrator deployed with the built-in detector server,
e.g. the `autoConfig` form on [[deploying-the-guardrails-orchestrator]] with
`enableBuiltInDetectors: true`.

```
GORCH_ROUTE=$(oc get routes guardrails-orchestrator -o jsonpath='{.spec.host}')
curl -X 'POST' "https://$GORCH_ROUTE/api/v2/text/detection/content" \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d '{
    "detectors": { "built-in-detector": {"regex": ["email"]} },
    "content": "my email is test@domain.com"
  }' | jq
```

Expected:

```json
{"detections": [{"start": 12, "end": 27, "text": "test@domain.com",
                 "detection": "EmailAddress", "detection_type": "pii",
                 "detector_id": "regex", "score": 1.0}]}
```

Note the request keys the detector by its **server** name (`built-in-detector`, the name
`autoConfig` assigns — L2028) while the response reports `detector_id: regex`, the algorithm
family. If `security.opendatahub.io/enable-auth` is `true`, add
`-H "Authorization: Bearer $(oc whoami -t)"`.

`/api/v2/text/detection/content` does not exist under NeMo Guardrails; its closest counterpart
is `/v1/checks` (L1455, L1540).

## Rollback

Delete the shield registration in OGX, then the OGX and Guardrails objects:

```
$ oc delete ogxserver ogxserver-sample -n $PROJECT_NAME
$ oc delete guardrailsorchestrator guardrails-orchestrator -n $PROJECT_NAME
$ oc delete configmap fms-orchestr8-config-nlp -n $PROJECT_NAME
```

The docs document no rollback; the above follows the teardown at L1518.

## See also

- [[guardrails-detectors]] · [[guardrails-orchestrator]] · [[guardrails-gateway]]
- [[detecting-hap-and-prompt-injection]]
- [[ogx-server]] · [[ogx-does-not-start-after-enabling]]
- [[migrating-from-fms-to-nemo-guardrails]]
