"""Start a small LightEval job in EvalHub and wait for the result. Run it inside the workbench."""

import os

from evalhub.client import SyncEvalHubClient
from evalhub.models import BenchmarkConfig, ExperimentConfig, JobSubmissionRequest, ModelConfig

namespace = open("/var/run/secrets/kubernetes.io/serviceaccount/namespace").read()
client = SyncEvalHubClient(
    base_url=os.environ["EVALHUB_URL"],
    auth_token_path="/var/run/secrets/kubernetes.io/serviceaccount/token",
    ca_bundle_path="/etc/pki/tls/custom-certs/ca-bundle.crt",
    tenant=namespace,
)
job = client.jobs.submit(JobSubmissionRequest(
    name="qwen-from-workbench",
    model=ModelConfig(
        url=os.environ["MAAS_BASE_URL"],
        name=os.environ["MAAS_MODEL_ID"],
        auth={"secret_ref": "poc-qwen-key"},
    ),
    benchmarks=[BenchmarkConfig(
        provider_id="lighteval", id="arc:easy", parameters={"num_examples": 10},
    )],
    experiment=ExperimentConfig(name="super-guide-evalhub"),
))
print("Job:", job.resource.id)
job = client.jobs.wait_for_completion(job.resource.id)
print(job.status.state.value)
for benchmark in job.results.benchmarks or []:
    print(benchmark.id, benchmark.metrics)
