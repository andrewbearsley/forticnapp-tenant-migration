# AWS resources

What the AWS integration types create in an account, the permissions they grant, and the existing resources they change.

The lists come from the public <a href="https://registry.terraform.io/namespaces/lacework" target="_blank">lacework Terraform modules</a>. The console wizard and the CloudFormation templates create the same kinds of resources, but names and grouping can differ. The deployment record in **Deployment History** (step 8 in [4. Cloud accounts](04-cloud-accounts-aws.md)) is the record for your account.

## Who can use the roles

FortiCNAPP reaches an account through IAM roles. The trust policy of a cross-account role allows only:

- the principal `arn:aws:iam::434813966438:role/lacework-platform`, which is FortiCNAPP
- with the integration's external ID, in the form `lweid:aws:v2:<tenant>:<aws account>:<random>`

The external ID ties the role to one tenant. The old and new tenants get separate roles and separate external IDs.

## Summary

| Integration | Where | IAM roles | Changes to existing resources |
|---|---|---|---|
| Configuration | Every connected account. IAM is global | 1 | None |
| CloudTrail | The account that owns the trail | 1 | None with a new trail. See below for an existing trail |
| Agentless scanning | Scanned accounts, plus a set per scanned region | 4 | None. It snapshots instance volumes, then deletes the snapshots |
| EKS audit logs | Regions with EKS clusters | 3 | Adds a subscription filter to the cluster log groups |

## Configuration

Reads the configuration of AWS resources for compliance and inventory.

| Resource | Detail |
|---|---|
| IAM role | Cross-account role, trusted as described above |
| AWS managed policy | `SecurityAudit`, attached to the role |
| Customer managed policies | Six policies, attached to the role. They add read actions for services `SecurityAudit` leaves out |

Permissions: read only. The policies hold `List`, `Get` and `Describe` actions, plus a few other read actions. No write actions.

## CloudTrail

Reads CloudTrail logs for activity alerts.

**New trail** (the default):

| Resource | Detail |
|---|---|
| CloudTrail trail | Multi-region trail, named `lacework-cloudtrail` |
| S3 buckets | A log bucket and an access-log bucket. Encrypted, versioned, public access blocked |
| KMS key | Encrypts the logs |
| SNS topic | Gets a notification when a log file lands |
| SQS queue | Subscribed to the SNS topic. FortiCNAPP reads it |
| IAM role and policy | Cross-account role |

Role permissions:

- read objects in the trail bucket (`s3:Get*`, `s3:ListBucket`)
- decrypt with the trail's KMS key (`kms:Decrypt`)
- read and delete messages in its own SQS queue
- read trail, topic and account alias details (`cloudtrail:DescribeTrails`, `sns:ListTopics`, `iam:ListAccountAliases` and similar)

**Existing trail:** the integration adds an SQS queue, a subscription on the existing SNS topic, and the role. The role needs read access to the existing bucket. The bucket policy and the KMS key policy can need a statement for it.

Give the tenants separate SQS queues. A queue delivers a message to one reader only. A second trail costs extra, because AWS charges for the second copy of management events.

## Agentless scanning

Scans EC2 instance volumes for vulnerabilities, with no agent.

**Once per account (global):**

| Resource | Detail |
|---|---|
| Cross-account role | FortiCNAPP assumes it. It can start and stop scan tasks on the scan cluster, and read and write the results bucket |
| ECS task role | Used by the scanner. It creates EBS snapshots of instance volumes, reads them, then deletes them |
| ECS execution role | Pulls the scanner image and writes its logs |
| EventBridge role | Starts the scan tasks on a schedule |
| S3 bucket | Scan results. Encrypted, public access blocked, with a lifecycle rule |
| Secrets Manager secret | Holds the tenant name and the scanner's token for that tenant |

**Per scanned region:**

| Resource | Detail |
|---|---|
| VPC, public subnet, internet gateway, route table, security group | Network for the scanner. Tagged `LWTAG_*`. You can give it an existing VPC instead |
| VPC flow log and CloudWatch log group | Logs for the scan network |
| ECS cluster and task definition | Fargate cluster that runs the scanner |
| EventBridge rule | Starts scans on a schedule |

An organisation-level integration also adds a snapshot role in the member accounts.

With two tenants, two scanners run. Snapshot and Fargate costs double during the overlap, because both scanners snapshot the volumes. The second scanner also adds a VPC per region. Check the VPC quota, which is five per region by default.

## EKS audit logs

Reads Kubernetes audit logs from EKS. Turn on audit logging on the clusters first.

| Resource | Detail |
|---|---|
| CloudWatch Logs subscription filter | On the cluster log groups. Sends audit logs to Firehose |
| Kinesis Data Firehose stream | Writes the logs to S3 |
| S3 buckets | A log bucket and an access-log bucket. Encrypted, versioned, public access blocked |
| KMS key and alias | Encrypts the logs |
| SNS topic | Gets a notification when an object lands |
| IAM roles | CloudWatch Logs to Firehose, Firehose to S3, and the cross-account role |

The cross-account role can read objects in the log bucket, subscribe to the SNS topic, and read log group, Firehose and cluster details.

A log group takes two subscription filters at most. If the old tenant and another tool already use both, free one before you connect the new tenant.

## CloudFormation names

The CloudFormation templates create the same kinds of resources. `<prefix>` is the **ResourceNamePrefix** parameter, which defaults to the tenant name.

| Template | Main resources | Role permissions |
|---|---|---|
| Configuration | Role `<prefix>-laceworkcwsrole-sa` | `SecurityAudit`, three read-only managed policies, and a read-only inline policy |
| CloudTrail and Configuration | Role `<prefix>-laceworkcwssarole`. With **CreateTrail = Yes**: trail, SNS topic and SQS queue named `<prefix>-laceworkcws`, a log bucket, an access-log bucket and a KMS key | As Configuration, plus read and delete messages in its SQS queue, and read objects in the trail bucket |
| Agentless scanning | Nested stacks and two self-managed StackSets. Roles named `<prefix>-...-<suffix>`: StackSet administration and execution, cross-account, snapshot, ECS task, task execution and task event. A results bucket, a secret, and a VPC and ECS cluster per scanned region | Cross-account role: start and stop scan tasks, read and write the results bucket. Task role: create EBS snapshots, and read or delete only snapshots tagged `LWTAG_SIDEKICK` |
| EKS audit logs | SNS topic, bucket and Firehose stream named `<prefix>-lacework-eks...`, a Firehose role and a cross-account role. One subscription filter stack per cluster | Read objects in the EKS bucket, subscribe to the SNS topic, and read log group, Firehose and cluster details |

The cross-account roles trust `arn:aws:iam::434813966438:role/lacework-platform` with the tenant's external ID, as described above.

These resources stay when you delete the stack: the CloudTrail log bucket, the agentless results bucket, the EKS bucket and the ECS service-linked role.
