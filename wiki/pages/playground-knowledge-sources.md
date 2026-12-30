---
type: concept
products: [rhoai]
versions: [rhoai-3.5]
sources:
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L586-638
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L713-752
verified: 2026-08-30
confidence: documented
---

# Choosing a knowledge source for playground RAG

Technology Preview.

Two ways to give the playground documents, and the choice is about who owns the
storage, not about retrieval quality.
(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L586-638)

| | File upload (default) | External vector store |
|---|---|---|
| Setup | none | administrator creates a ConfigMap and Secrets |
| Intended for | development and experimentation | production, shared workloads |
| Storage | per-playground, 5 GiB PVC | your database infrastructure |
| Sharing | one playground | many users and applications |
| Lifecycle | deleted with the playground | independent |

## The default

Creating a playground auto-provisions a pgvector-enabled PostgreSQL instance —
no database setup, embeddings on a persistent volume surviving pod restarts. The
resources it creates are listed in [[gen-ai-playground]].
(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L713-752)

The docs are unambiguous that this is **for development and experimentation
only**. The practical ceilings: 5 GiB, one playground, and everything vanishes
when the playground is deleted — PVC included, unrecoverable.

## When to move off it

Any one of these:
(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L586-638)

- More than 5 GiB of vectors.
- Several people or applications reading the same vector data.
- The data must outlive the playground.
- It has to sit inside your existing backup, replication and HA arrangements.

Supported external databases: **PostgreSQL with pgvector, Qdrant, Milvus**.
Validated versions and connectivity requirements are environment-specific —
the docs tell you to ask your administrator rather than publishing a matrix.

## A tab-name tell

If the tab reads **Knowledge**, external vector store support is enabled. If it
reads **RAG**, it is not. That is a faster check than reading the
`OdhDashboardConfig`.
(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L639-673)

## Third option, less visible

You can also point the OGX server at your own pgvector instance with environment
variables rather than going through the admin ConfigMap — useful when one
PostgreSQL should back everything rather than being offered as a picklist entry.
Covered in [[configuring-external-vector-stores-for-the-playground]].

## See also

- [[using-rag-in-the-playground]]
- [[configuring-external-vector-stores-for-the-playground]]
- [[gen-ai-playground]]
- [[ogx-server]]
