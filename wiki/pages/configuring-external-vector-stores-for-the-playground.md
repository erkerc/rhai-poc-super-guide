---
type: procedure
products: [rhoai]
versions: [rhoai-3.5]
sources:
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L674-712
  - raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L753-801
verified: 2026-08-30
confidence: documented
---

# Configuring external vector stores for the playground

Technology Preview. Administrator task. Makes existing vector databases
selectable in the playground's **Knowledge** tab, instead of users uploading
files into the per-playground pgvector instance. See
[[playground-knowledge-sources]] for whether you want this.

Supported: **PostgreSQL with pgvector, Qdrant, Milvus**.

## Preconditions

(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L674-712)

- OGX Operator installed and enabled — [[ogx-server]].
- One or more vector databases deployed **with data already ingested**. This
  path surfaces existing stores; it does not ingest anything.
- Connection details: hostname, port, credentials.
- The embedding model and embedding **dimension** used when the data was
  ingested. Get this right — a mismatch produces retrieval that runs and returns
  nonsense rather than an error.
- Permission to create ConfigMaps and Secrets in the project namespace.

## 1. Secret per database

OpenShift console → **Workloads → Secrets** → **Create → From YAML**:

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: my-vector-store-credentials
type: Opaque
stringData:
  password: <my_database_password>
```

Repeat for each database needing credentials. The name is referenced from
`secretRefs` below.

## 2. The gen-ai-aa-vector-stores ConfigMap

The name is fixed. **Workloads → ConfigMaps → Create ConfigMap**:

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: gen-ai-aa-vector-stores
data:
  config.yaml: |
    providers:
      vector_io:
        - provider_id: pgvector-prod
          provider_type: remote::pgvector
          config:
            host: <my_database_host>
            port: <my_database_port>
            db: <my_database_name>
            user: <my_database_user>
          custom_gen_ai:
            credentials:
              secretRefs:
                - name: my-vector-store-credentials
                  key: password
    registered_resources:
      vector_stores:
        - provider_id: pgvector-prod
          vector_store_id: vs_product-embeddings
          embedding_model: ibm-granite/granite-embedding-125m-english
          embedding_dimension: 768
          vector_store_name: "Product docs"
          metadata:
            description: "Ingested product documentation"
```

| Field | Notes |
|---|---|
| `provider_id` | your identifier, e.g. `pgvector-prod`, `qdrant-docs`. Ties the two lists together. |
| `provider_type` | `remote::pgvector`, `remote::qdrant` or `remote::milvus` |
| `db`, `user` | pgvector providers only |
| `secretRefs.name` | must match the Secret from step 1 |
| `vector_store_id` | identifier for the collection |
| `embedding_dimension` | **must match the dimension used at ingest** |
| `vector_store_name` | what users see in Gen AI Studio |

Adding a second store means entries in **both** lists — `providers.vector_io`
and `registered_resources.vector_stores` — sharing a `provider_id`. Adding to
only one is the usual mistake.

## 3. Feature flag

```bash
oc patch OdhDashboardConfig odh-dashboard-config -n redhat-ods-applications \
  --type=merge -p '{"spec":{"dashboardConfig":{"externalVectorStores":true}}}'
```

## Verification

**Gen AI studio → Playground** → **Knowledge** tab → enable the **RAG** toggle →
**Use an existing vector store**. Your stores appear in the list.

If the tab is still labelled **RAG** rather than **Knowledge**, the flag has not
taken effect.

## Alternative: point OGX at one PostgreSQL

A different shape of the same goal — instead of offering a picklist, make one
pgvector instance the default `vector_io` provider for the OGX server via
environment variables.
(raw/rhoai/3.5/experimenting-with-models-in-the-gen-ai-playground.md#L753-801)

| Variable | Default | Required | Meaning |
|---|---|---|---|
| `PGVECTOR_HOST` | none | yes | hostname or service name. **Setting this makes `remote::pgvector` the default `vector_io` provider.** |
| `PGVECTOR_PORT` | `5432` | no | port |
| `PGVECTOR_DB` | `vectordb` | no | database name |
| `PGVECTOR_USER` | `vectoruser` | no | user |
| `PGVECTOR_PASSWORD_SECRET_NAME` | none | conditional | Secret holding the password; required for password auth |
| `PGVECTOR_PASSWORD_SECRET_KEY` | `password` | no | key within that Secret |

`PGVECTOR_PASSWORD` is never set directly. RHOAI reads the secret name and key
and injects the value into the OGX pod as `PGVECTOR_PASSWORD` at runtime, where
the OGX server resolves it.

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: my-pgvector-credentials
type: Opaque
stringData:
  password: <your_postgresql_password>
```

At minimum set `PGVECTOR_HOST`; add `PGVECTOR_PASSWORD_SECRET_NAME` for
password-authenticated instances. For playground RAG on the auto-provisioned
instance RHOAI generates all of this into `genai-pgvector-credentials` and you
set none of it.

The full deployment procedure lives in *Deploy a PostgreSQL instance with
pgvector* in the *Configuring the Open Gen AI Experience Toolkit* guide, which is
not in `raw/` — the RHOAI 3.5 playground guide itself carries a `// TODO` where
that cross-reference should be.

## See also

- [[playground-knowledge-sources]]
- [[using-rag-in-the-playground]]
- [[ogx-server]]
- [[gen-ai-playground]]
