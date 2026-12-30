---
type: procedure
products: [rhoai, odh]
versions: [rhoai-3.5, maas-0.1.0]
sources:
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L99-137
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L191-215
  - raw/maas/docs/content/install/maas-setup.md#L26-85
verified: 2026-08-26
confidence: documented
---

# PostgreSQL for MaaS

`maas-api` uses PostgreSQL as its persistence layer: hashed API key material,
subscription bindings, expiry dates and revocation state. OpenShift AI does not
ship a database — provisioning, backing up and patching it is yours.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L191-200)

PostgreSQL 14 or later, reachable from the cluster network.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L128-133)

## What breaks without it

`maas-api` blocks on connecting and running the schema migration at startup, and
crash-loops until it succeeds. The pod does not degrade gracefully or start in a
read-only mode. Create the Secret first.
(raw/maas/docs/content/install/maas-setup.md#L26-35)

## The Secret

One key, `DB_CONNECTION_URL`, in the applications namespace —
`redhat-ods-applications` for RHOAI, `opendatahub` for ODH.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L201-210)

```bash
oc create secret generic maas-db-config \
  -n redhat-ods-applications \
  --from-literal=DB_CONNECTION_URL='postgresql://USER:PASSWORD@HOST:5432/DATABASE?sslmode=require'
```

**Namespace caveat.** With infrastructure namespace separation enabled (the
default on newer MaaS), the Secret belongs in the *infrastructure* namespace —
`redhat-ai-gateway-infra` for RHOAI, `odh-ai-gateway-infra` for ODH — not the
controller namespace. The infrastructure namespace is the source of truth for
database credentials. Putting it in the wrong one produces exactly the same
crash-loop as not creating it at all.
(raw/maas/docs/content/install/maas-setup.md#L30-40)

If you create or change the Secret *after* MaaS is already Managed, restart to
pick it up:

```bash
oc rollout restart deployment/maas-api -n redhat-ods-applications
```

Not needed when the Secret exists first.
(raw/maas/docs/content/install/maas-setup.md#L70-80)

## In-cluster instance

Template `manifests/templates/02-postgresql-template.yaml` — a StatefulSet, a
headless Service, a PVC template, a credentials Secret and the `maas-db-config`
Secret. No operator dependency, which is what makes it work on a disconnected
cluster with a mirrored image.

```bash
oc process -f manifests/templates/02-postgresql-template.yaml \
  -p PG_NAMESPACE=redhat-ods-applications \
  -p PG_STORAGE_SIZE=20Gi \
  --ignore-unknown-parameters=true | oc apply -f -
oc rollout status statefulset/maas-postgresql -n redhat-ods-applications --timeout=300s
```

`PG_PASSWORD` and `PG_ADMIN_PASSWORD` generate a random 24-character value when
left empty, so no password is ever written into a manifest.

**On `sslmode`.** The template defaults to `sslmode=disable` for this bundled
instance, and that is deliberate rather than lazy: the image serves plaintext,
and `sslmode=require` against a server with no TLS fails to connect. The traffic
stays on the pod network between two pods in the same namespace. If your policy
requires TLS in transit there too, configure TLS on the server first and only
then change the parameter — the setting on the client side does not create
encryption, it only demands it.

## External instance

Template `03-external-database-template.yaml` creates only the Secret. This is
the production shape: HA, backups, failover and patching belong to whatever runs
your other databases, not to a single-replica StatefulSet next to the workload it
serves.

```bash
oc process -f manifests/templates/03-external-database-template.yaml \
  -p MAAS_SECRET_NAMESPACE=redhat-ods-applications \
  -p PG_HOST=pg.example.com -p PG_DATABASE=maasdb \
  -p PG_USER=maasadmin -p PG_PASSWORD='...' -p PG_SSLMODE=verify-full \
  | oc apply -f -
```

Use `verify-full` rather than `require` where the server certificate chains to a
CA the cluster trusts. `require` encrypts but does not verify the peer, which
means it does not protect against the attack encryption is usually there to stop.

## Verification

```bash
oc get secret maas-db-config -n redhat-ods-applications
oc rollout status deployment/maas-api -n redhat-ods-applications --timeout=120s
oc logs deploy/maas-api -n redhat-ods-applications --tail=40
```

A healthy start logs the migration completing. A connection error, an
authentication failure or an sslmode mismatch all appear here, and all of them
look identical from the outside — a `CrashLoopBackOff`.

## Backup

API keys are stored hashed, so a lost database does not leak keys. It does mean
every existing key stops validating and every user must mint a new one, and the
plaintext key is only ever returned at creation time — there is no recovery path
for a user who lost theirs.
(raw/maas/docs/content/install/validation.md#L60-70)

Treat the database as the authoritative record of who currently has access.

## See also

- [[maas-http-500-errors]]
- [[enabling-maas-on-rhoai]]
- [[maas-api-401-and-crashloop-errors]]
- [[models-as-a-service]]
