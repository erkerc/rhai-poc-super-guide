---
source: kuadrant-operator
kind: repo
product: Kuadrant operator
repo: "https://github.com/Kuadrant/kuadrant-operator"
ref: main
commit: b150b26
title: authpolicy.yaml
url: "https://github.com/Kuadrant/kuadrant-operator/blob/main/examples/toystore/authpolicy.yaml"
path: examples/toystore/authpolicy.yaml
tokens: 267
---

```yaml
---
apiVersion: kuadrant.io/v1
kind: AuthPolicy
metadata:
  name: toystore
spec:
  targetRef:
    group: gateway.networking.k8s.io
    kind: HTTPRoute
    name: toystore
  rules:
    authentication:
      "apikey":
        apiKey:
          selector:
            matchLabels:
              app: toystore
      credentials:
        authorizationHeader:
          prefix: APIKEY
    response:
      success:
        filters:
          "ext_auth_data":
            json:
              properties:
                "user-id":
                  selector: auth.identity.metadata.annotations.secret\.kuadrant\.io/user-id
---
apiVersion: kuadrant.io/v1
kind: AuthPolicy
metadata:
  name: toystore
  namespace: gateway-system
spec:
  targetRef:
    group: gateway.networking.k8s.io
    kind: Gateway
    name: kuadrant-ingressgateway
  rules:
    authentication:
      "apikey":
        apiKey:
          selector:
            matchLabels:
              app: toystore
              admin: "yes"
        credentials:
          authorizationHeader:
            prefix: APIKEY
```
