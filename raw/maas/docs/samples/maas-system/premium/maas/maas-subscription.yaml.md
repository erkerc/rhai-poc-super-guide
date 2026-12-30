---
source: maas
kind: repo
product: ODH Models-as-a-Service
repo: "https://github.com/opendatahub-io/models-as-a-service"
ref: main
commit: 07a5185
title: maas-subscription.yaml
url: "https://github.com/opendatahub-io/models-as-a-service/blob/main/docs/samples/maas-system/premium/maas/maas-subscription.yaml"
path: docs/samples/maas-system/premium/maas/maas-subscription.yaml
tokens: 137
---

```yaml
apiVersion: maas.opendatahub.io/v1alpha1
kind: MaaSSubscription
metadata:
  name: premium-simulator-subscription
  namespace: models-as-a-service
  annotations:
    openshift.io/display-name: "Premium Simulator Subscription"
    openshift.io/description: "Premium-tier subscription with 1000 tokens/min rate limit"
spec:
  owner:
    groups:
      - name: premium-user
    users: []
  modelRefs:
    - name: premium-simulated-simulated-premium
      namespace: llm
      tokenRateLimits:
        - limit: 1000
          window: 1m
  priority: 20
```
