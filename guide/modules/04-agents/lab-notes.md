## Use MCP tools in the Playground {#playground-mcp}

Do modules 00 to 03 first. In the dashboard, open **Gen AI studio → Playground** and choose the project **llm**.

1. The first time, select **Create playground** and add Qwen.
2. Under **Model**, choose Qwen3.8 27B and the subscription `qwen3-8-27b-poc`.
3. Under **MCP**, choose **OpenShift-MCP-Server**. You do not need a token.
4. Send the prompt below.

~~~text Playground prompt
List the pods in the project llm. Which ones are not running?
~~~

## Run the mortgage agent {#mortgage-3730}

First [start the agent server](agent-setup.html). Then deploy the tools and register them at the MCP gateway.

~~~bash
DEMO=manifests/mortgage-3730
oc apply -k "$DEMO"
oc -n mcp-server wait \
  mcpserverregistration/mortgage-tools-gateway-binding \
  --for=condition=Ready --timeout=10m
oc apply --server-side --field-manager=mortgage-demo \
  -f "$DEMO/catalog.yaml"
~~~

Keep the port-forward running in the first terminal. Open the second terminal in `guide`.

~~~bash Terminal 1
oc -n llm port-forward svc/agent-ogx-server-service 18321:8321
~~~

~~~bash Terminal 2
python3 manifests/mortgage-3730/run_demo.py
~~~

Qwen calls two tools and writes a short handoff for Maria: $380,000, score 100 of 100, two open document checks. The script also prints both request IDs from the gateway log.

## Try the same agent in the Playground {#saved-mortgage-agent}

Under **MCP**, choose **Mortgage-Tools**. Paste the instructions under **Prompt** and send the question.

~~~text Agent instructions
Call the loan scoring tool and the compliance tool once each with the
application ID. Give Maria the loan amount, score, risk tier,
recommendation, open document checks and the decision owner.
~~~

~~~text Playground prompt
Review synthetic mortgage application 3730 for Maria.
~~~

Saving an agent is a Developer Preview feature.

## Good to know {#highlights}

- The Playground calls the MCP servers directly. The agent server uses the MCP gateway, so only its calls are in the audit log.
- For prompts and answers, [set up guardrails](agent-setup.html#guardrails).
- A guardrail in the MaaS gateway stops external models in 3.6.0. Read [the warning in step 06](agent-management-runbook.html#s6) first.
