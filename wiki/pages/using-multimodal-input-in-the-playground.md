---
type: procedure
products: [rhoai]
versions: [rhoai-3.5]
sources:
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L365-408
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L409-448
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L449-484
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L485-529
verified: 2026-08-30
confidence: documented
---

# Using multimodal input in the playground

Technology Preview. Three input types share one **Attach** menu in the message
bar but take three different paths through the system.
(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L365-408)

| Attach | Goes | Needs |
|---|---|---|
| **Upload image** | straight to the model for vision inference | `vision` capability |
| **Upload documents** | through the RAG pipeline into an inline vector store | tool calling |
| **Upload audio** | to an ASR model, transcript then sent as text | a separate `audio-transcription` model |

Image and document upload are frequently confused: an image is *seen* by the
model, a document is *retrieved from*. Uploading a PDF does not show the model
the page.

Controls only appear when the model declares the capability via the
`opendatahub.io/model-capabilities` annotation — see
[[playground-model-requirements]]. Missing annotation means the menu item is
simply absent, with no explanation. Capable models carry badge labels in the AI
assets endpoints table and the playground model selector.

## Image

(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L409-448)

Preconditions: a playground; a vision-enabled model available as an AI asset
endpoint with `"vision"` in its capabilities annotation; that model selected.

1. **Gen AI studio → Playground**, select the vision model.
2. **Attach** → **Upload image**.
3. JPG or PNG, up to **10 MB**. Wait for the upload.
4. Enter a prompt. With no text, the default is "Describe the image."
5. **Send**.

Verification: the image renders inline in the transcript and the response
references its content.

**One image per conversation.** After sending an image, **Upload image** is
disabled for the rest of that conversation — click **New Chat** to send a
different one.

In compare mode, image upload requires **every** compared model to have the
vision capability; if one lacks it, the control is disabled for all.

An image that uploads then produces an error or empty response is usually
missing `--trust-remote-code` / `--limit-mm-per-prompt` on the runtime —
[[troubleshooting-the-genai-playground]].

## Documents

(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L449-484)

Preconditions: a playground and a deployed model as an AI asset endpoint.

1. **Attach** → **Upload documents**.
2. **PDF, CSV or TXT**. Up to 10 files, 10 MB each.
3. Enter a prompt, or let the system generate a default.
4. **Send**.

Verification: the response references content from the uploaded documents.

Note the formats differ from the **Knowledge** tab's, which the docs give as
PDF, DOC or CSV. Document upload is always available in compare mode.

For persistent knowledge across a session, use the **Knowledge** tab instead —
[[using-rag-in-the-playground]].

## Audio

(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L485-529)

Preconditions: a playground; a deployed model; and **at least one model in the
workspace with the `audio-transcription` capability**. MaaS models cannot be ASR
endpoints — namespace-deployed or custom-endpoint only.

1. **Model** tab in the settings panel.
2. **Add audio transcription model**, and pick one from the dropdown.
3. **Attach** → **Upload audio**.
4. WAV or MP3, up to **10 MB**.
5. Wait for transcription. The text is included automatically on send.
6. Optional: type additional text alongside the transcription.
7. **Send**. To discard instead, remove the audio file before sending.

Verification: the model responds to the transcribed content.

One audio file per message, but many across a conversation, and audio and images
can coexist in one conversation in different messages. In compare mode, audio
uses the primary model's ASR settings.

Failure messages are specific and worth reading:
(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L1244-1342)

- "No speech detected" — the file is silence.
- "Transcription timed out" — shorter file, or check the ASR pod health.
- "Audio transcription failed" — model status, authentication, connectivity.

## See also

- [[playground-model-requirements]]
- [[using-rag-in-the-playground]]
- [[gen-ai-playground]]
- [[troubleshooting-the-genai-playground]]
