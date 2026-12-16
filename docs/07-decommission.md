# 7. Decommission

Start after production soaks in the new tenant.

1. Export the history you must keep: compliance reports, alerts, vulnerability reports.
2. Check the old tenant shows no active agents.
3. Disable the old agent access tokens.
4. Remove the old integrations from each account:
   - CloudFormation: delete the stack.
   - Terraform: run `terraform destroy`.
   - By hand: delete the IAM role, policies, and the CloudTrail resources made for the old tenant.
   - Keep a trail that the new tenant also uses.
5. Search each scanned region for resources tagged `lacework*`. Check EventBridge for leftover scan schedules.
6. Disable the old SIEM channel and API keys.
7. Delete the old secrets.
8. Close the old tenant.

**Rollback:** re-enable the old tokens, until step 8. After step 8, you can't roll back.
