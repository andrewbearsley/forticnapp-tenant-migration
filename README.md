# FortiCNAPP tenant migration

A guide and two read-only tools for moving to a new <a href="https://www.fortinet.com/products/forticnapp" target="_blank">FortiCNAPP</a> (formerly Lacework) tenant after a merger or a region move.

There's no tenant-to-tenant copy. You connect your clouds and agents to the new tenant, run both tenants side by side, then retire the old one.

```mermaid
flowchart LR
    subgraph AWS["Your AWS accounts"]
        R1["IAM role A"]
        W["Workloads with agents"]
        R2["IAM role B"]
    end
    R1 --> OLD["Old tenant"]
    W -- "old token" --> OLD
    W -. "new token" .-> NEW["New tenant"]
    R2 --> NEW
    OLD --> SIEM["SIEM"]
    NEW --> SIEM
```

## Key facts

- **A cloud account can connect to both tenants at the same time.** The tenants use separate IAM roles and external IDs.
- **An agent reports to one tenant.** A new access token and a rolling deploy move it, with the same agent image. The server URL changes only if the region changes.
- History stays in the old tenant. Export what you need before it closes.

## Phases

```mermaid
flowchart LR
    P1["1. Plan"] --> P2["2. New tenant"] --> P3["3. SIEM"] --> P4["4. Registries and code"]
    P4 --> P5["5. Cloud accounts"] --> P6["6. Agents"] --> P7["7. Cutover"] --> P8["8. Decommission"]
    P7 -. "next environment" .-> P5
```

| Phase | Production impact | Rollback |
|---|---|---|
| [1. Plan and inventory](docs/01-plan-and-inventory.md) | None | n/a |
| [2. Set up the new tenant](docs/02-new-tenant-setup.md) | None | n/a |
| [3. Alerting and SIEM](docs/03-alerting-and-siem.md) | None. Duplicate alerts during the overlap | Disable the new channel |
| [4. Registries and Code Security](docs/04-registries-and-code-security.md) | None on workloads. A short gap in pull request checks if the GitHub app moves | Delete the new integration |
| [5. Cloud accounts](docs/05-cloud-accounts-aws.md) | None on workloads. Adds IAM roles and log resources | Delete the new integration and its resources |
| [6. Agents](docs/06-agents.md) | One rolling deploy per service | Previous deployment revision |
| [7. Cutover and rollback](docs/07-cutover-validation-rollback.md) | As phases 5 and 6 | As phases 5 and 6 |
| [8. Decommission](docs/08-decommission.md) | None | Not possible after the old tenant closes |

[AWS resources](docs/aws-resources.md) lists the roles, permissions and resources each integration creates.

Do phase 4 once. Do phases 5 to 7 in dev first, then work up to production. Fill in a [change runbook](templates/change-runbook.md) per environment. The cloud account steps cover AWS. Azure and GCP follow the same pattern.

## Tools

| Tool | Purpose |
|---|---|
| `scripts/inventory.sh` | Lists what a tenant has: integrations, registries, code repositories, agents, tokens, alerting, policies, users. Secrets stay out |
| `scripts/compare.py` | Compares two inventories. Prints a checklist of what the new tenant still needs |

```bash
scripts/inventory.sh old-profile inventory/old
scripts/inventory.sh new-profile inventory/new
python3 scripts/compare.py inventory/old inventory/new --out checklist.md
```

You need the <a href="https://docs.fortinet.com/document/forticnapp/latest/cli-reference" target="_blank">lacework CLI</a>, `jq`, Python 3.10 or later, and a read-only API key for both tenants.

## Use with an AI agent

The forticnapp-lacework skill lets Claude Code, Codex or GitHub Copilot read a tenant with the same CLI: <a href="https://github.com/andrewbearsley/forticnapp-lacework-skill" target="_blank">https://github.com/andrewbearsley/forticnapp-lacework-skill</a>

Example prompts:

- "List the cloud integrations in the old tenant, with account and status."
- "Which agents report to the old tenant, by ECS service or cluster?"
- "Run the inventory on both profiles, compare them, and explain what's left."

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## Disclaimer

A community project under the MIT licence. It isn't an official Fortinet product and isn't supported by Fortinet. Test in a non-production environment first. Follow your own change process. Check the <a href="https://docs.fortinet.com/product/forticnapp" target="_blank">FortiCNAPP documentation</a> for current behaviour.
