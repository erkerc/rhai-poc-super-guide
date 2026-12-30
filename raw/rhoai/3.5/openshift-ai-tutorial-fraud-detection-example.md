---
source: rhoai
kind: product-docs
product: Red Hat OpenShift AI Self-Managed
version: 3.5
title: OpenShift AI tutorial - Fraud detection example
url: "https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.5/html-single/openshift_ai_tutorial_-_fraud_detection_example/index"
tokens: 17826
---

# OpenShift AI tutorial - Fraud detection example

---

Red Hat OpenShift AI Self-Managed 3.5

## Use OpenShift AI to train and deploy an example fraud detection model

Legal Notice

**Abstract**

Step-by-step guidance for using OpenShift AI to train an example model in JupyterLab, deploy the model, refine the model by using automated pipelines, and train the model by using distributed computing frameworks.

---

## PrefaceCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

This tutorial guides you through an end-to-end fraud detection workflow using Red Hat OpenShift AI.

## Chapter 1. IntroductionCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

Welcome! In this tutorial, you learn how to use data science, artificial intelligence (AI), and machine learning (ML) in an OpenShift development workflow.

You complete the following tasks in Red Hat OpenShift AI without installing any software on your computer:

- Explore a pre-trained fraud detection model by using a Jupyter notebook.
- Deploy the model by using OpenShift AI model serving.
- Refine and train the model by using automated pipelines.
- Learn how to train the model by using distributed computing frameworks.
- Implement machine learning features to ensure consistency between training and inference.

### 1.1. Understand the fraud detection modelCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

The example fraud detection model monitors credit card transactions for potential fraudulent activity. It analyzes the following credit card transaction details:

- The geographical distance from an earlier credit card transaction.
- The price of the current transaction, compared to the median price of all the transactions.
- Whether the user completed the transaction by using the hardware chip in the credit card, by entering a PIN number, or by making an online purchase.

Based on this data, the model outputs the likelihood of the transaction being fraudulent.

### 1.2. PrerequisitesCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

You must have access to an OpenShift cluster which has Red Hat OpenShift AI installed.

Important

If your cluster uses self-signed certificates, before you begin the tutorial, your OpenShift AI administrator must add self-signed certificates for OpenShift AI as described in the *Working with certificates* documentation.

If you’re ready, start the tutorial by navigating to the OpenShift AI dashboard.

**Additional resources**

- [Working with certificates](https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/latest/html/installing_and_uninstalling_openshift_ai_self-managed/working-with-certificates_certs)

## Chapter 2. Setting up a project and storageCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

Set up a project and storage as part of the fraud detection tutorial.

### 2.1. Navigate to the OpenShift AI dashboardCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

You can access the OpenShift AI dashboard from the OpenShift console. From the dashboard, you can verify that the installed OpenShift AI version matches the version used in this tutorial.

**Procedure**

