---
type: component
products: [rhoai]
versions: [rhoai-3.5]
sources:
  - raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L1563-1571
  - raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L1572-1624
  - raw/rhoai/3.5/enabling-ai-safety-with-guardrails.md#L1625-1717
verified: 2026-09-14
confidence: documented
---

# FMS Guardrails detectors and the Hugging Face detector serving runtime

> **Deprecated as of RHOAI 3.5** along with the rest of FMS Guardrails — see
> [[guardrails-orchestrator]] and [[migrating-from-fms-to-nemo-guardrails]]. The classifier
> models and `InferenceService` objects described here are *reusable* after migration: NeMo's
> `hf_classifier` rail with `engine: fms` points straight at them
> ([[fms-vs-nemo-guardrails-architecture]]).

A "detector" in the FMS Guardrails framework is a server that holds the guardrailing logic.
Any server implementing the IBM `/detectors` API is compatible; the main endpoint is
`/api/v1/text/contents` (L1574-1586):

```
curl $ENDPOINT/api/v1/text/contents -d \
'{"contents": ["Some message"], "detector_params": {}}'
```

Two supported kinds as of 3.5 (L1568-1570):

- **the built-in detector** — out-of-the-box algorithms, a sidecar of the Orchestrator pod;
- **Hugging Face detectors** — text classification models such as
  `ibm-granite/granite-guardian-hap-38m`, or any other HF text classifier.

## Built-in detector

Enabled with `enableBuiltInDetectors: true` on the [[guardrails-orchestrator]] CR, which
injects it as a sidecar. In the Orchestrator ConfigMap its service block must always be
`hostname: "127.0.0.1"`, `port: 8080` (L1775).

Regex-family algorithms (L1592-1599):

- `us-social-security-number`, `credit-card`, `email`, `ipv4`, `ipv6`, `us-phone-number`,
  `uk-post-code`
- `$CUSTOM_REGEX` — supply your own regex

File-type validators (L1601-1607):

- `json`, `xml`, `yaml`
- `json-with-schema:$SCHEMA`, `xml-with-schema:$SCHEMA` (an XSD), `yaml-with-schema:$SCHEMA`
  — note the docs say the *yaml* variant takes a **JSON** schema, not a YAML one (L1607).

**These file-type validators have no NeMo equivalent** (L1481); if you depend on them you must
write a custom action after migrating.

*Developer preview* (L1609): custom detectors defined in a `custom_detectors.py` file.

Algorithms are selected per request through `detector_params`: first the top-level taxonomy
(`regex`, `file_type`), then the list of algorithms within it (L1611-1623):

```json
{
  "contents": ["Some message"],
  "detector_params": { "regex": ["credit-card", "email"] }
}
```

Worked usage: [[detecting-pii-with-guardrails]].

## Hugging Face detector serving runtime

To use HF `AutoModelForSequenceClassification` models as detectors you first configure a
Hugging Face serving runtime (L1627). `guardrails-detector-huggingface-runtime` is a KServe
ServingRuntime for HF predictive text models, which is what
allows models like `ibm-granite/granite-guardian-hap-38m` into the TrustyAI Guardrails
ecosystem (L1631).

**Prerequisite**: `spec.kserve.rawDeploymentServiceConfig` set to `Headed` in your
[[datasciencecluster]] (L1635).

```yaml
apiVersion: serving.kserve.io/v1alpha1
kind: ServingRuntime
metadata:
  name: guardrails-detector-runtime
  annotations:
    openshift.io/display-name: Guardrails Detector ServingRuntime for KServe
    opendatahub.io/recommended-accelerators: '["nvidia.com/gpu"]'
  labels:
    opendatahub.io/dashboard: 'true'
spec:
  annotations:
    prometheus.io/port: '8080'
    prometheus.io/path: '/metrics'
  multiModel: false
  supportedModelFormats:
    - autoSelect: true
      name: guardrails-detector-huggingface
  containers:
    - name: kserve-container
      image: <detector runtime image — a moving value, see frontmatter/version page>
      command: [uvicorn, app:app]
      args: ["--workers=1", "--host=0.0.0.0", "--port=8000",
             "--log-config=/common/log_conf.yaml"]
      env:
        - name: MODEL_DIR
          value: /mnt/models
        - name: HF_HOME
          value: /tmp/hf_home
        - name: SAFE_LABELS
          value: "[0]"
      ports:
        - containerPort: 8000
          protocol: TCP
```

