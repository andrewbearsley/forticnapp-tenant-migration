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

## What the integrations create

| Integration | Creates | Notes |
|---|---|---|
| Configuration | IAM role with `SecurityAudit` and FortiCNAPP read-only policies | Read-only |
| CloudTrail | Trail, S3 buckets, KMS key, SNS topic, SQS queue, IAM role | Give the new tenant its own SQS queue |
| Agentless scanning | ECS cluster, networking per region, S3 bucket, schedule, IAM roles | A second integration scans the disks again |
| EKS audit logs | Log subscription filter, Firehose stream, SNS topic, KMS key, IAM roles | A log group takes two subscription filters at most |

Existing IAM roles and workloads stay unchanged. Two options touch existing resources. The existing-trail option adds an SNS subscription and can need bucket and KMS key policy changes. EKS audit logs add a subscription filter to cluster log groups.

## CloudTrail options

| Option | Adds | Trade-off |
|---|---|---|
| New trail (template default) | A full second set | Independent. AWS charges for the second copy of management events |
| Existing trail | A second SQS queue on the existing SNS topic, plus a role | No second trail. Keep the trail when you retire the old tenant |

Give the tenants separate SQS queues. A queue delivers a message to one reader only.

For an existing trail, the <a href="https://registry.terraform.io/modules/lacework/cloudtrail/aws/latest" target="_blank">lacework/cloudtrail/aws</a> module takes `use_existing_cloudtrail`, `bucket_arn`, `use_existing_sns_topic` and `sns_topic_arn`.

For an AWS Organizations or Control Tower trail, use the organisation-level integration.

## Connect an account

1. In the new tenant, go to **Settings > Integrations > Cloud accounts > Add New**.
2. Select AWS, then CloudFormation or Terraform.
3. Select the integration types the old tenant uses for this account.
4. Deploy the template with an AWS admin role.
5. Check the new integration shows OK.
6. Check the old integration still shows OK.

   The same account, filtered by ID, in the old tenant and in the new tenant:

   ![Old tenant: the account with Agentless and Configuration integrations](images/cloud-accounts-old-tenant.png)

   ![New tenant: the same account with a Configuration integration](images/cloud-accounts-new-tenant.png)

7. Check data arrives. The first compliance assessment can take up to 24 hours.

**Rollback:** delete the new stack, or run `terraform destroy`.
