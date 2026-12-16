# 2. Set up the new tenant

Do this before you change your cloud accounts or workloads. It has no production impact.

1. Confirm the region. Note its agent server URL (see [5. Agents](05-agents.md)).
2. Set up SSO, then add users and groups.
3. Create resource groups.
4. Create an agent access token per environment: **Settings > Configuration > Agent tokens > Add New**. Name the tokens after their environments.

   ![Create access token form, name production](images/create-agent-token.png)

5. Create custom policies and queries.
6. Set built-in policies to match the old tenant. `compare.py` lists the differences.
7. Create vulnerability and policy exceptions.
8. Create alert channels and alert rules (see [3. Alerting and SIEM](03-alerting-and-siem.md)).
9. Create report rules.

The <a href="https://registry.terraform.io/providers/lacework/lacework/latest/docs" target="_blank">lacework Terraform provider</a> can do steps 3 to 9 as code. Your change board can then review a plan.

## Check

Run the inventory on the new tenant, then `compare.py`. Expect open items for cloud integrations, and for token names and users that differ on purpose.
