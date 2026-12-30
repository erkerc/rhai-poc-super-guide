---
type: error
products: [rhoai]
versions: [rhoai-3.5]
sources:
  - raw/rhoai/3.5/working-with-ogx.md#L147-160
  - raw/rhoai/3.5/working-with-ogx.md#L302-324
  - raw/rhoai/3.5/working-with-ogx.md#L325-363
  - raw/rhoai/3.5/working-with-ogx.md#L737-811
  - raw/rhoai/3.5/working-with-ogx.md#L812-875
  - raw/rhoai/3.5/working-with-ogx.md#L1892-1925
  - raw/rhoai/3.5/working-with-ogx.md#L2301-2371
  - raw/rhoai/3.5/working-with-ogx.md#L2372-2411
  - raw/rhoai/3.5/working-with-ogx.md#L2412-2460
  - raw/rhoai/3.5/building-rag-applications-with-ogx.md
verified: 2026-09-14
confidence: documented
---

# An OGXServer exists but is unhealthy, or its APIs fail

This page is for a server that **has been created**. If nothing appeared at
all after setting `ogx: Managed`, start at
[[ogx-does-not-start-after-enabling]] — the single most common case there is
that the DSC flag starts only the Operator, and an `OGXServer` CR is yours to
create.

The component itself is [[ogx-server]]; the playground that sits on top of it
is [[gen-ai-playground]].

## Read the CR before the pod

`OGXServer` reports both a phase and conditions, and they usually name the
stage that failed. Pod logs are step 3, not step 1.

