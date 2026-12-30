---
source: kuadrant-operator
kind: repo
product: Kuadrant operator
repo: "https://github.com/Kuadrant/kuadrant-operator"
ref: main
commit: b150b26
title: tokenratelimitpolicy_httproute.yaml
url: "https://github.com/Kuadrant/kuadrant-operator/blob/main/examples/toystore/tokenratelimitpolicy_httproute.yaml"
path: examples/toystore/tokenratelimitpolicy_httproute.yaml
tokens: 108
---

```yaml
apiVersion: kuadrant.io/v1alpha1
kind: TokenRateLimitPolicy
metadata:
  name: token-limit-free
spec:
  targetRef:
    group: gateway.networking.k8s.io
    kind: HTTPRoute
    name: toystore
  limits:
    free:
      rates:
      - limit: 20000
        window: 1d
      when:
      - predicate: 'request.auth.claims["kuadrant.io/groups"].split(",").exists(g, g == "free")'
      counters:
      - expression: auth.identity.userid
```
