# My topic

## What you will build {#overview kicker="Overview" icon="ICO_STD_ARCHITECT" nav="Overview" num="–"}

One short paragraph. Say what works at the end and how long it takes.

<!-- variables -->

<!-- diagram: diagram.svg | What runs where | Select a box | One sentence that explains the picture. -->

> [!WARNING] Not run on a cluster yet
> Remove this note when `module.json` says `verified`.

## Do the first thing {#first step kicker="Prepare" icon="ICO_STD_CLI" nav="First step" num="1"}

1.  Say what the command does.

    ```bash title="check access"
    oc whoami --show-server
    curl -sI https://console-openshift-console.{{domain}} | head -1
    ```

2.  Say what the reader should see.

## Check the result {#verify step kicker="Verify" icon="ICO_STD_CHECKLIST" nav="Verify" num="2"}

| Check | Expected |
| --- | --- |
| `oc get nodes` | Every node is `Ready` |

<details><summary>Roll back</summary>

```bash
oc delete project my-topic
```

</details>

## Sources {#sources kicker="Evidence" icon="ICO_STD_QUESTION" nav="Sources" num="–"}

-   [OpenShift AI 3.6 documentation](https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6)
