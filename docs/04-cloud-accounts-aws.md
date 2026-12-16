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

**Account in an AWS organisation with an organisation trail:** select Configuration and Agentless in the wizard. Connect CloudTrail with the CloudFormation template.

**Rollback:** delete the integration in the new tenant. Then delete the AWS resources listed on its deployment record. Deleting the integration alone leaves the resources running, including the agentless scan schedule.

The wizard tags its resources with the keys `lacework_tag` and `lacework_integration`. The values differ between versions, and both tenants' resources can carry the same tags. Use the deployment record, not the tags alone, to tell them apart.

## Other methods

| Method | Use it when |
|---|---|
| CloudFormation | Your change process deploys stacks, or the account receives an organisation trail. Rollback is a stack delete |
| <a href="https://registry.terraform.io/namespaces/lacework" target="_blank">lacework Terraform modules</a> | You keep infrastructure as code. Rollback is `terraform destroy` |

For an existing trail, the <a href="https://registry.terraform.io/modules/lacework/cloudtrail/aws/latest" target="_blank">lacework/cloudtrail/aws</a> module takes `use_existing_cloudtrail`, `bucket_arn`, `use_existing_sns_topic` and `sns_topic_arn`.

For an AWS Organizations or Control Tower trail, use the organisation-level integration.
