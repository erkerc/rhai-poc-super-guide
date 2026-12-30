---
source: kuadrant-operator
kind: repo
product: Kuadrant operator
repo: "https://github.com/Kuadrant/kuadrant-operator"
ref: main
commit: b150b26
title: ratelimitpolicy_gateway.yaml
url: "https://github.com/Kuadrant/kuadrant-operator/blob/main/examples/toystore/ratelimitpolicy_gateway.yaml"
path: examples/toystore/ratelimitpolicy_gateway.yaml
tokens: 124
---

```yaml
apiVersion: kuadrant.io/v1
kind: RateLimitPolicy
metadata:
  name: toystore-gw
  namespace: gateway-system
spec:
  targetRef:
    group: gateway.networking.k8s.io
    kind: Gateway
    name: kuadrant-ingressgateway
  limits:
    "expensive-operation":
      rates:
      - limit: 2
        window: 30s
      when:
      - predicate: "request.method == 'POST'"

    "limit-per-ip":
      rates:
      - limit: 5
        window: 30s
      when:
      - predicate: "source.id == source.address"
```
