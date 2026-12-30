---
type: procedure
products: [rhoai, odh, rhcl, ocp]
versions: [rhoai-3.5, ocp-4.19, maas-0.1.0]
sources:
  - raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L99-308
  - raw/rhoai/3.5/installing-and-uninstalling-openshift-ai-self-managed.md#L371-380
  - raw/maas/docs/content/install/maas-setup.md#L14-366
  - raw/maas/docs/content/install/prerequisites.md#L14-84
  - raw/maas/docs/content/install/platform-setup.md#L212-260
  - raw/maas/docs/content/observability/setup.md#L16-38
verified: 2026-08-26
confidence: inferred
---

# Enabling MaaS on an OpenShift AI cluster that is already running

[[enabling-maas-on-rhoai]] assumes a bare cluster. This page is the case that
actually happens: RHOAI has been in production for months, people are using
workbenches and pipelines on it, and you need to add MaaS without disturbing any
of that.

The steps are the same. What changes is that three objects — the
`DataScienceCluster`, the `DSCInitialization` and the `OdhDashboardConfig` —
already exist and carry settings nobody in this repo put there. Creating them is
no longer the operation. Patching them is.

`confidence: inferred`. The individual mechanisms are documented; the brownfield
sequencing and the field-ownership reasoning below are assembled here rather than
described upstream. Run `preflight.sh` and a `--dry-run` before trusting it.

## The one thing that can go badly wrong

An `oc apply -f` of a `DataScienceCluster` that lists four components, onto a
cluster whose DSC lists fourteen, is a request to remove ten of them. On a live
cluster that means tearing down running workbenches, pipeline controllers and
model servers.

Client-side apply computes a three-way merge against the
`kubectl.kubernetes.io/last-applied-configuration` annotation. Fields present in
the last-applied configuration but absent from the new one are deleted. A DSC
created through the OpenShift console has no such annotation, so the first apply
is additive and the *second* one is destructive — which is the worst possible
failure mode, because the first one looks fine.

**Server-side apply is the fix, and it is not optional here.** With
`--server-side --field-manager=maas-templates`, the API server records that this
manager owns exactly the leaf fields in the submitted object. Fields owned by
other managers are untouched. Removing a field from the template later removes
only that field, and only because this manager had owned it.

```bash
oc apply -f - --server-side --force-conflicts --field-manager=maas-templates
```

`--force-conflicts` is required rather than merely convenient. An object created
before anyone used server-side apply has its fields attributed to the synthetic
`before-first-apply` manager, and claiming them is reported as a conflict. The
flag says "yes, take ownership of these specific fields" — it does not mean
"overwrite the object".

Templates 06, 07, 08 and 09 are therefore written as **partial objects**: they
contain only the fields MaaS needs, and they are meaningless applied any other
way.

## Step 1 — Survey before you touch anything

```bash
./manifests/scripts/preflight.sh manifests/scripts/params.env
```

Read-only. It reports the real names of the DSC and DSCI, the current state of
every component, which MaaS field the installed CRD actually accepts, whether
RHCL is present and at what version, whether User Workload Monitoring is on, and
whether anything present will fight the install.

It exits non-zero on a blocking finding. The blockers it looks for:

| Finding | Why it blocks |
|---|---|
| OpenShift below 4.19.9 | documented floor for MaaS (raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L99-110) |
| No RHCL/Kuadrant operator | MaaS cannot enforce auth or rate limits at all |
| **RHCL exactly 1.4.0** | silently bypasses gateway authentication — see below |
| A Service Mesh subscription | breaks the GatewayClass on OCP 4.19–4.21.21 — [[gatewayclass-stuck-waiting-for-controller]] |
| `noProxy` missing `.svc` | Authorino's callback to `maas-api` gets proxied and fails |
| DSC CRD exposes neither MaaS field | the operator predates MaaS |
| UWM disabled | MaaS reports `Degraded` |
| `APP_NAMESPACE` disagreeing with the DSCI | secrets would land where `maas-api` does not read them |

