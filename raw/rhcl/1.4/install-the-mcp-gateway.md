---
source: rhcl
kind: product-docs
product: Red Hat Connectivity Link
version: 1.4
title: Install the MCP gateway
url: "https://docs.redhat.com/en/documentation/red_hat_connectivity_link/1.4/html-single/install_the_mcp_gateway/index"
tokens: 11038
---

# Install the MCP gateway

---

Red Hat Connectivity Link 1.4

## Installing MCP gateway on single and multiple clusters

Red Hat OpenShift Documentation Team

Legal Notice

**Abstract**

To connect your backend MCP servers to your frontend services, install the MCP gateway

---

## Chapter 1. Install and configure MCP gatewayCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

You can get started with the MCP gateway by using Operator Lifecycle Manager (OLM). After you install the Operator, set up connections by applying the custom resources that you require.

Important

**Use the latest version**: Install or upgrade to Red Hat Connectivity Link 1.4.1 or later.

**Deprecation notice**: Red Hat Connectivity Link 1.4.0 is deprecated. OpenShift Container Platform clusters running Connectivity Link 1.4.0 might experience authentication failures, API key management errors, gateway instability, or gateway pod memory pressure because of integration changes that are not fully compatible on all supported OpenShift Container Platform and OpenShift Service Mesh combinations.

Important

MCP gateway is a Technology Preview feature only. Technology Preview features are not supported with Red Hat production service level agreements (SLAs) and might not be functionally complete. Red Hat does not recommend using them in production. These features offer early access to upcoming product features, enabling customers to test functionality and give feedback during the development process.

