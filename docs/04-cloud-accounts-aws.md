# 4. Cloud accounts (AWS)

Connect the AWS accounts to the new tenant. The old integration keeps running until [7. Decommission](07-decommission.md).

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

- Find out how the old integrations were created. Look for CloudFormation stacks named `lacework*`, Terraform code, or resources tagged `lacework_tag`. The old method doesn't limit the new one.
- Get temporary AWS credentials for an administrator role in the account. In the AWS access portal, select the account, then **Access keys** next to the role. FortiCNAPP uses these credentials only to deploy.
- Sign in to the new tenant as a FortiCNAPP administrator.
- Pick the region for the FortiCNAPP resources.

## Connect an account with the console wizard

The wizard is called **Automated configuration**. FortiCNAPP runs Terraform for you. You don't need Terraform installed, and you have no Terraform state to keep.

1. In the new tenant, go to **Settings > Integrations > Cloud accounts > Add New**.
2. Select **AWS**, then **Automated configuration**. Click **Next**.
3. Select **Account** for one account. **Organization** connects every account in the AWS organisation.
4. Select the integration types the old tenant uses for this account.
5. Enter the temporary credentials and the default region. Click **Next**.
6. Read the **Discovery Summary**. FortiCNAPP shows what it found and what it will create. Expand an integration to change it.
7. For CloudTrail, check the new tenant gets its own SQS queue. Reusing the trail, bucket and SNS topic is fine.
8. Click **Integrate**.
9. Save the resource list the wizard shows. You need it at decommission.
10. Check the new integration shows OK.
11. Check the old integration still shows OK.

    The same account, filtered by ID, in the old tenant and in the new tenant:

    ![Old tenant: the account with Agentless and Configuration integrations](images/cloud-accounts-old-tenant.png)

    ![New tenant: the same account with a Configuration integration](images/cloud-accounts-new-tenant.png)

12. Check data arrives. The first compliance assessment can take up to 24 hours.

If one integration type fails, the wizard removes the resources for all the types. Fix the cause and run it again.

**Rollback:** delete the integration in the new tenant. Then delete the AWS resources from the list you saved in step 9.

The wizard tags its resources with `lacework_tag = self-deployment` and `lacework_integration = <type>`. If the old integrations came from the wizard too, both tenants' resources carry the same tags. Use the saved list, not the tags alone, to tell them apart.

## Other methods

| Method | Use it when |
|---|---|
| CloudFormation | Your change process deploys stacks. Rollback is a stack delete |
| <a href="https://registry.terraform.io/namespaces/lacework" target="_blank">lacework Terraform modules</a> | You keep infrastructure as code. Rollback is `terraform destroy` |

For an existing trail, the <a href="https://registry.terraform.io/modules/lacework/cloudtrail/aws/latest" target="_blank">lacework/cloudtrail/aws</a> module takes `use_existing_cloudtrail`, `bucket_arn`, `use_existing_sns_topic` and `sns_topic_arn`.

For an AWS Organizations or Control Tower trail, use the organisation-level integration.
