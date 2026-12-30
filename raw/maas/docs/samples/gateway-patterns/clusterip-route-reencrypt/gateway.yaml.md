---
source: maas
kind: repo
product: ODH Models-as-a-Service
repo: "https://github.com/opendatahub-io/models-as-a-service"
ref: main
commit: 07a5185
title: gateway.yaml
url: "https://github.com/opendatahub-io/models-as-a-service/blob/main/docs/samples/gateway-patterns/clusterip-route-reencrypt/gateway.yaml"
path: docs/samples/gateway-patterns/clusterip-route-reencrypt/gateway.yaml
tokens: 249
---

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: maas-default-gateway
  namespace: openshift-ingress
  labels:
    kuadrant.io/gateway: "true"
    app.kubernetes.io/name: maas-gateway
  annotations:
    opendatahub.io/managed: "false"
    security.opendatahub.io/authorino-tls-bootstrap: "true"
spec:
  gatewayClassName: openshift-default
  infrastructure:
    parametersRef:
      group: ""
      kind: ConfigMap
      name: gw-options
  listeners:
    - name: https
      port: 443
      protocol: HTTPS
      allowedRoutes:
        namespaces:
          from: Selector
          selector:
            matchLabels:
              maas.opendatahub.io/gateway-access: "true"
      tls:
        certificateRefs:
          - group: ""
            kind: Secret
            # Must match the serving-cert-secret-name in gw-options ConfigMap.
            # service-ca-operator populates this Secret automatically.
            name: maas-gw-service-tls
        mode: Terminate
```
