# 1. Plan and inventory

Find out what the old tenant has before you plan.

## Take the inventory

1. In the old tenant, create an API key as a user or service user with read-only access: **Settings > Configuration > API keys**.
2. Add a CLI profile: `lacework configure -j <key.json> -p old-profile`.
3. Run `scripts/inventory.sh old-profile inventory/old`.
4. Read `inventory/old/summary.md`.
5. Delete the downloaded key file.

No API key? Read the same lists in the console under **Settings**.

## Read the results

| Type in `cloud-accounts.json` | Integration |
|---|---|
| `AwsCfg` | Configuration |
| `AwsCtSqs` | CloudTrail |
| `AwsSidekick` | Agentless scanning |
| `AwsEksAudit` | EKS audit logs |
| Ends in `Org` | Organisation-level |

## Ask the platform team

- How was each integration created: CloudFormation, Terraform, or by hand?
- How do workloads get the agent token: image, environment variable, secret, Helm value?
- Does anything call the FortiCNAPP API: SIEM, ticketing, scripts?
- What history must you keep, and for how long?
- Which region is each tenant in?

## Write the plan

For each environment, record:

- the cloud accounts
- the services or hosts with agents, and their token source
- the change window, the change owner and the rollback owner

Then fill in one [change runbook](../templates/change-runbook.md) for each environment.
