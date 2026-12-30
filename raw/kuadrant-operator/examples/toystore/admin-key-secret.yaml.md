---
source: kuadrant-operator
kind: repo
product: Kuadrant operator
repo: "https://github.com/Kuadrant/kuadrant-operator"
ref: main
commit: b150b26
title: admin-key-secret.yaml
url: "https://github.com/Kuadrant/kuadrant-operator/blob/main/examples/toystore/admin-key-secret.yaml"
path: examples/toystore/admin-key-secret.yaml
tokens: 73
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
    admin: "yes"
    authorino.kuadrant.io/managed-by: authorino
  name: toystore-admin-apikey
stringData:
  api_key: IAMADMIN
type: Opaque
```
