# EvalHub and benchmarks

## What you build {#overview kicker="Overview" icon="ICO_STD_ARCHITECT" nav="What you build" num="–"}

EvalHub runs evaluations as jobs in your project and stores the results in MLflow. You ask two questions about a model: are the answers good and safe, and is it fast enough? One API covers both.

<!-- diagram: diagram.yaml -->

| Provider | What it tests | Benchmarks in 3.6.0 |
| --- | --- | --- |
| `lm_evaluation_harness` | Knowledge, reasoning, languages | 167 |
| `lighteval` | The same areas, faster to set up. Supported since 3.6 | 28 |
| `inspect` | AISI Inspect AI: safety, alignment, agents, coding. Supported since 3.6 | 79 |
| `garak` | Attacks: prompt injection, jailbreaks, OWASP LLM Top 10 | 9 |
| `guidellm` | Speed: latency and throughput | 7 |

We counted the benchmarks with the API of EvalHub 3.6.0. The [EvalHub reference](https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/develop-evalhub_reference) lists 24 for `lighteval` and 8 for `garak`.

EvalHub 3.6 can also run `ruler`, `ifbench` and `followbench`, and `garak-kfp` through AI Pipelines. We didn't use them.

## Start EvalHub {#cluster-execution step kicker="Install" icon="ICO_COMP_OPERATOR" nav="Start EvalHub" num="01"}

You need MLflow from [module 05](mlflow-runbook.html) and Qwen behind MaaS from [module 02](gpu-management-runbook.html). MLflow must run first. Otherwise EvalHub starts without workspaces, and jobs that name an experiment fail.

```bash
oc -n redhat-ods-applications rollout status deploy/mlflow --timeout=10m
export POC_AI_HOST=$(oc -n openshift-ingress get route data-science-gateway -o jsonpath='{.spec.host}')
envsubst '$POC_AI_HOST' < manifests/06-evalhub.yaml.in | oc apply -f -
oc -n evalhub rollout status deploy/evalhub --timeout=5m
oc -n evalhub logs deploy/evalhub -c evalhub | grep 'MLflow workspace support probed'
```

Look for `workspaces_enabled=true`.

```yaml title="06-evalhub.yaml.in" file="../../manifests/06-evalhub.yaml.in"
```

EvalHub serves every project with the label `evalhub.trustyai.opendatahub.io/tenant`. `manifests/00-projects.yaml` sets it on `llm`. The operator then creates the roles in `llm`, so its service accounts can start jobs.

PostgreSQL from `01-storage.yaml` (module 05) keeps the job list. The script `prepare_poc_credentials.py` creates its Secret.

> [!WARNING] After an upgrade from 3.5
> EvalHub 3.6 ignores `MLFLOW_INSECURE_SKIP_VERIFY`. If your cluster uses the default self-signed ingress certificate, jobs fail with `x509: certificate signed by unknown authority`. Copy `ca-bundle.crt` from the ConfigMap `default-ingress-cert` in `openshift-config-managed` to a ConfigMap in `evalhub`, name it in `spec.mlflow.tls.caBundle`, and restart EvalHub.

## Measure speed {#step-4 step kicker="Run" icon="ICO_STD_GPU" nav="Measure speed" num="02"}

This job sends up to eight requests, one at a time. The first run pulls a 7.4 GB image, which took about two minutes.

```bash
export POC_MAAS_HOST=$(oc -n openshift-ingress get route maas-gateway-route -o jsonpath='{.spec.host}')
JOBS="https://$(oc -n evalhub get route evalhub -o jsonpath='{.spec.host}')/api/v1/evaluations/jobs"
submit() {
  envsubst '$POC_MAAS_HOST' < "$1" | curl -fsS "$JOBS" \
    -H "Authorization: Bearer $(oc whoami -t)" -H "X-Tenant: llm" \
    -H "Content-Type: application/json" --data-binary @- | jq -er '.resource.id'
}
result() {
  curl -fsS "$JOBS/$1" -H "Authorization: Bearer $(oc whoami -t)" -H "X-Tenant: llm" |
    jq '{state: .status.state, test: .results.test, benchmarks: [.results.benchmarks[]? | {id, metrics}]}'
}

SPEED_JOB=$(submit manifests/10-qwen-guidellm.json.in)
result "$SPEED_JOB"
```

```json title="10-qwen-guidellm.json.in" file="../../manifests/10-qwen-guidellm.json.in"
```

Run `result "$SPEED_JOB"` again until the state is `completed`. Qwen on one L40S gave 57 output tokens per second in this small test.

> [!NOTE] The field is `id`, not `benchmark_id`
> Some examples in the 3.6 documentation use `benchmark_id`. The 3.6.0 API refuses it with `400 request_validation_failed`.

## Check quality and safety {#step-2 step kicker="Run" icon="ICO_STD_SCALES" nav="Quality and safety" num="03"}

One job can use several providers. This one asks 10 easy science questions twice, 10 math questions, and runs a quick attack scan.