For more information about the support scope of Red Hat Technology Preview features, see [Technology Preview Features Support Scope](https://access.redhat.com/support/offerings/techpreview/).

### 1.1. Install the MCP gateway with OLMCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

You can install the MCP gateway deployment Operator by using Operator Lifecycle Manager (OLM) with the CLI. When choosing this path, you must create a `MCPGatewayExtension` custom resources (CR) manually and apply it to complete your initial setup.

**Prerequisites**

- You installed OpenShift Container Platform.
- You installed OpenShift CLI (`oc`).

**Procedure**

1. Create the namespace where you want to install MCP gateway by running the following command: `$ oc create ns <mcp_system>` Replace the default `<mcp_system>` with the namespace you want to use.
2. Create and the MCP gateway `Subscription` and `OperatorGroup` custom resources (CRs) by using the following example: `apiVersion: operators.coreos.com/v1alpha1 kind: Subscription metadata: name: mcp-gateway spec: source: redhat-operators sourceNamespace: openshift-marketplace name: mcp-gateway channel: preview --- apiVersion: operators.coreos.com/v1 kind: OperatorGroup metadata: name: mcp-gateway spec: targetNamespaces: - <mcp_system>` Replace `<mcp_system>` with the namespace you used in the earlier step.
3. Apply the resources by running the following command: `$ oc apply -n <mcp_system> -f <mcp_gateway.yaml>` Replace `<mcp_system>` with the namespace you used in the earlier step. Replace `<mcp_gateway.yaml>` with the name you used for your configuration file.
4. Confirm that the MCP gateway installation has finished by running the following commands: `$ oc wait --for=jsonpath={.status.installPlanRef.name} subscription mcp-gateway -n <mcp_system> --timeout=10s ip=$(oc get subscription mcp-gateway -n <mcp_system> -o=jsonpath={.status.installPlanRef.name})` Replace `<mcp_system>` with the namespace you used in the earlier step. `$ oc wait --for=condition=Installed installplan -n <mcp_system> ${ip} --timeout=60s` Replace `<mcp_system>` with the namespace you used in the earlier step. Expect the status of `installplan.operators.coreos.com/install-<suffix>` when MCP gateway is ready. The name of the install plan has a random suffix, for example, `4rql7`.

**Verification**

- Wait for the controller to be ready by running the following command: `$ oc wait csv -n <mcp_system> -l operators.coreos.com/mcp-gateway.<mcp_system>="" --for=jsonpath='{.status.phase}'=Succeeded --timeout=5m` Replace `<mcp_system>` with the namespace you used.

**Next steps**

- Configure a listener for your `Gateway` object.
- Create a `ReferenceGrant` CR if you require cross-namespace referencing.
- Deploy the MCP gateway by creating an `MCPGatewayExtension` CR.
- Configure authentication and authorization for your connections.
- Create `MCPServerRegistration` CRs to register your MCP servers.

### 1.2. Create a Gateway object for your MCP gatewayCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

You must make a `Gateway` object and configure listeners to create pods that handle your traffic, assign IP addresses, and give HTTP routes a place to connect.

Tip

You can attach your Red Hat Connectivity Link `DNSPolicy` CR to your `Gateway` object to automatically map your hostnames to your Gateway object’s IP address. Point your `DNSPolicy` CR to your `Gateway` object by `name` in the `targetRef:` section. The `DNSPolicy` CR must reside in the same namespace as the `Gateway` object.

**Prerequisites**

- You installed OpenShift Container Platform.
- You installed OpenShift CLI (`oc`).
- You installed the MCP gateway Operator.

**Procedure**

1. Create a `Gateway` object by using the following example as a template: **Example Gateway CR with listeners** `apiVersion: gateway.networking.k8s.io/v1 kind: Gateway metadata: name: mcp-gateway namespace: gateway-namespace spec: gatewayClassName: openshift-default listeners: - name: http port: 80 protocol: HTTP allowedRoutes: namespaces: from: All - name: mcps hostname: mcp.example.com port: 8080 protocol: HTTP allowedRoutes: namespaces: from: All - name: https hostname: mcp.apps.openshift.example.com port: 443 protocol: HTTPS allowedRoutes: namespaces: from: All tls: certificateRefs: - group: '' kind: Secret name: default-ingress-cert mode: Terminate` The custom resource (CR) is a `Gateway` named `mcp-gateway` that exists in the `gateway-namespace` namespace and has three listeners configured. On OpenShift Container Platform, the `spec.listeners.tls.certificateRefs:` value can specify the `Secret` CR containing the default wildcard certificate for the OpenShift Ingress controller. Important You must use the `spec.listeners[].name` value in the corresponding `MCPGatewayExtension` CR `spec.targetRef.sectionName:` field.
2. Apply the `Gateway` CR by running the following command: `$ oc apply -f <mcp_gateway.yaml>` Replace `<mcp_gateway.yaml>` with the name of your `Gateway` YAML.
3. Optional. Verify the Connectivity Link `DNSPolicy` CR attachment by checking its status with the following command: `$ oc get dnspolicy <mcp_dns_policy> -n <gateway_namespace> -o wide` Replace `<mcp_dns_policy>` with the name of your Connectivity Link `DNSPolicy` CR. Replace `<gateway_namespace>` with the `Gateway` object namespace. **Example output** `ACCEPTED: True`

### 1.3. Configure MCP gateway listenersCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

Connect your MCP gateway to your agentic AI systems by appending your `Gateway` custom resource (CR) with your MCP listener information. The MCP listener handles the transport protocol, opens an MCP session on the port, and establishes a security perimeter. You can also add listeners for unencrypted web traffic and secured traffic.

**Prerequisites**

- You are logged in to your OpenShift Container Platform cluster.
- You created a gateway custom resource (CR).
- You installed MCP gateway.
- You configured a gateway API provider.
- Optional. If you are adding a secure listener, you have a TLS certificate to reference. The certificate must be in the same namespace as the `Gateway` CR.

**Procedure**

1. Add an MCP gateway listener to your `Gateway` CR by appending it with the following command: `$ $ oc patch gateway <mcp_gateway> -n <gateway_namespace> --type='json' -p='[ { "op": "add", "path": "/spec/listeners/-", "value": { "name": "mcps", "hostname": "<mcp.example.com>", "port": 8080, "protocol": "HTTP", "allowedRoutes": { "namespaces": { "from": "All" } } } } ]'` Replace `<mcp_gateway>` with the name of your MCP gateway. Replace `<gateway_namespace>` with the namespace where your `Gateway` object is applied. Replace `<mcp.example.com>` with the hostname you want to use.
2. Verify that your listener is working by running the following command: `$ oc get gateway <mcp_gateway> -n <gateway_namespace> -o yaml` Replace `<mcp_gateway>` with the name of your MCP gateway deployment. Replace `<gateway_namespace>` with the namespace where your `Gateway` object is applied. The conditions `Accepted: True` and `Programmed: True` are expected in the `status` of the output.
3. Add a standard web traffic listener to your `Gateway` CR by appending it with the following command: `$ oc patch gateway <mcp_gateway> -n <gateway_namespace> --type='json' -p='[ { "op": "add", "path": "/spec/listeners/-", "value": { "name": "http-web", "port": 80, "protocol": "HTTP", "allowedRoutes": { "namespaces": { "from": "All" } } } } ]'` Replace `<mcp_gateway>` with the name of your MCP gateway. Replace `<gateway_namespace>` with the namespace where your `Gateway` object is applied. The `listener.name` value must be a unique name within the `Gateway` object. In this example, `http-web` is used. The `listener.port: 80,` is the standard port for unencrypted web traffic. You can add a `hostname` if you want to limit incoming domain names.
4. Add a secure listener to your `Gateway` CR by appending it with the following command: `$ oc patch gateway <mcp_gateway> -n <gateway_namespace> --type='json' -p='[ { "op": "add", "path": "/spec/listeners/-", "value": { "name": "https", "hostname": "<mcp.example.com>", "port": 443, "protocol": "HTTPS", "tls": { "mode": "Terminate", "certificateRefs": [ { "name": "mcp-tls-secret", "kind": "Secret" } ] }, "allowedRoutes": { "namespaces": { "from": "All" } } } } ]'` Replace `<mcp_gateway>` with the name of your MCP gateway deployment. Replace `<gateway_namespace>` with the namespace where your `Gateway` object is applied. Replace `<mcp.example.com>` with the hostname you are targeting. The `spec.listeners.tls.certificateRefs.name:` parameter specifies the name of your secret. This example uses `mcp-tls-secret`. The `spec.listeners.tls.mode: Terminate` value means that the gateway decrypts the traffic and sends it as plain text to your MCP server. You can specify the mode that you require. You must set a `spec.listeners.hostname` so that the relevant certificate is presented to the correct client.
5. Check that your certificates are properly linked by running the following command: `$ oc get gateway <mcp_gateway> -n <gateway_namespace> -o jsonpath='{.status.listeners[?(@.name=="https")]}'` Replace `<mcp_gateway>` with the name of your MCP gateway deployment. Replace `<gateway_namespace>` with the namespace where your `Gateway` object is applied. The `status` message outputs any errors.

**Verification**

- Check the status your listeners and related objects by running the following command: `$ oc describe gateway <mcp_gateway> -n <gateway_namespace>` Replace `<mcp_gateway>` with the name of your MCP gateway deployment. Replace `<gateway_namespace>` with the namespace where your `Gateway` object is applied. **Example output** `# ... Status: Listeners: - Name: http-web Supported Kinds: Group: gateway.networking.k8s.io Kind: HTTPRoute Conditions: Last Transition Time: 2026-04-01T... Message: None Reason: Programmed Status: True Type: Programmed - Name: https Conditions: Reason: ResolvedRefs Status: True Type: ResolvedRefs # ... Events: Type Reason Age From Message Normal Synced 12m gateway-api-controller Successfully synced Gateway configuration Normal IPAllocated 11m mcp-operator Assigned IP 192.168.1.100 to Gateway Normal ListenerAccepted 10m gateway-api-controller Listener "http-web" accepted Normal Programmed 10m gateway-api-controller Gateway has been successfully programmed # ...` The `Events` section of the output can also show port conflicts, problems with your `gatewayClassName:` value, missing routes, and a lack of permissions to read secrets.

### 1.4. Understand the MCPGatewayExtension custom resourceCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

You can deploy more than one MCP gateway instance within a single cluster by using more than one `Gateway` custom resource (CR).

You must use an `MCPGatewayExtension` CR for each `Gateway` CR. Each deployment of the MCP gateway manages its associated MCP servers by using the `MCPGatewayExtension` controller in the following ways:

- Defines which `Gateway` object the MCP gateway instance is responsible for.
- Determines where configuration `Secret` objects are created.
- Enables isolation by allowing more than one MCP gateway instance in different namespaces to target different `Gateway` objects.

Important

Each namespace can only have one `MCPGatewayExtension` CR. Each `Gateway` object can have only one `MCPGatewayExtension` CR. If more than one `MCPGatewayExtension` CR targets the same `Gateway` object, the controller marks newer ones as conflicted. The oldest `MCPGatewayExtension` CR wins.

The `MCPGatewayExtension` controller automatically creates an `HTTPRoute` CR named `mcp-gateway-route`. The automatically created `HTTPRoute` CR has the following characteristics:

- Routes `/mcp` traffic to the `mcp-gateway` broker service on port `8080`
- Uses the `hostname` from the `Gateway` listener. Wildcards such as `*.example.com` become `mcp.example.com`
- References the target gateway with the correct `sectionName`
- Is owned by the `MCPGatewayExtension` controller and is cleaned up automatically if the controller is deleted

### 1.5. Apply the MCPGatewayExtension custom resourceCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

To finish your installation of the MCP gateway deployment Operator by using Operator Lifecycle Manager (OLM), create a `MCPGatewayExtension` custom resources (CR) manually and apply it to complete your initial setup. After the extension is ready, both an `HTTPRoute` object and an Envoy filter are automatically created.

Important

Each namespace can only have one `MCPGatewayExtension` CR. Each `Gateway` object can have only one `MCPGatewayExtension` CR.

**Prerequisites**

- You installed OpenShift Container Platform.
- You installed OpenShift CLI (`oc`).
- You installed the MCP gateway Operator.
- You configured at least one listener.
- If you are creating your `MCPGatewayExtension` CR in a different namespace than your `Gateway` object, you have created a `ReferenceGrant` CR.

**Procedure**

1. Create an `MCPGatewayExtension` CR by using the following example as a template: **Example MCPGatewayExtension CR** `apiVersion: mcp.kuadrant.io/v1alpha1 kind: MCPGatewayExtension metadata: name: <mcp_gateway_one> namespace: <mcp_system> spec: targetRef: group: gateway.networking.k8s.io kind: Gateway name: <mcp_gateway> namespace: <gateway_system> sectionName: mcp httpRouteManagement: Enabled` Replace the `metadata.name:` parameter value with the name you want to use. Replace the `metadata.namespace:` parameter value with the namespace you want to use. The `spec.targetRef.sectionName:` parameter value must be the same as name of the listener on the gateway. In this example, `mcp` is used. The `spec.targetRef.namespace:` value must be the namespace of the `Gateway` object where you created your listener. In this example, `<gateway_system>` is used. The value of the `sectionName:` parameter must match the listener `name:` value defined on your `Gateway` object in the `<gateway_system>` namespace. In this example, `mcp` is used. The default setting of `spec.httpRouteManagement: Enabled` means automatically maintained `HTTPRoute` objects to ensure that traffic for discovered MCP tools is correctly routed through the `Gateway` object. If you require a customized `HTTPRoute` CR, set the `spec.httpRouteManagement:` field value to `Disabled`.
2. Apply the `MCPGatewayExtension` CR by running the following command: `$ oc apply -f <mcp_gateway_one>` Replace `<mcp_gateway_one>` with name you used.
3. Wait for the `MCPGatewayExtension` controller to be ready by running the following command: `$ oc wait --for=condition=Ready mcpgatewayextension/<mcp_gateway_one> -n <mcp_system>` Replace `<mcp_gateway_one>` with name you used. Replace `<mcp_system>` with name of your MCP gateway deployment. **Example successful output** `mcpgatewayextension.mcp.kuadrant.io/mcp-gateway-one condition met` **Example failure output** `error: timed out waiting for the condition on mcpgatewayextensions/mcp-gateway-one`

**Verification**

1. Verify that the automatic `HTTProute` object is created by running the following command: `$ oc get httproute mcp-gateway-route -n mcp-system` **Example output** `NAME HOSTNAMES AGE mcp-gateway-route ["mcp.example.com"] 5m`
2. Verify that the Envoy filter exists in the same namespace as the `Gateway` object by running the following command: `$ oc get envoyfilter -n <gateway_namespace> -l app.kubernetes.io/managed-by=mcp-gateway-controller` Replace `<gateway_namespace>` with the name of your `Gateway` CR namespace.

#### 1.5.1. The MCPGatewayExtension custom resource API referenceCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

You can use the following API reference information for each MCP gateway `MCPGatewayExtension` custom resource (CR).

| **Field** | **Type** | **Required** | **Description** |
|---|---|---|---|
| `spec` | [MCPGatewayExtensionSpec](https://github.com/Kuadrant/mcp-gateway/blob/main/docs/reference/mcpgatewayextension.md#mcpgatewayextensiontargetreference) | Yes | The specification for MCPGatewayExtension custom resource |
| `status` | [MCPGatewayExtensionStatus](https://github.com/Kuadrant/mcp-gateway/blob/main/docs/reference/mcpgatewayextension.md#mcpgatewayextensionstatus) | No | The status for the custom resource |

| **Field** | **Type** | **Required** | **Description** |
|---|---|---|---|
| `targetRef` | [MCPGatewayExtensionTargetReference](https://github.com/Kuadrant/mcp-gateway/blob/main/docs/reference/mcpgatewayextension.md#mcpgatewayextensiontargetreference) | Yes | The Gateway listener to extend with MCP protocol support |
| `publicHost` | String | No | Overrides the public host derived from the listener hostname. Use when the listener has a wildcard and you need a specific host |
| `privateHost` | String | No | Overrides the internal host used for hair-pinning requests back through the gateway. Defaults to `<gateway>-istio.<ns>.svc.cluster.local:<port>`, with an `https://` scheme prefix when the targeted Gateway listener uses the HTTPS protocol. The supplied value is honoured verbatim, so an operator can include a scheme, for example, `https://my-gw:443`, or pin to a different port. |
| `backendPingIntervalSeconds` | Integer | No | How often (in seconds) the broker pings upstream MCP servers. Min: 10, Max: 7200, Default: 60 |
| `trustedHeadersKey` | [TrustedHeadersKey](https://github.com/Kuadrant/mcp-gateway/blob/main/docs/reference/mcpgatewayextension.md#trustedheaderskey) | No | Configures trusted-header key pair for JWT-based tool filtering. When set, the public key secret is injected into the broker deployment with the `TRUSTED_HEADER_PUBLIC_KEY` environment variable. |
| `httpRouteManagement` | String | No | Controls whether the operator manages the gateway `HTTPRoute` CR. The default value is `Enabled`: creates and manages the `HTTPRoute` CR. `Disabled`: does not create an `HTTPRoute` CR. Disabling does not delete a route that was created before. |
| `sessionStore` | [SessionStore](https://github.com/Kuadrant/mcp-gateway/blob/main/docs/reference/mcpgatewayextension.md#sessionstore) | No | References a secret for Redis-based session storage. When not set, in-memory session storage is used. |
| `urlElicitation` | String | No | Controls URL-based token elicitation. `Enabled`: creates a separate `/tokens` HTTPRoute and passes `--enable-url-elicitation` to the broker. `Disabled` (default): no `/tokens` route is created. |

| **Field** | **Type** | **Required** | **Description** |
|---|---|---|---|
| `group` | String | Yes | Group of the target resource. Default: `gateway.networking.k8s.io` |
| `kind` | String | Yes | Kind of the target resource. Default: `Gateway` |
| `name` | String | Yes | Name of the target Gateway |
| `namespace` | String | No | Namespace of the target Gateway. Defaults to the MCPGatewayExtension namespace. Cross-namespace references require a ReferenceGrant |
| `sectionName` | String | Yes | Name of a listener on the target Gateway. The controller reads the listener’s port and hostname to configure the MCP Gateway instance |

| **Field** | **Type** | **Required** | **Description** |
|---|---|---|---|
| `secretName` | String | Yes | Name of the secret containing the PEM-encoded public key used by the broker to verify trusted-header JWTs. The secret must have a data entry with key `key`. When `generate` is `Enabled`, the operator creates this secret |
| `generate` | String | No | Controls whether the operator generates an ECDSA P-256 key pair. `Enabled`: creates `<secretName>` (public key) and `<secretName>-private` (private key) with owner references. `Disabled` (default): the secret must already exist. Changing this field requires deleting the existing secrets first to ensure the keys are a matching pair |

| **Field** | **Type** | **Required** | **Description** |
|---|---|---|---|
| `secretName` | String | Yes | Name of the secret containing a `CACHE_CONNECTION_STRING` data entry. The value should be a Redis connection string such as `redis://<user>:<pass>@<host>:<port>/<db>`. The secret must exist in the same namespace as the `MCPGatewayExtension` CR and must have the label `mcp.kuadrant.io/secret: "true"`. Injected as `CACHE_CONNECTION_STRING` environment variable into the MCP broker-router component deployment. |

| **Field** | **Type** | **Required** | **Description** |
|---|---|---|---|
| `conditions` | [Kubernetes meta/v1.Condition](https://pkg.go.dev/k8s.io/apimachinery/pkg/apis/meta/v1#Condition) | Yes | List of conditions that define the status of the resource |

| **Type** | **Description** |
|---|---|
| `Ready` | Indicates whether the `MCPGatewayExtension` is fully configured as follows: the broker-router deployment is running, the EnvoyFilter is applied, and trusted headers, if configured, are valid. |

| **Reason** | **Description** |
|---|---|
| `ValidMCPGatewayExtension` | The `MCPGatewayExtension` is valid and ready. |
| `InvalidMCPGatewayExtension` | Invalid configuration detected. |
| `ReferenceGrantRequired` | A `ReferenceGrant` is missing for a cross-namespace `Gateway` reference. |
| `DeploymentNotReady` | The broker-router deployment is not ready. |
| `SecretNotFound` | A referenced secret is missing, specifically the trusted headers or session store. |
| `SecretInvalid` | A referenced secret lacks the required data entry: `key` for trusted headers, `CACHE_CONNECTION_STRING` for session store. |

#### 1.5.2. Automatically created HTTPRoute exampleCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

Applying the `MCPGatewayExtension` custom resources (CR) generates an automatic `HTTPRoute` CR. The following is an example of the route.

**Example automatically generated `HTTPRoute` CR**

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: mcp-gateway-route
  namespace: mcp-gateway-namespace
spec:
  parentRefs:
  - name: mcp-gateway
    namespace: gateway-namespace
    sectionName: mcp
  rules:
  - matches:
    - path:
        type: PathPrefix
        value: /mcp
    backendRefs:
    - name: mcp-gateway
      port: 8080
```

- The value of the `spec.parentRefs.name:` parameter matches your `Gateway` CR name.
- The value of the `spec.parentRefs.namespace:` parameter matches your `Gateway` namespace.
- The value of the `spec.parentRefs.sectionName:` parameter matches the `spec.listeners[*].name` value of your `Gateway` object listener.
- The value of the `spec.rules.backendRefs.name:` is the Kubernetes service for your MCP gateway.
- The value of the `spec.rules.backendRefs.port:` is the port that the MCP gateway is listening on.

### 1.6. Apply a ReferenceGrant custom resourceCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

You can isolate teams within a single cluster by applying team-specific `MCPGatewayExtension` custom resources (CRs) in individual namespaces that all target a shared `Gateway` object. When you apply an `MCPGatewayExtension` CR in a different namespace than the `Gateway` CR, you must then create a `ReferenceGrant` in the namespace of the gateway to give access.

**Prerequisites**

- You installed OpenShift Container Platform.
- You installed OpenShift CLI (`oc`).
- You installed the MCP gateway Operator.
- You configured at least one listener.

**Procedure**

1. Create a `ReferenceGrant` CR by using the following example as a template: **Example `ReferenceGrant` CR** `apiVersion: gateway.networking.k8s.io/v1beta1 kind: ReferenceGrant metadata: name: <allow_team_a> namespace: gateway-system spec: from: - group: mcp.kuadrant.io kind: MCPGatewayExtension namespace: <team_a> to: - group: gateway.networking.k8s.io kind: Gateway` Replace the `metadata.name:` value with the name that you want to use. Replace the `spec.from.namespace:` value with the namespace where the `MCPGatewayExtension` CR is applied.
2. Apply the CR by running the following command: `$ oc apply -f <allow_team_a>` Replace `<allow_team_a>` with name you used.

### 1.7. DNS management with the MCP gatewayCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

You can use a variety of options to enable the resolution of `hostnames` associated within your `Gateway` object listeners, depending on the operating environment and targeted hostname.

For example, if the `hostname` is within the DNS zone defined by a `dns.config.openshift.io/cluster` resource, you can use the OpenShift Cluster Ingress Operator to register the IP address of the `Gateway` object in the associated cloud DNS provider. You must create the `Gateway` object in the namespace where the `IngressController` object is applied.

In environments where OpenShift Container Platform is not connected to a cloud provider, you must take additional steps to manage how the `Gateway` object is exposed outside the cluster and how traffic is resolved. You can use MetalLB to advertise IP addresses associated with the `Gateway` object. You can then either perform DNS registration manually, or use automation, such as the ExternalDNS Operator.

When `Gateway` and `MCPGatewayExtension` objects are applied in different namespaces, such as `openshift-ingress` and `mcp-system`, you must create a `ReferenceGrant` custom resource for cross-namespace communication.

### 1.8. Apply a customized HTTPRoute objectCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

In many production environments, you are likely to require a custom `HTTPRoute` object for your MCP gateway.

For example, if any of the following situations apply, use a custom HTTP route:

- An identity provider protects your MCP gateway.
- You have a web-based AI chat interface that requires cross-origin resource sharing (CORS) headers so that one domain can talk to the other.
- You need additional path rules for things such as version switching, health check services, and tool dashboards.

**Prerequisites**

- You installed OpenShift Container Platform.
- You installed OpenShift CLI (`oc`).
- You installed the MCP gateway Operator.
- You configured at least one listener.
- You created a `MCPGatewayExtension` custom resource (CR).

**Procedure**

1. If you have not already done so, disable automatic route creation on your corresponding `MCPGatewayExtension` object by running the following command: `$ oc patch mcpgatewayextension -n <mcp_system> <extension_name> \ --type merge -p '{"spec":{"httpRouteManagement":"Disabled"}}'` Replace `<mcp_system>` with the namespace where MCP gateway is installed. Replace `<extension_name>` with the name of your `MCPGatewayExtension` CR.
2. Create your customized `HTTPRoute` CR by using the following template: **Example customized `HTTPRoute` CR** `apiVersion: gateway.networking.k8s.io/v1 kind: HTTPRoute metadata: name: <mcp_route_custom> namespace: <mcp_system> spec: parentRefs: - name: <gateway_name> namespace: <gateway_namespace> sectionName: <mcp_gateway_listener> hostnames: - <'mcp.example.com'> rules: - matches: - path: type: PathPrefix value: /mcp filters: - type: ResponseHeaderModifier responseHeaderModifier: add: - name: Access-Control-Allow-Origin value: "*" - name: Access-Control-Allow-Methods value: "GET, POST, PUT, DELETE, OPTIONS, HEAD" - name: Access-Control-Allow-Headers value: "Content-Type, Authorization, Accept, Origin, X-Requested-With" - name: Access-Control-Max-Age value: "3600" - name: Access-Control-Allow-Credentials value: "true" backendRefs: - name: <mcp_gateway> port: 8080 - matches: - path: type: PathPrefix value: </.well_known/oauth_protected_resource> backendRefs: - name: <mcp_gateway> port: 8080` Replace the `metadata.name:` value with the name that you want to use. Replace the `metadata.namespace:` value with the namespace that you want to use. Replace the `spec.targetRef.sectionName:` parameter value with the MCP `Gateway` object listener. Replace the `spec.parentRefs.name:` value the name that you want to use. Replace `spec.parentRefs.namespace:` value with the namespace that you want to use. Replace the `spec.hostnames:` value or list with the values you want to use. Replace the `spec.rules.matches.path.value:` value with the URL path where you want to have your `Gateway` object available. Replace the `spec.rules.backend.Refs.name:` value with the name of your MCP gatewayoyment.
3. Apply the CR by running the following command: `$ oc apply -f <mcp_route_custom>` Replace `<mcp_route_custom>` with the name that you used for your `HTTPRoute` CR.
4. Delete the automatically created `HTTPRoute` CRs by running the following command: `$ oc delete httproute mcp-gateway-route -n mcp-system --ignore-not-found` Important If you do not delete existing `HTTPRoute` CRs, the Gateway API chooses one based on a `spec`-defined precedence chain used when multiple `HTTPRoute` CRs match the same request.

### 1.9. Verify that an MCP endpoint is accessible through your MCP gatewayCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

You can verify that your MCP gateway is reaching your Model Context Protocol (MCP) endpoint by running a curl command to check for communication.

**Prerequisites**

- You completed all of the installation steps.

**Procedure**

- Verify that the MCP endpoint is accessible through your MCP gateway instance by running the following command: `$ curl -X POST http://<mcp.example.com:port/mcp> \ -H "Content-Type: application/json" \ -H "Accept: application/json, text/event-stream" \ -d '{"jsonrpc": "2.0", "id": 1, "method": "initialize"}'` Replace `<mcp.example.com:port/mcp>` with your `<hostname_value/endpoint_name>`. **Example output** `{"jsonrpc":"2.0","id":1,"result":{"protocolVersion":"2025-11-25","capabilities":{"tools":{"listChanged":true}},"serverInfo":{"name":"Kuadrant MCP Gateway","version":"0.6.0"}}}`

### 1.10. Additional resourcesCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

- [Register on-premise MCP servers](https://docs.redhat.com/en/documentation/red_hat_connectivity_link/1.4/html-single/register_mcp_servers_and_create_policies/#mcp-gateway-register-on-prem-mcp-servers)
- [Register external MCP servers](https://docs.redhat.com/en/documentation/red_hat_connectivity_link/1.4/html-single/register_mcp_servers_and_create_policies/#mcp-gateway-register-ext-mcp-servers)

## Chapter 2. Deploy isolated MCP gateway instancesCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

You can deploy multiple MCP gateway instances within a single cluster to isolate traffic between teams. Each instance uses a single `MCPGatewayExtension` custom resource (CR) to manage associated MCP servers.

Important

MCP gateway is a Technology Preview feature only. Technology Preview features are not supported with Red Hat production service level agreements (SLAs) and might not be functionally complete. Red Hat does not recommend using them in production. These features offer early access to upcoming product features, enabling customers to test functionality and give feedback during the development process.

For more information about the support scope of Red Hat Technology Preview features, see [Technology Preview Features Support Scope](https://access.redhat.com/support/offerings/techpreview/).

### 2.1. How isolated MCP gateway deployment worksCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

By using isolated MCP gateway deployments, different teams can manage their own Model Context Protocol (MCP) servers independently. Each isolated MCP gateway deployment uses a single `MCPGatewayExtension` custom resource (CR).

You can deploy more than one MCP gateway instance within a single cluster by using more than one `Gateway` CR. You must use one `MCPGatewayExtension` CR for each `Gateway` CR.

Each deployment of the MCP gateway manages its associated MCP servers by using the `MCPGatewayExtension` CR in the following ways:

- Defines which `Gateway` object the MCP gateway instance is responsible for.
- Determines where configuration `Secret` objects are created.
- Enables isolation by allowing multiple MCP gateway instances in different namespaces to target different `Gateway` objects.

For example, Team A and Team B share a single, cluster-wide MCP gateway controller. Each team namespace has a different `Gateway` object, uses different Secrets, and has different `MCPServerRegistration` CRs.

- `MCPGatewayExtension` CR targeting `Gateway` A
- MCP broker and router
- Config Secret
- `MCPServerRegistration` CRs

- `MCPGatewayExtension` CR targeting `Gateway` B
- MCP broker and router
- Config Secret
- `MCPServerRegistration` CRs

#### 2.1.1. Important considerationsCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

One `MCPGatewayExtension` CR per namespace Each namespace can have only one `MCPGatewayExtension` CR. The controller writes configuration to a well-known `Secret` object name. More than one extension in the same namespace causes them to overwrite each other. One `MCPGatewayExtension` CR per `Gateway` object and listener Only one `MCPGatewayExtension` CR can target a specified listener for a given `Gateway` object. When more than one extension targets the same `Gateway` object, the controller marks newer ones as `Ready: False`, with a message starting with `conflict: `. The oldest extension by creation timestamp takes precedence. Cross-namespace `Gateway` object references require a `ReferenceGrant` CR The `ReferenceGrant` CR must exist in the target `Gateway` object namespace.

### 2.2. Deploy isolated MCP gateway instancesCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

You can deploy more than one isolated MCP gateway instance, each with its own `Gateway` object, `MCPGatewayExtension` custom resource (CR), and `ReferenceGrant` CR. To get started, create an isolated instance for a team. Repeat this procedure for each team that you need to isolate.

**Prerequisites**

- You installed OpenShift Container Platform.
- You installed OpenShift CLI (`oc`).
- You installed the MCP gateway in a cluster-central namespace.
- You configured at least one listener on the `Gateway` object applied in your central namespace.
- You set up multi-tenancy on your OpenShift Container Platform cluster.

**Procedure**

1. Get the hostname for Team A by running the following command: `$ echo "team-a.apps.$(oc get dns cluster -o jsonpath='{.spec.baseDomain}')"`
2. Create a team `Gateway` object for Team A by using the following example: `apiVersion: gateway.networking.k8s.io/v1 kind: Gateway metadata: name: <team_a_mcp_gateway> namespace: <gateway_system> spec: gatewayClassName: openshift-default listeners: - name: mcp hostname: <team_a_hostname> port: 443 protocol: HTTPS allowedRoutes: namespaces: from: All tls: certificateRefs: - group: '' kind: Secret name: default-ingress-cert mode: Terminate` Replace the `metadata.name` value with the name you want to use. If you want your central platform team to manage network infrastructure, TLS certificates, and public IP address allocations, use the same value for `metadata.namespace` as the cluster-wide `Gateway` object. If you want Team A to own everything from the network entry point to their MCP server pods, apply the `Gateway` object directly inside `<team_a>` in the `metadata.namespace` parameter. Replace the value of `spec.listeners.hostname` with the hostname for Team A.
3. Apply the `Gateway` CR by running the following command: `$ oc apply -f <team_a_mcp_gateway.yaml>` Replace `<team_a_mcp_gateway.yaml>` with the filename you used.
4. Verify the Team A `Gateway` object by running the following command: `$ oc get gateway <team_a_mcp_gateway> -n <gateway_system>` Replace with the Team A `Gateway` object name. Replace with the namespace where the Team A `Gateway` object is applied.
5. Create an `MCPGatewayExtension` CR for Team A to associate the namespace with the team `Gateway` object by using the following example: `apiVersion: mcp.kuadrant.io/v1alpha1 kind: MCPGatewayExtension metadata: name: <team_a_mcp_gateway_ext> namespace: <team_a> spec: targetRef: group: gateway.networking.k8s.io kind: Gateway name: <team_a_mcp_gateway> namespace: <gateway_system> sectionName: mcp` Replace the `metadata.name` value with the name you want to use. Replace the `metadata.namespace` value with the team namespace. Replace the `spec.targetRef.name` value with the name of the team `Gateway` object. Replace the `spec.targetRef.namespace` value with the name of the `Gateway` object namespace. Important You can create several `Gateway` objects in the same namespace, but you must only reference one `Gateway` object one time in your `MCPGatewayExtension` CRs.
6. Apply the `MCPGatewayExtension` CR by running the following command: `$ oc apply -f <team_a_mcp_gateway_ext.yaml>` Replace `<team_a_mcp_gateway_ext.yaml>` with the filename you used.
7. If you are using the central `Gateway` object namespace, create a `ReferenceGrant` CR in the `Gateway` object namespace by using the following example: `apiVersion: gateway.networking.k8s.io/v1beta1 kind: ReferenceGrant metadata: name: _<team_a_ref_grant>_ namespace: _<gateway_system>_ spec: from: - group: mcp.kuadrant.io kind: MCPGatewayExtension namespace: _<team_a>_ to: - group: gateway.networking.k8s.io kind: Gateway name: _<team_a_mcp_gateway>_` Replace the `metadata.name` value with the name you want to use. Replace the `metadata.namespace` value with the namespace where your `Gateway` object is applied. Replace the `spec.from.namespace` value with the team namespace. Replace the `spec.to.name` value with the team `Gateway` object name.
8. Apply the `ReferenceGrant` CR by running the following command: `$ oc apply -f <team_a_ref_grant.yaml>` Replace `<team_a_ref_grant.yaml>` with the filename you used.
9. Verify the team `MCPGatewayExtension` CR by running the following command: `$ oc wait --for=condition=Ready mcpgatewayextension/<team_a_mcp_gateway_ext> -n <team_a> --timeout=60s` Replace `<team_a_mcp_gateway_ext>` with the name of the extension. Replace `<team_a>` with the team namespace.
10. Verify that a pod prefixed `mcp-gateway-` in the team namespace is running by using the following command: `$ oc get pods -n <team_a>` Replace `<team_a>` with the team namespace.

**Next steps**

- Repeat the steps for additional teams by creating the namespace, `Gateway` object, `MCPGatewayExtension` CR, and `ReferenceGrant` CR with the relevant team values. For example, "Team B", and so on.

### 2.3. Expose isolated MCP gateway instances externallyCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

After you deploy isolated MCP gateway instances, you can expose each `Gateway` object externally by creating OpenShift Container Platform routes with TLS termination. Repeat these steps for each team.

**Prerequisites**

- You installed OpenShift Container Platform.
- You installed OpenShift CLI (`oc`).
- You deployed an isolated MCP gateway instance for a team.

**Procedure**

1. Create an OpenShift Container Platform route for the Team A `Gateway` object by using the following example: `apiVersion: route.openshift.io/v1 kind: Route metadata: name: <team_a_route> namespace: <gateway_system> spec: host: <team_a_host> tls: insecureEdgeTerminationPolicy: Redirect termination: edge port: targetPort: mcp to: kind: Service name: <team_a_mcp_gateway>-openshift-default weight: 100 wildcardPolicy: None` Replace the `metadata.name` value with the route name that you want to use. Replace the `metadata.namespace` value with the namespace where the `Gateway` object is applied. Replace the value of `spec.host` with the hostname for the team you are making the route for. Replace the value of `spec.to.name` with the `Gateway` object name and `gatewayClassName` value.
2. Apply the CR by running the following command: `$ oc apply -f <team_a_route.yaml>` Replace `<team_a_route.yaml>` with the name that you used for your `Route` CR.
3. Verify that the router has successfully admitted the route and mapped it to active endpoints by running the following command: `$ oc describe route <team_a_route> -n <gateway_system>` Replace `<team_a_route>` with the name of the route. Replace `<gateway_system>` with the namespace where the `Gateway` object is applied.

**Next steps**

Register MCP servers with each `Gateway` object. When registering MCP servers, ensure that each `HTTPRoute` CR `parentRef` targets the correct `Gateway` object, for example:

- Team A instance: `team_a_gateway` in the `gateway_system` namespace.

### 2.4. Additional resourcesCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

- [Troubleshoot isolated MCP gateway deployments](https://docs.redhat.com/en/documentation/red_hat_connectivity_link/1.4/html-single/troubleshoot/#mcp-gateway-ts-isolated-deployment)
- [Register on-premise MCP servers](https://docs.redhat.com/en/documentation/red_hat_connectivity_link/1.4/html-single/register_mcp_servers_and_create_policies/#mcp-gateway-register-on-prem-mcp-servers)
- [Register external MCP servers](https://docs.redhat.com/en/documentation/red_hat_connectivity_link/1.4/html-single/register_mcp_servers_and_create_policies/#mcp-gateway-register-ext-mcp-servers)

## Legal NoticeCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

Copyright Empty© Red Hat.

Except as otherwise noted below, the text of and illustrations in this documentation are licensed by Red Hat under the Creative Commons Attribution–Share Alike 3.0 Unported license . If you distribute this document or an adaptation of it, you must provide the URL for the original version.

Red Hat, as the licensor of this document, waives the right to enforce, and agrees not to assert, Section 4d of CC-BY-SA to the fullest extent permitted by applicable law.

Red Hat, the Red Hat logo, JBoss, Hibernate, and RHCE are trademarks or registered trademarks of Red Hat, LLC. or its subsidiaries in the United States and other countries.

Linux® is the registered trademark of Linus Torvalds in the United States and other countries.

XFS is a trademark or registered trademark of Hewlett Packard Enterprise Development LP or its subsidiaries in the United States and other countries.

The OpenStack® Word Mark and OpenStack logo are trademarks or registered trademarks of the Linux Foundation, used under license.

All other trademarks are the property of their respective owners.
