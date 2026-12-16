# 5. Cloud accounts (AWS)

Connect the AWS accounts to the new tenant. The old integration keeps running until [8. Decommission](08-decommission.md).

An account can connect to both tenants at the same time. The integrations have separate IAM roles. FortiCNAPP assumes a role only with its integration's external ID.

```mermaid
flowchart LR
    subgraph ACC["AWS account"]
        CT["CloudTrail"] --> S3["S3 bucket"] --> SNS["SNS topic"]
        SNS --> Q1["SQS queue A"] --> RA["IAM role A<br/>external ID A"]
        SNS --> Q2["SQS queue B"] --> RB["IAM role B<br/>external ID B"]
    end
    RA --> OLD["Old tenant"]
    RB --> NEW["New tenant"]
```

[AWS resources](aws-resources.md) lists the roles, permissions and resources that the integration types create, and the existing resources they change.

## Before you start

- Find out how the old integrations were created. In the old tenant, open **Cloud accounts > Deployment History**. It lists console wizard and template deployments. Accounts not listed there were connected with Terraform or by hand. The old method doesn't limit the new one.
- Get temporary AWS credentials for an administrator role in the account. Use the AWS access portal: select the account, click **Access keys** next to the role, then copy the values under **Option 3**. An `aws sts assume-role` session also works. The form needs a session token, so long-lived access keys don't work.
- Sign in to the new tenant as a FortiCNAPP administrator.
- Pick the default region for the FortiCNAPP resources, and the regions to scan if you use agentless scanning.

## Connect an account with the console wizard

The wizard is called **Automated configuration**. FortiCNAPP runs Terraform for you. You don't need Terraform installed.

1. In the new tenant, go to **Settings > Integrations > Cloud accounts > Add New**.
2. **Select method:** select **AWS**, then **Automated Configuration**.
3. **Authorize:** enter the access key ID, secret access key, session token and default region. Leave the organisation toggle off for one account.
4. On the same page, turn on **Simulate IAM permissions**. It finds denials from service control policies and permission boundaries before any resource is created.
5. **Configure:** select the integration types the old tenant uses for this account. For agentless scanning, set **Scanning regions**.
6. For CloudTrail, the wizard creates a new trail, bucket, SNS topic and SQS queue. To use the existing trail, open **Advanced options** and turn on **Use an existing CloudTrail**. Check the new tenant gets its own SQS queue.
7. **Review & Deploy:** read the plan, then deploy. It takes about 5 to 10 minutes.
8. Open **Deployment History**. Check the status of each integration type. The record lists the resources it created, by ARN.
9. Check the new integration shows OK.
10. Check the old integration still shows OK.

    The same account, filtered by ID, in the old tenant and in the new tenant:

    ![Old tenant: the account with Agentless and Configuration integrations](images/cloud-accounts-old-tenant.png)

    ![New tenant: the same account with a Configuration integration](images/cloud-accounts-new-tenant.png)

11. Check data arrives. The first compliance assessment can take up to 24 hours.

If an integration type fails, the wizard removes the resources of that type only. Types that succeeded stay deployed. Fix the cause, then click **Redeploy integrations** on the deployment record.

**Account in an AWS organisation with an organisation trail:** select Configuration and Agentless in the wizard. Connect CloudTrail with [CloudFormation](#connect-an-account-with-cloudformation).

**Rollback:** delete the integration in the new tenant. Then delete the AWS resources listed on its deployment record. Deleting the integration alone leaves the resources running, including the agentless scan schedule.

The wizard tags its resources with the keys `lacework_tag` and `lacework_integration`. The values differ between versions, and both tenants' resources can carry the same tags. Use the deployment record, not the tags alone, to tell them apart.

## Connect an account with CloudFormation

Use CloudFormation if your change process deploys stacks, or if the account receives an AWS organisation trail. A new stack runs next to the old tenant's stacks.

1. In the new tenant, go to **Settings > Integrations > Cloud accounts > Add New**.
2. Select **AWS**, then **AWS CloudFormation**. Select the integration type.
3. Download the template, or click **Run CloudFormation Template**. The second option opens the AWS console in the account and region you used last. Check both.
4. Give the stack a name that the old stacks don't use. Stack names are unique per region.
5. Keep the default **ResourceNamePrefix**. It is the new tenant's name, so the resource names differ from the old stack's.
6. For CloudTrail, keep **CreateTrail** set to **Yes**. See [Delete the old stacks](#delete-the-old-stacks) for the reason.
7. Acknowledge the IAM capabilities, then create the stack. The stack registers the integration in the new tenant. Allow a minute after `CREATE_COMPLETE`.
8. For EKS audit logs, open the new integration and use **Instrument New Cluster**. It gives a second template, one stack per cluster.

You need `AdministratorAccess` in the account to run the templates. [AWS resources](aws-resources.md#cloudformation-names) lists the names and permissions.

### Run next to the old stacks

| Item | Effect |
|---|---|
| Stack name | Must differ from the old stack in the same region, or the create fails |
| Resource names | Built from `ResourceNamePrefix`. Different tenants, different names |
| Registration | FortiCNAPP checks for a duplicate account within one tenant only |
| ECS service-linked role | An account has one `AWSServiceRoleForECS`. The agentless template tolerates an existing role and uses it |
| CloudTrail | **CreateTrail = Yes** adds a second multi-region trail. AWS allows five trails per region |
| Agentless scanning | Adds a second VPC and internet gateway per scanned region. Hosts are scanned twice during the overlap |
| EKS audit logs | Adds a second subscription filter per log group. A log group takes two at most |

### Delete the old stacks

Deleting an old stack removes nothing that a new stack created. The new integrations keep running, with one exception: a CloudTrail stack with **CreateTrail = No** that points at the old stack's trail. Deleting the old stack removes that trail, its SNS topic and its KMS key, and the new integration stops getting logs. Keep **CreateTrail = Yes**, or point the new stack at a trail that no old stack owns.

After you delete the old stacks:

- Delete the retained resources by hand: the old CloudTrail log bucket, the agentless results bucket and the EKS bucket. The templates keep them on stack delete.
- Keep `AWSServiceRoleForECS`. ECS uses it, and the template keeps it on delete.
- Delete the old agentless integration in the old tenant. Configuration, CloudTrail and EKS stacks remove their integration on delete. The agentless stack doesn't.
- Delete the old per-cluster EKS subscription filter stacks. This frees the filter slot.

## Terraform

The <a href="https://registry.terraform.io/namespaces/lacework" target="_blank">lacework Terraform modules</a> suit teams that keep infrastructure as code. Rollback is `terraform destroy`. For an existing trail, the <a href="https://registry.terraform.io/modules/lacework/cloudtrail/aws/latest" target="_blank">lacework/cloudtrail/aws</a> module takes `use_existing_cloudtrail`, `bucket_arn`, `use_existing_sns_topic` and `sns_topic_arn`.
