---
type: procedure
products: [rhoai, ocp, rhcl]
versions: [rhoai-3.5, ocp-4.19]
sources:
  - raw/rhoai/3.5/installing-and-uninstalling-openshift-ai-self-managed-in-a-d.md#L225-269
  - raw/rhoai/3.5/installing-and-uninstalling-openshift-ai-self-managed-in-a-d.md#L688-834
  - raw/maas/docs/content/install/maas-setup.md#L86-129
  - raw/maas/docs/samples/gateway-patterns/clusterip-route-reencrypt/openshift-route.yaml.md#L30-46
  - raw/maas/docs/content/install/platform-setup.md#L243-252
  - raw/maas/docs/content/advanced-administration/external-oidc.md#L160-165
verified: 2026-08-26
confidence: inferred
---

# MaaS on disconnected clusters and behind an enterprise proxy

What changes when the cluster cannot reach the internet, or can only reach it
through a proxy that re-signs TLS. Nothing here changes the shape of the MaaS
install in [[enabling-maas-on-rhoai]]; it changes about a dozen values.

`confidence: inferred` on this page: the individual mechanisms are documented
(image mirroring, trusted CA bundles, the ClusterIP gateway pattern), but the
combination as a MaaS install path is assembled here rather than described in one
place upstream. Verify against your own cluster before relying on it.

## The four things that differ

### 1. Operator catalogs

Every `Subscription` in template `01-operators-template.yaml` takes its
`source` and `sourceNamespace` from parameters. Point them at your mirrored
catalog. See [[mirroring-images-for-disconnected-install]] for building it.

```bash
-p CATALOG_SOURCE=cs-redhat-operator-index \
-p RHCL_CATALOG_SOURCE=cs-redhat-operator-index \
-p PLATFORM_CATALOG_SOURCE=cs-redhat-operator-index
```

