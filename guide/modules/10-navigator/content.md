# Navigator demo

## At a glance {#glance kicker="Overview" icon="ICO_STD_CALENDAR" nav="At a glance" num="–"}

A fictitious bank asks for 8 H100 GPUs to run a private coding assistant for 300 developers. Navigator turns that sentence into a sized, governed model service that needs one. The live part takes 13 minutes and runs from a coding agent, Claude Desktop or the OpenShift AI playground.

| Act | Time | What the audience sees | Tools |
| --- | --- | --- | --- |
| 1 Ask | 2 min | A sentence becomes a workload: 45 active users, 0.45 requests/s peak | `get_use_case_defaults` `get_expected_rps` |
| 2 Choose | 4 min | 1 GPU or 8, with latency, quality and cost. Then a full plan to review | `recommend_model` `plan_deployment` |
| 3 Deploy | 4 min | A docs check that changes the setup, a yes, and a published model | `rhokp search` `check_maas_readiness` `deploy_maas_model` `get_maas_model` |
| 4 Use | 3 min | A group, a token limit, and a coding tool writing code | MaaS dashboard, OpenCode |

**Suggested order:** run acts 1 to 3 in the playground. Then show act 1 for a few seconds in a coding agent, to prove that the client doesn't matter. Finish act 4 in a coding tool.

