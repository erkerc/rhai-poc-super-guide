---
type: procedure
products: [rhoai, ocp]
versions: [rhoai-3.5]
sources:
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L228-269
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L270-309
verified: 2026-08-30
confidence: documented
---

# Configuring playground custom endpoints

Technology Preview. Custom endpoints let the playground use models that are not
deployed in the project namespace: another namespace on the same cluster, or an
external provider such as OpenAI, Anthropic or AWS.

Two halves — an administrator opens the feature, a user creates the endpoint.

## Administrator: the flags

Three options on `OdhDashboardConfig`, and they are not equivalent in risk.
(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L228-269)

| Option | Effect |
|---|---|
| `aiAssetCustomEndpoints` | users can see and use custom endpoints, for models in another namespace on the same cluster |
| `externalProviders` | users can additionally create endpoints for external third-party providers |
| `clusterDomains` | extra domains treated as internal, beyond `.svc.cluster.local` which always is |

**`externalProviders` sends data off the cluster.** Everything from the
responses API — RAG context, MCP tool results, user input — can leave. Evaluate
that against your organisation's data security requirements before enabling it;
the two flags are separable precisely so you can have in-cluster custom
endpoints without it.

Preconditions: cluster administrator, access to `OdhDashboardConfig`.

```yaml
spec:
  dashboardConfig:
    aiAssetCustomEndpoints: true
  genAiStudioConfig:
    externalProviders: true
    clusterDomains: []
```

See [[managing-dashboard-applications]] for editing the dashboard
configuration.

Verification: users see **Create endpoint** on the **AI asset endpoints** page,
and — if `externalProviders` is on — can select external providers there.

## User: create an endpoint

(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L270-309)

Preconditions: a playground configured; the feature enabled; you can create
ConfigMaps and Secrets in your namespace; and you have the endpoint URL plus an
access token (another namespace) or API key (external provider).

1. **Gen AI studio → AI asset endpoints** → **Create endpoint**.
2. Fill in the form:

   | Field | Notes |
   |---|---|
   | Model type | **Inferencing** (chat), **Embedding** (RAG vectors), **Transcription** (audio → text; adds `audio-transcription` automatically and requires an OpenAI-compatible `audio/transcriptions` API) |
   | Model capabilities | tags shown to other users. Add **Vision** or custom values here — this is the UI equivalent of the `opendatahub.io/model-capabilities` annotation in [[playground-model-requirements]] |
   | Model ID | **must match the provider's model ID exactly** |
   | Display name | friendly name shown in tables and selectors |
   | Embedding dimensions | embedding models only; the output vector size |
   | Endpoint URL | another namespace: `https://<service_name>.<namespace>.svc.cluster.local`. External: the provider's API URL |
   | API key or token | stored as a Kubernetes Secret, **shared at project level** |
   | Verify model | optional connectivity and compatibility test. For transcription models it sends a short silent clip and checks the response |
   | Use case | optional, helps others understand what it is for |

3. **Create**. The endpoint appears on the **AI asset endpoints** page.
4. **Add to Playground**, then **Try in Playground** or pick it from the models
   dropdown.

Use **Verify model** before **Create** where possible — a wrong Model ID or URL
otherwise surfaces later as inference failures inside the playground, at a point
where the playground looks like the problem.

The credential is project-shared, not personal. Anyone with project access uses
it.

### Verification

- The endpoint is listed with the correct endpoint type.
- Selecting it in the playground returns inference responses.

## Data-egress note, again

Connecting an external third-party provider sends responses-API data — RAG
context, MCP tool results, user input — outside the cluster. Confirm your
security policies allow it before creating the endpoint, not after.
(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L270-309)

## See also

- [[gen-ai-playground]]
- [[configuring-a-genai-playground]]
- [[playground-model-requirements]]
- [[models-as-a-service]]