This example matches the default template shipped with RHOAI and, per the docs, "should
suffice for the majority of use-cases" (L1683). The image tag is version-specific: the
community example at L1667 pins a `quay.io/trustyai/...` tag, while the supported
Red Hat image is `registry.redhat.io/rhoai/odh-guardrails-detector-huggingface-runtime-rhel9`
tagged with your RHOAI version, and the docs state the detector examples require **OpenShift
AI 2.25 or later** (L2404, L2410). Take the tag from the raw source or the cluster, never from
this page.

### `SAFE_LABELS` — the one knob that matters

`SAFE_LABELS` specifies which prediction label(s) from the
`AutoModelForSequenceClassification` count as a "safe" response and therefore do **not**
trigger guardrailing (L1683). For a four-class model with `SAFE_LABELS: "[0, 1]"`, a
predicted label of `0` or `1` is safe while `2` or `3` triggers guardrailing. The default is
`[0]` — i.e. only class 0 is safe, everything else blocks. It is a JSON-formatted list, and
it is model-specific: get the label ordering wrong and the detector inverts.

### Runtime reference values (as of 3.5)

Template `guardrails-detector-huggingface-serving-template`; runtime name
`guardrails-detector-huggingface-runtime`; display name
`Hugging Face Detector ServingRuntime for KServe`; model format
`guardrails-detector-hf-runtime` (L1687-1693).

| | |
|---|---|
| Server | uvicorn `app:app` |
| Container port | `8000` |
| Prometheus metrics port / path | `8080` / `/metrics` |
| Log config path | `/common/log_conf.yaml` |
| `MODEL_DIR` | `/mnt/models` |
| `HF_HOME` | `/tmp/hf_home` |
| `SAFE_LABELS` | `[0]` |
| `--workers` | `1` |
| `--host` / `--port` | `0.0.0.0` / `8000` |

Note the model-format string is spelled `guardrails-detector-huggingface` in the example
ServingRuntime (L1659) but `guardrails-detector-hf-runtime` in the reference table (L1693) and
in the Chapter 4 examples (L2404). Match whichever your `InferenceService`
`modelFormat.name` uses — they must agree or the runtime will not be selected.

### Endpoints

| Endpoint | Method | Description | Headers |
|---|---|---|---|
| `/health` | GET | health check; returns `"ok"` when the detector is functioning (L2440) | — |
| `/api/v1/text/contents` | POST | content detection | `Content-Type: application/json`, `accept: application/json`, `detector-id: {detector_name}` |

## Depends on / depended on by

- Depends on: KServe in `RawDeployment` + `Headed` mode ([[datasciencecluster]]),
  ServingRuntime and InferenceService (KServe CRDs), and for prometheus scraping
  [[collecting-metrics-from-user-workloads]].
- Depended on by: [[guardrails-orchestrator]] (registers them under `detectors`),
  [[guardrails-gateway]] (references them by name in route presets),
  [[detecting-hap-and-prompt-injection]], [[detecting-pii-with-guardrails]].

## Architecture caveat

As of 3.5 these images are **not supported on `arm64`, `s390x` and `ppc64le`** (L2444):
`quay.io/rgeada/llm_downloader:latest`, `quay.io/trustyai/modelmesh-minio-examples:latest`,
and the community `quay.io/trustyai/guardrails-detector-huggingface-runtime` image. The
documented workaround is to download the HAP and prompt-injection models from Hugging Face
into S3-compatible storage and deploy them via the RHOAI dashboard, using the compatible
Hugging Face `ServingRuntime` image listed under **Serving Runtime Templates**
([[adding-custom-model-serving-runtime]]).

## See also

- [[guardrails-orchestrator]] · [[guardrails-gateway]]
- [[accelerator-serving-runtimes]] · [[adding-custom-model-serving-runtime]]
- [[migrating-from-fms-to-nemo-guardrails]]