```bash
oc get ogxserver -A
oc get ogxserver <name> -n <ns> -o jsonpath='{.status.phase}{"\n"}'
oc get ogxserver <name> -n <ns> -o jsonpath='{.status.conditions}' | jq
oc get pods -n <ns> | grep <name>
oc logs -n <ns> -l app=ogx --tail=100
```
(raw/rhoai/3.5/working-with-ogx.md#L147-160,
raw/rhoai/3.5/working-with-ogx.md#L1892-1925)

A healthy start ends with these four lines, and their absence is itself
diagnostic — the server exits before `Application startup complete` for every
configuration failure below:

```plaintext
INFO: Started server process
INFO: Waiting for application startup.
INFO: Application startup complete.
INFO: Uvicorn running on http://['::', '0.0.0.0']:8321
```
(raw/rhoai/3.5/working-with-ogx.md#L1892-1925)

Readiness can also be waited on directly:

```bash
oc wait --for=jsonpath='{.status.phase}'=Ready ogxserver/<name> -n <ns> --timeout=300s
```

---

## The pod restarts, or never reaches startup

### A referenced Secret is invisible to the operator

Every secret referenced by `SecretKeyRef` in the CR must be in the **same
namespace** as the `OGXServer` **and** carry the label `ogx.io/watch: "true"`.
Without the label the operator does not cache it; secrets without the label
are read through a non-cached client with eventual consistency, which makes
the failure intermittent rather than clean.

A missing label presents as a missing credential — the wrong thing to go
looking for.

```bash
oc get secret <name> -n <ns> --show-labels
oc label secret <name> -n <ns> ogx.io/watch=true
```
(raw/rhoai/3.5/working-with-ogx.md#L737-811)

The same label applies to the CA bundle ConfigMap: a PEM `ConfigMap` for
server trust must be in the OGXServer's namespace with `ogx.io/watch: "true"`.
(raw/rhoai/3.5/working-with-ogx.md#L325-363). Field-level rules, limits and
validation failure conditions are in OGX server CA bundle configuration reference;
the wiring procedure is [[configuring-ca-bundle-for-ogx-server]].

### PostgreSQL is unreachable, or the user cannot create the database

You provision and manage PostgreSQL — in-cluster or external — and it must be
version 14 or later and reachable from the cluster network. OGX creates the
metadata database named by `POSTGRES_DB` **only if the PostgreSQL user has
sufficient privileges**; an under-privileged user gives a server that starts
and then fails on first write rather than a clean connection error.

Check the five variables the CR actually passes, then prove the path from
inside the namespace:

```bash
oc get ogxserver <name> -n <ns> -o jsonpath='{.spec.workload.overrides.env}' | jq
# POSTGRES_HOST, POSTGRES_PORT, POSTGRES_DB, POSTGRES_USER, POSTGRES_PASSWORD(secretKeyRef)

oc run pgcheck --rm -it --restart=Never -n <ns> --image=registry.redhat.io/rhel9/postgresql-16 -- \
  psql "host=<postgres-host> port=<port> user=<user> dbname=postgres" -c '\l'
```
(raw/rhoai/3.5/working-with-ogx.md#L1892-1925)

### TLS refuses the start

TLS is required by default: without `tls_certfile` and `tls_keyfile`, or
`--insecure`, the server exits with
`TLS required: set tls_certfile/tls_keyfile in server config or pass --insecure to disable`.
Only FIPS 140-3 approved cipher suites are permitted when TLS is on, and a
non-approved cipher is a hard error; TLS 1.0 and 1.1 are unsupported.
(raw/rhoai/3.5/working-with-ogx.md#L302-324). Covered in full as cause 3 of
[[ogx-does-not-start-after-enabling]].

---

## The server is Ready but a call fails

### Vector operations fail, or RAG returns nothing

**The pgvector provider is not enabled automatically.** It is enabled when
`ENABLE_PGVECTOR` is set, and `PGVECTOR_HOST` at minimum must be supplied —
setting `PGVECTOR_HOST` is what makes `remote::pgvector` the default
`vector_io` provider. Supplying the Secret alone does nothing.
(raw/rhoai/3.5/working-with-ogx.md#L2301-2371,
raw/rhoai/3.5/working-with-ogx.md#L2412-2460)

`PGVECTOR_PASSWORD` is never set directly. OpenShift AI reads
`PGVECTOR_PASSWORD_SECRET_NAME` and `PGVECTOR_PASSWORD_SECRET_KEY` (default
key: `password`), locates the Secret, and injects the value into the pod at
runtime. A password set as a literal env var is therefore ignored.

```bash
oc get ogxserver <name> -n <ns> -o jsonpath='{.spec.workload.overrides.env}' | jq \
  '[.[] | select(.name|startswith("PGVECTOR") or .=="ENABLE_PGVECTOR")]'
```

Choosing between the auto-provisioned store and your own instance is
[[playground-knowledge-sources]]; the external-store wiring is
[[configuring-external-vector-stores-for-the-playground]].

### The playground's own pgvector resources were changed or deleted

A playground auto-provisions a pgvector PostgreSQL instance under the
`genai-pgvector-` prefix with the label `gen-ai.opendatahub.io/pgvector`:

| Kind | Name |
|---|---|
| Secret | `genai-pgvector-credentials` |
| ConfigMap | `genai-pgvector-init` |
| PersistentVolumeClaim | `genai-pgvector-storage` (5 GiB) |
| Deployment | `genai-pgvector` (PostgreSQL 16 + pgvector) |
| Service | `genai-pgvector` (5432) |
| NetworkPolicy | `genai-pgvector` (same-namespace traffic only) |

These are managed by the Gen AI Studio service, **not by an operator**. That
is the trap: nothing reconciles them back. If one is manually deleted or
modified, the documented recovery is to **delete and recreate the playground**.
Changing the playground's model preserves the instance and its embeddings;
deleting the playground removes all of them.

This store is Technology Preview and intended for development only — use your
own PostgreSQL for production.
(raw/rhoai/3.5/working-with-ogx.md#L2372-2411)

```bash
oc get all,secret,cm,pvc,networkpolicy -n <project> -l gen-ai.opendatahub.io/pgvector
```

### A call to another in-cluster service is refused

OGX ships default `NetworkPolicy` rules; traffic outside them needs an
explicit custom rule. A newly added vector database, guardrails service or
model endpoint in another namespace is denied by default rather than timing
out ambiguously.
(raw/rhoai/3.5/working-with-ogx.md#L812-875)

### Requests are rejected as unauthenticated or unauthorized

OGX supports direct token validation and gateway-delegated authentication, and
route-level plus resource-level ABAC on top. Two rules decide most cases:
access rules are evaluated **in declaration order with first-match priority
and a default deny**, and `UpstreamHeaderAuthProvider` trusts headers only
from a trusted upstream — using it behind anything else makes identity
spoofable, so the operator's trust model is the thing to check, not the
policy text.
(raw/rhoai/3.5/working-with-ogx.md#L737-811, and the authorization guidelines
at raw/rhoai/3.5/working-with-ogx.md#L550-736)

---

## After a Llama Stack migration

OGX is the rename of Llama Stack, and the objects do not convert themselves.
`LlamaStackDistribution` CRs never become `OGXServer` CRs; the watch label
changed from `llamastack.io/watch` to `ogx.io/watch`
(raw/rhoai/3.5/working-with-ogx.md#L45), which turns every previously working
Secret into an invisible one. Adopt storage and networking from the old object
with the `ogx.io/adopt-storage` and `ogx.io/adopt-networking` annotations
rather than deleting first. Full sequence: cause 2 of
[[ogx-does-not-start-after-enabling]].

## See also

- [[ogx-server]] — the CR and its fields
- [[ogx-does-not-start-after-enabling]] — nothing appeared at all
- OGX server CA bundle configuration reference, [[configuring-ca-bundle-for-ogx-server]]
- [[gen-ai-playground]], [[troubleshooting-the-genai-playground]]
- [[playground-knowledge-sources]], [[configuring-external-vector-stores-for-the-playground]]
- [[rhoai-dashboard-feature-missing]] — `genAiStudio` needs `ogx: Managed`
