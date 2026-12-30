"""Call Qwen from a workbench and record the run, trace and prompt in MLflow.

Run it inside the workbench, after `pip install openai`. OpenShift AI sets the MLFLOW_* variables.
manifests/15-workbench.yaml.in sets the MAAS_* variables.
"""

import os
import time

import mlflow
from openai import OpenAI

MODEL = os.environ["MAAS_MODEL_ID"]
client = OpenAI(base_url=os.environ["MAAS_BASE_URL"], api_key=os.environ["MAAS_API_KEY"])

mlflow.set_experiment("qwen-lab")
mlflow.openai.autolog()

prompt = mlflow.genai.register_prompt(
    name="qwen-lab-summary",
    template="Summarize this in one sentence for {{audience}}: {{text}}",
    commit_message="First version",
)

with mlflow.start_run(run_name="qwen-serving") as run:
    start = time.perf_counter()
    answer = client.chat.completions.create(
        model=MODEL,
        messages=[{
            "role": "user",
            "content": prompt.format(
                audience="a platform team",
                text="MLflow keeps the runs of each OpenShift project in its own workspace.",
            ),
        }],
        max_tokens=200,
        extra_body={"chat_template_kwargs": {"enable_thinking": False}},
    )
    mlflow.log_params({"model": MODEL, "prompt_version": prompt.version})
    mlflow.log_metrics({
        "latency_seconds": time.perf_counter() - start,
        "completion_tokens": answer.usage.completion_tokens,
    })
    mlflow.log_text(answer.choices[0].message.content, "answer.txt")

mlflow.flush_trace_async_logging()
traces = mlflow.search_traces(run_id=run.info.run_id, return_type="list")
print("Answer:", answer.choices[0].message.content)
print("Run:", run.info.run_id)
print("Traces:", len(traces))
print("Artifacts:", [f.path for f in mlflow.artifacts.list_artifacts(run_id=run.info.run_id)])
