# Packages

One Kustomize package per module of the guide. Apply them in this order: `00-base`, `01-maas`, `02-gpu`, `03-mcp`, `05-mlflow`, `06-evalhub`, `04-agents`, `07-workbenches`, `08-external-models`, `11-gateway-guardrails`.

```bash
DOMAIN=$(oc get ingress.config.openshift.io cluster -o jsonpath='{.spec.domain}')
oc kustomize 00-base | sed "s/REPLACE_CLUSTER_DOMAIN/$DOMAIN/g" | oc apply -f -
```

- All packages except `01-maas` are copies of `guide/manifests`. Edit the file there and run `make gitops`. `make check` fails if a copy differs.
- No password is in Git. These Secrets must exist: `postgres-creds` and `maas-db-config` before `01-maas`; `poc-registry-db-credentials`, `poc-ogx-db-credentials`, `poc-evalhub-db-credentials` and `poc-qwen-key` after `02-gpu`; `external-model-key` before `08-external-models`. Module G0 has the commands.
- `01-workaround-usage-dashboard` is **not officially supported**. It changes the queries of the Usage dashboards, and nothing includes it. It needs `oc apply --server-side --force-conflicts`. Read module 01 first.
- `11-workaround-external-models` is **not officially supported**. It is a lab workaround for 3.6.0, and nothing includes it. Read module 11 first.
- The guide has more than these packages: MCP guardrails, high availability, benchmarks and other model providers are optional and stay in the modules.