```bash
QUALITY_JOB=$(submit manifests/16-qwen-quality.json.in)
result "$QUALITY_JOB"
```

```json title="16-qwen-quality.json.in" file="../../manifests/16-qwen-quality.json.in"
```

It took 90 seconds, with the images already on the nodes:

| Benchmark | Result for Qwen3.8-27B-INT4 |
| --- | --- |
| `arc_easy` (LM Evaluation Harness) | 0.7 `acc_norm`, limit 0.6: pass |
| `arc:easy` (LightEval) | 0.9 accuracy |
| `inspect/gsm8k` (Inspect AI) | 1.0 accuracy |
| `quick` (Garak) | 0 successful attacks: pass |
| Overall | 0.85: pass |

Ten questions only show that the setup works. Remove `num_examples` for a real result, and plan for hours and for the token limit of your subscription.

- **Threshold:** `pass_criteria.threshold` sets your own limit. Without it, EvalHub uses the default of the benchmark. For attack rates, lower is better.
- **Tokenizer:** `lm_evaluation_harness` needs the Hugging Face name of the tokenizer, because the MaaS model name isn't a repository.
- **List all benchmarks:** `curl … /api/v1/evaluations/providers/garak | jq -r '.benchmarks[].id'`. For the OWASP scan, use `owasp_llm_top10`.

> [!TP] Benchmark collections in the dashboard
> A collection is a ready list of benchmarks with weights, such as `safety-and-fairness-v1`. In the API, send `"collection": {"id": "safety-and-fairness-v1"}` instead of `benchmarks`. We didn't run a full collection.

## Read the results {#step-5 step kicker="Run" icon="ICO_STD_CHECKLIST" nav="Read the results" num="04"}

Open **Develop & train → Evaluations → Runs** and select `llm`. The page is a Technology Preview.

![Evaluation run with the status Complete and the result 85%](../../../wiki/assets/screenshots/rhoai-3.6/evaluation-result.jpg "The job from step 3 in the dashboard.")

For the details, open **Develop & train → Experiments** and the experiment `super-guide-evalhub`. Each job creates:

- One run with the name of the job. It holds `evaluation-card.json`, a summary that you can archive with a release.
- One run for each benchmark, with the metrics and the raw report. Garak adds an HTML report.

![Runs of the experiment super-guide-evalhub](../../../wiki/assets/screenshots/rhoai-3.6/mlflow-runs.jpg "One run for the job and one for each benchmark.")

## Stop a release that didn't pass {#step-8 step kicker="Run" icon="ICO_COMP_ORCHESTRATOR" nav="Release gate" num="05"}

The script ends with an error if the job didn't complete or pass. Use it in a pipeline before you register or publish a model.

```bash
oc -n llm cp scripts/workbench_gate.py poc-workbench-0:/opt/app-root/src/ -c poc-workbench
oc -n llm exec poc-workbench-0 -c poc-workbench -- python workbench_gate.py "$QUALITY_JOB"
```

```python title="workbench_gate.py" file="../../scripts/workbench_gate.py"
```

A job without any threshold has no overall result, so the gate stops it too.

<details><summary>Start a job from Python</summary>

`scripts/workbench_eval.py` uses the EvalHub SDK in the workbench. In SDK 1.1.1 the method is `jobs.submit`; the documentation shows `jobs.create`.

```python title="workbench_eval.py" file="../../scripts/workbench_eval.py"
```

</details>

## Find the limit with a load test {#step-7 step kicker="Scale" icon="ICO_COMP_OBSERVABILITY" nav="Load test" num="06"}

EvalHub is good for repeatable checks. To find the point where the model gets slow, run GuideLLM as a job with several load levels. Two limits can hide the real speed of the GPU, so check them first:

1. **The token limit of the subscription.** `qwen3-8-27b-poc` allows 100,000 tokens a minute. Above that you get `429`.
2. **The MaaS gateway.** In 3.6.0, each gateway pod handles 8 requests at a time, and the next one gets `500`. [Module 01](../maas-guide/maas-poc-runbook.html) runs four gateway pods with a round-robin route, which is enough for 32.

```bash
oc apply -f manifests/guidellm/guidellm-results-viewer.yaml
oc process --local -f manifests/guidellm/guidellm-benchmark-template.yaml \
  -p TARGET_URL="https://$POC_MAAS_HOST" \
  -p MODEL_NAME=publishers/llm/models/RedHatAI/Qwen3.8-27B-INT4 \
  -p TOKENIZER_NAME=RedHatAI/Qwen3.8-27B-INT4 \
  -p DATA_CONFIG='{"kind":"synthetic_text","prompt_tokens":256,"output_tokens":128}' \
  -p PROFILE_LOAD_VALUES=1,4,8,16 -p MAX_SECONDS=20 -p RUN_ID=smoke1 | oc apply -f -
oc -n llm logs -f -l run-id=smoke1
```

The key comes from the Secret `poc-qwen-key`, and the job verifies the certificate of the gateway. GuideLLM prints nothing until all levels are finished. Read the results at `http://localhost:8080/dashboard/`:

