"""Stop a release when an evaluation job didn't pass. Run it inside the workbench or a pipeline.

python workbench_gate.py JOB_ID

It reads the REST API, because the EvalHub SDK 1.1.1 doesn't return the pass result.
"""

import json
import os
import sys
from urllib.request import Request, urlopen

ACCOUNT = "/var/run/secrets/kubernetes.io/serviceaccount/"
request = Request(
    f"{os.environ['EVALHUB_URL']}/api/v1/evaluations/jobs/{sys.argv[1]}",
    headers={
        "Authorization": "Bearer " + open(ACCOUNT + "token").read(),
        "X-Tenant": open(ACCOUNT + "namespace").read(),
    },
)
with urlopen(request, timeout=30) as response:
    job = json.load(response)

results = job.get("results") or {}
for benchmark in results.get("benchmarks") or []:
    print(benchmark["id"], benchmark.get("metrics"), benchmark.get("test"))
total = results.get("test") or {}
print("State:", job["status"]["state"], "Score:", total.get("score"), "Pass:", total.get("pass"))
sys.exit(0 if job["status"]["state"] == "completed" and total.get("pass") else 1)
