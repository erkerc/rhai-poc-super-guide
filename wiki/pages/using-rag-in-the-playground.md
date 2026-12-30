---
type: procedure
products: [rhoai]
versions: [rhoai-3.5]
sources:
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L530-574
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L575-585
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L639-673
verified: 2026-08-30
confidence: documented
---

# Using RAG in the playground

Technology Preview. Creating a playground auto-provisions a pgvector-enabled
PostgreSQL instance for embeddings, so there is no database setup — see
[[gen-ai-playground]] for the resources this creates and
[[playground-knowledge-sources]] for when to use something else.

## Preconditions

- A playground configured for the project.
- Files ready. **PDF, DOC or CSV**, up to 10 files, 10 MB each.
- A model that can call tools. RAG retrieval is a `knowledge_search` tool call,
  so the vLLM tool-calling arguments in [[playground-model-requirements]] must
  be set or the model will simply not search, with no error.

## Upload and query

(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L530-574)

1. **Gen AI studio → Playground**.
2. **Knowledge** tab in the settings panel.
3. **Upload files** → **Upload**.
4. Drag and drop or browse.
5. Optional: adjust **Maximum chunk length**, **Chunk overlap** and
   **Delimiter** — below.
6. **Upload**, and wait for processing. A **Source uploaded** notification
   appears and the file is listed under **Uploaded files**.
7. Repeat for further files.
8. Optional: review the default system instructions in the **Prompt** tab.
9. Ask something in the chat that the model could not know otherwise.

### Verification

The response draws on the uploaded documents rather than on training data. Ask
about something specific enough that a generic answer is obviously wrong.

## When the model ignores the documents

The most common complaint, and it is a prompting problem, not a retrieval one.
Force the tool in the **Prompt** tab:
(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L530-574)

- "You **MUST** use the `knowledge_search` tool to obtain updated information."
- "Always search the knowledge base before answering questions about company
  policies, recent events, or specific documentation."

Note the docs name the tool `knowledge_search` here and `file_search` in the
troubleshooting chapter. Both appear in RHOAI 3.5 documentation; if one
directive has no effect, try the other name before concluding the model cannot
call tools.
(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L1244-1342)

## Chunking settings

(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L575-585)

| Setting | What it does |
|---|---|
| **Maximum chunk length** | max word count per chunk. Smaller for precise retrieval; larger for broad context such as summarisation. |
| **Chunk overlap** | words from the end of one chunk repeated at the start of the next, to keep context continuous across the boundary. |
| **Delimiter** | where a chunk is allowed to end — `.` for sentences, `\n` for paragraphs, `;` for clauses. Keeps sentences and paragraphs intact alongside the length limit. |

Defaults are a reasonable start; tune when retrieval returns fragments that read
as cut off mid-thought.

## Using an external vector store instead

If an administrator has configured them per
[[configuring-external-vector-stores-for-the-playground]]:
(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L639-673)

1. **Knowledge** tab. **The tab is named `Knowledge` only when external vector
   store support is enabled — a tab labelled `RAG` means it is not.** That is
   the quickest way to tell.
2. Enable the **RAG** toggle at the top of the tab.
3. **Use an existing vector store**, then pick one from the list.
4. Ask about content you know is in that store.

Verification: the response contains details specific to your stored documents,
not in the model's general training data.

## Document upload via the chat is a different path

Attaching documents from the message **Attach** menu also goes through the RAG
pipeline, but into an inline vector store scoped to that conversation. It is not
the same as the **Knowledge** tab. See
[[using-multimodal-input-in-the-playground]].

## Persistence

Embeddings survive pod restarts and configuration updates, including model
changes. They do **not** survive deleting the playground — the PVC goes with it.

## See also

- [[playground-knowledge-sources]]
- [[configuring-external-vector-stores-for-the-playground]]
- [[gen-ai-playground]]
- [[playground-model-requirements]]
- [[troubleshooting-the-genai-playground]]