```bash
oc -n llm port-forward svc/guidellm-results-viewer 8080:8080
```

Our run on one L40S, 20 seconds for each level, with 256 input and 128 output tokens and no failed requests:

| Streams | Output tokens per second | Time to first token, median and p95 | Time between tokens, median |
| --- | --- | --- | --- |
| 1 | 95 | 0.24 s · 0.28 s | 7.9 ms |
| 4 | 288 | 0.34 s · 0.55 s | 10.7 ms |
| 8 | **423** | 0.47 s · 0.94 s | 15.2 ms |
| 16 | 416 | 2.3 s · 3.7 s | 19.1 ms |

The best point is 8 streams. At 16, the model isn't faster, and users wait five times longer for the first word.

> [!WARNING] Look at the error count first
> In an earlier run, 589 of 607 requests failed with `500` in the first level, because an evaluation used the gateway at the same time. The summary still showed good latency, because GuideLLM calculates it from successful requests only.

<details><summary>Full test: chat, RAG and agent requests</summary>

| Use case | `DATA_CONFIG` |
| --- | --- |
| Chat | `{"kind":"synthetic_text","prompt_tokens":512,"output_tokens":256}` |
| RAG | `{"kind":"synthetic_text","prompt_tokens":3000,"output_tokens":300}` |
| Agent, coding | `{"kind":"synthetic_text","prompt_tokens":4096,"output_tokens":512}` |

Use `PROFILE_LOAD_VALUES=1,2,4,8,16` and `MAX_SECONDS=300`. That takes about 25 minutes. Keep the same GuideLLM version for runs that you compare. We didn't run these.

</details>

## Decide {#gate kicker="Reference" icon="ICO_STD_SCALES" nav="Decide" num="–"}

These limits are examples. Agree on your own with the customer before the test.

| Question | Tool | Example limit |
| --- | --- | --- |
| Good answers? | LM Evaluation Harness, LightEval, Inspect AI | Overall result is pass, and not worse than the model you use today |
| Safe? | Garak, safety collections | At most 5% successful attacks |
| Fast to start? | GuideLLM | Time to first token, p95, under 1 second for chat |
| Fast enough to read? | GuideLLM | Time between tokens, p95, under 50 ms |
| Stable? | GuideLLM | No errors at the planned load |

## Troubleshooting {#troubleshooting kicker="Reference" icon="ICO_STD_ALERT" nav="Troubleshooting" num="–"}

| What you see | Cause | What to do |
| --- | --- | --- |
| `mlflow_required_for_experiment` | EvalHub has no `MLFLOW_TRACKING_URI` | Check `spec.env` in the `EvalHub` object |
| `Workspace context is required` | MLflow was created after EvalHub | Restart EvalHub |
| `x509: certificate signed by unknown authority` | EvalHub doesn't trust the MLflow route | See the warning in step 1 |
| `resource_does_not_exist` | The benchmark isn't in this provider | List the benchmarks. Names from Inspect AI start with `inspect/` |
| **Runs** is empty after a restart, but MLflow has the runs | EvalHub uses `sqlite`, which is in memory | Use `postgresql`, as in `06-evalhub.yaml.in` |
| A client in the cluster times out | A network policy closes the internal address | Use the EvalHub route |
| `lm_evaluation_harness` asks for `trust_remote_code` | The tokenizer has its own code | Set `tokenizer` to a repository without custom code |
| `ifeval` fails with `Feature type 'Json' not found` | Known issue in 3.6 | Use `leaderboard_ifeval` |
| `ACLUE`, `CMMLU`, `Pile` or `SCROLLS` don't load their data | Known issue in 3.6, no workaround | Use another benchmark |
| `quick_perf_test` fails with `sweep_size` | `rate` must be 2 or more there | Use `concurrent`, or a higher rate |
| `garak-kfp` fails with `401` or a timeout | Known issue in 3.6: the job can't reach AI Pipelines | Use `garak`, or follow the workaround in the release notes |
| `500` in the GuideLLM result | The gateway limit from step 6 | More gateway pods and `balance: roundrobin` on the route |
| `429` in the GuideLLM result | The token limit of the subscription | Use a subscription for benchmarks |

`LMEvalJob` objects still work, but they were deprecated in 3.5. Use EvalHub for new work.

## What was tested {#tested kicker="Reference" icon="ICO_STD_CHECKLIST" nav="What was tested" num="–"}

We ran steps 1 to 5 on December 30 and 31, 2026, on OpenShift AI 3.6.0. For step 6 we ran the same GuideLLM image, command, Secret and volumes, but not through `oc process`. We opened the evaluation pages in a browser, but started all jobs through the API. We didn't start the results viewer.

Sources: [Run evaluations](https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/develop-header_discovering_evaluation_options_and_running_evaluations) · [EvalHub reference](https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/develop-evalhub_reference) · [Secure the evaluation platform](https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/develop-securing_the_evaluation_platform) · [Release notes](https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/whats_new-red_hat_openshift_ai_3_6_release_notes)