> [!WARNING] Check the support status before a customer meeting
> Navigator and the MaaS tools used here come from the upstream project [opendatahub-io/rhoai-mcp](https://github.com/opendatahub-io/rhoai-mcp). The Red Hat blog of August 7, 2026 calls Navigator a developer preview, and a search of the OpenShift AI 3.6 release notes on December 29, 2026 did not find it. The MaaS tools are an open pull request. Present this module as a demo, not as a supported feature.

## What runs where {#arch kicker="Overview" icon="ICO_STD_ARCHITECT" nav="What runs where" num="–"}

<!-- diagram: diagram.svg | What runs where | Select a box | Clients reach one MCP server. It may write to one namespace and cannot grant access. -->

## Your values {#values kicker="Overview" icon="ICO_STD_GEAR" nav="Your values" num="–"}

Change these once and the commands below follow. The files in `manifests/navigator/` keep the defaults, so edit them too if you change a value.

<!-- variables -->

## Check the cluster {#p1 step kicker="Prepare · day before" icon="ICO_STD_CHECKLIST" nav="Cluster check" num="P1"}

Everything the demo depends on, in one pass. You need [module 01](../maas-guide/maas-poc-runbook.html) working first, plus a model with tool calling for the playground.

```bash
oc whoami && oc whoami --show-server
# MaaS on (3.6 keeps it under aigateway), gateway programmed, maas-api running
oc get datasciencecluster default-dsc -o jsonpath='{.spec.components.aigateway.modelsAsAService.managementState}{"\n"}'
oc get gateway maas-default-gateway -n openshift-ingress
oc get deploy maas-api -n redhat-ai-gateway-infra
# Optional: Red Hat docs MCP server in the cluster, for the docs check in act 3
oc get mcpservers rhokp -n mcp-servers
```

The docs check in act 3 needs a documentation MCP server. In the playground, that is the Red Hat Offline Knowledge Portal running in the cluster. In a coding agent, use the Red Hat documentation MCP server that this repository already configures.

<details><summary>On another cluster: remove an older rhoai-mcp first</summary>

Check it before you delete it: an older install may have a public route without sign-in, and may be registered in the MCP Gateway. Remove the registration first, so the gateway stops serving its tools.

```bash
oc delete mcpserverregistration rhoai-mcp -n rhoai-mcp
oc delete httproute rhoai-mcp-route -n rhoai-mcp
oc delete route rhoai-mcp -n rhoai-mcp
oc delete mcpserver rhoai-mcp -n rhoai-mcp            # also removes its Deployment, Service and NetworkPolicy
oc delete networkpolicy allow-rhoai-mcp -n rhoai-model-registries
oc delete clusterrolebinding,clusterrole rhoai-mcp
oc delete namespace rhoai-mcp                         # check its secrets first
```

</details>

## Create the namespace and the MCP server {#p2 step kicker="Prepare · day before" icon="ICO_COMP_PLUGIN" nav="Namespace and MCP" num="P2"}

One file creates the namespace, the service account and its limited rights, and a pinned MCP build with the MaaS tools from [pull request 112](https://github.com/opendatahub-io/rhoai-mcp/pull/112). Review it, then apply.

```bash
oc apply -f manifests/navigator/navigator-demo.yaml
oc rollout status deploy/rhoai-mcp -n navigator-demo
oc logs deploy/rhoai-mcp -n navigator-demo | grep -iE "plugins active|Planner available|error"   # 4/4 plugins active
# What the server may and may not do
SA=system:serviceaccount:navigator-demo:rhoai-mcp
oc auth can-i create llminferenceservices.serving.kserve.io -n navigator-demo --as=$SA   # yes
oc auth can-i create llminferenceservices.serving.kserve.io -n default --as=$SA          # no
oc auth can-i list secrets -n navigator-demo --as=$SA                                    # no
oc auth can-i create maassubscriptions.maas.opendatahub.io -n models-as-a-service --as=$SA # no
```

<details><summary>navigator-demo.yaml</summary>

```yaml title="navigator-demo.yaml" file="../../manifests/navigator/navigator-demo.yaml"
```

</details>

> [!NOTE] Why a plain Deployment, with no route and no OIDC
> A plain Deployment, because the MCP Lifecycle Operator failed to reconcile `rhoai-mcp` in our test ("cannot set an ownerRef on a resource you can't delete"). No route, because the server does not ask callers to sign in; only this namespace, the dashboard and a logged-in `oc port-forward` can reach it. No OIDC, because the server's tool filter checks permissions cluster-wide, so it hides `deploy_maas_model` from a user who may only write to one namespace.

> [!WARNING] Why the server starts through a small script
> The image is unchanged. The script `start.py` overrides two values. **1.** The build asks for the `DataScienceCluster` API at `v1`, but OpenShift AI 3.6.0 serves only `v2` and `v3`, so the MaaS tools failed with "Resource not found". **2.** The planner's template hard-codes the community image `vllm/vllm-openai:latest`. The script puts in the official Red Hat AI Inference image, `registry.redhat.io/rhaii/vllm-cuda-rhel9`, by the digest that the NVIDIA runtime in OpenShift AI 3.6.0 uses.

> [!NOTE] Why the namespace has its own serving runtime
> `plan_deployment` takes the first runtime whose name contains "vllm". That can be any custom template on the cluster. The official `vllm-cuda-runtime` in the namespace is found first.

> [!NOTE] Do you need a separate planner backend for llm-d?
> No. The planner now runs inside `rhoai-mcp` by default. A separate backend is optional (`RHOAI_MCP_PLANNER_MODE=remote`). It can write llm-d files, but as upstream Helm and kustomize, not as an `LLMInferenceService`, and `rhoai-mcp` doesn't ask for them. `deploy_maas_model` creates the `LLMInferenceService` directly.

> [!NOTE] Why not the image that ships with 3.6.0
> It has no MaaS tools, and its `get_expected_rps` only works with a remote planner, so the workload table in act 1 would stay incomplete.

> [!WARNING] Access rights stay with you
> The server can publish a model but cannot grant access to it. Kubernetes can't limit "create" to certain names, so letting it write MaaS policies would let it open any model on this shared cluster. You apply the policy in P5, and that makes a better story.

## Confirm the planner sees real benchmarks {#p3 step kicker="Prepare · day before" icon="ICO_STD_SCALES" nav="Planner data" num="P3"}

Open the tunnel and list the tools. You should see 27, including `recommend_model` and `deploy_maas_model`.

```bash
# Terminal A: keep the tunnels open for the whole session
oc port-forward svc/rhoai-mcp 18000:8000 -n navigator-demo &
oc port-forward svc/rhokp 18080:8080 -n mcp-servers &   # only if you use rhokp

# Terminal B
curl -s http://127.0.0.1:18000/health
uvx fastmcp list http://127.0.0.1:18000/mcp --transport http | grep -E "recommend_model|deploy_maas_model|get_expected_rps"
```

> [!WARNING] Don't run the server on your laptop for this demo
> Started locally, it has no catalog URL and falls back to bundled synthetic benchmarks. For the same question it then recommends different models than the playground does. The tunnel keeps every client on the same data.

## Connect a shared large model {#p4 step kicker="Prepare · day before" icon="ICO_STD_ORCHESTRATION" nav="Shared model" num="P4"}

The demo needs one large model that already runs somewhere else. It drives the playground, and it is the "quality" option that the bank reuses instead of buying 8 GPUs. The example uses GLM 5.3 Flash, because that is the planner's quality pick. Any OpenAI-compatible endpoint with tool calling works. [Module 08](external-models-runbook.html) covers providers in depth.

```bash
# 1. MaaS provider key. Reads the key without printing it; the label is required by the gateway
read -rs PROVIDER_KEY
printf %s "$PROVIDER_KEY" | oc create secret generic glm-provider-key -n navigator-demo --from-file=api-key=/dev/stdin
oc label secret glm-provider-key -n navigator-demo inference.llm-d.ai/ipp-managed=true
unset PROVIDER_KEY

# 2. Set the provider host and model id in the manifest
sed -i.bak -e "s|EXTERNAL_LLM_HOST|{{llmhost}}|" -e "s|EXTERNAL_MODEL_ID|{{llmid}}|" manifests/navigator/navigator-demo-maas.yaml
```

For the playground, add the same model in **Gen AI studio › AI asset endpoints › Create endpoint** in the `navigator-demo` project. The dashboard hides this option until `aiAssetCustomEndpoints` is `true` in `OdhDashboardConfig`. The 3.6 documentation labels it Technology Preview. An endpoint outside the cluster also needs `genAiStudioConfig.externalProviders: true`.

> [!WARNING] Ask the owner first
> Everyone in the demo shares one provider key and its limit. Tell the owner of the endpoint the date and the expected load. Prompts and tool results leave the cluster when the endpoint is external, so use demo data only.

## Publish the shared model through MaaS, with a limit {#p5 step kicker="Prepare · day before" icon="ICO_RH_CONNECTIVITY_LINK" nav="MaaS and limits" num="P5"}

This is the policy you show in act 4: one group, one model, 200,000 tokens per user per hour.

```bash
oc adm groups new {{group}} 2>/dev/null || true
oc adm groups add-users {{group}} "$(oc whoami)"
oc apply -f manifests/navigator/navigator-demo-maas.yaml
oc get externalprovider,externalmodel,maasmodelref -n navigator-demo
oc get maasauthpolicy,maassubscription -n models-as-a-service | grep navigator-demo
```

<details><summary>navigator-demo-maas.yaml</summary>

```yaml title="navigator-demo-maas.yaml" file="../../manifests/navigator/navigator-demo-maas.yaml"
```

</details>

Mint a key and call the model once. Create a second key as a backup and keep it in your password manager.

```bash
export MAAS_URL=https://maas.{{domain}}
RESP=$(curl -sS -X POST "$MAAS_URL/maas-api/v1/api-keys" -H "Authorization: Bearer $(oc whoami -t)" \
  -H "Content-Type: application/json" -d '{"name":"navigator-demo","expiresIn":"24h","subscription":"{{group}}"}')
export MAAS_API_KEY=$(echo "$RESP" | jq -r .key); echo "$RESP" | jq 'del(.key)'
curl -sS "$MAAS_URL/maas-api/v1/models" -H "Authorization: Bearer $MAAS_API_KEY" | jq -r '.data[].id'
# Use the exact id printed above. A wrong model name returns 404, not an access error
export MODEL_ID=glm-53-flash
curl -sS "$MAAS_URL/v1/chat/completions" -H "Authorization: Bearer $MAAS_API_KEY" -H "Content-Type: application/json" \
  -d "{\"model\":\"$MODEL_ID\",\"max_tokens\":200,\"messages\":[{\"role\":\"user\",\"content\":\"Reply with one word: ready\"}]}" | jq '{answer:.choices[0].message.content,usage}'
```

## Set up the playground {#p6 step kicker="Prepare · day before" icon="ICO_STD_AI_EXP" nav="Playground" num="P6"}

Add these entries to the playground's MCP server list. The list is shared by the whole cluster; this adds keys and leaves the others alone. **Navigator-Demo** shows up in every project, but its network policy only lets playgrounds in `navigator-demo` use it.

```bash
cat > /tmp/mcp-patch.yaml <<'EOF'
data:
  Navigator-Demo: |
    {"url":"http://rhoai-mcp.navigator-demo.svc.cluster.local:8000/mcp","transport":"streamable-http",
     "description":"Navigator demo: planner and MaaS tools, limited to the navigator-demo namespace"}
  Red-Hat-Docs: |
    {"url":"http://rhokp.mcp-servers.svc.cluster.local:8080/mcp","transport":"streamable-http",
     "description":"Red Hat Offline Knowledge Portal search"}
EOF
# Leave out Red-Hat-Docs if rhokp does not run in the cluster
oc patch configmap gen-ai-aa-mcp-servers -n redhat-ods-applications --type merge --patch-file /tmp/mcp-patch.yaml
```

1.  Open **Gen AI studio**, select the project **Navigator demo**, and create a playground with the model from P4.
2.  On the MCP panel, select **Navigator-Demo** and **Red-Hat-Docs**. Click the active-tools badge and keep only these:<br>`get_use_case_defaults` `get_expected_rps` `recommend_model` `plan_deployment` `check_maas_readiness` `deploy_maas_model` `get_maas_model` `search`
3.  Paste the Navigator prompt below into the system instructions and save it.

<details><summary>Navigator prompt for the playground</summary>

```prompt title="navigator-prompt.md" file="../../manifests/navigator/navigator-prompt.md"
```

</details>

> [!NOTE] Why the prompt matters
> The playground can use MCP tools but cannot load the Navigator skills. This prompt carries the same steps and adds rules that the skills lack today, such as not treating an L40S as an L4.

## Set up the laptop clients {#p7 step kicker="Prepare · day before" icon="ICO_STD_CLI" nav="Laptop clients" num="P7"}

Set up the client that you will show, plus one spare. The examples use `rhokp` for the docs check. If you use the hosted Red Hat documentation server instead, replace that entry with `https://docs-mcp.api.redhat.com/mcp` and sign in with your Red Hat account. All of them use the tunnels from P3. The coding agents need a clone of the project, because the Navigator skill lives in it.

<!-- tabs -->
#### Tab: Claude Code

Run in a clone of `opendatahub-io/rhoai-mcp`, which contains the `/navigator` skill. Keep the server name exactly `rhoai-mcp`; the skill looks for it.

```bash
git clone https://github.com/opendatahub-io/rhoai-mcp.git && cd rhoai-mcp
claude mcp add --scope project --transport http rhoai-mcp http://127.0.0.1:18000/mcp
claude mcp add --scope project --transport http rhokp     http://127.0.0.1:18080/mcp
claude        # then type /mcp and check that both are connected
```

#### Tab: Claude Desktop

**Easiest:** open the same `rhoai-mcp` folder in the desktop app's Code tab. It uses the project's MCP servers and skills, so the script is the same as for Claude Code.

**In a normal chat:** go to Settings › Desktop app › Manage (next to Extensions), scroll to Local MCP servers, choose Edit config, and add the block below. Then quit and reopen the app. Entries that have only a URL are skipped, so `mcp-remote` bridges to the tunnel.

```json title="claude_desktop_config.json"
{
  "mcpServers": {
    "rhoai-mcp": { "command": "/opt/homebrew/bin/npx", "args": ["-y", "mcp-remote", "http://127.0.0.1:18000/mcp"] },
    "rhokp":     { "command": "/opt/homebrew/bin/npx", "args": ["-y", "mcp-remote", "http://127.0.0.1:18080/mcp"] }
  }
}
```

Check the `npx` path with `which npx`. Put the Navigator prompt from P6 in the instructions of a Claude project and start the chat there.

#### Tab: Codex

Codex reads skills from `.agents/skills`, so copy them there first. Then add the servers to `.codex/config.toml` in the clone and trust the project when Codex asks.

```bash
cd rhoai-mcp && mkdir -p .agents .codex && cp -R .claude/skills .agents/skills
codex         # after adding the file below; type /mcp to check both servers
```

```toml title=".codex/config.toml"
[mcp_servers.rhoai-mcp]
url = "http://127.0.0.1:18000/mcp"

[mcp_servers.rhokp]
url = "http://127.0.0.1:18080/mcp"
```

Start the skill with `$navigator`. Keep the direct connection: the `rhoai-mcp` project notes that Codex sees no Navigator tools through the MCP Gateway.

#### Tab: Antigravity

Antigravity also reads `.agents/skills`. The app, the IDE and the CLI share the same format; for a remote server the key is `serverUrl`, not `url`.

```bash
cd rhoai-mcp && mkdir -p .agents && cp -R .claude/skills .agents/skills   # skip the copy if you did it for Codex
```

```json title=".agents/mcp_config.json"
{
  "mcpServers": {
    "rhoai-mcp": { "serverUrl": "http://127.0.0.1:18000/mcp" },
    "rhokp":     { "serverUrl": "http://127.0.0.1:18080/mcp" }
  }
}
```

Open the clone as the workspace and check both servers under MCP Servers, or with `/mcp` in the CLI. Start the skill with `/navigator`.

#### Tab: OpenCode / OpenChamber

This is the coding tool for act 4: GLM 5.3 Flash through your MaaS gateway. With the two MCP servers added, it can run acts 1 to 3 as well. **OpenChamber** is a visual interface on top of OpenCode, so it is easier to read on a projector. Put this file in the clone and open that folder in OpenChamber; if a server is missing there, add it as Remote under Settings › MCP.

The format is for OpenCode V2; V1 uses different keys, so check `opencode --version`. OpenCode reads `.claude/skills`, so there is nothing to copy. In OpenChamber, type `$` and pick `navigator`.

```json title="opencode.json"
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "servers": {
      "rhoai-mcp": { "type": "remote", "url": "http://127.0.0.1:18000/mcp", "oauth": false },
      "rhokp":     { "type": "remote", "url": "http://127.0.0.1:18080/mcp", "oauth": false }
    }
  },
  "providers": {
    "bank": {
      "name": "Bank MaaS",
      "package": "@opencode/ai/providers/openai-compatible",
      "settings": { "baseURL": "https://maas.{{domain}}/v1", "apiKey": "{env:MAAS_API_KEY}" },
      "models": { "glm-53-flash": { "name": "GLM 5.3 Flash" } }
    }
  }
}
```

<!-- /tabs -->

## Rehearse and record {#p8 step kicker="Prepare · day before" icon="ICO_STD_RECYCLE" nav="Rehearse" num="P8"}

1.  Run acts 1 to 4 three times in the playground and three times in the coding agent you plan to show. Note any answer that changes.
2.  Compare the planner's picks with the table in act 2. The catalog changes over time. Update your slides if the picks differ.
3.  Record one clean run as a fallback. Keep it on the laptop.
4.  Run the [reset](#reset).

## 30 minutes before {#p9 step kicker="Prepare · on site" icon="ICO_STD_CALENDAR" nav="On site" num="P9"}

```bash
oc login --web https://{{api}}:6443
oc port-forward svc/rhoai-mcp 18000:8000 -n navigator-demo &
oc port-forward svc/rhokp 18080:8080 -n mcp-servers &
curl -s -o /dev/null -w "mcp %{http_code}\n" http://127.0.0.1:18000/health
oc get maasmodelref glm-53-flash -n navigator-demo                     # Ready
oc get llminferenceservice {{live}} -n navigator-demo         # NotFound: the name is free
# Then ask the planner one question in each client: the first call after a restart is the slow one
```

Tabs: playground, project deployments, Settings › MaaS governance, usage dashboard. Terminal font at 18 pt or more. Notifications off.

## Ask {#a1 step kicker="Live · 2 min" icon="ICO_STD_QUESTION" nav="Ask" num="1"}

> [!SAY] Say
> A team at a fictitious bank wants a coding assistant for 300 developers. Their request says 8 H100s, "to be safe". Let's ask for evidence instead.

<!-- tabs -->
#### Tab: Playground

```prompt
We're building a private coding assistant for 300 developers at a bank. It writes whole functions and explains them. Code can't leave our data center. Balance quality and cost. Plan for H100 GPUs: we're sizing a new order, so ignore the GPUs in this lab cluster.
```

#### Tab: Claude Code

```prompt
/navigator We're building a private coding assistant for 300 developers at a bank. It writes whole functions and explains them. Code can't leave our data center. Balance quality and cost. Plan for H100 GPUs: we're sizing a new order, so ignore the GPUs in this lab cluster.
```

#### Tab: Codex

```prompt
$navigator We're building a private coding assistant for 300 developers at a bank. It writes whole functions and explains them. Code can't leave our data center. Balance quality and cost. Plan for H100 GPUs: we're sizing a new order, so ignore the GPUs in this lab cluster.
```

#### Tab: Antigravity

```prompt
/navigator We're building a private coding assistant for 300 developers at a bank. It writes whole functions and explains them. Code can't leave our data center. Balance quality and cost. Plan for H100 GPUs: we're sizing a new order, so ignore the GPUs in this lab cluster.
```

#### Tab: OpenChamber

Type `$`, pick `navigator`, then paste:

```prompt
We're building a private coding assistant for 300 developers at a bank. It writes whole functions and explains them. Code can't leave our data center. Balance quality and cost. Plan for H100 GPUs: we're sizing a new order, so ignore the GPUs in this lab cluster.
```

#### Tab: Claude Desktop

Same prompt. In the Code tab start with `/navigator`; in a project chat, paste it as it is.

```prompt
We're building a private coding assistant for 300 developers at a bank. It writes whole functions and explains them. Code can't leave our data center. Balance quality and cost. Plan for H100 GPUs: we're sizing a new order, so ignore the GPUs in this lab cluster.
```

<!-- /tabs -->

| What appears | Value |
| --- | --- |
| Use case | Detailed code generation |
| Prompt / response | 1,024 / 1,024 tokens |
| Active users | about 45 of 300 |
| Traffic | 0.225 requests/s average, 0.45 peak |
| Targets (p95) | TTFT 375 ms · ITL 30 ms · end-to-end 31.1 s |

**Point at:** 45 active users. That number is why 8 GPUs may be too many. Answer: *"Those targets work."*

> [!WARNING] Name the GPU in the first sentence you type
> On a cluster with L40S GPUs, the skill's GPU table reads "L40S" as "L4", and the planner has no L40S benchmarks. If the agent still says L4, reply: *"Use H100 only. Don't map L40S to L4."*

## Choose {#a2 step kicker="Live · 4 min" icon="ICO_STD_SCALES" nav="Choose" num="2"}

> [!SAY] Say
> Now it ranks validated models against benchmarks for that GPU and those targets.

| Option | Model | GPUs | TTFT p95 | End-to-end p95 | Quality | Cost/month |
| --- | --- | --- | --- | --- | --- | --- |
| Balanced and Cost | Gemma 4 26B A4B FP8 | **1× H100** | 180 ms | 15.4 s | 76.31 | **$3,285** |
| Performance | Gemma 4 26B A4B FP8 | 2× H100 | 137 ms | 9.1 s | 76.31 | $6,570 |
| Quality | GLM 5.3 Flash | **8× H100** | 174 ms | 21.8 s | 89.54 | **$26,280** |

Planner estimates from `rhoai-mcp` on December 29, 2026, with the model catalog of an OpenShift AI 3.6.0 cluster. Your catalog may differ. Cost is $4.50 per GPU-hour × 730 hours, from the planner's own price list. The scale behind the quality score isn't documented in the output.

<details><summary>If someone asks: why Gemma, and not Qwen3.8 27B?</summary>

It was a close call. Qwen came fourth, behind three versions of Gemma, on the same single H100 and at the same price.

| Planner input | Gemma 4 26B FP8 | Qwen3.8 27B NVFP4 |
| --- | --- | --- |
| Cost per month | $3,285 | $3,285 |
| TTFT / ITL / end-to-end p95 | 180 ms / 14 ms / 15.4 s | 198 ms / 18 ms / 19.1 s |
| Coding · math · instructions | **75.0 · 89.3 · 83.5** | 70.4 · 81.8 · 78.9 |
| Overall · hard prompts | 69.2 · 80.2 | **77.5** · 80.2 |
| Agentic | No data, filled with 55.4 | 60.1 |
| Quality score | **76.31** | 74.70 |
| Balanced score | **78.7** | 77.5 |

Balanced score = quality ×4, price ×4, latency ×1. The scores are percentiles from data fetched on August 29, 2026, for both models **without reasoning**. So say "two good candidates for one GPU", and test both with your own code. `recommend_model` returns only the winner per category and has no option to ask for a model by name.

</details>

**Review the plan.** Same client, next message:

```prompt
Show me the deployment plan for the balanced option, for namespace navigator-demo. Don't deploy it.
```

| In the generated plan | Seen on Dec 29, 2026 | What an architect does with it |
| --- | --- | --- |
| Model weights | `modelcar-redhatai-gemma-4-26b-a4b-it-fp8-dynamic:3.0` | FP8 quantized. Good |
| GPU settings | 1× H100, tensor parallel size 1 | Good. The 8-GPU option uses size 8 |
| Replicas | 1 to 2, with an autoscaler | Two replicas need a second GPU |
| Serving image | Red Hat AI Inference, `rhaii/vllm-cuda-rhel9` by digest | Good. Set by the demo server; the planner's own default is the community image |
| Model path | `--model=RedHatAI/gemma-4-…`, a Hugging Face name | **Change it** to `/mnt/models`. The plan mounts the weights as a modelcar, so nothing should come from the internet |
| Serving runtime | `vllm-cuda-runtime` | Good. The official one, already in the namespace |
| CPU and memory | 24 CPUs and 128 GiB requested per replica | Check it against your node size |
| Context length | 8,192 tokens | **Raise it:** coding tools send far more, then size the GPU again |
| Also generated | Autoscaler, metrics and a Grafana dashboard | Keep |

**Point at:** minutes to a plan you can review, and the review is still yours.

> [!SAY] Say
> One GPU meets the targets. Eight GPUs buy about 13 more quality points. So the everyday work goes to Gemma. And GLM? Another team already runs it, so we'll share theirs.

## Deploy {#a3 step kicker="Live · 4 min" icon="ICO_STD_AUTOMATION" nav="Deploy" num="3"}

> [!SAY] Say
> Before we deploy, let's check one thing in the product docs.

**The docs check.** Ask this in any client:

```prompt
Before we deploy, check the Red Hat docs: do MaaS token limits apply to every API format our coding tools could use?
```

**Expect:** no. Subscription token limits apply to OpenAI Chat Completions requests only; the Anthropic Messages and OpenAI Responses formats aren't metered. So the coding tool must use `/v1/chat/completions`.

**Point at:** the agent changed the plan because of a document, not a guess.

> [!SAY] Say
> Now let's publish. The agent may write to one namespace, and only after I say yes.

```prompt
Check that MaaS is ready in navigator-demo. This lab has no free GPU, so deploy a small stand-in there with the simulator: name {{live}}, model Qwen/Qwen3-0.6B from hf://Qwen/Qwen3-0.6B. Don't grant access to anyone.
```

1.  The agent calls `check_maas_readiness`: four checks pass.
2.  It proposes `deploy_maas_model` and waits. Say **yes**.
3.  **Fill the wait.** In testing, Ready took 2 min 53 s the first time and between 1 min 42 s and 1 min 49 s with cached images. The status reads `Unknown` for the first minute or so. Start act 4 and come back.
4.  Ask for the status again. It calls `get_maas_model`: status **Ready**, MaaS phase **Pending**. That is correct: nobody has access yet.
5.  Switch to the dashboard: project **Navigator demo** › Deployments.

> [!WARNING] Say that it is a simulator
> `deploy_maas_model` has no GPU setting. Without an image it starts a CPU simulator that returns random text. Tell the audience: "This proves the path: deploy, register, govern. In production, the same kind of object gets the Red Hat AI Inference image and one H100." Don't chat with the simulator in front of an audience. The tool also leaves out the llm-d scheduler, so don't claim cache-aware routing for it. And don't swap in the 26B model here: OpenShift AI may download its full weights before the simulator starts.

<details><summary>If someone asks: the production manifest with a GPU and the llm-d scheduler</summary>

```yaml title="production-llminferenceservice.yaml" file="../../manifests/navigator/production-llminferenceservice.yaml"
```

</details>

## Use {#a4 step kicker="Live · 3 min" icon="ICO_STD_DEVELOPER" nav="Use" num="4"}

> [!SAY] Say
> Published isn't the same as open. Nobody can call the new model yet. Access is my job, not the agent's.

1.  Dashboard › **Settings › MaaS governance**: open **Bank developers**. One group, GLM 5.3 Flash, 200,000 tokens per hour.
2.  Show that a call without a key is refused with **401**, then the same call with a key.

```bash
curl -s -o /dev/null -w "no key: %{http_code}\n" "$MAAS_URL/v1/chat/completions" -H "Content-Type: application/json" -d "{\"model\":\"$MODEL_ID\",\"messages\":[]}"
opencode      # or open the folder in OpenChamber; choose Bank MaaS / GLM 5.3 Flash
```

In OpenCode or OpenChamber, ask for something the room can judge:

```prompt
Write a Python function that validates a Turkish IBAN, including the mod-97 check. Add three tests and explain the check digits in two sentences.
```

**Point at:** the usage dashboard, filtered to the subscription. Metrics can lag by a minute or two.

> [!SAY] Say
> Eight GPUs requested. One GPU to order. The big model is shared, with a limit per developer. And every number came from evidence we can show.

## If something fails {#fallback kicker="Safety net" icon="ICO_STD_ALERT" nav="If something fails" num="–"}

| What you see | Do this |
| --- | --- |
| Tools missing, or "connection refused" | A port-forward died. Restart both, then reconnect with `/mcp`. In the playground, reselect the server. |
| The answer talks about L4 GPUs | Say: "Use H100 only. Don't map L40S to L4." |
| A row shows a GPU you didn't ask for | The planner had no match and widened the search. Say so, and ask again with H100. |
| The recommended models changed | The catalog was updated. Read out what is on screen; the 1-versus-many point usually holds. Check it in rehearsal. |
| The shared model is slow or down | Switch to the coding agent you rehearsed. The tools and numbers are the same. |
| The planner is slow | In testing the first call took 8.5 seconds and the full plan 15 seconds. Talk through the 45 active users. |
| Deployment isn't Ready | Show `get_maas_model`, move to act 4. The shared model doesn't depend on it. |
| MaaS returns 404 | Usually the wrong model name: use the exact id from `/maas-api/v1/models`. A deployed model is published as `publishers/navigator-demo/models/…`, not under the short name that the deploy tool suggests. If the name is right, the namespace label is missing: `oc label ns navigator-demo maas.opendatahub.io/gateway-access=true --overwrite` |
| MaaS returns 401 | The key is missing, wrong or expired. |
| MaaS returns 403 | No matching `MaaSAuthPolicy`, or the key was minted before you joined the group. Mint a new key. |
| MaaS returns 429 | No subscription covers the model, or the token limit is used up. The second one is a good live moment. |
| The readiness check says "Resource not found: DataScienceCluster" | The Deployment lost its start script. Apply `navigator-demo.yaml` again. |
| `ExternalProvider` not Ready | Check that the secret has the key `api-key` and the label `inference.llm-d.ai/ipp-managed=true`. |
| Everything fails | Play the recording from P8. |

## Reset {#reset kicker="Safety net" icon="ICO_STD_RECYCLE" nav="Reset" num="–"}

```bash
# After each run: remove only what the live demo created
oc delete maasmodelref {{live}} -n navigator-demo --ignore-not-found
oc delete llminferenceservice {{live}} -n navigator-demo --ignore-not-found
```

<details><summary>Remove the whole demo after the event</summary>

```bash
oc delete maassubscription {{group}} -n models-as-a-service --ignore-not-found
oc delete maasauthpolicy {{group}}-access -n models-as-a-service --ignore-not-found
oc patch configmap gen-ai-aa-mcp-servers -n redhat-ods-applications --type json \
  -p '[{"op":"remove","path":"/data/Navigator-Demo"},{"op":"remove","path":"/data/Red-Hat-Docs"}]'
oc delete networkpolicy allow-navigator-demo-mcp -n rhoai-model-registries
oc delete clusterrolebinding navigator-demo-mcp-reader
oc delete group {{group}}
oc delete namespace navigator-demo        # also deletes the provider key
```

</details>

## What was tested, and what wasn't {#tested kicker="Evidence" icon="ICO_STD_CHECKLIST" nav="What was tested" num="–"}

Checked on one OpenShift AI 3.6.0 cluster on December 29 and 30, 2026. The objects were deleted, rebuilt from the two manifests, and checked again. Commands in P4 changed after that run, so repeat them.

| Item | Status |
| --- | --- |
| Namespace, MCP server, access rights | **Pass.** 27 tools. The server can create models in its namespace. It can't write elsewhere, read secrets or change MaaS policies |
| Planner numbers in acts 1 and 2 | **Pass** with the live catalog |
| The generated plan in act 2 | **Generated, not run.** The cluster had no H100 |
| Readiness check and deploy in act 3 | **Pass** with the start script from P2. The unmodified image failed the readiness check |
| Reset | **Pass.** Same objects removed, name free again |
| Docs search from `navigator-demo` | **Pass** with `rhokp` in the cluster |
| Call without a key | **Pass.** 401 on the published model id |
| Playground network path | **Pass.** The playground service reaches both MCP servers. Other namespaces can't reach the demo server |
| Shared model through MaaS | **Not run.** The objects were accepted; the provider key was missing |
| MaaS key, token limit, usage dashboard | **Not run.** They need the shared model first |
| The four-step prompt in the playground | **Not run.** Rehearse this first |
| Laptop tunnel and all laptop clients | **Not run.** Written from their documentation. The `rhoai-mcp` project lists Claude Code, Claude Desktop and Codex as verified clients |

## Sources {#sources kicker="Evidence" icon="ICO_STD_QUESTION" nav="Sources" num="–"}

-   [rhoai-mcp pull request 112](https://github.com/opendatahub-io/rhoai-mcp/pull/112): MaaS tools, by `suhasvkashyap`. [rhoai-mcp](https://github.com/opendatahub-io/rhoai-mcp): Navigator skills and planner integration.
-   [OpenShift AI 3.6: external model providers](https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/configure-route_inference_traffic_to_external_model_providers), including the secret key and label.
-   [OpenShift AI 3.5: Govern LLM access with Models-as-a-Service](https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.5/html-single/govern_llm_access_with_models-as-a-service/index), passthrough limitations.
-   [OpenShift AI 3.6: playground requirements and assets](https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/develop-configure_playground_requirements_and_assets).
-   [Red Hat blog on Workflow Navigator](https://www.redhat.com/en/blog/stop-burning-your-ai-budget-optimize-gpu-usage-and-model-deployment-workflow-navigator), August 7, 2026.
-   [Claude Desktop: local MCP servers](https://support.claude.com/en/articles/10949351). [OpenCode: providers](https://opencode.ai/docs/providers) and [skills](https://opencode.ai/docs/skills). [OpenChamber: MCP](https://docs.openchamber.dev/mcp/). [Codex: MCP](https://learn.chatgpt.com/docs/extend/mcp) and [skills](https://learn.chatgpt.com/docs/build-skills). [Antigravity: MCP](https://antigravity.google/docs/cli/mcp) and [skills](https://antigravity.google/docs/skills).
-   [rhoai-mcp client compatibility](https://github.com/opendatahub-io/rhoai-mcp/blob/main/docs/client-compatibility.md), verified December 8, 2026.
-   [OpenShift AI 3.6: dashboard configuration options](https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/reference-dashboard_reference_details), for the custom endpoint flags.
