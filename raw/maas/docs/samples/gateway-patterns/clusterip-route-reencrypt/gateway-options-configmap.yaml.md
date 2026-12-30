---
source: maas
kind: repo
product: ODH Models-as-a-Service
repo: "https://github.com/opendatahub-io/models-as-a-service"
ref: main
commit: 07a5185
title: gateway-options-configmap.yaml
url: "https://github.com/opendatahub-io/models-as-a-service/blob/main/docs/samples/gateway-patterns/clusterip-route-reencrypt/gateway-options-configmap.yaml"
path: docs/samples/gateway-patterns/clusterip-route-reencrypt/gateway-options-configmap.yaml
tokens: 162
---

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: gw-options
  namespace: openshift-ingress
data:
  # See https://istio.io/latest/docs/tasks/traffic-management/ingress/gateway-api/
  service: |
    metadata:
      annotations:
        # OpenShift service-ca-operator auto-provisions a TLS certificate into this Secret.
        # The Secret name here MUST match the certificateRefs in the Gateway listener.
        service.beta.openshift.io/serving-cert-secret-name: "maas-gw-service-tls"
    spec:
      # ClusterIP avoids provisioning an external LoadBalancer; the OpenShift Route
      # handles external ingress instead.
      type: ClusterIP
```
