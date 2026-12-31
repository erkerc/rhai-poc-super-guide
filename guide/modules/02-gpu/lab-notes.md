## Check the GPU and storage {#cluster-execution}

Do module 00 first. Run the commands from the `guide` folder. This example uses one NVIDIA L40S, the `llm` project and a CephFS storage class.

~~~bash
oc get namespace llm
oc get nodes -L node.kubernetes.io/instance-type
oc get storageclass ocs-storagecluster-cephfs
~~~

## Download the model {#step4}

Skip this step if the model is already on the volume. The Job downloads Qwen and its small draft model. It took about three minutes here.

~~~bash
oc apply -f manifests/qwen38-hardware-profile.yaml
oc apply -f manifests/qwen38-cache.yaml
oc apply -f manifests/qwen38-download.yaml

oc -n llm wait job/download-qwen38-27b-int4 \
  --for=condition=Complete --timeout=60m
~~~

## Serve Qwen {#step3}

The service uses the gateway from module 01. It stays not ready until that gateway exists, but the model already loads. Look at the changes first. A diff ends with code 1 when it finds changes.

~~~bash
oc diff -f manifests/qwen38-single-gpu.yaml
~~~

~~~bash
oc apply -f manifests/qwen38-single-gpu.yaml
oc -n llm wait llminferenceservice/qwen3-8-27b-int4 \
  --for=condition=Ready --timeout=20m
~~~

~~~manifest
qwen38-single-gpu.yaml
~~~

## Publish Qwen through MaaS {#step7}

Give the model a subscription and an access policy. Without them, MaaS answers every request with an error.

~~~bash
oc apply -f manifests/qwen38-maas.yaml
oc -n llm wait maasmodelref/qwen3-8-27b-int4 \
  --for=jsonpath='{.status.phase}'=Ready --timeout=10m
~~~

~~~manifest
qwen38-maas.yaml
~~~

Then create an API key and send a request, as in [module 01](../maas-guide/maas-poc-runbook.html). Clients must use the full model name, `publishers/llm/models/RedHatAI/Qwen3.8-27B-INT4`. The short names return an empty 404. `GET /v1/models` with your key shows the name.

## Good to know {#highlights}

- Use `qwen3_xml` as the tool-call parser and `qwen3` as the reasoning parser.
- Prefix caching is off on purpose. With caching and the draft model, a repeated prompt of more than about 8,000 tokens came back broken. Agents repeat their prompt in every step, so they hit this first. Send a long prompt twice after each change of the vLLM options. The [wiki page](../../../wiki/pages/prefix-caching-with-hybrid-models.md) compares both options.
- The draft model is optional. Without it, remove the three `--speculative-config` options, the volume and the volume mount.
- `rolloutStrategy` stops the old pod before the new one starts. With one GPU, Qwen is offline during a change.
- With a second L40S, `oc apply -f manifests/qwen38-ha.yaml` changes the same service to two replicas behind the llm-d scheduler. It uses prefix caching instead of the draft model.
