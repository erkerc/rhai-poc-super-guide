## Start the agent server {#sandbox}

The agent server is OGX. It uses Qwen through MaaS and keeps its state in PostgreSQL. Run the commands from the `guide` folder. The script creates the passwords and a MaaS key that works for 24 hours. It does not print them.

~~~bash
python3 scripts/prepare_poc_credentials.py
oc apply -f manifests/01-storage.yaml
oc -n llm rollout status deploy/poc-ogx-db

export POC_MAAS_HOST=$(oc -n openshift-ingress get route \
  maas-gateway-route -o jsonpath='{.spec.host}')
envsubst < manifests/05-ogx.yaml.in | oc apply -f -
oc -n llm wait ogxserver/agent-ogx-server \
  --for=jsonpath='{.status.phase}'=Ready --timeout=5m
~~~

~~~manifest
05-ogx.yaml.in
~~~

## Let the agent call a tool {#mortgage-3730}

Keep the port-forward running. Use a second terminal in `guide`.

~~~bash Terminal 1
oc -n llm port-forward svc/agent-ogx-server-service 18321:8321
~~~

~~~bash Terminal 2
python3 scripts/check_ogx_mcp.py
~~~

The check asks Qwen for the status. Qwen calls `poc_status` through the MCP gateway, and the script finds the call in the gateway log.

## Test guardrails {#guardrails}

This NeMo server finds personal data and forbidden words. It needs no model.

~~~bash
oc apply -f manifests/04-nemo.yaml
oc -n llm rollout status deploy/nemo-quickstart --timeout=5m

NEMO=$(oc -n llm get route nemo-quickstart -o jsonpath='{.spec.host}')
for prompt in "What is the capital of France?" "My email is alice@example.com."
do
  jq -n --arg t "$prompt" '{model:"test", messages:[{role:"user", content:$t}]}' |
    curl -fsS "https://$NEMO/v1/guardrail/checks" \
      -H "Authorization: Bearer $(oc whoami -t)" \
      -H "Content-Type: application/json" \
      --data-binary @- | jq .status
done
~~~

The first answer is `success`, the second is `blocked`. For your own rules, see [step 06](agent-management-runbook.html#s6).

## Optional: run code in a sandbox {#catalog}

A sandbox is a pod that can reach one MCP server and nothing else.

~~~bash
oc apply -f manifests/llm-agent-sandbox/00-operator.yaml
until oc get crd sandboxes.agents.x-k8s.io; do sleep 10; done
oc apply -f manifests/llm-agent-sandbox/01-workloads.yaml
oc -n llm wait pod/agent-sandbox --for=condition=Ready --timeout=5m
oc -n llm exec -i pod/agent-sandbox -- python3 - \
  < manifests/llm-agent-sandbox/check_from_sandbox.py
~~~

## Good to know {#highlights}

- The agent server restarts once or twice while PostgreSQL starts.
- After 24 hours, run `python3 scripts/prepare_poc_credentials.py --renew-maas-keys` and restart the agent server.
- Return to [the mortgage agent](agent-management-runbook.html#mortgage-3730).
