---
source: maas
kind: repo
product: ODH Models-as-a-Service
repo: "https://github.com/opendatahub-io/models-as-a-service"
ref: main
commit: 07a5185
title: maas-subscription.yaml
url: "https://github.com/opendatahub-io/models-as-a-service/blob/main/docs/samples/maas-system/free/maas/maas-subscription.yaml"
path: docs/samples/maas-system/free/maas/maas-subscription.yaml
tokens: 134
---

```yaml
apiVersion: maas.opendatahub.io/v1alpha1
kind: MaaSSubscription
metadata:
  name: simulator-subscription
  namespace: models-as-a-service
  annotations:
    openshift.io/display-name: "Simulator Subscription (Free)"
    openshift.io/description: "Free-tier subscription with 100 tokens/min rate limit"
spec:
  owner:
    groups:
      - name: system:authenticated
    users: []
  modelRefs:
    - name: facebook-opt-125m-simulated
      namespace: llm
      tokenRateLimits:
        - limit: 100
          window: 1m
  priority: 10
```