Set `INSTALL_PLAN_APPROVAL=Manual` if change control requires approving each
InstallPlan. Note the interaction with the OSSM conflict described in
[[gatewayclass-stuck-waiting-for-controller]]: any operator installed into
`openshift-operators` can pull an OSSM upgrade into its InstallPlan, so manual
approval is a feature here, not friction.
(raw/maas/docs/content/install/platform-setup.md#L243-252)

### 2. Images

Three images are pulled by the MaaS templates and each is a parameter:

| Parameter | Template | Default |
|---|---|---|
| `POSTGRES_IMAGE` | 02 | `registry.redhat.io/rhel9/postgresql-16:latest` |
| `SIMULATOR_IMAGE` | 10 | `ghcr.io/llm-d/llm-d-inference-sim:v0.8.2` |
| `IMAGE` | 11 | `quay.io/modh/vllm:rhoai-3.5-cuda` |

`ghcr.io` is the one people forget. It is not on the Red Hat mirror list, so it
must be mirrored deliberately — and the simulator is what makes the fast
verification path in step 9 possible, so it is worth mirroring rather than
skipping.

The bundled PostgreSQL is a plain StatefulSet with no operator dependency
specifically so that mirroring one image is the whole of its supply chain.

### 3. Model weights

`hf://` does not work without egress. Three alternatives, in rough order of
preference:

- `oci://<mirror>/<repo>:<tag>` — the model packaged as an OCI modelcar, mirrored
  like any other image. Same tooling, same signing story as the rest of the
  cluster.
- `pvc://<claim>/<path>` — weights loaded onto a PVC out of band.
- `HF_ENDPOINT` pointed at an internal HuggingFace mirror, keeping `hf://` URIs.

All three are `MODEL_URI` / `HF_ENDPOINT` parameters on template 12.

### 4. Ingress

Use the ClusterIP + Route pattern, template
`04-gateway-clusterip-route-template.yaml`. A disconnected or bare-metal cluster
usually has no cloud LoadBalancer to provision.
(raw/maas/docs/content/install/maas-setup.md#L86-99)

`SERVICE_CA_BUNDLE` is **required** here, not optional. The OpenShift Router on
such clusters does not implicitly trust service-ca, and without the bundle in the
Route's `destinationCACertificate` the re-encrypt handshake fails with an error
that reads as a Gateway certificate problem.
(raw/maas/docs/samples/gateway-patterns/clusterip-route-reencrypt/openshift-route.yaml.md#L30-46)

```bash
oc get cm signing-cabundle -n openshift-service-ca \
  -o jsonpath='{.data.ca-bundle\.crt}' > /tmp/service-ca.crt
oc process -f manifests/templates/04-gateway-clusterip-route-template.yaml \
  -p GATEWAY_HOST=maas.apps.mycluster.example.com \
  -p SERVICE_CA_BUNDLE="$(cat /tmp/service-ca.crt)" | oc apply -f -
```

## Enterprise proxy

### Where the CA bundle goes

Two places, and both are needed.

`openshift-config` ConfigMap referenced by the cluster `Proxy` — template
`00-prereq-cluster-config-template.yaml`, parameter `TRUSTED_CA_BUNDLE`.

`DSCInitialization.spec.trustedCABundle.customCABundle` — template 06, same
parameter. This is what gets the certificate into OpenShift AI's own workloads;
the cluster proxy trust bundle does not reach them on its own.
(raw/rhoai/3.5/installing-and-uninstalling-openshift-ai-self-managed-in-a-d.md#L748-834)

See [[how-rhoai-handles-certificates]] and
[[adding-certificates-to-custom-ca-bundle]] for the mechanics.

### Where the proxy variables go

Template 01 injects `HTTP_PROXY`, `HTTPS_PROXY` and `NO_PROXY` into the RHCL
operator Subscription's `spec.config.env`. Template 11 injects them into the
model container.

**Keep `NO_PROXY` covering `.cluster.local`, `.svc` and the service CIDR.** This
is the failure worth pre-empting: proxying in-cluster traffic breaks Authorino's
callback to `maas-api`, and the resulting `AUTH_FAILURE` looks exactly like a
policy misconfiguration. You will spend an afternoon on AuthPolicies before
suspecting the proxy.

The default in `params.example.env`:

```
NO_PROXY=.cluster.local,.svc,10.0.0.0/8,172.30.0.0/16
```

Adjust the CIDRs to your cluster's pod and service networks.

### What actually needs egress

Scope: the following list covers locally hosted models. External models require
outbound inference connectivity as well; the RHOAI 3.5 external-routing procedure
creates provider networking resources and requires a real provider inference test.
See [[azure-openai-maas-http-proxy]] for the forward-proxy documentation gap.
(raw/rhoai/3.5/govern-llm-access-with-models-as-a-service.md#L2245-2263)

Very little at runtime, which is the good news:

- **Authorino → the OIDC issuer's JWKS endpoint**, but only if you configured
  external OIDC. That host must be reachable and outside `NO_PROXY`.
  (raw/maas/docs/content/advanced-administration/external-oidc.md#L160-165)
- **The model pod → model weights**, at first start, and only for `hf://`.
- Nothing else. The gateway, Authorino, Limitador, `maas-api` and PostgreSQL all
  talk to each other over the pod network.

## Secrets

No secret is hardcoded in any template. `PG_PASSWORD` and `PG_ADMIN_PASSWORD`
generate a random 24-character value when left empty; `HF_TOKEN`,
`TRUSTED_CA_BUNDLE` and the OIDC parameters default to empty.

Pass them via `--param-file` rather than `-p`. `-p` puts the value in the process
list and in your shell history; a param file does not, and it is the same file
`apply-all.sh` uses.

## Verification

The verification sequence in [[enabling-maas-on-rhoai]] is unchanged and is the
right test — it exercises the gateway, auth, the database and rate limiting
without needing egress. If the simulator model was mirrored, the whole path can
be verified before any real model or GPU is involved.

## See also

- [[enabling-maas-on-rhoai]]
- [[mirroring-images-for-disconnected-install]]
- [[maas-gateway-patterns]]
- [[how-rhoai-handles-certificates]]
- [[maas-external-oidc]]
