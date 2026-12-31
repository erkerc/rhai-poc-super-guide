"""Register the Qwen version in Model Registry, with a link to its MLflow run.

Run it inside the workbench: python workbench_register.py RUN_ID
"""

import os
import sys

from model_registry import ModelRegistry

run_id = sys.argv[1]
namespace_file = "/var/run/secrets/kubernetes.io/serviceaccount/namespace"
workspace = os.environ.get("MLFLOW_WORKSPACE") or open(namespace_file).read().strip()
token_file = "/var/run/secrets/kubernetes.io/serviceaccount/token"

registry = ModelRegistry(
    server_address=os.environ["MODEL_REGISTRY_URL"],
    port=443,
    author="poc-workbench",
    user_token=open(token_file).read(),
    custom_ca="/etc/pki/tls/custom-certs/ca-bundle.crt",
)
model = registry.register_model(
    "Qwen3.8-27B",
    uri="hf://RedHatAI/Qwen3.8-27B-INT4",
    version="int4-poc",
    model_format_name="vLLM",
    model_format_version="1",
    metadata={
        "mlflow_run_id": run_id,
        "mlflow_run_url": f"{os.environ['MLFLOW_TRACKING_URI']}/#/runs/{run_id}?workspace={workspace}",
    },
)
version = registry.get_model_version("Qwen3.8-27B", "int4-poc")
print("Model:", model.id, "Version:", version.id, version.custom_properties["mlflow_run_id"])