The RHCL 1.4.0 check deserves singling out. On that exact version management
endpoints return `AUTH_FAILURE` while inference endpoints work — and work
*unauthenticated*. The visible symptom is far less serious than the invisible
one. Upgrade to 1.4.1 or later before anything else.
(raw/maas/docs/content/install/prerequisites.md#L22-40)

## Step 2 — Discover the real names

They are usually `default-dsc` and `default-dsci`. Usually is not always,
particularly on clusters built by someone else's GitOps.

```bash
oc get datasciencecluster -o name
oc get dscinitialization -o name
oc get dscinitialization <name> -o jsonpath='{.spec.applicationsNamespace}'
```

`patch-existing.sh` discovers all three and passes them in as parameters. Leave
`DSC_NAME` and `DSCI_NAME` empty in `params.env` unless you have more than one
and need to pin a specific object.

The applications namespace is the one that matters most. Everything that follows
— the database Secret, the dashboard config, the `maas-api` deployment — is
scoped to it, and the script refuses to run if `params.env` disagrees with the
cluster rather than quietly writing to the wrong place.

## Step 3 — Read the diff

```bash
./manifests/scripts/patch-existing.sh manifests/scripts/params.env --dry-run
```

For each patched object this prints the rendered partial and an `oc diff
--server-side` against the live object. That diff is the real deliverable of this
page: it is the difference between "I think this is additive" and knowing it.

Read the DSC diff especially. It should show additions under `components` and
nothing under any component you did not name.

## Step 4 — Apply

```bash
./manifests/scripts/patch-existing.sh manifests/scripts/params.env
```

Operators are skipped by default, because RHOAI is already installed. Pass
`--with-operators` when preflight said RHCL, cert-manager or LWS are missing —
that runs template 01, which installs them without touching the RHOAI operator's
own subscription.

## What the script does differently from the greenfield path

**Operators (01)** — skipped unless asked.

**Gateway (04/05)** — skipped if a Gateway of that name already exists. An
existing gateway may be carrying live traffic and is not ours to redefine. The
script instead verifies the two annotations MaaS depends on and adds them if
absent:

- `opendatahub.io/managed: "false"` — without it the ODH model controller
  overwrites MaaS-managed auth policies, intermittently
- `security.opendatahub.io/authorino-tls-bootstrap: "true"` — without it the
  MaaS controller never emits the EnvoyFilter that puts TLS on the
  Envoy-to-Authorino hop

(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L138-159)

A cluster that already runs llm-d usually has a Gateway called
`openshift-ai-inference`. That is a *different* gateway from
`maas-default-gateway`; MaaS needs its own, and models are attached to it by
adding a second entry to `spec.router.gateway.refs` rather than by replacing the
first.
(raw/maas/docs/content/install/model-setup.md#L188-224)

**DSCI (06)** — server-side apply of two field trees only: `monitoring` and
`trustedCABundle`.

**DSC (07/08)** — server-side apply of four components only.

**Dashboard (09)** — server-side apply of six `dashboardConfig` keys only.

## The trusted CA bundle is the one field that does not merge

`spec.trustedCABundle.customCABundle` is a single PEM string. Server-side apply
protects *fields*, not the contents of a field. Setting it replaces whatever is
there.

On a cluster behind an enterprise proxy, that field is often already populated —
and the certificates in it are what let workbenches reach an internal registry
and pipelines reach internal S3. Replacing it breaks those, some minutes later,
in a way nobody will connect to a MaaS install.

Read it first and paste the combined bundle:

```bash
oc get dscinitialization <name> \
  -o jsonpath='{.spec.trustedCABundle.customCABundle}' > /tmp/existing-ca.pem
cat /tmp/existing-ca.pem /tmp/new-ca.pem > /tmp/combined-ca.pem
```

`preflight.sh` warns when that field is already populated and counts the
certificates in it.

See [[how-rhoai-handles-certificates]] and
[[adding-certificates-to-custom-ca-bundle]].

## Components you may have to turn on, and what that costs

MaaS itself needs `kserve` Managed on the RHOAI path. The UI needs more, and each
is a real deployment on a cluster that is already running something.

| Component | Needed for | If it is currently Removed |
|---|---|---|
| `kserve` | MaaS on the RHOAI path | mandatory; nothing works without it |
| `ogx` | the `genAiStudio` dashboard flag | new deployments; the flag shows a broken tab without it |
| `dashboard` | all MaaS UI | almost certainly already Managed |
| `llamastackoperator` | GenAI Studio on ODH | new operator deployment |
| `wva` | the load-aware demo only | leave Removed unless you want it |

(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L228-248)

Turning a component from `Removed` to `Managed` makes the operator install it.
That is a rollout on a live cluster and belongs in a change window, not in the
same five minutes as everything else. `preflight.sh` lists current states so you
can decide which of these is a separate conversation.

## Rollback

```bash
oc patch datasciencecluster <name> --type=merge \
  -p '{"spec":{"components":{"kserve":{"modelsAsService":{"managementState":"Removed"}}}}}'
```

A merge patch, not an apply, because you are changing one field back and want
nothing else considered. This stops the operator reconciling MaaS workloads. It
does not remove the Gateway, the database, or the MaaS custom resources — those
are yours.

Components you turned on for MaaS stay on until you turn them off. Do that
deliberately and separately; `ogx` going back to `Removed` also removes the Gen AI
playground from everyone who has started using it.

**Do not delete `AITenant/models-as-a-service`** as a way to reset. The controller
bootstraps the default AITenant once per `Config/default` lifecycle and does not
recreate it, so MaaS UI and API workflows stop working until the state is
restored by hand.
(raw/maas/docs/content/install/maas-setup.md#L349-361)

## Verification

Unchanged from the greenfield path:

```bash
./manifests/scripts/validate.sh manifests/scripts/params.env
```

Plus one check that only matters here — confirm nothing else changed:

```bash
oc get datasciencecluster <name> -o json \
  | jq '.spec.components | to_entries[] | "\(.key)=\(.value.managementState)"'
```

Compare against the `preflight.sh` output you took before starting. Anything that
moved and should not have, moved because of a client-side apply.

## See also

- [[enabling-maas-on-rhoai]] — the greenfield sequence and the verification detail
- [[datasciencecluster]] and [[dscinitialization]] — what the objects are
- [[gatewayclass-stuck-waiting-for-controller]]
- [[maas-api-401-and-crashloop-errors]]
- [[maas-disconnected-and-proxy-install]]
- [[maas-dashboard-features]]
