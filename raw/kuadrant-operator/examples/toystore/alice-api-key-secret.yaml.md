---
source: kuadrant-operator
kind: repo
product: Kuadrant operator
repo: "https://github.com/Kuadrant/kuadrant-operator"
ref: main
commit: b150b26
title: alice-api-key-secret.yaml
url: "https://github.com/Kuadrant/kuadrant-operator/blob/main/examples/toystore/alice-api-key-secret.yaml"
path: examples/toystore/alice-api-key-secret.yaml
tokens: 70
---

```yaml
---
apiVersion: v1
kind: Secret
metadata:
  annotations:
    secret.kuadrant.io/user-id: alice
  creationTimestamp: null
  labels:
    app: toystore
    authorino.kuadrant.io/managed-by: authorino
  name: toystore-alice-apikey
stringData:
  api_key: ALICEKEYFORDEMO
type: Opaque
```
