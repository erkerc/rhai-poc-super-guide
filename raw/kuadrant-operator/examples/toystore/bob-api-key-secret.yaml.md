---
source: kuadrant-operator
kind: repo
product: Kuadrant operator
repo: "https://github.com/Kuadrant/kuadrant-operator"
ref: main
commit: b150b26
title: bob-api-key-secret.yaml
url: "https://github.com/Kuadrant/kuadrant-operator/blob/main/examples/toystore/bob-api-key-secret.yaml"
path: examples/toystore/bob-api-key-secret.yaml
tokens: 69
---

```yaml
---
apiVersion: v1
kind: Secret
metadata:
  annotations:
    secret.kuadrant.io/user-id: bob
  creationTimestamp: null
  labels:
    app: toystore
    authorino.kuadrant.io/managed-by: authorino
  name: toystore-bob-apikey
stringData:
  api_key: BOBKEYFORDEMO
type: Opaque
```