1. After you log in to the OpenShift console, click the application launcher icon on the header. ![OpenShift AI dashboard link](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/d2eb6844c6b592eef2773144a8bb75af/t-fdt-ocp-console-ds-tile.png)
2. Log in to the OpenShift AI dashboard by using your OpenShift credentials. OpenShift AI uses the same credentials as OpenShift for the dashboard, notebooks, and all other components. The OpenShift AI dashboard shows the **Home** page. Note You can navigate back to the OpenShift console by clicking the application launcher. ![OpenShift console link](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/9e5e93bd2563331b2ea13168fe31b2bf/t-fdt-ds-console-ocp-tile.png) For now, stay in the OpenShift AI dashboard.
3. Make sure that the version of this tutorial matches the OpenShift AI version on your cluster. Red Hat OpenShift AI 3.5 is the version described in this tutorial. To find the OpenShift AI version for your cluster: In the top navigation bar of the OpenShift AI dashboard, next to your username, click the help icon ( ![Help icon](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/f51bc99ab756a783873cbbffe4ceac4d/t-fdt-rhoai-help-icon.png) ) and then select **About**. The **About** page shows the installed version.
4. Check the [Red Hat OpenShift AI Supported Configurations for 3.x](https://access.redhat.com/articles/rhoai-supported-configs-3.x) page to verify that your installed version is a supported version.
5. If this version of the tutorial does not match the installed version, access the matching version of the tutorial: Navigate to the [Red Hat OpenShift AI documentation page](https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed). Select the matching version from the drop-down list.

**Next step**

Create your project

### 2.2. Create your projectCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

To implement a data science workflow, you must create a project as described in the following procedure. Projects help your team to organize and work together on resources within separated namespaces. From a project, you can create many workbenches, each with its own IDE environment (for example, JupyterLab), and each with its own connections and cluster storage. In addition, the workbenches can share models and data with pipelines and model servers.

**Prerequisites**

- You have logged in to **Red Hat OpenShift AI**.

**Procedure**

1. From the left navigation menu, select **Projects**. This page lists any existing projects that you have access to. You can select an existing project (if any) or create a new one.
2. Click **Create project**. Note You can start a Jupyter notebook by clicking the **Start basic workbench** button. However, in that case, it is a one-off Jupyter notebook run in isolation.
3. In the **Create project** modal, enter a display name and description. ![New project form](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/52bf517e6fd7d56f4754379efb7cd1e3/t-fdt-ds-project-new-form.png) Note If you are sharing an environment where several users who are following this tutorial at the same time, enter a unique display name for your project, for example: “Fraud detection <username>” and replace <username> with your name.
4. Click **Create**.

**Verification**

Your project opens in the dashboard.

You can click the tabs to view more information about the project components and project access permissions:

![New project](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/c3fc7eb66bec3e64f52799ec9f246358/t-fdt-ds-project-new.png)

- **Workbenches** are instances of your development and experimentation environment. They typically contain individual development environments (IDEs), such as JupyterLab, RStudio, and Code Server.
- **Pipelines** are a structured series of processes that collect, process, analyze, and visualize data. With AI pipelines, you can automate the execution of notebooks and Python code. By using pipelines, you can run long training jobs or retrain your models on a schedule without having to manually run them in a notebook.
- **Deployments** for quickly serving a trained model. A model server is a container image for a machine learning model. It exposes APIs to receive data, run the data through a trained model, and delivers a result (for example, a fraud alert).
- **Cluster storage** is a persistent volume that retains the files and data you’re working on within a workbench. A workbench has access to one or more cluster storage instances.
- **Connections** contain object data which you can use for purposes such as configuration parameters and storing models, data, or artifacts.
- **Permissions** define which users and groups can access the project.

**Next step**

Configure storage credentials

### 2.3. Configure storage credentialsCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

Add connections to workbenches to connect your project to data inputs and object storage buckets. A connection is a resource that has the configuration parameters needed to connect to a data source or data sink, such as an AWS S3 object storage bucket.

For this tutorial, you run a provided script that creates the following local S4 storage buckets for you:

- **My Storage** - Use this bucket for storing your models and data. You can reuse this bucket and its connection for your notebooks and model servers.
- **Pipelines Artifacts** - Use this bucket as storage for your pipeline artifacts. When you create a pipeline server, you need a pipeline artifacts bucket. For this tutorial, create this bucket to separate it from the first storage bucket for clarity.

Note

Although you can use one storage bucket for both storing models and data and for storing pipeline artifacts, this tutorial follows the recommended practice of using separate storage buckets for each purpose.

The provided script also creates a connection to each storage bucket.

If you want to use your own S3-compatible object storage buckets, you can create connections to your own storage instead.

**Additional resources**

- Run an automated script for local object storage
- Create connections to your own S3-compatible object storage

#### 2.3.1. Run an automated script for local object storageCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

If you do not have your own S3-compatible storage or if you want to use a disposable local "Super Simple Storage Service" (S4) instance instead, run a script (provided in the following procedure) that automatically completes these tasks:

- Creates an S4 instance in your project.
- Creates two storage buckets in that S4 instance.
- Generates a random user id and password for your S4 instance.
- Creates two connections in your project, one for each bucket and both using the same credentials.
- Installs required network policies for service mesh functionality.

Important

The S4-based Object Storage that the script creates is **not** meant for production usage.

Note

If you want to connect to your own storage, see Create connections to your own S3-compatible object storage.

**Prerequisites**

- You must know the OpenShift resource name for your project so that you run the provided script in the correct project. To get the project’s resource name: In the OpenShift AI dashboard, select **Projects** and then click the **?** icon next to the project name. A text box opens with information about the project, including its resource name: ![Project list resource name](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/a44382366702411e685bb296667154dc/t-fdt-ds-project-list-resource-hover.png)

**Procedure**

1. In the OpenShift AI dashboard, click the application launcher icon and then select the **OpenShift Console** option. ![OpenShift Console Link](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/9a1bbfd73acc62b9be036a37c0509e24/t-fdt-ds-project-ocp-link.png)
2. In the OpenShift console, click **+** in the top navigation bar, and then click **Import YAML**. ![Add resources Icon](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/ea243b555e3963f0546442ce30c6037c/t-fdt-ocp-console-add-icon.png)
3. Click the down arrow next to the project name, and then select your project from the list of projects. If needed, type the name of your project in the **Select project** search field. ![Select a project](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/76503803481fd2fce99f9c66f3798d35/t-fdt-ocp-console-select-project.png)
4. Verify that you selected the correct project. ![Selected project](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/287373a609385241eba79701456e91ab/t-fdt-ocp-console-project-selected.png)
5. Copy the following code and paste it into the **Import YAML** editor. Note This code is the contents of the `setup-s3-job.yaml` file. It applies the `setup-s3-no-sa.yaml` file. `--- apiVersion: v1 kind: ServiceAccount metadata: name: demo-setup --- apiVersion: rbac.authorization.k8s.io/v1 kind: RoleBinding metadata: name: demo-setup-edit roleRef: apiGroup: rbac.authorization.k8s.io kind: ClusterRole name: edit subjects: - kind: ServiceAccount name: demo-setup --- apiVersion: batch/v1 kind: Job metadata: name: create-s3-storage spec: selector: {} template: spec: containers: - args: - -ec - |- echo -n 'Setting up S4 instance and connections' oc apply -f https://github.com/rh-aiservices-bu/fraud-detection/raw/main/setup/setup-s3-no-sa.yaml command: - /bin/bash image: image-registry.openshift-image-registry.svc:5000/openshift/tools:latest imagePullPolicy: IfNotPresent name: create-s3-storage restartPolicy: Never serviceAccount: demo-setup serviceAccountName: demo-setup`
6. Click **Create**.

**Verification**

1. In the OpenShift console, there is a "Resources successfully created" message and a list of the following resources: `demo-setup` `demo-setup-edit` `create-s3-storage`
2. In the OpenShift AI dashboard: Select **Projects** and then click the name of your project, **Fraud detection**. Click **Connections**. There are two connections listed: `My Storage` and `Pipeline Artifacts`. ![Connections for Fraud Detection](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/7b81877416b745da03e2fc464553ba36/t-fdt-ds-project-connections.png)

Important

If your cluster uses self-signed certificates, your OpenShift AI administrator might need to configure a certificate authority (CA) to securely connect to the S3 object storage, as described in [Accessing S3-compatible object storage with self-signed certificates](https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/latest/html/installing_and_uninstalling_openshift_ai_self-managed/working-with-certificates_certs#accessing-s3-compatible-object-storage-with-self-signed-certificates_certs) (Self-Managed).

**Next steps**

- Decide whether you want to complete the pipelines section of this tutorial. With OpenShift AI pipelines, you can automate the execution of your notebooks and Python code. You can run long training jobs or retrain your models on a schedule without having to manually run them in a notebook. If you want to complete the pipelines section of this tutorial, go to Enable AI pipelines.
- Decide whether you want to complete the *Distribute training with the Training Operator* section of this tutorial. In that section, you implement a distributed training job by using Kueue for managing job resources. If you want to complete the *Distribute training with the Training Operator* section of this tutorial, go to Set up Kueue resource.
- Otherwise, skip to Create a workbench.

#### 2.3.2. (Optional) Create connections to your own S3-compatible object storageCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

If you have existing S3-compatible storage, you can create connections to your own storage buckets instead of using the automated script for local object storage.

Note

Skip this procedure if you completed the steps in Run an automated script for local object storage.

If you have existing S3-compatible storage buckets that you want to use for this tutorial, you must create a connection to one storage bucket for saving your data and models. If you want to complete the pipelines section of this tutorial, create another connection to a different storage bucket for saving pipeline artifacts.

When you create a connection to storage in a production-ready project, follow these security guidelines:

- Store credentials in secrets rather than plaintext.
- Use least-privilege access policies for S3 buckets.
- Rotate access keys periodically.

**Prerequisites**

To create connections to your existing S3-compatible storage buckets, you need the following credential information for the storage buckets:

- Endpoint URL
- Access key
- Secret key
- Region
- Bucket name

If you do not have this information, contact your storage administrator.

**Procedure**

1. Create a connection for saving your data and models: In the OpenShift AI dashboard, navigate to the page for your project. Click the **Connections** tab, and then click **Create connection**. ![Add connection](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/55adbb5bc5c452a2f585df963a328607/t-fdt-ds-project-add-dc.png) In the **Add connection** modal, for the **Connection type** select **S3 compatible object storage - v1**. Complete the **Add connection** form and name your connection **My Storage**. This connection is for saving your personal work, including data and models. ![Add my storage form](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/cdd5a895c1ba10ec89edae0420605747/t-fdt-ds-project-my-storage-form.png) Click **Create**.
2. Create a connection for saving pipeline artifacts: Note If you do not intend to complete the pipelines section of the tutorial, you can skip this step. Click **Add connection**. Complete the form and name your connection **Pipeline Artifacts**. ![Add pipeline artifacts form](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/a077967400c640ff5a2262ff0040db58/t-fdt-ds-project-pipeline-artifacts-form.png) Click **Create**.

**Verification**

In the **Connections** tab for the project, check to see that your connections are listed.

![List of project connections](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/7b81877416b745da03e2fc464553ba36/t-fdt-ds-project-connections.png)

Important

If your cluster uses self-signed certificates, your OpenShift AI administrator might need to provide a certificate authority (CA) to securely connect to the S3 object storage, as described in [Accessing S3-compatible object storage with self-signed certificates](https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/latest/html/installing_and_uninstalling_openshift_ai_self-managed/working-with-certificates_certs#accessing-s3-compatible-object-storage-with-self-signed-certificates_certs) (Self-Managed).

**Next steps**

- Decide whether you want to complete the pipelines section of this tutorial. With OpenShift AI pipelines, you can automate the execution of your notebooks and Python code. You can run long training jobs or retrain your models on a schedule without having to manually run them in a notebook. If you want to complete the pipelines section of this tutorial, go to Enable AI pipelines.
- Decide whether you want to complete the *Distribute training with the Training Operator* section of this tutorial. In that section, you implement a distributed training job by using Kueue for managing job resources. If you want to complete the *Distribute training with the Training Operator* section of this tutorial, go to Set up Kueue resource.
- Otherwise, skip to Create a workbench.

### 2.4. (Optional) Enable AI pipelinesCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

You must prepare your tutorial environment to use ai pipelines.

Note

If you do not intend to complete the pipelines section of this tutorial, you can skip to the next section, Set up Kueue resource.

Later in this tutorial, you implement an example pipeline by using the JupyterLab Elyra extension. Elyra enables you to create a visual, end-to-end pipeline workflow that runs in OpenShift AI.

**Prerequisites**

- You have installed local object storage buckets and created connections, as described in Configure storage credentials.

**Procedure**

1. In the OpenShift AI dashboard, on the **Fraud Detection** page, click the **Pipelines** tab.
2. Click **Configure pipeline server**. ![Create pipeline server button](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/c58a367bb7f96d8a8a05b0c0b6270f61/t-fdt-ds-project-create-pipeline-server.png)
3. In the **Configure pipeline server** form, click **Autofill from connection** and then click **Pipeline Artifacts**. The **Configure pipeline server** form fills with credentials for the connection. ![Selecting the Pipeline Artifacts connection](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/010fc6c667cc6a0df025375bb975ef68/t-fdt-ds-project-create-pipeline-server-form.png)
4. In the **Advanced Settings** section, leave the default values.
5. Click **Configure pipeline server**.
6. Wait until the loading spinner disappears and **Start by importing a pipeline** is displayed. Important You must wait until the pipeline configuration is complete before you continue and create your workbench. If you create your workbench before the pipeline server is ready, your workbench cannot submit pipelines to it. You can click **View progress and event logs**. If you have waited more than 5 minutes, and the pipeline server configuration does not complete, you can click **Cancel pipeline server setup** and create it again. You can also ask your OpenShift AI administrator to verify that they applied self-signed certificates on your cluster as described in [Working with certificates](https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/latest/html/installing_and_uninstalling_openshift_ai_self-managed/working-with-certificates_certs) (Self-Managed).

**Verification**

1. Navigate to the **Pipelines** tab for the project.
2. Next to **Import pipeline**, click the action menu (⋮) and then select **Manage pipeline server configuration**. ![Manage pipeline server configuration](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/c57c9d98a297e64ec05de6d5ac2d2840/t-fdt-ds-project-pipeline-server-view.png) An information box opens and displays the object storage connection information for the pipeline server.

**Next step**

If you want to complete the *Distribute training with the Training Operator* section of this tutorial, go to Set up Kueue resource.

Otherwise, skip to Create a workbench.

### 2.5. (Optional) Set up Kueue resourcesCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

Distributed training in OpenShift AI uses the Red Hat build of Kueue for admission and scheduling. Before you run the Ray or Training Operator examples in this tutorial, a cluster administrator must install and configure the Red Hat build of Kueue Operator as described in [Kueue workflow](https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.5/html/managing_openshift_ai/managing-workloads-with-kueue#kueue-workflow_kueue).

Also, you must prepare your tutorial environment so that you can use Kueue for distributing training with the Training Operator.

In the *Distribute training with the Training Operator* section of this tutorial, you implement a distributed training job by using Kueue for managing job resources. With Kueue, you can manage cluster resource quotas and how different workloads consume them.

Note

If you do not intend to use Kueue to schedule your training jobs in the *Distribute training with the Training Operator* section of this tutorial, skip this procedure and continue to the next section, Create a workbench.

**Procedure**

1. In the OpenShift AI dashboard, click the application launcher icon and then select the **OpenShift Console** option. ![OpenShift Console Link](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/9a1bbfd73acc62b9be036a37c0509e24/t-fdt-ds-project-ocp-link.png)
2. In the OpenShift console, click **+** in the top navigation bar, and then click **Import YAML**. ![Add resources Icon](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/ea243b555e3963f0546442ce30c6037c/t-fdt-ocp-console-add-icon.png)
3. Click the down arrow next to the project name, and then select your project from the list of projects. If needed, type the name of your project in the **Select project** search field. ![Select a project](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/76503803481fd2fce99f9c66f3798d35/t-fdt-ocp-console-select-project.png)
4. Verify that you selected the correct project. ![Selected project](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/287373a609385241eba79701456e91ab/t-fdt-ocp-console-project-selected.png)
5. Copy the following code and paste it into the **Import YAML** editor. `--- apiVersion: kueue.x-k8s.io/v1beta1 kind: ResourceFlavor metadata: name: default-flavor --- apiVersion: kueue.x-k8s.io/v1beta1 kind: ClusterQueue metadata: name: cluster-queue spec: namespaceSelector: {} resourceGroups: - coveredResources: ["cpu", "memory"] flavors: - name: "default-flavor" resources: - name: "cpu" nominalQuota: 4 - name: "memory" nominalQuota: 8Gi --- apiVersion: kueue.x-k8s.io/v1beta1 kind: LocalQueue metadata: name: local-queue spec: clusterQueue: cluster-queue`
6. Click **Create**.

**Verification**

- The OpenShift console displays a "Resources successfully created" message with a list of the following resources:
- `default-flavor`
- `cluster-queue`
- `local-queue`

**Next step**

Create a workbench

## Chapter 3. Creating a workbench and using notebooksCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

Create a workbench and use notebooks as part of the fraud detection tutorial.

### 3.1. Create a workbenchCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

A workbench is an instance of your development and experimentation environment. When you create a workbench, you select a workbench image that has the tools and libraries that you need for developing models.

**Prerequisites**

- You created a `My Storage` connection as described in Configure storage credentials.
- If you intend to complete the pipelines section of this tutorial, you configured a pipeline server as described in Enable AI pipelines.
- If you intend to complete the *Distribute training with the Training Operator* section of this tutorial, you completed the procedure described in Set up Kueue resource.

**Procedure**

1. Navigate to the project detail page for the project that you created in Create your project.
2. Click the **Workbenches** tab, and then click the **Create workbench** button. ![Create workbench button](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/c6fb78499030e95434c39d0b6e605962/t-fdt-ds-project-create-workbench.png)
3. Enter the name and description. ![Workbench name and description](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/dfc9374bd17a1954940c0bbe0e66a638/t-fdt-create-workbench-form-name-desc.png) Red Hat provides several supported workbench images. In the **Workbench image** section, you can select one of the default images or a custom image that an administrator has set up for you. The **Tensorflow** image has the libraries needed for this tutorial.
4. For the workbench image: Select the image that includes **Tensorflow**: **Jupyter | Tensorflow | CUDA | Python 3.12** For the image version, select **2025.2**. ![Workbench image](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/402c5e9310e349438cb479a31f61e75d/t-fdt-create-workbench-form-image.png)
5. Under the **Deployment size** section, for **Hardware profile**, select **`default-profile`**.
6. Keep the default environment variables and storage options. ![Workbench storage](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/b2dcb0a32a3ffc73d2cf323f169f1045/t-fdt-create-workbench-form-env-storage.png)
7. For **Connections**, click **Attach existing connection**.
8. Select `My Storage` (the object storage that you configured earlier) and then click **Attach**. ![Connection form](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/77a724194b2a72c1c2777a1340ac04b4/t-fdt-create-workbench-form-data-connection.png)
9. Click **Create workbench**.

**Verification**

In the **Workbenches** tab for the project, the status of the workbench changes from `Starting` to `Running`.

![Workbench list](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/a819313bd7f84363504f2adf11135267/t-fdt-ds-project-workbench-list.png)

Note

If you made a mistake, you can edit the workbench to make changes.

![Workbench list edit](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/6777fbf612017b6af9bead63ed620b20/t-fdt-ds-project-workbench-list-edit.png)

**Next step**

Import tutorial files

### 3.2. Import tutorial filesCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

The JupyterLab environment is web-based, but all operations run on Red Hat OpenShift AI and are backed by the OpenShift cluster. This configuration allows you to run notebooks without installing local tools or consuming local CPU, GPU, or memory resources.

**Prerequisites**

You created a workbench, as described in Create a workbench.

**Procedure**

1. In the **Workbenches** tab for your project, click the link for your workbench. If prompted, log in and allow JupyterLab to authorize your user. ![Open workbench](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/6aaa0e28ba8da744e58c5c992acf46bb/t-fdt-ds-project-workbench-open.png) Your JupyterLab environment window opens. This file-browser window shows the files and folders that are saved inside your own personal space in OpenShift AI.
2. Bring the content of this tutorial inside your JupyterLab environment: On the toolbar, click the **Git Clone** icon: ![Git Clone icon](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/813a6c71086eebf5eff0caf9b0b9b8cb/t-fdt-jupyter-git-icon.png) Enter the following tutorial Git **https** URL: `https://github.com/rh-aiservices-bu/fraud-detection.git` ![Git Modal](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/abce22ede633e7f10d802a72f4ff303c/t-fdt-jupyter-git-modal.png) Select the **Include submodules** option, and then click **Clone**. In the file browser, double-click the newly-created **fraud-detection** folder to expand its contents. ![Jupyter file browser](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/bd3effb949140b537d3e5c1b9a06ccf0/t-fdt-jupyter-file-browser.png) In the left navigation bar, click the **Git** icon, and then click **Current Branch** to expand the branches and tags selector panel. On the **Branches** tab, in the **Filter** field, enter **v3.5**. ![Git Clone icon](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/4ddd84b038b5265e3d8c6cb65514b81d/t-fdt-jupyter-git-icon-version.png) Select **origin/v3.5**. The current branch changes to **v3.5**.

**Verification**

1. In the left navigation bar, click the file browser icon to view the notebooks that you cloned from Git. ![Jupyter file browser - fraud-detection](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/16f7c0fb5a9a724617d65d6f5c95b03a/t-fdt-jupyter-file-browser-2.png)
2. Verify that the Git version at the bottom of the JupyterLab window is **v3.5**.

**Next step**

Run code in a notebook

or

Train the fraud detection model

### 3.3. Run code in a notebookCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

Note

If you’re already at ease with Jupyter, you can skip to the next section.

A notebook is an environment where you have *cells* that can display formatted text or code.

This is an empty cell:

![Jupyter Cell](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/d71e3fe421a5876a2464ccb79c10dd6e/t-fdt-cell.png)

This is a cell with some code:

![Jupyter Cell Code](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/6829d93a90ff2a3f4498e2827f714a8a/t-fdt-cell_code.png)

Code cells contain Python code that you can run interactively. You can edit the code and then run it. The code does not run on your computer or in the browser, but directly in your connected environment, **Red Hat OpenShift AI** in your case.

You can run a code cell from the notebook interface or from the keyboard:

- **From the user interface:** Select the cell (by clicking inside the cell or to the left side of the cell) and then click **Run** from the toolbar. ![Jupyter Run](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/ffab426a4de03c296ad709a9667a27e1/t-fdt-run_button.png)
- **From the keyboard:** Press `CTRL` + `ENTER` to run a cell or press `SHIFT` + `ENTER` to run the cell and automatically select the next one.

After you run a cell, you can see the result of its code and information about when the code in the cell ran, as shown in this example:

![Jupyter run cell](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/639325cd1ac51dec90cb0dcecdf730f6/t-fdt-cell_run.png)

When you save a notebook, the code and the results are saved. You can reopen the notebook to view the results without having to run the program again, and still having access to the code.

Notebooks are so named because they are like a physical *notebook*: you can take notes about your experiments, along with the code itself, including any parameters that you set. You can see the output of the experiment inline (this is the result after a cell runs), along with all the notes that you want to take. To take notes, from the menu switch the cell type from `Code` to `Markdown`.

**Prerequisites**

- You have imported the tutorial files into your JupyterLab environment as described in Import tutorial files.

**Procedure**

1. In your JupyterLab environment, locate the `0_sandbox.ipynb` file and double-click it to launch the notebook. The notebook opens in a new tab in the content section of the environment. ![Notebook 0](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/ea04e543f86c0983d501224ec5176518/t-fdt-jupyter-notebook-0.png)
2. Experiment by, for example, running the existing cells, adding more cells and creating functions. You can do what you want - it is your environment and there is no risk of breaking anything or impacting other users. This environment isolation is also a great advantage brought by OpenShift AI.
3. Optionally, create a new notebook in which the code cells are run by using a Python 3 kernel: Create a new notebook by either selecting **File →New →Notebook** or by clicking the Python 3 tile in the Notebook section of the launcher window: ![New notebook](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/c861dc941942531635e6ce17e8e368be/t-fdt-new_notebook.png) You can use different kernels, with different languages or versions, to run in your notebook.

**Additional resources**

- [the Jupyter site](https://jupyter.org/)

**Next step**

Train the fraud detection model

### 3.4. Train the fraud detection modelCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

In your notebook environment, open the `1_experiment_train.ipynb` file and follow the instructions directly in the notebook. The instructions guide you through some simple data exploration, experimentation, and model training tasks.

![Jupyter Notebook 1](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/818f63cf7c9257c1392bc9e3cf0f2abc/t-fdt-jupyter-notebook-1.png)

**Procedure**

1. In the JupyterLab interface, open the `1_experiment_train.ipynb` file.
2. Follow the instructions in the notebook to explore the data, experiment with features, and train the model.
3. Save the model in Open Neural Network Exchange (ONNX) format. By using ONNX, you can transfer models between frameworks with minimal preparation and without the need for rewriting the models.

**Additional resources**

- Prepare the model for deployment

## Chapter 4. Deploying and testing a modelCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

Deploy and test a model as part of the fraud detection tutorial.

### 4.1. Prepare the model for deploymentCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

After you train a model, you can deploy it by using the OpenShift AI model serving capabilities. Model serving in OpenShift AI requires that you store models in object storage so that the model server pods can access them.

To prepare a model for deployment, you must move the model from your workbench to your S3-compatible object storage. Use the connection that you created in the Configure storage credentials section and upload the model from a notebook.

**Prerequisites**

- You created the `My Storage` connection and have added it to your workbench. ![Data storage in workbench](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/7b81877416b745da03e2fc464553ba36/t-fdt-ds-project-connections.png)

**Procedure**

1. In your JupyterLab environment, open the `2_save_model.ipynb` file.
2. Follow the instructions in the notebook to make the model accessible in storage.

**Verification**

When you have completed the notebook instructions, the `models/fraud/1/model.onnx` file is in your object storage and it is ready for your model server to use.

**Next step**

Deploy the model

### 4.2. Deploy the modelCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

You can use an OpenShift AI model server to deploy the model as an API.

**Prerequisites**

- You have saved the model as described in Prepare the model for deployment.
- You have installed KServe and enabled the model serving platform.
- You have enabled a preinstalled or custom model-serving runtime.

**Procedure**

1. In the OpenShift AI dashboard, navigate to the project details page and click the **Deployments** tab.
2. Click **Deploy model**. The **Deploy a model** wizard opens.
3. In the **Model details** section, provide information about the model: For **Model location**, select **Existing connection** and then select **My Storage**. For **Path**, enter `models/fraud`. For **Model type**, select **Predictive model**. Click **Next**.
4. In the **Model deployment** section, configure the deployment: For **Model deployment name**, enter `fraud`. For **Description**, enter a description of your deployment. For the hardware profile, keep the default value. For **Model framework (name - version)**, select `onnx-1`. For the **Serving runtime** field, accept the auto-selected runtime, `OpenVINO Model Server`. Click **Next**.
5. In the **Advanced settings** section, accept the defaults by clicking **Next**.
6. In the **Review** section, click **Deploy model**.

**Verification**

- Confirm that the deployed model is shown on the **Deployments** tab for the project, and on the **Deployments** page of the dashboard with a **Started** status. ![Deployed model status](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/786de3835b2eb06de61904cc010d8cd9/t-fdt-ds-project-model-list-status.png)

**Next step**

Test the model API

### 4.3. Test the model APICopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

After you deploy the model, you can test its API endpoints.

**Procedure**

1. In the OpenShift AI dashboard, navigate to the project details page and click the **Deployments** tab.
2. Take note of the model’s Inference endpoint URL. You need this information when you test the model API. If the **Inference endpoint** field has an **Internal endpoint details** link, click the link to open a text box that shows the URL details, and then take note of the **restUrl** value. ![Model inference endpoint](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/778533ecce111741c4fd69cd60fac0a8/t-fdt-ds-project-model-inference-endpoint.png) **NOTE:** When you test the model API from inside a workbench, you might need to edit the endpoint to specify `8888` for the port, depending on the configuration of your RHOAI installation. For example: `http://fraud-predictor.fraud-detection.svc.cluster.local:8888`
3. Return to the JupyterLab environment and try out your new endpoint. Follow the directions in `3_rest_requests.ipynb` to try a REST API call.

**Next step**

(Optional) Understand pipeline automation

(Optional) Run a pipeline generated from Python code

## Chapter 5. Implement AI pipelinesCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

Implement pipelines as part of the fraud detection tutorial.

### 5.1. Understand pipeline automationCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

Earlier, you used a notebook to train and save your model. Optionally, you can automate these tasks by using Red Hat OpenShift AI pipelines. Pipelines automate the execution of multiple notebooks and Python code. By using pipelines, you can run long training jobs or retrain your models on a schedule without having to manually run them in a notebook.

To explore the pipeline editor, complete the steps in the following procedures to create your own pipeline.

Alternately, you can skip the following procedures and instead run the `4-train-save.pipeline` file.

#### 5.1.1. Create a pipelineCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

You can create a pipeline by using the GUI pipeline editor. This pipeline automates the notebook workflow that you used earlier to train a model and save it to S3 storage.

**Prerequisites**

- You configured a pipeline server as described in Enable AI pipelines.
- If you configured the pipeline server after you created your workbench, you stopped and then started your workbench.

**Procedure**

1. Open your workbench’s JupyterLab environment. If the launcher is not visible, click **+** to open it. ![Pipeline buttons](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/aa11b9d32f84710ff14679c902fcda44/t-fdt-wb-pipeline-launcher.png)
2. Click **Pipeline Editor**. ![Pipeline Editor button](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/148acfb9f21af6b7dc68bc7bc0237b4e/t-fdt-wb-pipeline-editor-button.png) You have created a blank pipeline.
3. Set the default runtime image for when you run your notebook or Python code. In the pipeline editor, click **Open Panel**. ![Open Panel](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/e219ced5e66fd89c5fee369c20da4827/t-fdt-wb-pipeline-panel-button-loc.png) Select the **Pipeline Properties** tab. ![Pipeline Properties Tab](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/0464e7a1ec461cee5160c5a6ba875ba5/t-fdt-wb-pipeline-properties-tab.png) In the **Pipeline Properties** panel, scroll down to **Generic Node Defaults** and **Runtime Image**. Set the value to `Runtime | Tensorflow | Cuda | Python 3.12`. ![Pipeline Runtime Image0](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/02e4fddd3e117767f953890ba5a40cf3/t-fdt-wb-pipeline-runtime-image.png)
4. Select **File** → **Save Pipeline**.

**Verification**

- In the JupyterLab file browser, the pipeline file (for example, `untitled.pipeline`) appears in your working directory.

**Next step**

Add nodes to your pipeline

#### 5.1.2. Add nodes to your pipelineCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

Add some steps, or **nodes**, in your pipeline for the `1_experiment_train.ipynb` and `2_save_model.ipynb` notebooks.

**Prerequisites**

- You created a pipeline file as described in title

**Procedure**

1. From the JupyterLab file-browser panel, drag the `1_experiment_train.ipynb` and `2_save_model.ipynb` notebooks onto the pipeline canvas. ![Drag and Drop Notebooks](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/6fb24a9ce46a7144017e36bddc6a7e72/t-fdt-wb-pipeline-drag-drop.png)
2. Click the output port of `1_experiment_train.ipynb` and drag a connecting line to the input port of `2_save_model.ipynb`. ![Connect Nodes](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/7a88278848ffbcc0a7796a6350f94bc0/t-fdt-wb-pipeline-connect-nodes.png)
3. Save the pipeline.

**Verification**

- Your pipeline has two nodes.

**Next step**

Specify the training file as a dependency

#### 5.1.3. Specify the training file as a dependencyCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

Set node properties in your pipeline to specify the training file as a dependency.

Note

If you do not set this file dependency, the file is not included in the node when it runs and the training job fails.

**Prerequisites**

- You added two nodes to your pipeline as described in Add nodes to your pipeline.

**Procedure**

1. Click the `1_experiment_train.ipynb` node. ![Select Node 1](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/b4caaecf295e7a8f9966094a3f05dca9/t-fdt-wb-pipeline-node-1.png)
2. In the **Properties** panel, click the **Node Properties** tab.
3. Scroll down to the **File Dependencies** section and then click **Add**. ![Add File Dependency](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/378b6d9ebf34c3df999c3c3e7ca43cc3/t-fdt-wb-pipeline-node-1-file-dep.png)
4. Set the value to `data/*.csv` which has the data to train your model.
5. Select the **Include Subdirectories** option. ![Set File Dependency Value](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/8a5967185fa59b0b1bbc3e58fb3f9859/t-fdt-wb-pipeline-node-1-file-dep-form.png)
6. **Save** the pipeline.

**Verification**

- The training file is a dependency of the first node in your pipeline.

**Next step**

Creating output files

#### 5.1.4. Creating output filesCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

You must set the `models/fraud/1/model.onnx` file as the output file for both nodes in your pipeline.

**Prerequisites**

- You added the training file as a dependency to the first node in your pipeline, as described in Specify the training file as a dependency.

**Procedure**

1. Select node 1.
2. Select the **Node Properties** tab.
3. Scroll down to the **Output Files** section, and then click **Add**.
4. Set the value to `models/fraud/1/model.onnx`. ![Set file dependency value](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/e590e6cd3a2a423dc1a160fd63cc542b/t-fdt-wb-pipeline-node-1-file-output-form.png)
5. Repeat steps 2-4 for node 2.
6. Click **Save Pipeline**.

**Verification**

- In node 1, the notebook creates the `models/fraud/1/model.onnx` file.
- In node 2, the notebook uploads the `models/fraud/1/model.onnx` file to the S3 storage bucket.

**Next step**

Configure storage connections

#### 5.1.5. Configure storage connectionsCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

In node 2, the notebook uploads the model to the S3 storage bucket. You must set the S3 storage bucket keys by using the secret created by the `My Storage` connection that you set up in Configure storage credentials.

You can use this secret in your pipeline nodes without having to save the information in your pipeline code. This is important, for example, if you want to save your pipelines - without any secret keys - to source control.

The name of the secret is `my-storage`.

Note

If you named your connection something other than `My Storage`, you can obtain the secret name in the OpenShift AI dashboard by hovering over the help (?) icon in the **Connections** tab.

![My Storage Secret Name](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/eb2d92fb312a85001163325d188cac4e/t-fdt-dsp-dc-secret-name.png)

The `my-storage` secret includes the following fields:

- `AWS_ACCESS_KEY_ID`
- `AWS_DEFAULT_REGION`
- `AWS_S3_BUCKET`
- `AWS_S3_ENDPOINT`
- `AWS_SECRET_ACCESS_KEY`

You must set the secret name and key for each of these fields.

**Prerequisites**

- You created the `My Storage` connection, as described in Configure storage credentials.
- You set the `models/fraud/1/model.onnx` file as the output file for both nodes in your pipeline, as described in Creating output files.

**Procedure**

1. Remove any pre-filled environment variables. Select node 2, and then select the **Node Properties** tab. Under **Additional Properties**, note that some environment variables have been pre-filled. The pipeline editor inferred that you need them from the notebook code. Because you do not want to save the value in your pipelines, remove all of these environment variables. Click **Remove** for each of the pre-filled environment variables. ![Remove Env Var](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/0c41ea0faf53bc059db4cef130a435a6/t-fdt-wb-pipeline-node-remove-env-var.png)
2. Add the S3 bucket and keys by using the Kubernetes secret. Under **Kubernetes Secrets**, click **Add**. ![Add Kubernetes Secret](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/4fe8259f3fbc37330cd0df340a4fec25/t-fdt-wb-pipeline-add-kube-secret.png) Enter the following values and then click **Add**. **Environment Variable**: `AWS_ACCESS_KEY_ID` **Secret Name**: `my-storage` **Secret Key**: `AWS_ACCESS_KEY_ID` ![Secret Form](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/4b35195448a3cf527047085b7222d90c/t-fdt-wb-pipeline-kube-secret-form.png)
3. Repeat Step 2 for each of the following Kubernetes secrets: **Environment Variable**: `AWS_SECRET_ACCESS_KEY` **Secret Name**: `my-storage` **Secret Key**: `AWS_SECRET_ACCESS_KEY` **Environment Variable**: `AWS_S3_ENDPOINT` **Secret Name**: `my-storage` **Secret Key**: `AWS_S3_ENDPOINT` **Environment Variable**: `AWS_DEFAULT_REGION` **Secret Name**: `my-storage` **Secret Key**: `AWS_DEFAULT_REGION` **Environment Variable**: `AWS_S3_BUCKET` **Secret Name**: `my-storage` **Secret Key**: `AWS_S3_BUCKET`
4. Select **File** → **Save Pipeline As** to save and rename the pipeline. For example, rename it to `My Train Save.pipeline`.

**Verification**

- In the **Node Properties** tab for node 2, the **Kubernetes Secrets** section lists all five environment variables configured with the `my-storage` secret.

**Next step**

Run your pipeline

#### 5.1.6. Run your pipelineCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

You can upload and run your pipeline directly from the pipeline editor. Use either your newly created pipeline or the provided `4-train-save.pipeline` file.

**Prerequisites**

- You set the S3 storage bucket keys, as described in Configure storage connections.
- You configured a pipeline server, as described in Enable AI pipelines.
- If you created your workbench before the pipeline server was available, you stopped and restarted the workbench.

**Procedure**

1. In the JupyterLab pipeline editor toolbar, click **Run Pipeline**. ![Pipeline Run Button](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/a1dfbd751c0d2af3692a77c4fd0b3585/t-fdt-wb-pipeline-run-button.png)
2. Enter a name for your pipeline.
3. Verify that the **Runtime Configuration:** is set to `Pipeline`.
4. Click **OK**. **NOTE:** If you see an error message stating that "no runtime configuration for Pipelines is defined", you might have created your workbench before the pipeline server was available. To address this error, you must verify that you configured the pipeline server and then restart the workbench.
5. In the OpenShift AI dashboard, open your project and expand the newly created pipeline. ![New pipeline expanded](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/80fb880275b348798d6c1e91bb33dbbc/t-fdt-dsp-pipeline-complete.png)
6. Click **View runs**. ![View runs for selected pipeline](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/8b1c3ba3828e2b7124e3cd5b02018f11/t-fdt-dsp-view-run.png)
7. Click your run and then view the pipeline run in progress. ![Pipeline run progress](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/c3942d1350c582c99658aba701844b49/t-fdt-pipeline-run-complete.png)

**Verification**

- The `models/fraud/1/model.onnx` file is in your S3 bucket.

**Next step**

- (Optional) Run a pipeline generated from Python code
- Serve the model, as described in Prepare the model for deployment.

### 5.2. Run a pipeline generated from Python codeCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

Earlier, you created a simple pipeline by using the GUI pipeline editor. You might want to create pipelines by using code that can be version-controlled and shared with others. The [Kubeflow pipelines (kfp)](https://github.com/kubeflow/pipelines) SDK provides a Python API for creating pipelines. The SDK is available as a Python package. With this package, you can use Python code to create a pipeline and then compile it to YAML format. Then you can import the YAML code into OpenShift AI.

This tutorial does not describe the details of how to use the SDK. Instead, it provides the files for you to view and upload.

**Procedure**

1. Optionally, view the provided Python code in your JupyterLab environment by navigating to the `fraud-detection-notebooks` project’s `pipeline` directory. It contains the following files: `5_get_data_train_upload.py` is the main pipeline code. `build.sh` is a script that builds the pipeline and creates the YAML file. For your convenience, the output of the `build.sh` script is provided in the `5_get_data_train_upload.yaml` file. The `5_get_data_train_upload.yaml` output file is located in the top-level `fraud-detection` directory.
2. Right-click the `5_get_data_train_upload.yaml` file and then click **Download**.
3. Upload the `5_get_data_train_upload.yaml` file to OpenShift AI. In the OpenShift AI dashboard, navigate to your project page. Click the **Pipelines** tab and then click **Import pipeline**. Enter values for **Pipeline name** and **Pipeline description**. Click **Upload** and then select `5_get_data_train_upload.yaml` from your local files to upload the pipeline. ![Import pipeline](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/dd6a6b3b4aa2997f2126978ae65cd898/t-fdt-dsp-pipline-import-upload.png) Click **Import pipeline** to import and save the pipeline. The pipeline shows in graphic view. ![Graphic view of pipeline](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/f7b9dff1080ee23dfde95e543e77d746/t-fdt-python-pipeline-graph.png)
4. Select **Actions** → **Create run**.
5. On the **Create run** page, provide the following values: For **Experiment**, leave the value as `Default`. For **Name**, type any name, for example `Run 1`. For **Pipeline**, select the pipeline that you uploaded. You can leave the other fields with their default values. ![Create Pipeline Run form](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/ce7f2e5e5914669aa3daafbe681afd99/t-fdt-pipeline-create-run-form.png)
6. Click **Create run** to create the run.

**Verification**

- A new run starts immediately. ![New pipeline run](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/3a195f43f9b3e200c6284ffc2bc8b1cd/t-fdt-pipeline-run-in-progress.png)

## Chapter 6. Running a distributed workloadCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

You can distribute the training of a machine learning model across many CPUs by using by using Ray or the Training Operator.

### 6.1. Understand distributed training optionsCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

Earlier, you trained the fraud detection model directly in a notebook and then in a pipeline. You can also distribute the training of a machine learning model across many CPUs.

Distributing training is not necessary for a simple model. However, by applying it to the example fraud model, you learn how to train more complex models that require more compute power.

**NOTE:** Distributed training in OpenShift AI uses the Red Hat build of Kueue for admission and scheduling. Before you run the Ray or Training Operator examples in this tutorial, complete the Kueue resource setup tasks.

You can try one or both of the following options:

- The Ray distributed computing framework
- The Training Operator

**Additional resources**

- Set up Kueue resource
- Distribute training with Ray
- Distribute training with the Training Operator

#### 6.1.1. Distribute training with RayCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

You can use Ray, a distributed computing framework, to parallelize Python code across many CPUs or GPUs.

**NOTE:** Distributed training in OpenShift AI uses the Red Hat build of Kueue for admission and scheduling. Before you run a distributed training example in this tutorial, complete the Kueue resource setup tasks.

In your notebook environment, open the `6_distributed_training.ipynb` file and follow the instructions directly in the notebook. The instructions guide you through setting authentication, creating Ray clusters, and working with jobs.

Optionally, if you want to view the Python code for this step, you can find it in the `ray-scripts/train_tf_cpu.py` file.

![Jupyter Notebook](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/95913f7b6c49eb6fa0ba50b9b34fb449/t-fdt-jupyter-notebook.png)

**Additional resources**

- Set up Kueue resource
- [Ray TensorFlow guide](https://docs.ray.io/en/latest/train/distributed-tensorflow-keras.html)

#### 6.1.2. Distribute training with the Training OperatorCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

The Training Operator is a tool for scalable distributed training of machine learning (ML) models created with various ML frameworks, such as PyTorch.

**NOTE:** Distributed training in OpenShift AI uses the Red Hat build of Kueue for admission and scheduling. Before you run a distributed training example in this tutorial, complete the Kueue resource setup tasks.

In your notebook environment, open the `7_distributed_training_kfto.ipynb` file and follow the instructions directly in the notebook. The instructions guide you through setting authentication, initializing the Training Operator client, and submitting a `PyTorchJob`.

You can also view the complete Python code in the `kfto-scripts/train_pytorch_cpu.py` file.

![Jupyter Notebook](https://access.redhat.com/webassets/avalon/d/Red_Hat_OpenShift_AI_Self-Managed-3.5-OpenShift_AI_tutorial_-_Fraud_detection_example-en-US/images/6128e659947f185ea1217452ce2897be/t-fdt-kfto-jupyter-notebook.png)

**Additional resources**

- Set up Kueue resources
- [Training Operator PyTorchJob guide](https://www.kubeflow.org/docs/components/trainer/legacy-v1/user-guides/pytorch)

## Chapter 7. Use machine learning featuresCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

You can distribute the training of a machine learning model across many CPUs by using by using Ray or the Training Operator.

### 7.1. Understand Feature Store conceptsCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

Optionally, you can use a feature store to address common challenges in machine learning (ML) workflows. You can set up a local feature store with the fraud detection data set.

#### 7.1.1. Use machine learning features for training and inferenceCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

The Fraud Detection training notebook, `1_experiment_train.ipynb`, loads features with the following code:

```plaintext
df = pd.read_csv('data/train.csv')
X_train = df.iloc[:, [1, 2, 4, 5, 6]].values
```

In the REST Inference for model server deployment notebook, `3_rest_requests.ipynb`, the same features are manually constructed with the following code:

```plaintext
data = [0.3111400080477545, 1.9459399775518593, 1.0, 0.0, 0.0]
```

The notebooks use completely disconnected code paths for the same features. Consider the following scenario:

> You want to add `distance_from_home` as a sixth feature to improve the model. You update the training notebook to include column index `0` in `feature_indexes`, retrain the model, and deploy it. But the inference code in `3_rest_requests.ipynb` still sends only five values — nobody updated the feature vector construction there. The model now receives a `[1, 5]` shaped input when it expects `[1, 6]`, and the REST call either crashes or silently maps the wrong values to the wrong features, producing incorrect fraud predictions in production.

You want to add `distance_from_home` as a sixth feature to improve the model. You update the training notebook to include column index `0` in `feature_indexes`, retrain the model, and deploy it. But the inference code in `3_rest_requests.ipynb` still sends only five values — nobody updated the feature vector construction there. The model now receives a `[1, 5]` shaped input when it expects `[1, 6]`, and the REST call either crashes or silently maps the wrong values to the wrong features, producing incorrect fraud predictions in production.

This issue is an example of *training/serving skew* — a class of bugs where the features used during training differ from those used during inference. It is one of the most common and hardest-to-debug issues in production ML systems.

#### 7.1.2. What is Feature Store?Copy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

Feature Store in Red Hat OpenShift AI is based on the Feast open-source project. The Feature Store central feature registry provides a single place to define, discover, and manage features. It offers the following capabilities:

- **Historical feature retrieval** — Get point-in-time correct features for training.
- **Online feature serving** — Get low-latency features for real-time inference.
- **Feature services** — Curate different feature sets for different models or teams.

The following table describes the key Feature Store concepts used in this tutorial:

| Concept | Description |
|---|---|
| **Entity** | The key used to look up features (for example, a transaction ID or customer ID). |
| **Feature View** | A group of related features from a single data source. |
| **Feature Service** | A curated set of features for a specific model or use case. |
| **Offline Store** | Storage for historical feature data (used for training). |
| **Online Store** | Low-latency storage of the latest feature values (used for inference). |

**Additional resources**

- [Feast](https://feast.dev/)
- Set up a local feature store

### 7.2. Set up a local feature storeCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

In the Implementing features with Feature Store notebook, `8_feature_store_feast.ipynb`, you use Feature Store in local mode, with a SQLite-based registry and online store and a file-based offline store, which requires no external infrastructure.

The Fraud Detection tutorial is not intended for a production environment. The `8_feature_store_feast.ipynb` notebook uses local mode as a fully functional alternative.

For information on using Feature Store in a production environment, see [Configuring Feature Store](https://docs.redhat.com/en/documentation/red_hat_openshift_ai_self-managed/3.5/html/working_with_machine_learning_features/configuring_feature_store).

**Prerequisites**

- You have imported the tutorial files into your JupyterLab environment as described in Import tutorial files.
- You have run the `1_experiment_train.ipynb` notebook and it produces the `artifact/scaler.pkl`.

**Procedure**

1. In your JupyterLab environment, open the `8_feature_store_feast.ipynb` file and follow the instructions in the notebook. The notebook guides you through the following tasks: Install the `feast` Python package. Prepare a 10,000-row data subset with entity IDs and timestamps (required by Feature Store). Configure a local Feature Store instance. Define feature views and a feature service. Apply the definitions to the Feature Store registry. Materialize features to the online store. Retrieve historical features (training use case) and verify data integrity. Retrieve online features (inference use case). Integrate Feature Store features with the fraud detection model.

## Chapter 8. ConclusionCopy linkLink copied to clipboard!

Copy linkLink copied to clipboard!

Congratulations. In this tutorial, you learned how to incorporate data science, artificial intelligence, and machine learning into an OpenShift development workflow.

You used an example fraud detection model and completed the following tasks:

- Explored a pre-trained fraud detection model by using a Jupyter notebook.
- Deployed the model by using OpenShift AI model serving.
- Refined and trained the model by using automated pipelines.
- Distributed model training across multiple nodes by using Ray and the Training Operator.
- Implemented machine learning features to ensure consistency between training and inference.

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
