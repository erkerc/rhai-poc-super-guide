"""Ask the agent to review application 3730 and find both tool calls in the gateway audit log.

Start this first, in a second terminal:
  oc -n llm port-forward svc/agent-ogx-server-service 18321:8321
"""
import json
import re
import subprocess
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
EXPECTED = {"mortgage_loan_scoring", "mortgage_compliance"}


def oc(*args):
    return subprocess.check_output(["oc", *args], text=True).strip()


def run(marker):
    body = json.loads((ROOT / "request.json").read_text())
    tool = body["tools"][0]
    tool["headers"]["User-Agent"] = marker
    tool["authorization"] = oc("-n", "llm", "create", "token", "poc-client",
                               "--audience=poc-mcp-gateway", "--duration=10m")
    request = Request("http://127.0.0.1:18321/v1/responses", data=json.dumps(body).encode(),
                      headers={"Content-Type": "application/json"})
    try:
        with urlopen(request, timeout=170) as response:
            return json.load(response)
    except HTTPError as err:
        # Do not print the body. It can repeat the token.
        raise SystemExit(f"OGX returned HTTP {err.code}") from None


def tool_data(output):
    value = json.loads(output) if isinstance(output, str) else output
    if isinstance(value, dict) and "application_id" in value:
        return value
    items = value["content"] if isinstance(value, dict) else value
    return json.loads(next(item["text"] for item in items if item["type"] == "text"))


def audit(since, marker):
    for _ in range(8):
        access = oc("-n", "gateway-system", "logs", "-l", "gateway.networking.k8s.io/gateway-name=mcp-gateway",
                    "-c", "istio-proxy", "--since-time=" + since, "--tail=-1")
        broker = oc("-n", "mcp-system", "logs", "deploy/mcp-gateway", "--since-time=" + since)
        tagged = [row for row in access.splitlines() if marker in row]
        hits = {}
        for line in broker.splitlines():
            if not all(part in line for part in ("audit=true", "status=200",
                                                 "server=mcp-server/mortgage-tools-gateway-binding",
                                                 "user=system:serviceaccount:llm:poc-client")):
                continue
            tool = re.search(r"\btool=(loan_scoring|compliance)\b", line)
            ident = re.search(r"\brequest_id=([0-9a-f-]+)\b", line)
            if tool and ident and any(ident[1] in row for row in tagged):
                hits["mortgage_" + tool[1]] = ident[1]
        if set(hits) == EXPECTED:
            return hits
        time.sleep(1)
    raise SystemExit("The gateway log does not show both tool calls")


def main():
    since = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    marker = "mortgage-demo/" + str(uuid.uuid4())
    result = run(marker)
    output = result.get("output") or []
    calls = {item["name"]: item for item in output if item["type"] == "mcp_call"}
    answer = " ".join(part["text"] for item in output if item["type"] == "message"
                      for part in item.get("content", []) if part.get("type") == "output_text")
    if result.get("status") != "completed" or set(calls) != EXPECTED or any(c.get("error") for c in calls.values()):
        raise SystemExit("The agent did not complete both tool calls")
    score = tool_data(calls["mortgage_loan_scoring"]["output"])
    checks = tool_data(calls["mortgage_compliance"]["output"])
    if score["risk_score_100"] != 100 or checks["compliance_verdict"] != "APPROVE_WITH_CONDITIONS":
        raise SystemExit("The tools did not return the demo results")
    for word in ("380", "42", "maria"):
        if word not in answer.lower():
            raise SystemExit(f"The answer does not mention {word}")
    print(answer)
    print(json.dumps({"model": result["model"], "auditRequestIds": audit(since, marker)}, indent=2))


if __name__ == "__main__":
    main()
