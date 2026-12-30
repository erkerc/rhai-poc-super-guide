## Before you start {#s1}

Do modules 00, 01 and 02 first. Module 00 installs Connectivity Link, turns on the MCP Lifecycle Operator and creates the projects. Run the commands from the `guide` folder.

~~~bash
oc -n openshift-operators get deploy mcp-gateway-controller
oc -n redhat-ods-applications get pods \
  -l app.kubernetes.io/name=mcp-lifecycle-operator
oc get namespace mcp-server mcp-system gateway-system
~~~

## Create the gateway and the MCP servers {#cluster-execution}

All MCP servers run in `mcp-server`. The first file creates the gateway. The second file deploys three servers: a small status tool, the MCP server for OpenShift and the MCP server for OpenShift AI. The last two can only read.

~~~bash
oc apply -f manifests/08-mcp-gateway.yaml
oc -n mcp-system wait mcpgatewayextension/mcp-gateway-one \
  --for=condition=Ready --timeout=5m

oc apply --server-side -f manifests/07-mcp-server.yaml
oc -n mcp-server wait mcpserverregistration --all \
  --for=condition=Ready --timeout=10m
oc -n mcp-server get mcpserver
~~~

~~~manifest
08-mcp-gateway.yaml
~~~

## Call a tool through the gateway {#s9}

Keep the port-forward running in the first terminal. Open the second terminal in `guide`.

~~~bash Terminal 1
oc -n gateway-system port-forward \
  svc/mcp-gateway-openshift-default 18993:8001
~~~

~~~bash Terminal 2
export POC_MCP_TOKEN=$(oc -n llm create token poc-client \
  --audience=poc-mcp-gateway --duration=10m)
python3 scripts/check_mcp.py
unset POC_MCP_TOKEN
~~~

The check expects HTTP 401 without a token, one tool in the filtered list and the text `PoC tool online`.

## Turn on guardrails for tool calls {#guardrails}

The gateway sends every tool call to NeMo Guardrails. It blocks prompt injection in the arguments and in the results.

~~~bash
oc apply -f manifests/13-mcp-guardrails.yaml
oc -n mcp-system rollout status deploy/nemo-mcp-guardrails --timeout=5m
oc -n mcp-system annotate mcpgatewayextension mcp-gateway-one \
  mcp.kuadrant.io/guardrails-ref=mcp-guardrails --overwrite
~~~

Run `check_mcp.py` again. The first call can fail with `guardrails check unavailable` while NeMo loads its model.

## Good to know {#highlights}

- Every tool call is in the log: `oc -n mcp-system logs deploy/mcp-gateway | grep audit=true`.
- Change gateway servers with `oc apply`. The dashboard can drop the `spec.gateway` setting.
- Next, [use the tools in the Playground and in an agent](agent-management-runbook.html#playground-mcp).
