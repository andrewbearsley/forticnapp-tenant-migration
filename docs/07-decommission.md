# 7. Decommission

Start after production soaks in the new tenant.

1. Export the history you must keep: compliance reports, alerts, vulnerability reports.
2. Check the old tenant shows no active agents.
3. Disable the old agent access tokens.
4. Save the list of AWS resources for each old integration. For a console wizard integration, open it in the old tenant: the integration page lists its resources.
5. Delete the old integrations in the old tenant. This leaves their AWS resources in place.
6. Remove the old AWS resources from each account:
   - CloudFormation: delete the stack.
   - Terraform: run `terraform destroy`.
   - Console wizard or by hand: delete the resources on the list from step 4. [AWS resources](aws-resources.md) shows what to look for.
   - Keep a trail, bucket or SNS topic that the new tenant also uses.
7. Check that no IAM role still trusts FortiCNAPP with the old tenant's external ID. Check EventBridge for leftover scan schedules.
8. Disable the old SIEM channel and API keys.
9. Delete the old secrets.
10. Close the old tenant.

Both tenants' resources can carry the same `lacework*` tags. Before you delete a resource, check it against the list, or check the external ID in its role's trust policy.

**Rollback:** re-enable the old tokens, until step 10. After step 10, you can't roll back.
