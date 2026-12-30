---
source_url: https://docs.redhat.com/en/documentation/red_hat_openshift_ai/3.6/configure-assembly_prerequisites_mass
version: 3.6
fetched_date: 2026-12-21
---

Configure MaaS for deployment
=============================



Configure MaaS for deployment
=============================

When you set up governed model access, you can configure Models-as-a-Service (MaaS) with PostgreSQL and TLS. Governed model access provides a secure, multi-tenant model access layer.

Platform and Operator prerequisites for Models-as-a-Service
-----------------------------------------------------------

Before deploying Models-as-a-Service (MaaS) in Red Hat OpenShift AI, verify that your cluster has the required platform components, Operators, and infrastructure resources.

**Platform and access requirements:**

* You have a cluster with OpenShift version 4.19.9 or later.
* You have cluster administrator access to install Operators and create cluster-scoped resources.
* Your cluster has a functional ingress controller with valid TLS certificates for external access.
* You have installed OpenShift CLI (`oc`).

**Operator requirements:**

* You have installed Red Hat OpenShift AI 3.5 or later.
* You have enabled distributed inference with llm-d, including authentication for LLM Inference Service.
* You have installed the Red Hat Connectivity Link Operator version 1.5.1 or later to the `openshift-operators` namespace and created a `Kuadrant` custom resource in the `kuadrant-system` namespace with ready status.
* If you plan to use vLLM runtime with Models-as-a-Service, you have set `spec.dashboardConfig.vLLMDeploymentOnMaaS` to `true` in the `OdhDashboardConfig` custom resource. vLLM runtime for Models-as-a-Service is available as a Technology Preview feature. For more information, see [Technology Preview Features Support Scope](https://access.redhat.com/support/offerings/techpreview/).

Note:

Red Hat recommends RHCL 1.5.1 or later. If you are on RHCL 1.5.0, see [Models-as-a-Service known issues](../whats-new/maas-known-issues.html). For information about the RHCL versions supported with this release, see [Red Hat OpenShift AI 3.x supported configurations](https://access.redhat.com/articles/rhoai-supported-configs-3.x).

If you deploy MaaS on Red Hat Connectivity Link 1.5, or if you also run the MCP Gateway on the same cluster, additional verification steps apply. For more information, see [Run MaaS on Red Hat Connectivity Link 1.5](configure-assembly_prerequisites_mass#run-maas-on-rhcl-15 "Red Hat Connectivity Link (RHCL) 1.5 consolidates the authentication and rate limiting components that Models-as-a-Service (MaaS) depends on into a single operator. Verify the Kuadrant instance, gateway address, and operator memory limit, especially with the MCP Gateway on the same cluster.").

To install the required operator subscriptions using example manifests and scripts, see [Prerequisites](https://rh-aiservices-bu.github.io/rhoai-maas-guide/modules/main/01-prerequisites.html) in the Models-as-a-Service companion guide.

**Infrastructure requirements:**

* You have created a `DataScienceCluster` resource with both AI Gateway and MaaS controller enabled:
  + `spec.components.aigateway.managementState: Managed`
  + `spec.components.aigateway.modelsAsAService.managementState: Managed`

    For more information, see [MaaS configuration](configure-assembly_enable_mass#maas-configuration "To enable Models-as-a-Service (MaaS), you must configure the DataScienceCluster custom resource.").

    Note:

    If you are upgrading from OpenShift AI 3.3 or 3.4 where MaaS was enabled under `spec.components.kserve.modelsAsService`, see [MaaS configuration](configure-assembly_enable_mass#maas-configuration "To enable Models-as-a-Service (MaaS), you must configure the DataScienceCluster custom resource.") for migration guidance.
* You have enabled User Workload Monitoring on your OpenShift cluster. User Workload Monitoring is required for MaaS to collect and expose usage metrics for token consumption, request counts, and rate limiting. Without User Workload Monitoring enabled, the MaaS installation shows a `Degraded` status. For information about enabling User Workload Monitoring, see [Enabling monitoring for user-defined projects](https://docs.redhat.com/en/documentation/monitoring_stack_for_red_hat_openshift/4.20/html/configuring_user_workload_monitoring/preparing-to-configure-the-monitoring-stack-uwm#enabling-monitoring-for-user-defined-projects-uwm_preparing-to-configure-the-monitoring-stack-uwm).
* You have deployed a PostgreSQL database instance, version 14 or later, that is reachable from the OpenShift cluster network. This database is required for API key lifecycle management. OpenShift AI does not provide a PostgreSQL database. You must provision and manage your own PostgreSQL instance.

To configure Kuadrant, Authorino, and User Workload Monitoring using example manifests and scripts, see [Platform configuration](https://rh-aiservices-bu.github.io/rhoai-maas-guide/modules/main/02-platform-config.html) in the Models-as-a-Service companion guide.

**Related reference**  

* [Gateway requirements for Models-as-a-Service](configure-assembly_prerequisites_mass#maas-gateway-requirements "Models-as-a-Service (MaaS) requires a configured Gateway API infrastructure for routing and securing model endpoints. You must create the required gateway resources and configure TLS before deploying MaaS.")

**Related information**  

* [Models-as-a-Service companion guide](https://rh-aiservices-bu.github.io/rhoai-maas-guide/modules/main/index.html)
* [Enabling monitoring for user-defined projects](https://docs.redhat.com/en/documentation/monitoring_stack_for_red_hat_openshift/4.20/html/configuring_user_workload_monitoring/preparing-to-configure-the-monitoring-stack-uwm#enabling-monitoring-for-user-defined-projects-uwm_preparing-to-configure-the-monitoring-stack-uwm)

### Gateway requirements for Models-as-a-Service

Models-as-a-Service (MaaS) requires a configured Gateway API infrastructure for routing and securing model endpoints. You must create the required gateway resources and configure TLS before deploying MaaS.

**GatewayClass and Gateway:**

* You have created a `GatewayClass` resource configured for the OpenShift Gateway Controller (`openshift.io/gateway-controller/v1`), or you are using the pre-existing `openshift-default` GatewayClass.
* You have created a `Gateway` named `maas-default-gateway` in the `openshift-ingress` namespace. The `Gateway` resource must include the following annotations:
  + `opendatahub.io/managed: "false"` - Prevents the ODH Model Controller from overriding MaaS-managed authorization policies.
  + `security.opendatahub.io/authorino-tls-bootstrap: "true"` - Enables TLS communication between the `Gateway` and `Authorino`.

To configure `GatewayClass`, `Gateway`, and Authorino by using example manifests and scripts, see [Platform configuration](https://rh-aiservices-bu.github.io/rhoai-maas-guide/modules/main/02-platform-config.html) in the Models-as-a-Service companion guide.

Note:

In multitenant deployments, each tenant requires a dedicated Gateway with a unique hostname.
The `maas-default-gateway` serves only the default tenant.
Each additional tenant Gateway must include the same required annotations and use the `openshift-default` GatewayClass.
For per-tenant Gateway configuration, see [Multi-tenancy prerequisites for Models-as-a-Service](configure-set_up_maas_multi_tenancy#maas-multi-tenancy-prerequisites "Before you evaluate MaaS multi-tenancy, verify that the base MaaS deployment, required platform dependencies, tenant identity, and administrative access are ready.").

Note:

Apply the `security.opendatahub.io/authorino-tls-bootstrap: "true"` annotation to any other `Gateway` on the cluster that uses a Kuadrant `AuthPolicy`. MaaS enables the Authorino TLS listener, so a Gateway whose authentication filter connects to Authorino without TLS returns HTTP 500 for every request after you attach an `AuthPolicy` to it. When the annotation is present and Authorino TLS is enabled, the model controller creates a `<gateway_name>-authn-ssl` `EnvoyFilter` in the Gateway namespace that adds TLS to the Authorino connection.

**Related tasks**  

* [Configure TLS for Models-as-a-Service](configure-assembly_prerequisites_mass#configure-tls-for-maas "To enable secure authentication and authorization for model endpoints, you must configure TLS communication between Authorino and the Models-as-a-Service (MaaS) API service.")

**Related information**  

* [Models-as-a-Service companion guide](https://rh-aiservices-bu.github.io/rhoai-maas-guide/modules/main/index.html)
* [Enabling the Gateway API](https://docs.redhat.com/en/documentation/openshift_container_platform/latest/networking-enable_gateway_api_ingress_operator)

### Configure TLS for Models-as-a-Service

To enable secure authentication and authorization for model endpoints, you must configure TLS communication between `Authorino` and the Models-as-a-Service (MaaS) API service.

#### Before you begin

* You have installed the Red Hat Connectivity Link Operator and created a `Kuadrant` custom resource.
* You have access to OpenShift CLI (`oc`).
* You have cluster administrator privileges for the OpenShift cluster where OpenShift AI is installed.

#### Procedure

1. Annotate the `Authorino` service to enable service serving certificate generation in OpenShift: 

   ```
   oc annotate service authorino-authorino-authorization \
     -n kuadrant-system \
     service.beta.openshift.io/serving-cert-secret-name=authorino-server-cert \
     --overwrite
   ```

   The service-ca-operator generates a TLS certificate signed by the cluster service CA and stores it in the `authorino-server-cert` secret.
2. Patch the `Authorino` custom resource to enable the TLS listener: 

   ```
   oc patch authorino authorino -n kuadrant-system --type=merge --patch '
   {
     "spec": {
       "listener": {
         "tls": {
           "enabled": true,
           "certSecretRef": {
             "name": "authorino-server-cert"
           }
         }
       }
     }
   }'
   ```

   `Authorino` uses the generated certificate for inbound TLS communication.
3. Configure the `Authorino` deployment with environment variables for TLS certificate validation: 

   ```
   oc -n kuadrant-system set env deployment/authorino \
     SSL_CERT_FILE=/var/run/secrets/kubernetes.io/serviceaccount/service-ca.crt \
     REQUESTS_CA_BUNDLE=/var/run/secrets/kubernetes.io/serviceaccount/service-ca.crt
   ```

   Note:

   OpenShift projects the `openshift-service-ca.crt` ConfigMap, which service-ca-operator populates with the service CA bundle, into every pod's service account volume at `/var/run/secrets/kubernetes.io/serviceaccount/service-ca.crt`. This is the bundle that signs the `maas-api` serving certificate, and it requires no extra volume mount on the Authorino deployment—which matters because authorino-operator manages that deployment and reverts volumes added to it.

   Verify the file is actually present in the pod rather than relying on the absence of errors. Authorino is written in Go, and Go's `crypto/x509` ignores an unreadable `SSL_CERT_FILE` and falls back to the system trust store, so a path that does not exist produces no certificate errors in the logs while never trusting the service CA:

   ```
   kubectl -n kuadrant-system exec deploy/authorino -- \
     ls -l /var/run/secrets/kubernetes.io/serviceaccount/service-ca.crt
   ```
4. Annotate your `Gateway` resource to enable automatic TLS configuration: 

   ```
   oc annotate gateway maas-default-gateway \
     -n openshift-ingress \
     security.opendatahub.io/authorino-tls-bootstrap="true" \
     --overwrite
   ```

   The MaaS controller detects this annotation and creates an `EnvoyFilter` resource that configures the Envoy proxy to use TLS when communicating with `Authorino`.

#### Results

* Verify that the `Authorino` service has the serving certificate annotation:

  ```
  oc get service authorino-authorino-authorization \
    -n kuadrant-system \
    -o jsonpath='{.metadata.annotations.service\.beta\.openshift\.io/serving-cert-secret-name}'
  ```

  Expected output:

  ```
  authorino-server-cert
  ```
* Verify that the `authorino-server-cert` secret exists:

  ```
  oc get secret authorino-server-cert -n kuadrant-system
  ```

  Expected output:

  ```
  NAME                     TYPE                DATA   AGE
  authorino-server-cert    kubernetes.io/tls   2      5m
  ```
* Verify that the `Authorino` CR has TLS enabled:

  ```
  oc get authorino authorino -n kuadrant-system -o jsonpath='{.spec.listener.tls.enabled}'
  ```

  Expected output:

  ```
  true
  ```
* Verify that the `Authorino` deployment has the TLS certificate environment variables configured:

  ```
  $ oc get deployment/authorino -n kuadrant-system -o jsonpath='{.spec.template.spec.containers[0].env[?(@.name=="SSL_CERT_FILE")].value}'
  ```

  Expected output:

  ```
  /var/run/secrets/kubernetes.io/serviceaccount/service-ca.crt
  ```
* Verify that the `Gateway` has the TLS bootstrap annotation:

  ```
  oc get gateway maas-default-gateway -n openshift-ingress \
    -o jsonpath='{.metadata.annotations.security\.opendatahub\.io/authorino-tls-bootstrap}'
  ```

  Expected output:

  ```
  true
  ```

#### What to do next

* [Configure the database secret for Models-as-a-Service](configure-assembly_prerequisites_mass#configure-postgresql-secret-for-maas "You must create a secret that contains your PostgreSQL database connection details. This database is required for API key lifecycle management in Models-as-a-Service.")

### Configure the database secret for Models-as-a-Service

You must create a secret that contains your PostgreSQL database connection details. This database is required for API key lifecycle management in Models-as-a-Service.

#### Before you begin

* You have deployed a PostgreSQL database instance, version 14 or later, that is reachable from the OpenShift cluster network. OpenShift AI does not provide a PostgreSQL database. You must provision and manage your own PostgreSQL instance before proceeding.
* You have access to OpenShift CLI (`oc`).
* You have permissions to create secrets in the infrastructure namespace. The default infrastructure namespace is `redhat-ai-gateway-infra` for OpenShift AI 3.5 and later.

Note:

In OpenShift AI 3.5 and later, the `maas-db-config` secret is stored in the infrastructure namespace instead of the `redhat-ods-applications` namespace.
To determine the infrastructure namespace for your deployment, query the `MaasTenantConfig` status:

```
$ oc get maastenantconfig default-tenant -n models-as-a-service \
  -o jsonpath='{.status.infraNamespace}'
```

#### Procedure

1. Create the `maas-db-config` secret in the infrastructure namespace:

   ```
   $ oc create secret generic maas-db-config \
     -n <infrastructure_namespace> \
     --from-literal=DB_CONNECTION_URL='postgresql://<username>:<password>@<hostname>:<port>/<database>?sslmode=require'
   ```

   where:

   `<infrastructure_namespace>`
   :   Specifies the infrastructure namespace. The default is `redhat-ai-gateway-infra` for OpenShift AI 3.5 and later.

   `<username>`
   :   Specifies the PostgreSQL database username.

   `<password>`
   :   Specifies the PostgreSQL database password.

   `<hostname>`
   :   Specifies the hostname or IP address of the PostgreSQL server.

   `<port>`
   :   Specifies the port number for the PostgreSQL server, typically `5432`.

   `<database>`
   :   Specifies the name of the PostgreSQL database.

       The following example shows a complete connection string:

       ```
       postgresql://maasadmin:XXXXX@pg.example.com:5432/maasdb?sslmode=require
       ```
2. Optional: Restart the `maas-api` deployment to apply the configuration if MaaS is already enabled in the `DataScienceCluster` resource:

   ```
   $ oc rollout restart deployment/maas-api -n <infrastructure_namespace>
   ```

   This step is not required if the secret exists before you enable MaaS in the `DataScienceCluster` resource.

#### Results

* Verify that the `maas-db-config` secret exists in the infrastructure namespace:

  ```
  $ oc get secret maas-db-config -n <infrastructure_namespace>
  ```

  Expected output:

  ```
  NAME             TYPE     DATA   AGE
  maas-db-config   Opaque   1      5s
  ```

#### What to do next

* [MaaS configuration](configure-assembly_enable_mass#maas-configuration "To enable Models-as-a-Service (MaaS), you must configure the DataScienceCluster custom resource.")
* [MaasTenantConfig custom resource reference](configure-maas_multi_tenancy_reference#maas-tenant-config-reference "The MaasTenantConfig custom resource stores per-tenant runtime configuration for Models-as-a-Service (MaaS), including API key, telemetry, API translation, and scaling settings.")

### Run MaaS on Red Hat Connectivity Link 1.5

Red Hat Connectivity Link (RHCL) 1.5 consolidates the authentication and rate limiting components that Models-as-a-Service (MaaS) depends on into a single operator. Verify the Kuadrant instance, gateway address, and operator memory limit, especially with the MCP Gateway on the same cluster.

#### Before you begin

* You have cluster administrator privileges for the OpenShift cluster where OpenShift AI is installed.
* You have access to the OpenShift CLI (`oc`).
* You are deploying MaaS with RHCL 1.5.1 or later, or you upgraded an existing RHCL 1.4 or RHCL 1.5.0 installation to RHCL 1.5.1 or later.
* If you also run the MCP Gateway, you installed it as described in [Install the MCP gateway Operator](configure-install_mcp_gateway_operator "Install Red Hat Connectivity Link (RHCL) 1.5 to use the Technology Preview MCP gateway integration in OpenShift AI 3.6. The RHCL Operator manages the MCP gateway controller as part of the RHCL installation.").

#### About this task

Red Hat recommends RHCL 1.5.1 or later for Models-as-a-Service on Red Hat OpenShift AI 3.6. If you are on RHCL 1.5.0, see [Models-as-a-Service known issues](../whats-new/maas-known-issues.html).

In RHCL 1.5, `rhcl-operator` is a single operator. The operator deploys the Authorino, Limitador, DNS, developer portal, and MCP Gateway components itself from bundled Helm charts, and tracks them in the cluster-scoped `KuadrantControlPlane` resource named `default`. RHCL 1.5 no longer uses separate operator subscriptions for those components, and the MCP Gateway API is served only as `mcp.kuadrant.io/v1`.

Important:

Whether a specific RHCL version can be used with your OpenShift AI release is defined by the supported configurations for that release. For more information, see [Red Hat OpenShift AI 3.x supported configurations](https://access.redhat.com/articles/rhoai-supported-configs-3.x).

Because MaaS and the MCP Gateway share one RHCL operator, one Kuadrant instance, and one Authorino instance, the following conditions apply. Verify each condition before you publish models.

#### Procedure

1. Verify that the RHCL operator and its components are ready:

   ```
   $ oc get csv -n openshift-operators -l '!olm.copiedFrom'
   ```

   The output shows `rhcl-operator.v1.5.1` or later with a `Succeeded` phase. If the output shows `rhcl-operator.v1.5.0`, upgrade to RHCL 1.5.1 or later before you continue.

   ```
   $ oc get kuadrantcontrolplane default \
     -o jsonpath='{range .status.components[*]}{.name}{"\t"}{.chartVersion}{"\t"}{.ready}{"\n"}{end}'
   ```

   The output lists `authorino-operator`, `limitador-operator`, `mcp-gateway`, `dns-operator`, and `developer-portal-controller`, each with `true` in the last column.
2. Verify that the cluster has exactly one `Kuadrant` resource:

   ```
   $ oc get kuadrant -A
   ```

   RHCL 1.5 reconciles a single `Kuadrant` instance. The expected output is one row for the `kuadrant-system` namespace.

   If you installed the MCP Gateway first, its setup creates a second `Kuadrant` resource in the MCP Gateway namespace. RHCL 1.5 ignores that resource without a status message or event, and MaaS does not receive Authorino resources in `kuadrant-system`. Delete the extra `Kuadrant` resource before you continue so that the MaaS instance is the one that RHCL reconciles:

   ```
   $ oc delete kuadrant <mcp_gateway_kuadrant_name> -n <mcp_gateway_namespace>
   ```
3. If you also run the MCP Gateway, make sure that its gateway reaches Authorino over TLS:

   MaaS enables the Authorino TLS listener. A Gateway whose authentication filter connects to Authorino without TLS returns HTTP 500 for every request as soon as an `AuthPolicy` is attached to it. This condition is not specific to the MCP Gateway: any Gateway on the cluster that uses a Kuadrant `AuthPolicy` is affected.

   Add the Authorino TLS bootstrap annotation to the gateway, and the model controller creates a TLS `EnvoyFilter` for it:

   ```
   $ oc annotate gateway <mcp_gateway_name> -n <mcp_gateway_namespace> \
     security.opendatahub.io/authorino-tls-bootstrap=true --overwrite
   ```

   Confirm that the model controller created the `<mcp_gateway_name>-authn-ssl` `EnvoyFilter` in the namespace of the gateway:

   ```
   $ oc get envoyfilter -n <mcp_gateway_namespace>
   ```

   If you already maintain an `EnvoyFilter` for the gateway that connects to Authorino, update it instead so that it names the Authorino service in `kuadrant-system` and uses TLS:

   ```
   $ sed 's/authorino-authorino-authorization\.mcp-gateway\.svc/authorino-authorino-authorization.kuadrant-system.svc/g' \
     <mcp_gateway_envoyfilter_file> | oc apply -f -
   ```
4. On clusters with a single load balancer address, keep the MCP Gateway service from claiming the address that the MaaS gateway requires:

   If the cluster has one MetalLB address, a `LoadBalancer` service created for the MCP Gateway can take that address. The `maas-default-gateway` `Gateway` then stays in a `Programmed=False` state with reason `AddressNotAssigned`, and MaaS models report `GatewaysNotReady`. The MCP endpoint is reachable through its OpenShift `Route`, so the MCP Gateway service does not need a load balancer address.

   ```
   $ oc get gateway -A
   ```

   If `maas-default-gateway` does not have an address, set the MCP Gateway service type to `ClusterIP` in the MCP Gateway infrastructure parameters, then confirm that `maas-default-gateway` receives the address:

   ```
   $ oc patch gateway <mcp_gateway_name> -n <mcp_gateway_namespace> --type=merge -p \
     '{"spec":{"infrastructure":{"parametersRef":{"group":"","kind":"ConfigMap","name":"mcp-gateway-infra"}}}}'
   ```

   The referenced `ConfigMap` contains the service settings for the MCP Gateway, for example `spec.type: ClusterIP`.
5. Raise the memory limit of the RHCL operator if you run more than one gateway:

   The RHCL 1.5 CSV limits `kuadrant-operator-controller-manager` to 500Mi. Running the MaaS gateway, the MCP Gateway, and their policies can approach that limit, and the operator can be restarted or OOM-killed when you add subscriptions or policies.

   ```
   $ oc adm top pod -n openshift-operators | grep kuadrant-operator
   $ oc get deploy kuadrant-operator-controller-manager -n openshift-operators \
     -o jsonpath='{.spec.template.spec.containers[0].resources}{"\n"}'
   ```

   Raise the limit through the `Subscription` resource. The `Deployment` is owned by the CSV, so a direct patch to the `Deployment` is reverted by the Operator Lifecycle Manager:

   ```
   $ oc patch subscription rhcl-operator -n openshift-operators --type=merge -p '{
     "spec": {"config": {"resources": {
       "requests": {"cpu": "100m", "memory": "512Mi"},
       "limits":   {"memory": "2Gi"}
     }}}
   }'
   ```

   The RHCL 1.5 CSV contains only the `kuadrant-operator-controller-manager` deployment, so this setting does not change the resources of the Authorino, Limitador, or MCP Gateway components.
6. Verify that Authorino serves its TLS certificate:

   When the Authorino operator adopts the `authorino-authorino-authorization` service that MaaS creates, it can replace the service without the annotation that requests a serving certificate. Authorino then does not start its TLS listener, and requests that create or use API keys fail with HTTP 500.

   ```
   $ oc get svc authorino-authorino-authorization -n kuadrant-system \
     -o jsonpath='{.metadata.annotations.service\.beta\.openshift\.io/serving-cert-secret-name}{"\n"}'
   ```

   The expected output is `authorino-server-cert`. If the output is empty, add the annotation again and restart Authorino:

   ```
   $ oc annotate svc authorino-authorino-authorization -n kuadrant-system \
     service.beta.openshift.io/serving-cert-secret-name=authorino-server-cert --overwrite
   $ oc rollout restart deployment/authorino -n kuadrant-system
   $ oc wait kuadrant/kuadrant -n kuadrant-system --for=condition=Ready --timeout=180s
   ```
7. Verify that MaaS enforces authentication and rate limiting:

   For more information, see [Verify Models-as-a-Service deployment](configure-verify_maas_installation "After you deploy Models-as-a-Service, you can run a series of checks to confirm that the required custom resources, monitoring components, and tenant configuration are in place."). Requests to a published model without an API key must return HTTP 401, and requests with an invalid API key must return HTTP 403.

#### Results

* The RHCL 1.5 operator and its components report a ready state.
* The cluster has a single `Kuadrant` resource in the `kuadrant-system` namespace.
* Every gateway that uses an `AuthPolicy` reaches Authorino over TLS in `kuadrant-system`.
* The `maas-default-gateway` `Gateway` has a load balancer address.
* MaaS policies are enforced, and model endpoints reject unauthenticated requests.

* If the `Kuadrant` resource reports `Ready=False` with reason `MissingDependency` although the components are installed, restart the RHCL operator. For more information, see [Models-as-a-Service known issues](../whats-new/maas-known-issues.html).
* If API key requests return HTTP 500, verify the Authorino serving certificate as described in step 6.
* If the MCP endpoint returns HTTP 500 after you attach an `AuthPolicy`, verify that the `EnvoyFilter` for that gateway points to Authorino in `kuadrant-system` and uses TLS.
* If MaaS models report `GatewaysNotReady`, verify that `maas-default-gateway` has a load balancer address and that no other gateway service holds the single address in the pool.

**Related tasks**  

* [Install the MCP gateway Operator](configure-install_mcp_gateway_operator "Install Red Hat Connectivity Link (RHCL) 1.5 to use the Technology Preview MCP gateway integration in OpenShift AI 3.6. The RHCL Operator manages the MCP gateway controller as part of the RHCL installation.")

**Related reference**  

* [Platform and Operator prerequisites for Models-as-a-Service](configure-assembly_prerequisites_mass#maas-prerequisites "Before deploying Models-as-a-Service (MaaS) in Red Hat OpenShift AI, verify that your cluster has the required platform components, Operators, and infrastructure resources.")

**Related information**  

* [Red Hat Connectivity Link 1.5 documentation](https://docs.redhat.com/en/documentation/red_hat_connectivity_link/1.5)
